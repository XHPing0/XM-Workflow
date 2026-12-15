"""Node detail and atomic, version-aware parameter updates shared by the workspaces."""
from copy import deepcopy

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QUndoCommand
from PySide6.QtWidgets import QMenu, QMessageBox

from mainapp import ui
from mainapp.zujian.canvas_undo import history, refresh
from .fusion_kit import Board, ACCENT, MUTED, GREEN, RED, guarded, label_icon, shadow, icon
from .fusion_diagram import Diagram
from .documents import fingerprint


def outgoing(node):
    return {key for key,port in node.outputs if port.edges}


def ports_key(node, params):
    if node.spec.name in ("鼠标","键盘"):
        return bool(params.get("post_wait"))
    if node.spec.name=="场景":
        from mainapp.script_engine.scenes import ports
        return ports(params)
    if node.spec.name=="调用":
        from mainapp.script_engine.contracts import result_ports
        return result_ports(params)
    return None


class ParamsEdit(QUndoCommand):
    card_ids = frozenset()

    def __init__(self, scene, node, after, title, settings=None, member_order=None):
        super().__init__(title)
        self.scene,self.node = scene,node
        self.before,self.after = deepcopy(node.params),deepcopy(after)
        self.member_order=member_order
        if member_order is not None:
            removed=set(range(len(node.params.get("成员",[]))))-set(member_order)
            if any(port.edges and any(name.startswith(f"#{i+1} ") for i in removed)
                   for name,port in node.inputs+node.outputs):
                raise ValueError("成员仍有连线，请先断开对应端口。")
        self.ports = ports_key(node,self.before)!=ports_key(node,self.after)
        self.edges = self.edge_signature()
        self.settings = (deepcopy(scene.workflow_settings), deepcopy(settings)) if settings is not None else None

    def edge_signature(self):
        return sorted((name, len(port.edges)) for name,port in self.node.inputs+self.node.outputs if port.edges)

    def valid(self, expected):
        return (not self.scene.engine_locked and self.scene.nodes.get(self.node.node_id) is self.node
                and self.node.params==expected and (not (self.ports or self.member_order is not None) or self.edge_signature()==self.edges)
                and (not self.settings or self.scene.workflow_settings==self.settings[int(expected is self.after)]))

    def prepare(self):
        if not self.valid(self.after):
            raise ValueError("卡片或连线已有其他修改，无法撤销此操作。")

    def can_redo(self):
        return self.valid(self.before)

    def restore(self, values):
        if self.settings:
            self.scene.workflow_settings=deepcopy(self.settings[int(values is self.after)])
        self.node.params.clear()
        self.node.params.update(deepcopy(values))
        if self.node.spec.name in ("组合","顺序") and (self.member_order is not None or
                any(self.before.get(k)!=self.after.get(k) for k in ("成员","成员显示","成员批注"))):
            order=self.member_order or []
            moves=[(i,j) for j,i in enumerate(order) if i is not None]
            if values is self.before:
                moves=[(j,i) for i,j in moves]
            self.node._member_port_map={f"#{i+1} {suffix}":f"#{j+1} {suffix}"
                                        for i,j in moves for suffix in ("参数","条件")}
            try:
                self.node.set_composition_titles(values.get("成员",[]))
            finally:
                self.node._member_port_map={}
            self.node.params.clear()
            self.node.params.update(deepcopy(values))
            self.scene.recompute_branch_codes()
            self.edges=self.edge_signature()
        if self.ports:
            self.node.build_ports()
        elif self.node.spec.name=="场景":
            self.node.refresh_output_port_labels()
        if self.settings:
            for other in self.scene.nodes.values():
                if other.spec.name=="场景":
                    other.refresh_output_port_labels()
        self.node._refresh_info_rows()
        self.node.update()
        refresh(self.scene)

    def undo(self):
        self.restore(self.before)

    def redo(self):
        self.restore(self.after)


def update_node(shell, node, params, original, title="修改卡片属性", settings=None, member_order=None):
    scene = shell.host.scene
    if (scene.engine_locked or shell.controls.manager.active_scripts()
            or scene.nodes.get(node.node_id) is not node or node.params != original):
        raise ValueError("工作流运行中或卡片已更改，请停止运行并重新打开卡片。")
    if not params.get("post_wait") and original.get("post_wait") and outgoing(node)&{"超时","采集失败"}:
        raise ValueError("请先处理后置等待的超时或采集失败连线。")
    if original != params or settings is not None and scene.workflow_settings != settings:
        history(scene).stack().push(ParamsEdit(scene,node,params,title,settings,member_order))


