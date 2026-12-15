"""Compact, keyboard-accessible rows shared by all inline card forms."""

from PySide6.QtCore import Qt, QSize
from PySide6.QtWidgets import (QWidget,QSizePolicy,QComboBox,QDoubleSpinBox,QPlainTextEdit)

from .fusion_kit import (text,rule,btn,select,integer,line_edit,Switch,row_layout,
                         ACCENT,MUTED,INK,icon,font)
from .fusion_motion import Tween


def compact(control,px=14,height=32):
    control.setFont(font(px))
    control.setMinimumWidth(0)
    control.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
    control.setFixedHeight(height)
    return control


def fixed(control,width):
    control.setSizePolicy(QSizePolicy.Fixed,QSizePolicy.Fixed)
    control.setFixedWidth(width)
    return control


def action(parent,name,fn,glyph="",kind="outline",tip="",px=14):
    return compact(btn(parent,name,fn,glyph,kind,size=17,px=px,tip=tip),px)


class Section(QWidget):
    def __init__(self,form,title,opened):
        super().__init__(form.body)
        self.form=form
        self.title=title
        self.expanded=form.panel.opened.get(title,opened)
        outer=row_layout(self,0,vertical=True)
        self.button=action(self,title,self.toggle,kind="nav")
        self.button.setFont(font(14,True))
        self.button.setAccessibleName(title)
        self.button.setStyleSheet("QPushButton[kind=nav]{padding-left:0;text-align:left;}")
        outer.addWidget(self.button)
        self.area=QWidget(self)
        self.box=row_layout(self.area,7,vertical=True)
        self.box.setContentsMargins(0,3,0,6)
        outer.addWidget(self.area)
        self.animation=Tween(self,self.progress,float(self.expanded),160)
        self.area.setVisible(self.expanded)
        self.icon()

    def icon(self):
        self.button.setIcon(icon("chevron-down" if self.expanded else "chevron-right",MUTED,16))
        self.button.setIconSize(QSize(16,16))
        self.button.setToolTip(("收起" if self.expanded else "展开")+self.title)

    def toggle(self):
        self.expanded=not self.expanded
        self.form.panel.opened[self.title]=self.expanded
        self.icon()
        self.animation.move(float(self.expanded))

    def progress(self,ratio):
        self.area.setVisible(ratio>.001)
        self.area.setMaximumHeight(16777215 if ratio>=.999 else round(ratio*self.box.sizeHint().height()))


class Form:
    """Each editor writes only its own field. No constructor emits a document change."""
    def __init__(self,panel,body,params,edit,prefix=""):
        self.panel,self.body,self.p,self.edit,self.prefix=panel,body,params,edit,prefix
        self.root=row_layout(body,7,vertical=True)
        self.root.setContentsMargins(13,4,13,10)
        self.root.setAlignment(Qt.AlignTop)
        self.box=self.root
        self.controls=panel.controls

    def group(self,title,opened=False):
        line=rule(self.body)
        line.setFixedHeight(1)
        self.root.addWidget(line)
        section=Section(self,title,opened)
        self.root.addWidget(section)
        self.panel.sections[title]=section
        self.box=section.box
        return section.button

    def add(self,widget):
        self.box.addWidget(widget)
        return widget

    def buttons(self,*buttons):
        row=QWidget(self.body)
        layout=row_layout(row,6)
        for item in buttons:
            a=item if isinstance(item,QWidget) else action(row,*item)
            layout.addWidget(a,1)
        self.add(row)
        return row

    def hint(self,message,tint=MUTED):
        obj=text(self.body,message,13,False,tint)
        obj.setWordWrap(True)
        obj.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        obj.setTextInteractionFlags(Qt.TextSelectableByMouse)
        return self.add(obj)

    def field(self,key,label,control,*,tip="",stack=False):
        control.setAccessibleName(label)
        if key:
            control.setObjectName("xm_"+self.prefix+key)
            self.controls[self.prefix+key]=control
        if tip:
            control.setToolTip(tip)
        if not label:
            return self.add(control)
        frame=QWidget(self.body)
        layout=row_layout(frame,4 if stack else 7,vertical=stack)
        title=text(frame,label,14,False,INK)
        title.setBuddy(control)
        if tip:
            title.setToolTip(tip)
        if not stack:
            title.setFixedWidth(min(145,max(82,title.fontMetrics().horizontalAdvance(label)+2)))
        layout.addWidget(title)
        if isinstance(control,Switch):
            layout.addStretch()
            frame.setMinimumHeight(29)
            layout.addWidget(control)
        else:
            layout.addWidget(control,1)
        self.add(frame)
        return control

    def write(self,key,value,rebuild=False,callback=None):
        if callback:
            return callback(value)
        return self.edit({key:value},rebuild=rebuild)

    def choice(self,key,options,label=None,default=None,*,value=None,change=None,rebuild=False,tip=""):
        if isinstance(options,str):
            options=options.split()
        value=self.p.get(key,default) if value is None else value
        c=compact(select(self.body,options,value))
        c.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        c.setMaxVisibleItems(14)
        c.currentIndexChanged.connect(lambda i:self.write(key,c.currentData(),rebuild,change) if i>=0 else None)
        return self.field(key,label if label is not None else key,c,tip=tip)

    def flag(self,key,label=None,default=False,*,value=None,change=None,rebuild=False,tip=""):
        name=label or key
        value=self.p.get(key,default) if value is None else value
        control=Switch(self.body,name,bool(value))
        control.setFixedSize(40,23)
        control.toggled.connect(lambda on:self.write(key,on,rebuild,change))
        return self.field(key,name,control,tip=tip)

    def number(self,key,low,high,default,label=None,*,string=False,suffix="",real=False,change=None,rebuild=False,value=None):
        raw=self.p.get(key,default) if value is None else value
        try:
            val=float(raw) if real else int(raw)
        except (TypeError,ValueError,OverflowError):
            val=default
        if real:
            c=QDoubleSpinBox(self.body)
            c.setDecimals(4)
            c.setSingleStep(.01)
            c.setRange(low,high)
            c.setValue(val)
            c.setKeyboardTracking(False)
            c.setSuffix(suffix)
        else:
            c=integer(self.body,val,low,high,suffix)
        compact(c)
        c.valueChanged.connect(lambda n:self.write(key,str(n) if string else n,rebuild,change))
        return self.field(key,label or key,c)

    def line(self,key,label=None,default="",*,hint="",value=None,change=None,stack=False,tip="",multiline=False):
        raw=self.p.get(key,default) if value is None else value
        raw="" if raw is None else str(raw)
        if multiline:
            field=compact(QPlainTextEdit(self.body),14,78)
            field.setPlainText(raw)
            field.setPlaceholderText(hint)
            read=field.toPlainText
        else:
            field=compact(line_edit(self.body,hint,raw))
            read=field.text
        def commit():
            nonlocal raw
            value=read()
            if value!=raw:
                if self.write(key,value,False,change) is False:
                    return False
                raw=value
            return True
        self.panel.pending[field]=(commit,lambda:read()!=raw)
        field.installEventFilter(self.panel)
        if not multiline:
            field.editingFinished.connect(lambda:self.panel.flush(field))
        return self.field(key,label if label is not None else key,field,tip=tip,stack=stack)
