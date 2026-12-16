"""Compact live property forms over the real canvas and its native undo stack."""
from copy import deepcopy

from PySide6.QtCore import Qt,QEvent,QTimer
from PySide6.QtWidgets import (QFrame,QWidget,QScrollArea,QSizePolicy,QAbstractSpinBox)
from .fusion_capture import Job
from .fusion_fields import Form,action,fixed
from .fusion_kit import (ACCENT,STYLE,MUTED,Spin,ellipsis,text,rule,row_layout,font,icon,shadow)
from .fusion_motion import reveal


# Short summaries are also used on the upstream/downstream diagram.
FIELDS={
    "启停":"启停控制 启停模式 启停热键 启停按键",
    "中转":"传入参数类型 数据处理方式 范围重塑方式 处理值 时间规则 计算算式 文本前缀 文本后缀",
    "延迟":"延迟模式 时长 抖动最小值 抖动最大值 目标时间 备用时长",
    "键盘":"按键类型 按键 执行方式 输入模式 注入模型 使用传入参数",
    "鼠标":"按键 执行方式 输入模式 移动坐标 使用传入参数 长按时长",
    "OCR":"操作模式 判断模式 识别模式 识别范围 反向判断",
    "颜色":"取色模式 颜色 坐标 识别范围 反向判断 识别模式",
    "变化":"侦测模式 侦测类型 目标状态 确认帧数 轮询间隔ms 超时模式",
    "场景":"candidates on_no_match poll_ms timeout_ms cooldown_ms",
    "稳定":"mode region interval_ms confirm_frames timeout_ms",
    "调用":"workflow_id inputs outputs timeout_ms retries",
    "返回":"result values",
    "进度":"operation key amount checkpoint_id require_scene",
    "录制":"录制类型 录制数据名 输入模式 注入模型 绑定目标窗口",
    "系统":"操作类型 计时方式 计时时长",
    "组合":"成员 operator min_hits confirm_frames hold_ms",
    "顺序":"成员 成员设置",
}
LABELS={"candidates":"候选场景","on_no_match":"未命中","poll_ms":"检测间隔","timeout_ms":"总超时",
        "cooldown_ms":"冷却时间","mode":"等待方式","region":"检测区域","interval_ms":"采样间隔",
        "confirm_frames":"确认帧数","workflow_id":"调用目标","inputs":"传入值","outputs":"接收值",
        "retries":"重试次数","result":"业务结果","values":"返回字段","operation":"记录方式",
        "key":"进度名称","amount":"数量","checkpoint_id":"检查点","require_scene":"验证场景",
        "operator":"判断方式","min_hits":"至少命中","hold_ms":"持续时间","轮询间隔ms":"轮询间隔"}
VALUES={"stable":"等待稳定","change":"等待变化","change_then_stable":"变化后稳定",
        "unknown":"未知","wait":"等待","all":"全部满足","any":"任一满足",
        "count":"计数","checkpoint":"检查点","increment":"累加","set":"设置"}


def card_fields(kind,p):
    items=[]
    for key in FIELDS.get(kind,"").split():
        value=p.get(key)
        if value is None or value=="":
            continue
        if type(value) is bool:
            shown="开启" if value else "关闭"
        elif key in ("region","移动坐标","坐标","识别范围") and isinstance(value,(list,tuple)):
            shown=", ".join(map(str,value[:4]))
        elif isinstance(value,(list,tuple,dict)):
            shown=f"{len(value)} 项"
        elif isinstance(value,(str,int,float)):
            shown=str(value).replace("\n"," ")[:140]
            if key in ("mode","operation","operator","on_no_match"):
                shown=VALUES.get(shown,shown)
            if key.endswith(("_ms","ms")) or key in ("时长","备用时长","抖动最小值","抖动最大值"):
                shown+=" ms"
        else:
            continue
        items.append((LABELS.get(key,key),shown))
        if len(items)==5:
            break
    if not items:
        items.append(("卡片设置","使用默认值"))
    return items


def overview(node):
    items=card_fields(node.spec.name,node.params)
    if len(items)<5:
        incoming=sum(len(port.edges) for _,port in node.inputs)
        outgoing=sum(len(port.edges) for _,port in node.outputs)
        items.append(("原生连线",f"{incoming} 入   {outgoing} 出"))
    return tuple(items)


