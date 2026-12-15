"""Packaging workspace. Use the installed builder, points check and native progress dialog."""
from pathlib import Path
from PySide6.QtCore import Qt,QTimer,Signal,QSignalBlocker
from PySide6.QtWidgets import QMessageBox,QFileDialog
from mainapp.zujian import package_dialog as native, package_builder
from .fusion_capture import Job
from .fusion_kit import (Board, Segments, select, line_edit, label_icon, ellipsis,
                         icon, recolor, INK, MUTED, ACCENT, GREEN)


def stem_for(value):
    stem=value.strip()
    if stem.lower().endswith(".exe"):
        stem=stem[:-4]
    return package_builder.sanitize_stem(stem)


def paths(directory,stem,portable):
    root=Path(directory)
    if portable:
        root=root/(stem+"_"+native.L("pk_portable_suffix"))
    return root,root/(stem+".exe"),root/(stem+"_数据")


def preflight(entries):
    """Follow the same dependency closure as the player without building or touching output."""
    from mainapp.ui import MainWindow
    from mainapp.script_engine.compiler import compile_workflow
    from mainapp.script_engine.bundle import prepare
    from mainapp.script_engine import dependencies
    count=0
    names=set()
    for name,path in entries:
        graph=MainWindow.decode_workflow(path.read_bytes())
        plan=compile_workflow(graph,name,str(path.parent))
        _,assets=prepare(plan)
        count+=len(assets)
        names.add(name)
        names.update(sub.script_name for _,sub in dependencies.traverse(plan))
    return count,names


class Builder(native.PackageExeDialog):
    changed=Signal()

    def __init__(self,host):
        self.ready=False
        self.disposed=False
        self.approved_path=""
        super().__init__(host)

        self._env_checked_on_show=True
        self._debounce=QTimer(self,singleShot=True,interval=260)
        self._debounce.timeout.connect(self._check_env_async)
        self.cmb_mode.setCurrentIndex(self.cmb_mode.findData("portable"))

    def _on_env_path_changed(self,_):
        self._env_seq+=1
        self.ready=False
        self.btn_build.setEnabled(False)
        if hasattr(self,"_debounce"):
            self._debounce.start()
            self.changed.emit()

    def _check_env_async(self):
        if self.disposed:
            return
        self._debounce.stop()
        self.ready=False
        self._env_seq+=1
        super()._check_env_async()
        self.changed.emit()

    def _on_env_checked(self,res):
        if self.disposed or res.get("_seq")!=self._env_seq:
            return
        super()._on_env_checked(res)
        self.ready=bool(res.get("ok"))
        self.approved_path=self._env_path() if self.ready else ""
        self.changed.emit()

    def selected(self):
        return list(self._multi_names) if self.chk_multi.isChecked() else [self.cmb_script.currentText()]

    def busy(self):
        return bool(self._thread and self._thread.is_alive())

    def _start_build(self):
        if self.busy():
            return
        if not self.ready or self.approved_path!=self._env_path() or not self._env_path():
            self._check_env_async()
            return
        parent=self if self.isVisible() else self.mw
        name=self.edit_exe_name.text().strip()
        stem=stem_for(name)
        raw=name[:-4] if name.lower().endswith(".exe") else name
        if not raw or raw!=stem or Path(stem).is_reserved():
            return QMessageBox.warning(parent,"检查打包设置","请输入有效的 EXE 文件名，不要包含目录。")
        directory=self.edit_outdir.text().strip()
        if not directory or not Path(directory).is_absolute():
            return QMessageBox.warning(parent,"选择目录","请选择完整的输出目录。")
        try:
            entries=[(n,Path(self.mw._workflow_file_path(n))) for n in self.selected()]
            _,names=preflight(entries)
            if any(n in self.mw.script_dirty for n in names):
                raise ValueError("主流程或子流程仍有未保存的修改，请先保存再打包。")
            portable=self.cmb_mode.currentData()=="portable"
            root,_,_=paths(directory,stem,portable)
            library=entries[0][1].resolve().parent.parent
            if root.resolve().is_relative_to(library) or library.is_relative_to(root.resolve()):
                raise ValueError("为避免覆盖源文件，请把输出目录与工作流库分开。")
            if root.exists() and not root.is_dir():
                raise ValueError("输出路径已被文件占用。")
            if root.exists() and any(root.iterdir()):
                msg=f"目录已有文件。打包会替换同名程序、数据目录及运行组件。\n{root}\n\n继续打包吗？"
                if QMessageBox.question(parent,"确认输出目录",msg,QMessageBox.Yes|QMessageBox.No,
                                        QMessageBox.No)!=QMessageBox.Yes:
                    return
        except Exception as exc:
            return QMessageBox.warning(parent,"打包检查失败",str(exc))
        self.edit_exe_name.setText(stem)
        super()._start_build()

    def done(self,result):
        if self.busy():
            return
        super().done(result)

    def closeEvent(self,event):
        if self.busy():
            event.ignore()
            self.btn_cancel_run.setFocus()
            return
        super().closeEvent(event)


