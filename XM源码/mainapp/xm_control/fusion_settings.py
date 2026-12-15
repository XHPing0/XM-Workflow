"""Settings, local capability switches and editor preferences on the Fusion shell."""
from PySide6.QtCore import Qt, QSignalBlocker, QTimer, QSize
from PySide6.QtWidgets import (QWidget, QStackedWidget, QMessageBox, QFileDialog,
                               QFrame, QComboBox, QSpinBox, QLineEdit, QSizePolicy)
from mainapp.zujian import app_settings, settings_dialog as native
from diaoyong.server_config import APP_VERSION
from .fusion_motion import Tween,reveal
from .fusion_kit import (Board, Switch, INK, ACCENT, MUTED, font, icon, line_edit, select, integer,
                         text, label_icon, btn, row_layout, scroll_content, recolor, guarded, ellipsis)


GROUPS=(
    ("general","常规","settings"),
    ("appearance","外观","palette"),
    ("shortcuts","快捷键","keyboard"),
    ("window","窗口与采集","app-window"),
    ("recording","录制与回放","camera"),
    ("mcp","MCP 权限","shield-check"),
    ("about","关于","info")
)
TITLES={key:title.casefold() for key,title,_ in GROUPS}


class KeyField(native.KeyCaptureButton):
    def _apply_style(self):
        error=self._capturing or self._conflict
        self.setStyleSheet("QPushButton{border:1px solid #e15660;color:#b91c1c;background:#fff2f2;border-radius:9px;}"
                           if error else "")


class Entry(QFrame):
    """A preference row, including its search tokens and an optional secondary action."""
    def __init__(self,parent,title,description,widget,extra=None):
        super().__init__(parent)
        self.setStyleSheet("QFrame#settingRow{border:0;border-bottom:1px solid #e3e7f0;background:white;}")
        self.setObjectName("settingRow")
        self.title=title
        self.terms=(title+" "+description).casefold()
        self.layout_row=layout=row_layout(self,15)
        self.names=names=row_layout(None,4,0,True)
        self.head=text(self,title,22,True)
        self.desc=text(self,description,18,False,MUTED)
        self.desc.setToolTip(description)
        for label in (self.head,self.desc):
            label.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        self.head.setToolTip(title)
        names.addWidget(self.head)
        if description:
            names.addWidget(self.desc)
        else:
            self.desc.hide()
        layout.addLayout(names,1)
        self.widget=widget
        self.extra=extra
        widget.setAccessibleName(title)
        layout.addWidget(widget)
        if extra:
            layout.addWidget(extra)

    def update_size(self,s):
        self.setFixedHeight(max(54,min(73,round(92*s))) if self.desc.toolTip() else max(42,min(54,round(68*s))))
        self.head.setFont(font(max(13,min(16,20*s)),True))
        self.desc.setFont(font(max(12,min(14,17*s))))
        self.layout_row.setContentsMargins(0,6,12,6)
        self.layout_row.setSpacing(round(14*s))
        self.names.setSpacing(round(3*s))
        w=self.widget
        if isinstance(w,Switch):
            w.setFixedSize(max(34,min(46,round(60*s))),max(18,min(24,round(31*s))))
        else:
            w.setFont(font(max(12,min(15,18*s))))
            if isinstance(w,QSpinBox):
                w.lineEdit().setFont(w.font())
            width=435 if isinstance(w,QLineEdit) else 307 if isinstance(w,KeyField) else 246
            w.setFixedSize(max(124,round(width*s)),max(28,min(36,round(44*s))))
        if self.extra:
            self.extra.setFixedSize(round(52*s),max(27,round(45*s)))
            self.extra.setIconSize(QSize(round(23*s),round(23*s)))

    def resizeEvent(self,event):
        super().resizeEvent(event)
        for label in (self.head,self.desc):
            ellipsis(label,label.toolTip())