class PanelGrip(QWidget):
    def __init__(self,panel):
        super().__init__(panel)
        self.panel=panel
        self.setCursor(Qt.SizeHorCursor)
        self.setToolTip("拖动调节属性宽度，双击恢复")
        self.setAccessibleName("调整属性面板宽度")
        self.origin=None

    def mousePressEvent(self,event):
        if event.button()==Qt.LeftButton:
            self.origin=event.globalPosition().x(),self.panel.width()

    def mouseMoveEvent(self,event):
        if self.origin and event.buttons()&Qt.LeftButton:
            x,width=self.origin
            self.panel.editor.panel_width=max(310,min(510,round(width+x-event.globalPosition().x())))
            self.panel.editor.arrange()

    def mouseReleaseEvent(self,event):
        if self.origin:
            self.origin=None
            self.panel.shell.index.remember("panel_width",self.panel.editor.panel_width)

    def mouseDoubleClickEvent(self,event):
        self.origin=None
        self.panel.editor.panel_width=0
        self.panel.shell.index.remember("panel_width",0)
        self.panel.editor.arrange()


class Inspector(QFrame):
    """One editor per selection with conflict-aware, undoable field changes."""
    def __init__(self,editor):
        super().__init__(editor)
        self.editor,self.host=editor,editor.host
        self.shell=self.host.fusion
        self.node=self.key=self.member=None
        self.expected={}
        self.opened={}
        self.controls={}
        self.visual=None
        self.pending={}
        self.sections={}
        self.template_index=0
        self.locked=self.rendering=self.committing=False
        self.serial=0
        self.work=Job(self)
        self.frame=self.source=self.result=None
        self.setObjectName("xmInspector")
        self.setStyleSheet(STYLE.replace("#fusionPage","#xmInspector")+"""
           #xmInspector {background:white;border:1px solid #dfe4ed;border-radius:15px;}
           #xmInspector QScrollArea,#xmInspector QWidget#inlineBody {background:white;border:0;}
           #xmInspector QPushButton {border-radius:8px;padding:0 4px;}
           #xmInspector QComboBox,#xmInspector QLineEdit,#xmInspector QSpinBox,
           #xmInspector QPlainTextEdit,#xmInspector QDoubleSpinBox {border-radius:7px;padding:2px 7px;}
           #xmInspector QPushButton#breakpoint:checked {background:#fff0f1;color:#ba3043;}
           #xmInspector QSlider::handle:horizontal {width:16px;margin:-6px 0;border-radius:8px;}
        """)
        shadow(self,13,3)
        outer=row_layout(self,0,vertical=True)
        outer.setContentsMargins(2,3,2,5)
        top=QWidget(self)
        head=row_layout(top,4)
        head.setContentsMargins(12,5,7,3)
        self.heading=text(top,"卡片属性",16,True)
        head.addWidget(self.heading)
        self.number=text(top,"",13,False,MUTED)
        head.addWidget(self.number)
        head.addStretch()
        self.expand=action(top,"",self.detail,"arrow-up-right","plain","查看上下游连线")
        fixed(self.expand,32)
        self.close_button=action(top,"",self.unselect,"close","plain","关闭属性面板")
        fixed(self.close_button,32)
        head.addWidget(self.expand)
        head.addWidget(self.close_button)
        outer.addWidget(top)
        line=QWidget(self)
        names=row_layout(line,6)
        names.setContentsMargins(13,3,13,7)
        self.badge=text(line)
        names.addWidget(self.badge)
        self.title=text(line,"",15,True)
        self.title.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        names.addWidget(self.title,1)
        self.kind=text(line,"",13,False,MUTED)
        names.addWidget(self.kind)
        outer.addWidget(line)
        for i in range(2):
            divider=rule(self)
            divider.setFixedHeight(1)
            outer.addWidget(divider)
            if not i:
                self.scroll=QScrollArea(self)
                self.scroll.setWidgetResizable(True)
                self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
                outer.addWidget(self.scroll,1)
        bottom=QWidget(self)
        actions=row_layout(bottom,6)
        actions.setContentsMargins(9,6,10,2)
        self.debug=action(bottom,"断点",self.toggle_breakpoint,"bug","plain","卡片断点在启用编排断点后生效")
        self.debug.setObjectName("breakpoint")
        self.debug.setCheckable(True)
        fixed(self.debug,68)
        actions.addWidget(self.debug)
        self.more=action(bottom,"视觉工作台",self.workspace,"","outline","在大图上框选、取色和测试，可更换样本或连续测试")
        actions.addWidget(self.more,1)
        self.test=action(bottom,"测试一次",self.single,"play","primary","获取最新画面测试一次，不点击、不执行后续动作")
        actions.addWidget(self.test,1)
        self.status=text(bottom,"修改自动应用",13,False,MUTED,Qt.AlignRight|Qt.AlignVCenter)
        actions.addWidget(self.status,1)
        outer.addWidget(bottom)
        self.grip=PanelGrip(self)
        self.grip.raise_()

    @staticmethod
    def parts(template):
        name=str(template.get("name") or template.get("file_base") or "图片")
        base,sep,suffix=name.rpartition("-")
        if sep and suffix.strip().isdecimal() and len(suffix.strip())<=4:
            return base,min(100,int(suffix))
        return name,100

    def resizeEvent(self,event):
        super().resizeEvent(event)
        self.grip.setGeometry(0,42,7,max(12,self.height()-85))
        if self.node:
            ellipsis(self.title,self.full_title,max(54,self.width()-self.kind.sizeHint().width()-74))
        for control in self.findChildren(Spin):
            control.fit_value()

    def eventFilter(self,watched,event):
        if event.type()==QEvent.FocusOut and watched in self.pending:
            self.flush(watched)
        return super().eventFilter(watched,event)

    def flush(self,field):
        if self.rendering or self.committing or field not in self.pending:
            return True
        commit,_=self.pending[field]
        return commit()

    def has_pending(self):
        if not self.node or self.rendering or self.committing:
            return False
        return any(changed() for _,changed in self.pending.values()) or any(
            isinstance(c,QAbstractSpinBox) and c.hasFocus() and c.lineEdit().isModified()
            for c in self.controls.values())

    def finish(self):
        if self.rendering or self.committing or not self.node:
            return True
        for field in tuple(self.pending):
            if not self.flush(field):
                return False
        for control in self.controls.values():
            if isinstance(control,QAbstractSpinBox) and control.hasFocus():
                control.interpretText()
                # Ctrl+S commits without moving focus away from the spin box.
                control.lineEdit().setModified(False)
        return True

    def current(self):
        n=self.node
        return (n is not None and not self.host.scene.engine_locked and self.host.scene.nodes.get(n.node_id) is n
                and self.host.active_script==self.workflow and self.expected==n.params)

    def message(self,value):
        self.shell.message(value)

    def clear(self):
        if self.node is None:
            return
        self.finish()
        self.serial+=1
        self.node=self.key=self.member=None
        self.pending={}
        self.controls={}
        self.expected={}
        self.frame=self.source=self.result=None

    def change(self,values,*,remove=(),rebuild=False,settings=None,member_order=None):
        if self.rendering or self.committing:
            return False
        if not self.current():
            self.key=None
            self.message("卡片已更改或正在运行，请重新选择")
            return False
        p=deepcopy(self.expected)
        target=p
        if self.member is not None:
            # Opening a member of an older workflow must not populate missing
            # defaults or add an undo command. Allocate rows on the first edit.
            rows=p.get("成员设置") or []
            p["成员设置"]=rows
            while len(rows)<len(p["成员"]):
                rows.append({})
            target=rows[self.member]
        target.update(deepcopy(values))
        for key in remove:
            target.pop(key,None)
        if p==self.expected and settings is None:
            return True
        self.committing=True
        try:
            from .fusion_node import update_node
            update_node(self.shell,self.node,p,self.expected,settings=settings,member_order=member_order)
            self.expected=deepcopy(self.node.params)
        except (KeyError,ValueError,RuntimeError,TypeError) as exc:
            self.message(str(exc))
            self.key=None
            return False
        finally:
            self.committing=False
        self.serial+=1
        self.result=None
        if rebuild:
            self.render()
        elif self.recognition:
            self.visual.invalidate()
        self.shell.bar.refresh()
        return True

    def toggle_breakpoint(self):
        if self.member is not None:
            return
        if self.change({"调试断点":self.debug.isChecked()}) and self.debug.isChecked():
            self.editor.controls.manager.fusion_breakpoints=True
            self.message("已启用编排断点，下一次从编排页运行时生效")

    def unselect(self):
        if self.finish():
            self.host.scene.clearSelection()

    def detail(self):
        if self.current() and self.finish():
            self.shell.open("detail",node=self.node)

    def single(self):
        if self.current() and self.finish() and self.recognition:
            self.visual.request("test")

    def workspace(self,intent="",**options):
        if self.current() and self.finish() and self.recognition and not self.locked:
            return self.shell.open("recognition",node=self.node,member=self.member,
                                   index=self.template_index,intent=intent,**options)

    def show_member(self,index):
        if not self.current() or not self.finish():
            return
        if index is not None:
            items=self.expected.get("成员",[])
            if not 0<=index<len(items):
                return
            values=self.expected.get("成员设置") or []
            if not isinstance(values,list) or index<len(values) and not isinstance(values[index],dict):
                return self.message("当前成员的设置无效")
        self.serial+=1
        self.member=index
        self.frame=self.source=self.result=None
        self.template_index=0
        self.render(reset=True)

    def display(self,node,title,glyph):
        if self.committing or self.rendering:
            return
        locked=bool(self.host.scene.engine_locked or self.editor.controls.manager.active_scripts())
        conf=self.host.scene.workflow_settings.get("capture_default")
        key=(id(node),self.host.active_script,node._display_name,locked,conf)
        if self.key==key and self.expected==node.params:
            return
        reset=self.node is not node
        if reset:
            self.finish()
        if reset or not self.key or self.key[-1]!=conf or self.expected!=node.params:
            self.serial+=1
            self.frame=self.source=self.result=None
        if reset:
            self.template_index=0
            self.member=None
            self.opened={}
        self.key,self.node,self.locked=key,node,locked
        self.workflow=self.host.active_script
        self.expected=deepcopy(node.params)
        self.kind_title,self.glyph=title,glyph
        self.render(reset)

    def render(self,reset=False):
        if self.rendering or not self.node:
            return
        self.rendering=True
        try:
            self._render(reset)
        finally:
            self.rendering=False

    def shutdown(self):
        self.rendering=True
        self.work.close()

    def _render(self,reset):
        previous=0 if reset else self.scroll.verticalScrollBar().value()
        if self.member is not None and not 0<=self.member<len(self.expected.get("成员",())):
            self.member=None
        if self.member is None:
            self.card_type=self.node.spec.name
            self.full_title=self.node._display_name or self.kind_title
            self.kind.setText(self.kind_title if self.full_title!=self.kind_title else "")
            glyph=self.glyph
        else:
            self.card_type=self.expected["成员"][self.member]
            title,glyph=self.editor.library.labels.get(self.card_type,(self.card_type,"box"))
            self.full_title=f"{self.member+1} · {title}"
            self.kind.setText(self.kind_title)
        self.number.setText(f"#{self.node.node_id:02d}")
        self.badge.setPixmap(icon(glyph,ACCENT,20).pixmap(20))
        ellipsis(self.title,self.full_title,max(54,self.width()-self.kind.sizeHint().width()-74))
        self.recognition=self.card_type in ("图片","OCR","颜色")
        self.debug.setVisible(self.member is None)
        self.debug.setChecked(bool(self.expected.get("调试断点")))
        self.debug.setEnabled(not self.locked)
        self.status.setVisible(not self.recognition or self.locked)
        self.status.setText("运行中 · 只读" if self.locked else "修改自动应用")
        self.test.setVisible(self.recognition and not self.locked)
        self.test.setEnabled(not self.work.future)
        self.test.setText("测试一次")
        self.more.setVisible(self.recognition and not self.locked)
        self.controls={}
        self.sections={}
        self.pending={}
        body=QWidget()
        body.setObjectName("inlineBody")
        params=self.params()
        form=Form(self,body,params,self.change)
        if self.member is not None:
            form.add(action(body,"返回"+self.kind_title,lambda:self.show_member(None),"left","plain"))
        if self.recognition:
            from .fusion_vision_fields import Visual
            self.visual=Visual(form)
        else:
            self.visual=None
            from .fusion_card_fields import build
            build(form,self.card_type)
        if "高级设置" in self.sections:
            self.advanced=self.sections["高级设置"].button
        body.setEnabled(not self.locked)
        old=self.scroll.takeWidget()
        if old:
            old.hide()
            old.deleteLater()
        self.scroll.setWidget(body)
        body.show()
        self.scroll.verticalScrollBar().setValue(previous)
        if reset and self.isVisible():
            reveal(body,130,.26)
        self.grip.raise_()

    def params(self):
        if self.member is None:
            return self.expected
        rows=self.expected.get("成员设置") or []
        return rows[self.member] if self.member<len(rows) else {}