class Draft(Board):
    """Editors hold their own values until Apply and check the target again on commit."""
    def __init__(self, shell, node):
        super().__init__(shell)
        self.node = node
        self.workflow = shell.host.active_script
        self.original = deepcopy(node.params)
        self.dirty = False

    def change(self, *_):
        self.dirty = True

    def commit(self, params, settings=None):
        if self.workflow != self.host.active_script:
            raise ValueError("当前工作流已切换，请重新选择卡片")
        update_node(self.shell,self.node,params,self.original,settings=settings)
        self.original = deepcopy(self.node.params)
        self.dirty = False

    def cancel(self):
        self.dirty = False
        self.shell.back()

    def leave(self):
        if not self.dirty:
            return True
        choice = QMessageBox.question(self,"未应用的卡片修改","放弃本页尚未应用的修改？",
                                      QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
        return choice == QMessageBox.Yes

    def advanced(self):
        if not self.leave():
            return
        self.dirty = False
        current = self.host.scene.nodes.get(self.node.node_id) is self.node
        self.shell.back()
        if current:
            self.shell.edit_card(self.node,advanced=True)


class Detail(Board):
    def __init__(self, shell, node, result=None):
        super().__init__(shell)
        self.node = node
        self.workflow = shell.host.active_script
        self.graph = self.area(Diagram(self,self.controls.root,"detail"),0,0,1672,875)
        self.graph.opened.connect(self.focus)
        self.graph.selected.connect(self.pick)
        self.result = result or {}
        self.fingerprint = None
        self.graph.set_graph(self.controls.canvas.graph(),node.node_id,self.result)
        self.left = self.action(self,"",self.shell.back,19,20,44,43,"chevron-right",tip="返回卡片库")
        self.right = self.action(self,"",self.properties,1609,20,44,43,"left",tip="卡片属性")
        self.actions = self.surface(408,161,529,65,True)
        self.test = self.action(self.actions," 测试",self.recognize,8,5,130,54,"play","plain",20)
        self.action(self.actions," 复制",self.copy,150,5,136,54,"copy","plain",20)
        self.point = self.action(self.actions," 断点",self.toggle,304,5,130,54,"link","plain",20)
        self.point.setCheckable(True)
        self.action(self.actions,"",self.menu,451,5,71,54,"more","plain",tip="更多卡片操作")
        for x in (145,293,443):
            self.divider(self.actions,x,17,1,31)
        self.zoom = self.action(self," 150%",self.zoom_menu,35,794,160,48,"search")
        self.graph.zoomed.connect(lambda scale:self.zoom.setText(f"  {scale*150:.0f}%"))
        self.subset=self.title(self,"",79,19,517,46,17,False,MUTED)
        self.summary = self.surface(623,769,426,69,True)
        self.check = self.area(label_icon(self.summary,"circle-check",GREEN,34),23,16,36,36)
        self.status = self.title(self.summary,"",74,8,181,51,23)
        self.divider(self.summary,258,17,1,35)
        self.time = self.title(self.summary,"",281,9,134,50,19,False,MUTED)
        self.sync()

    def resized(self):
        if hasattr(self,"actions"):
            self.position(self.actions,(self.graph.focus_x()*1672-264.5,161,529,65))

    def sync(self):
        self.resized()
        count=len(self.graph.neighborhood())
        self.subset.setText(f"当前卡片与直接相连的 {count-1} 张卡片" if count<self.graph.total and count>1
                            else "当前卡片暂无连线" if count==1 else "")
        self.point.setChecked(bool(self.node.params.get("调试断点")))
        self.point.setToolTip("移除断点" if self.point.isChecked() else "设置断点")
        testable=self.node.spec.name in ("图片","OCR","颜色")
        self.test.setEnabled(testable)
        self.test.setToolTip("打开视觉工作台" if testable else "仅图片、OCR 和颜色卡支持单帧测试")
        self.summary.setVisible(testable)
        ready=self.result.get("matched")
        self.status.setText("单卡测试通过" if ready else "单卡未命中" if ready is False else "等待单卡测试")
        self.check.setPixmap(icon("circle-check" if ready else "info", GREEN if ready else RED if ready is False else MUTED,34).pixmap(34))
        ms=self.result.get("duration_ms")
        self.time.setText(f"耗时  {ms:g} ms" if ms is not None else "耗时  —")

    def activate(self, visible):
        if not visible:
            return
        if self.host.scene.nodes.get(self.node.node_id) is not self.node:
            self.info("工作流已更改，请重新打开卡片")
            QTimer.singleShot(0,self.shell.back)
            return
        graph=self.controls.canvas.graph()
        key=fingerprint(graph)
        if key!=self.fingerprint:
            if self.fingerprint and self.result.get("signature")!=fingerprint(self.node.params):
                self.result = {}
            self.graph.set_graph(graph,self.node.node_id,self.result)
            self.fingerprint=key
            self.sync()

    def show_result(self, result):
        self.result=dict(result,signature=fingerprint(self.node.params))
        self.graph.result = self.result
        self.graph.update()
        self.sync()

    def recognize(self):
        self.shell.open("recognition",node=self.node)

    def copy(self):
        if self.host.scene.nodes.get(self.node.node_id) is self.node:
            ui.copy_nodes_to_clipboard(self.host.scene,[self.node])
            self.info("已复制卡片，可返回编排粘贴")

    def toggle(self):
        values=dict(self.node.params)
        values["调试断点"]=not values.get("调试断点")
        guarded(self,lambda:update_node(self.shell,self.node,values,self.node.params,"切换断点"))
        self.sync()
        if self.point.isChecked():
            self.controls.manager.fusion_breakpoints=True
            self.info("已启用编辑器断点，下一次从编排页运行时生效")

    def menu(self):
        menu=QMenu(self)
        menu.addAction("编辑属性",self.properties)
        menu.addAction("定位到画布",lambda:self.focus(self.node.node_id))
        menu.addAction("恢复视图",self.graph.reset)
        menu.exec(self.actions.mapToGlobal(self.actions.rect().bottomRight()))

    def properties(self):
        self.shell.edit_card(self.node)

    def pick(self,key):
        if key!=self.node.node_id:
            self.focus(key)

    def focus(self,key):
        if self.workflow!=self.host.active_script or key not in self.host.scene.nodes:
            return
        if self.shell.switch(0):
            self.controls.canvas.focus(self.workflow,[key])

    def zoom_menu(self):
        menu=QMenu(self)
        for pct in (75,100,125,150,175,200):
            def choose(checked=False,value=pct):
                self.graph.reset()
                self.graph.zoom=value/150
                self.graph.update()
                self.zoom.setText(f"  {value}%")
            menu.addAction(str(pct)+"%",choose)
        menu.exec(self.zoom.mapToGlobal(self.zoom.rect().topLeft()))