class SettingsPage(Board):
    def __init__(self,shell,section="general"):
        super().__init__(shell)
        self.breadcrumb("软件设置","settings",("返回画布","运行中心","工具箱")[shell.tab()])
        aside=self.aside=self.surface(10,89,370,770,True)
        self.closed=shell.index.prefs.get("settings_collapsed") is True
        self.slide=Tween(self,lambda _:self.resized(),float(not self.closed))
        self.fold=self.action(aside,"",self.toggle_side,8,6,36,34,"chevrons-left","plain",tip="设置分类")
        self.fold.setShortcut("Ctrl+Shift+B" if shell.tab()==1 else "Ctrl+B")
        self.search=self.area(line_edit(aside,"搜索设置",search=True),27,28,317,52,22)
        self.search.setClearButtonEnabled(True)
        self.panel=self.surface(392,89,1271,770,True)
        self.pages=self.area(QStackedWidget(self.panel),1,1,1269,768)
        self.pages.setObjectName("settingsStack")
        self.pages.setFrameShape(QFrame.NoFrame)
        self.pages.setStyleSheet("#settingsStack,#settingsSection{background:transparent;border:0;}")
        self.buttons={}
        self.groups={}
        self.entries={}
        self.forms={}
        self.fields={}
        self.hotkeys={}
        self.live={}
        self.active=""
        self.changes=set()
        self.dots=self.host.view.fusion_dots
        self.conflicts=set()
        self.values=app_settings.load_settings()
        self.values.update({"网格线":self.host.act_grid.isChecked(),"直线":self.host.act_edge_straight.isChecked(),
                            "声音提示":self.host.act_sound.isChecked(),"快捷键启用":self.host.act_hotkeys.isChecked()})
        self.base=dict(self.values)
        self.base["关闭软件时"]=native.close_action_of(self.values)
        self.base["点阵背景"]=self.dots
        self.base["减少动效"]=bool(self.host.property("xmReduceMotion"))
        self.terms={}
        self.no_results=self.title(aside,"没有匹配的设置",37,129,292,60,20,False,MUTED)
        self.no_results.hide()
        for i,(key,title,glyph) in enumerate(GROUPS):
            b=self.action(aside,"    "+title,lambda k=key:self.show_group(k),18,108+i*69,334,62,glyph,"nav",22,size=31)
            b.setCheckable(True)
            b.setStyleSheet("QPushButton{padding-left:22px;}")
            self.buttons[key]=b
            self.terms[key]=title.casefold()
            self.entries[key]=[]
            self.groups[key]=body=QWidget()
            body.setObjectName("settingsSection")
            self.pages.addWidget(body)
            self.title(body,title,36,20,442,58,32)
            if key!="mcp":
                scroll,rows=scroll_content(body)
                self.area(scroll,37,98,1203,650 if key=="about" else 552)
                self.forms[key]=(rows,row_layout(rows,0,0,True),scroll)
        self.apply_btn=self.action(self.panel,"应用设置",self.save,1042,690,186,53,kind="primary",px=21)
        self.hint=self.title(self.panel,"",38,691,716,51,18,False,MUTED)
        self.revert_button=self.action(self.panel,"撤销更改",self.discard,841,690,178,53,px=20)
        self.permissions()
        self.build_general()
        self.build_appearance()
        self.build_keys()
        self.build_media()
        self.build_about()
        for _,lay,_ in self.forms.values():
            lay.addStretch(1)
        self.empty=self.title(self.panel,"请更换关键词",320,315,611,66,24,False,MUTED)
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.hide()
        self.search.textChanged.connect(self.filter)
        self.pulse=QTimer(self,interval=350)
        self.pulse.timeout.connect(self.refresh_live)
        self.refresh_live()
        self.show_group(section)

    def permissions(self):
        body=self.groups["mcp"]
        self.divider(body,215,34,1,29)
        self.dot=self.title(body,"",242,42,16,16)
        self.connection=self.title(body,"",269,22,606,54,22,True)
        self.title(body,"本机",1125,22,105,54,21,False,MUTED).setAlignment(Qt.AlignRight|Qt.AlignVCenter)
        self.title(body,"允许本机 MCP 连接画布",38,119,1039,61,26)
        self.live_switch(body,"enabled",134)
        self.divider(body,38,209,1193)
        self.title(body,"仅本次会话",38,225,628,51,22,False,MUTED)
        for i,(key,title,desc,glyph) in enumerate((
                ("visual","允许 MCP 观察目标窗口","读取绑定窗口的画面","eye"),
                ("external","允许运行含外部操作的工作流","包括键鼠操作","cursor"))):
            y=294+i*111
            self.area(label_icon(body,glyph,INK,35),41,y+8,41,48)
            self.title(body,title,115,y-6,952,44,24)
            self.title(body,desc,115,y+33,965,38,20,False,MUTED)
            self.divider(body,38,y+90,1193)
            self.live_switch(body,key,y+16)
        self.note=self.area(QFrame(body),38,545,1193,61)
        self.note.setStyleSheet("QFrame{border:0;background:#edf2fb;border-radius:11px;}")
        self.area(label_icon(self.note,"lock",INK,27),22,10,39,40)
        self.title(self.note,"查看历史画面和导出片段需单独授权。",75,3,954,54,22,False,"#39445d")
        self.action(self.note,"前往历史",lambda:self.shell.open("history"),1008,7,170,47,"arrow-up-right","link",18)
        self.release=self.action(body,"释放目标窗口并清空临时画面",self.release_binding,39,652,377,52,px=21)
        self.grant_text=self.title(body,"允许 MCP 录制当前绑定窗口",625,649,501,54,20,False)
        self.live_switch(body,"grant",661)
        self.terms["mcp"]+=" 观察 目标窗口 连接 画布 权限 运行 外部操作 键鼠 授权 释放 临时画面 录制窗口 历史画面 导出"

    def live_action(self,key):
        if key=="grant":
            return self.controls.recordings.grant
        return getattr(self.controls,key)

    def live_switch(self,parent,key,y):
        action=self.live_action(key)
        item=Switch(parent,action.text())
        self.live[key]=self.area(item,1164,y,67,35)
        item.clicked.connect(lambda value,k=key:self.set_permission(k,value))

    def set_permission(self,key,value):
        action=self.live_action(key)
        if action.isEnabled() and action.isChecked()!=value:
            action.trigger()
        self.refresh_live()

    def release_binding(self):
        if self.controls.release_target.isEnabled():
            self.controls.release_target.trigger()
            self.info("已释放 MCP 目标窗口并清空临时画面")
        else:
            self.info("当前没有绑定的 MCP 目标窗口")
        self.refresh_live()

    def refresh_live(self):
        c=self.controls
        online=c.listener.server.isListening() and c.enabled.isChecked()
        label=("已连接" if c.listener.clients else "已就绪") if online else (
               "已暂停" if not c.enabled.isChecked() else "未连接")
        self.connection.setText(label)
        self.connection.setToolTip("本机连接按请求建立，空闲时显示已就绪。")
        radius=min(self.dot.width(),self.dot.height())//2
        key=(online,radius)
        if key!=getattr(self,"dot_state",None):
            self.dot_state=key
            recolor(self.dot,"white","#10b86a" if online else "#a5adbc",radius)
        for name,switch in self.live.items():
            action=self.live_action(name)
            switch.setEnabled(action.isEnabled())
            switch.setChecked(action.isChecked())
        grant=c.recordings.grant
        self.grant_text.setVisible(grant.isEnabled())
        self.live["grant"].setVisible(grant.isEnabled())
        self.release.setToolTip(c.release_target.text() if c.release_target.isEnabled() else "当前没有绑定的目标窗口")

    def activate(self,visible):
        if visible:
            self.refresh_live()
            self.pulse.start()
        else:
            self.pulse.stop()

    def row(self,section,title,desc,widget,extra=None):
        parent,layout,_=self.forms[section]
        entry=Entry(parent,title,desc,widget,extra)
        layout.addWidget(entry)
        self.entries[section].append(entry)
        self.terms[section]+=" "+entry.terms
        entry.update_size(self.scale)
        return widget

    def field(self,section,key,desc="",*,label="",choices=None,extra=None):
        value=self.base[key]
        name=label or key
        if choices:
            w=select(None,choices,value)
            signal=w.currentIndexChanged
        elif type(value) is bool:
            w=Switch(None,name,value)
            signal=w.clicked
        elif type(value) is int:
            w=integer(None,value,1,999)
            signal=w.valueChanged
        else:
            w=line_edit(None,"使用默认目录",value)
            signal=w.textChanged
        self.fields[key]=w
        signal.connect(lambda *_:self.edited(key))
        return self.row(section,name,desc,w,extra)

    def link(self,group,name,desc,action,callback,glyph="arrow-up-right"):
        return self.row(group,name,desc,btn(None,action,callback,glyph,"plain",tint=ACCENT))

    def build_general(self):
        add=lambda key,*args,**kw:self.field("general",key,*args,**kw)
        add("记住窗口位置","下次启动时还原窗口尺寸与位置")
        add("运行前自动保存","开始执行前保存当前工作流")
        add("运行结束提示","任务结束时显示提示")
        add("删除二次确认","删除卡片前询问")
        add("声音提示","播放运行和停止提示音")
        add("关闭软件时",choices=[k for k,_ in native.CLOSE_ACTION_ITEMS])
        add("启动时预热","启动时准备本地识别组件")
        add("开机自启","随 Windows 启动 XM")
        add("语言","适用于经典界面和原有对话框",choices=[(native.LANG_LABELS.get(k,k),k) for k in native.LANG_CODES])

    def build_appearance(self):
        add=lambda key,*args,**kw:self.field("appearance",key,*args,**kw)
        add("减少动效","直接显示页面和侧栏切换结果，首次使用时跟随系统设置")
        add("点阵背景","未显示网格线时使用点阵")
        add("网格线","在画布上显示网格线")
        add("画布网格间距",choices=[(f"{n} px",n) for n in (20,25,40,50)])
        add("直线","使用直线连接卡片",label="直线连线")
        add("运行时流光动效","显示正在执行的连接")
        add("画布低细节自动切换","缩小画布时精简卡片细节")
        add("显示硬件信息","显示经典状态栏的硬件信息")
        add("主题模式","适用于经典界面，融合工作区保持浅色",choices=["亮色","暗色"])
        add("界面字体大小","适用于经典界面",choices=["小","中","大"])

    def build_keys(self):
        self.field("shortcuts","快捷键启用","启用全局运行与停止快捷键")
        self.field("shortcuts","快捷键独占","匹配的快捷键由 XM 处理")
        dlg=native.SettingsDialog
        for name,group in (("全局",dlg._MASTER_HOTKEY_NAMES),("画布",dlg._CANVAS_HOTKEY_NAMES),
                           ("录制与回放",dlg._REC_HOTKEY_NAMES),("颜色",dlg._COLOR_HOTKEY_NAMES),
                           ("OCR",dlg._OCR_HOTKEY_NAMES),("图片",dlg._IMAGE_HOTKEY_NAMES)):
            for key,label in group:
                field=KeyField(str(self.base.get(key,"")))
                field.setMinimumWidth(0)
                field.captured.connect(lambda _,k=key:self.edited(k))
                extra=btn(None,"",lambda k=key:self.restore_key(k),"undo","plain",tip="恢复此项默认快捷键")
                self.hotkeys[key]=self.fields[key]=field
                self.row("shortcuts",name+"　·　"+native.get_text("zh_CN",label),"",field,extra)

    def restore_key(self,key):
        self.hotkeys[key].set_hotkey_text(app_settings.DEFAULT_SETTINGS.get(key,""))
        self.edited(key)

    def build_media(self):
        self.link("window","窗口绑定","选择本机目标窗口、预览画面并调整采集范围","选择窗口",
                  lambda:self.shell.open("window"),"app-window")
        self.link("window","运行管理","显示悬浮窗，查看各工作流的状态","显示悬浮窗",self.shell.show_manager,"monitor-play")
        self.link("window","悬浮窗样式与行为","调整尺寸、位置、锁定、显示范围和置顶方式","运行管理设置",
                  self.host.on_run_manager,"settings")
        self.link("window","画面采集","配置采集频率、窗口遮挡、麦克风和本地存储","录制选项",
                  self.controls.recordings.show,"camera")
        self.link("window","MCP 访问控制","窗口观察与外部操作仅对本次会话生效","权限设置",
                  lambda:self.select("mcp"),"shield-check")
        self.link("recording","画面历史","浏览回放、语音字幕与导出片段，逐条设置历史授权","历史回放",
                  lambda:self.shell.open("history"),"history")
        self.link("recording","录制与存储","设置画面录制目标、声音和画面历史保存位置","录制选项",
                  self.controls.recordings.show,"camera")
        self.field("recording","回放循环次数","键鼠录制的默认回放次数")
        self.field("recording","回放速度","键鼠动作回放速度",choices=[(v+"×",v) for v in ("0.5","1","1.5","2")])
        self.field("recording","录制存储位置","键鼠录制默认目录，与画面历史分开管理",
                   extra=btn(None,"",self.pick,"folder","plain",tip="选择录制目录"))
        self.field("recording","录制提示音")
        self.field("recording","录制失焦自动暂停","目标窗口失去焦点时暂停键鼠录制")

    def pick(self):
        directory=self.fields["录制存储位置"]
        path=QFileDialog.getExistingDirectory(self,"录制存储位置",directory.text() or str(self.controls.root))
        if path:
            directory.setText(path)

    def build_about(self):
        self.link("about","XM Workflow　v"+str(APP_VERSION),"Windows 工作流编辑器 · 融合界面","工作流列表",
                  lambda:self.shell.switch(0) and self.shell.open("library"),"workflow")
        self.link("about","运行中心","查看运行状态、时间轴和异常记录","打开运行中心",
                  lambda:self.shell.switch(1),"activity")
        self.link("about","本机 MCP 服务","权限由本机控制，退出软件后临时授权失效","查看权限",
                  lambda:self.select("mcp"),"shield-check")

    def filter(self):
        query=self.search.text().strip().casefold()
        keys=[]
        for key in self.buttons:
            show=query in self.terms[key]
            self.buttons[key].setVisible(show)
            if show:
                keys.append(key)
                match_all=query in TITLES[key]
                for row in self.entries[key]:
                    row.setVisible(match_all or query in row.terms)
                if key in self.forms:
                    self.forms[key][2].verticalScrollBar().setValue(0)
        self.show_group(self.active if self.active in keys else keys[0] if keys else "")
        self.resized()

    def select(self,key):
        self.search.clear()
        self.show_group(key)

    def show_group(self,key):
        changed=key!=self.active
        self.active=key
        self.pages.setVisible(bool(key))
        self.empty.setVisible(not key)
        self.no_results.setVisible(not key)
        for tag,name,glyph in GROUPS:
            b=self.buttons[tag]
            b.setChecked(key==tag)
            b.setFont(font(15,key==tag))
            b.setIcon(icon(glyph,ACCENT if key==tag else INK,32))
        if key:
            self.pages.setCurrentWidget(self.groups[key])
            if changed:
                reveal(self.groups[key])
        if key=="mcp":
            self.refresh_live()
        self.update_actions()

    def toggle_side(self):
        self.closed=not self.closed
        self.shell.index.remember("settings_collapsed",self.closed)
        self.slide.move(float(not self.closed))

    def resized(self):
        if not hasattr(self,"pulse"):
            return
        width=round(52+(min(230,max(190,round(self.width()*.18)))-52)*self.slide.value)
        mini=width<168
        self.aside.setGeometry(12,self.aside.y(),width,self.aside.height())
        self.fold.setGeometry(8,6,36,34)
        self.fold.setIconSize(QSize(19,19))
        self.fold.setIcon(icon("chevrons-right" if self.closed else "chevrons-left",size=19))
        self.fold.setToolTip(("展开" if self.closed else "收起")+"设置分类")
        self.fold.setAccessibleName(self.fold.toolTip())
        self.search.setVisible(not mini)
        self.search.setGeometry(47,7,max(1,width-56),33)
        self.search.setFont(font(14))
        self.no_results.setVisible(not mini and not self.active)
        self.no_results.setGeometry(14,53,width-19,42)
        self.no_results.setFont(font(14))
        i=0
        for key,title,glyph in GROUPS:
            b=self.buttons[key]
            if not b.isHidden():
                b.setGeometry(6,52+i*41,width-12,39)
                b.setFont(font(15,key==self.active))
                b.setIconSize(QSize(19,19))
                b.setToolTip(title)
                b.setText("" if mini else "   "+title)
                b.setStyleSheet("QPushButton{padding-left:0;text-align:center;}" if mini else
                               "QPushButton{padding-left:10px;text-align:left;}")
                i+=1
            for row in self.entries[key]:
                row.update_size(self.scale)
        self.resize_surface(self.panel,width+24,self.width()-width-36,1271)
        self.refresh_live()

    def value(self,key):
        field=self.fields[key]
        if isinstance(field,KeyField):
            return field.hotkey_text()
        if isinstance(field,Switch):
            return field.isChecked()
        if isinstance(field,QComboBox):
            return field.currentData()
        if isinstance(field,QSpinBox):
            return field.value()
        return field.text().strip()

    def edited(self,key):
        if self.value(key)==self.base.get(key):
            self.changes.discard(key)
        else:
            self.changes.add(key)
        if key in self.hotkeys:
            self.validate_keys()
        self.update_actions()

    def validate_keys(self):
        self.conflicts=native.find_hotkey_conflicts({key:self.value(key) for key in self.hotkeys})
        for key,field in self.hotkeys.items():
            field.set_conflict(key in self.conflicts)

    def update_actions(self):
        show=self.active not in ("","about","mcp")
        for b in (self.apply_btn,self.revert_button,self.hint):
            b.setVisible(show)
        self.apply_btn.setEnabled(bool(self.changes and not self.conflicts))
        self.revert_button.setEnabled(bool(self.changes))
        if self.conflicts:
            value="快捷键冲突，请修改标红的按键"
        elif self.changes:
            value=f"有 {len(self.changes)} 项设置尚未应用"
        elif self.active=="shortcuts":
            value="点击快捷键后按下新组合，按 Esc 取消"
        else:
            value=""
        self.hint.setText(value)

    def discard(self):
        for key in self.changes:
            widget=self.fields[key]
            value=self.base[key]
            with QSignalBlocker(widget):
                if isinstance(widget,KeyField):
                    widget.set_hotkey_text(value)
                elif isinstance(widget,Switch):
                    widget.setChecked(value)
                elif isinstance(widget,QComboBox):
                    widget.setCurrentIndex(widget.findData(value))
                elif isinstance(widget,QSpinBox):
                    widget.setValue(value)
                else:
                    widget.setText(value)
        self.changes.clear()
        self.validate_keys()
        self.update_actions()

    def save(self):
        if not self.changes:
            return True
        if self.conflicts:
            self.select("shortcuts")
            self.info("请先解决快捷键冲突")
            return False
        return bool(guarded(self,self.persist,"设置未保存"))

    def persist(self):
        # Keep independent toolkit paths, overlay changes and host menu edits made while open.
        current=app_settings.load_settings()
        for key,act in (("网格线",self.host.act_grid),("直线",self.host.act_edge_straight),
                        ("声音提示",self.host.act_sound),("快捷键启用",self.host.act_hotkeys)):
            current[key]=act.isChecked()
        for key in self.changes:
            if key=="关闭软件时":
                current.update(native.close_action_values(self.value(key)))
            elif key not in ("点阵背景","减少动效"):
                current[key]=self.value(key)
        if self.changes-{"点阵背景","减少动效"}:
            app_settings.save_settings(current)
            self.host.apply_software_settings(current)
        if "减少动效" in self.changes:
            reduce=self.value("减少动效")
            self.host.setProperty("xmReduceMotion",reduce)
            self.shell.index.remember("reduce_motion",reduce)
        if "点阵背景" in self.changes:
            self.shell.set_dots(self.value("点阵背景"))
        self.base.update({key:self.value(key) for key in self.changes})
        self.changes.clear()
        self.update_actions()
        self.info("设置已应用")
        return True

    def leave(self):
        if not self.changes:
            return True
        result=QMessageBox.question(self,"未保存设置","离开前保存软件设置？MCP 权限已即时生效。",
                                    QMessageBox.Save|QMessageBox.Discard|QMessageBox.Cancel,QMessageBox.Save)
        if result==QMessageBox.Save:
            return self.save()
        return result==QMessageBox.Discard