class PackagePage(Board):
    def __init__(self,shell):
        super().__init__(shell)
        self.jobs=Job(self)
        self.valid=False
        self.pending=None
        self.dlg=b=Builder(self.host)
        self.breadcrumb("打包为 EXE","box","返回工具箱" if shell.tab()==2 else "返回画布")
        self.action(self,"高级设置",self.advanced,1481,19,165,48,"sliders-horizontal","plain",19,
                    tip="多工作流、语言、编译环境与其他设置")
        left=self.surface(10,93,1025,756,True)
        right=self.surface(1048,93,615,756,True)
        self.title(left,"打包设置",34,14,410,46,27)
        self.title(left,"画面适配",34,426,410,46,27)
        for label,y in zip(("工作流","EXE 名称","打包模式","输出目录","制作分辨率","制作缩放","编译环境"),
                           (91,167,244,321,492,563,673)):
            self.title(left,label,33,y,195,50,22,False)
        self.divider(left,33,406,960)
        self.divider(left,33,645,960)
        self.divider(left,164,685,1,27)
        scripts=[b.cmb_script.itemText(i) for i in range(b.cmb_script.count())]
        self.script=self.area(select(left,scripts),246,91,748,52,22)
        self.filename=self.area(line_edit(left,"程序.exe"),246,167,748,51,22)
        self.mode=self.area(Segments(left,["便携版文件夹","单文件 EXE"]),246,244,748,52)
        self.output=self.area(line_edit(left,"选择输出文件夹"),246,321,748,51,22)
        self.output.setTextMargins(0,0,42,0)
        self.action(left,"",self.browse,934,322,57,48,"folder","plain",tip="打开文件夹",size=28)
        self.divider(left,927,331,1,31)
        self.res=self.area(select(left,["1280 × 720","1366 × 768","1600 × 900","1920 × 1080",
                                       "2560 × 1440","3840 × 2160","自定义…"]),246,492,748,50,22)
        self.dpi=self.area(select(left,[(f"{v}%",v) for v in range(50,501,25)]),246,563,748,50,22)
        self.dpi.setToolTip("记录制作时的 Windows 缩放，播放器会提示分辨率或缩放差异。")
        self.badge=self.action(left,"选择编译环境",self.environment,205,675,242,45,"folder","tint",19)
        self.retry=self.action(left,"重新检测",self.check,856,675,145,47,px=20)
        self.title(right,"输出预览",36,14,410,46,27)
        self.fold=self.action(right,"",self.toggle,31,81,38,50,"chevron-down","plain",tip="收起或展开目录")
        self.area(label_icon(right,"folder",ACCENT,34),76,79,40,54)
        self.folder=self.title(right,"",130,79,445,54,22,False)
        self.branches=[]
        self.lines=[]
        self.branches.append(self.divider(right,93,135,2,126))
        for i,name in enumerate(("XM","folder","folder")):
            y=135+i*50
            self.branches.append(self.divider(right,93,y+24,20,2))
            if not i:
                mark=self.title(right,"XM",125,y+8,33,33,14,True)
                mark.setAlignment(Qt.AlignCenter)
                recolor(mark,"white",INK,7)
            else:
                mark=self.area(label_icon(right,name,ACCENT,32),122,y,38,50)
            self.branches.append(mark)
            self.lines.append(self.title(right,"",173,y,405,50,22,False))
        self.divider(right,30,324,558)
        self.title(right,"打包检查",36,342,410,51,27)
        self.checks=[]
        for i in range(3):
            y=396+64*i
            if i:
                self.divider(right,30,y-3,558)
            mark=self.title(right,"",49,y+16,26,26,18,True)
            mark.setAlignment(Qt.AlignCenter)
            self.checks.append((mark,self.title(right,"",97,y,469,58,22,False)))
        self.start=self.action(right,"开始打包",self.build,30,650,558,76,"box","primary",27,size=37)
        self.host.act_save.triggered.connect(self.scan)
        b.changed.connect(self.env_state)
        self.script.currentTextChanged.connect(self.choose)
        self.filename.textChanged.connect(self.tree)
        self.mode.changed.connect(self.tree)
        self.output.textChanged.connect(self.tree)
        self.res.activated.connect(self.resolution)
        self.expanded=True
        self.read()
        self.check()

    def read(self):
        b=self.dlg
        multi=b.chk_multi.isChecked()
        with QSignalBlocker(self.script):
            if self.script.count() and self.script.itemData(self.script.count()-1)=="multi":
                self.script.removeItem(self.script.count()-1)
            if multi:
                self.script.addItem(f"已选 {len(b.selected())} 个工作流 · 在高级设置中调整","multi")
                self.script.setCurrentIndex(self.script.count()-1)
            else:
                self.script.setCurrentText(b.cmb_script.currentText())
        self.script.setEnabled(not multi)
        self.mode.setIndex(int(b.cmb_mode.currentData()=="onefile"))
        self.output.setText(b.edit_outdir.text())
        self.output.setCursorPosition(0)
        self.filename.setText(stem_for(b.edit_exe_name.text())+".exe")
        size=f"{b.spin_w.value()} × {b.spin_h.value()}"
        if self.res.findText(size)<0:
            self.res.insertItem(0,size)
        self.res.setCurrentText(size)
        if self.dpi.findData(b.spin_dpi.value())<0:
            self.dpi.addItem(f"{b.spin_dpi.value()}%",b.spin_dpi.value())
        self.dpi.setCurrentIndex(self.dpi.findData(b.spin_dpi.value()))
        self.tree()

    def write(self):
        b=self.dlg
        b.edit_outdir.setText(self.output.text().strip())
        b.edit_exe_name.setText(self.filename.text().strip())
        b.cmb_mode.setCurrentIndex(b.cmb_mode.findData("onefile" if self.mode.index() else "portable"))
        if " × " in self.res.currentText():
            w,h=self.res.currentText().split(" × ")
            b.spin_w.setValue(int(w))
            b.spin_h.setValue(int(h))
        b.spin_dpi.setValue(self.dpi.currentData())

    def resolution(self,index):
        if self.res.itemText(index)=="自定义…":
            self.dlg.spin_w.setFocus()
            self.advanced()

    def choose(self,name):
        self.dlg.cmb_script.setCurrentText(name)
        self.filename.setText(self.dlg.edit_exe_name.text()+".exe")
        self.scan()

    def environment(self):
        self.dlg._pick_env_path()

    def check(self):
        self.dlg._check_env_async()
        self.scan()

    def scan(self):
        self.valid=False
        self.enable()
        entries=[(n,Path(self.host._workflow_file_path(n))) for n in self.dlg.selected() if n]
        self.pending=None
        if not entries or not all(p.is_file() for n,p in entries):
            self.mark(0,False,"请先保存工作流")
            self.mark(1,None,"等待选择工作流")
            return
        self.mark(0,True,"已保存工作流")
        self.mark(1,None,"正在检查素材…")
        if not self.jobs.submit(preflight,lambda result,error:self.scanned(entries,result,error),entries):
            self.pending=entries

    def scanned(self,entries,result,error):
        if self.pending is not None:
            self.scan()
            return
        if [name for name,_ in entries]!=self.dlg.selected():
            return
        names=result[1] if result else [n for n,_ in entries]
        dirty=any(name in self.host.script_dirty for name in names)
        self.valid=not error and not dirty
        self.mark(0,not dirty,"请先保存工作流修改" if dirty else "已保存工作流")
        self.mark(1,not error,error or "素材完整",error or f"已检查 {result[0]} 个资源")
        self.enable()

    def mark(self,index,state,value,detail=""):
        mark,label=self.checks[index]
        mark.tint="#0cbb6e" if state else "#e69b21" if state is False else MUTED
        mark.symbol="check" if state else "info" if state is False else "more"
        self.render_mark(mark)
        ellipsis(label,value)
        if detail:
            label.setToolTip(detail)
        label.full_text=value

    def render_mark(self,mark):
        radius=min(mark.width(),mark.height())//2
        mark.setPixmap(icon(mark.symbol,"white",24).pixmap(max(10,round(radius*1.53))))
        recolor(mark,"white",mark.tint,radius)

    def env_state(self):
        b=self.dlg
        label="编译环境可用" if b.ready else b.lbl_env.text() if b._env_path() else "尚未配置编译环境"
        self.mark(2,b.ready,label,b.lbl_env.text())
        self.badge.setText(" 检测通过" if b.ready else " 选择编译环境" if not b._env_path() else " 更换编译环境")
        self.badge.setIcon(icon("circle-check" if b.ready else "folder",GREEN if b.ready else ACCENT,24))
        self.badge.setToolTip(b._env_path()+"\n"+b.lbl_env.text())
        self.badge.setStyleSheet("QPushButton{color:#138155;background:#e5f9f0;border:0;border-radius:17px;}" if b.ready else "")
        self.enable()

    def enable(self):
        ok=bool(self.output.text().strip() and self.filename.text().strip())
        self.start.setEnabled(ok and self.valid and self.dlg.ready and not self.dlg.busy())
        self.start.setToolTip("使用已保存的工作流打包" if self.start.isEnabled() else "请检查打包设置并完成右侧检查")

    def toggle(self):
        self.expanded=not self.expanded
        for obj in self.branches+self.lines:
            obj.setVisible(self.expanded)
        self.fold.setIcon(icon("chevron-down" if self.expanded else "chevron-right",INK))

    def tree(self):
        portable=not self.mode.index()
        root,exe,data=paths(self.output.text(),stem_for(self.filename.text()),portable)
        self.output.setToolTip(self.output.text())
        ellipsis(self.folder,root.name or str(root))
        self.folder.setToolTip(str(root))
        for label,value in zip(self.lines,[exe.name,data.name,"mainapp / Lib"]):
            ellipsis(label,value)
        self.lines[2].setToolTip("包括运行组件，实际文件取决于编译环境和所选模式")
        self.enable()

    def resized(self):
        self.tree()
        for mark,label in self.checks:
            if hasattr(label,"full_text"):
                self.render_mark(mark)
                detail=label.toolTip()
                ellipsis(label,label.full_text)
                label.setToolTip(detail)

    def browse(self):
        path=QFileDialog.getExistingDirectory(self,"输出目录",self.output.text())
        if path:
            self.output.setText(path)

    def advanced(self):
        self.write()
        self.dlg.edit_exe_name.setText(stem_for(self.dlg.edit_exe_name.text()))
        self.show_dialog()

    def build(self):
        if self.start.isEnabled():
            self.write()
            self.dlg._start_build()
            if self.dlg.stack.currentIndex()==1:
                self.show_dialog()

    def show_dialog(self):
        self.dlg.exec()
        if not self.disposed:
            self.read()
            self.check()

    def leave(self):
        if self.dlg.busy():
            self.info("请等待打包完成或取消打包")
            return False
        return True

    def shutdown(self):
        self.host.act_save.triggered.disconnect(self.scan)
        self.jobs.close()
        self.dlg.disposed=True
        self.dlg._debounce.stop()
        self.dlg.deleteLater()
        super().shutdown()
