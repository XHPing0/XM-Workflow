"""A shared light appearance for XM-owned native editors, popups and system prompts.

Native dialogs keep their normal lifetime, validators, hotkeys, and apply/close callbacks.
Translucent overlays (crop, sampling, timer and recording), OS pickers and the classic
interface are deliberately outside the scope of this style.
"""
from pathlib import Path
from PySide6.QtCore import QObject,QEvent,Qt,QTimer
from PySide6.QtWidgets import (QApplication,QDialog,QMenu,QFileDialog,QColorDialog,QFontDialog,
                               QDialogButtonBox,QPushButton,QMessageBox,QComboBox,QAbstractButton,
                               QFrame,QWidget,QScrollArea,QVBoxLayout)


MENU="""
/* xm-menu */
QMenu { background:white;color:#1b2130;border:1px solid #dce1ed;border-radius:9px;
        padding:5px;font:15px "Microsoft YaHei UI"; }
QMenu::item { padding:7px 29px 7px 22px; border-radius:6px; background:transparent; }
QMenu::item:selected { background:#e8ebff;color:#2436ac; }
QMenu::item:disabled { color:#939bad; }
QMenu::separator { height:1px; background:#e6eaf1; margin:4px 7px; }
"""

DIALOG="""
/* xm-aux */
QDialog[xmAux=true] { background:#f7f8fc; color:#1c2231; }
QDialog[xmAux=true] QWidget { color:#1c2231; selection-background-color:#5364fb; selection-color:white; }
QDialog[xmAux=true] QLabel { background:transparent; border:0; }
QDialog[xmAux=true] QLabel:disabled, QDialog[xmAux=true] QCheckBox:disabled,
QDialog[xmAux=true] QRadioButton:disabled { color:#8891a6; }
QDialog[xmAux=true] QGroupBox { border:1px solid #dfe4ef; background:#ffffff;
    border-radius:11px; margin-top:10px; padding-top:11px; }
QDialog[xmAux=true] QGroupBox::title { subcontrol-origin:margin; left:12px; padding:0 5px; color:#29304b; }
QDialog[xmAux=true] QCheckBox, QDialog[xmAux=true] QRadioButton { background:transparent;spacing:6px; }
QDialog[xmAux=true] QLineEdit, QDialog[xmAux=true] QComboBox, QDialog[xmAux=true] QAbstractSpinBox,
QDialog[xmAux=true] QTextEdit, QDialog[xmAux=true] QPlainTextEdit {
    background:white; border:1px solid #cfd5e2; border-radius:7px; padding:3px 5px; }
QDialog[xmAux=true] QLineEdit:focus, QDialog[xmAux=true] QComboBox:focus,
QDialog[xmAux=true] QAbstractSpinBox:focus, QDialog[xmAux=true] QPlainTextEdit:focus,
QDialog[xmAux=true] QTextEdit:focus { border-color:#5b69fb; }
QDialog[xmAux=true] QAbstractSpinBox QLineEdit, QDialog[xmAux=true] QComboBox QLineEdit {
    background:transparent; border:0; padding:0; }
QDialog[xmAux=true] QLineEdit:disabled, QDialog[xmAux=true] QComboBox:disabled,
QDialog[xmAux=true] QAbstractSpinBox:disabled { background:#eef1f7; color:#858da1; }
QDialog[xmAux=true] QPushButton {background:#fff; color:#191f30; border:1px solid #d1d7e6;
    border-radius:8px; padding:4px 8px; }
QDialog[xmAux=true] QPushButton:hover { background:#eff1ff; border-color:#a6b1ff; }
QDialog[xmAux=true] QPushButton:pressed, QDialog[xmAux=true] QPushButton:checked {
    background:#dfe5ff; color:#3044de; border-color:#bbc5fe; }
QDialog[xmAux=true] QPushButton[xmPrimary=true]:enabled, QDialog[xmAux=true] QPushButton:default:enabled {
    background:#5061fb; border-color:#5061fb; color:white; }
QDialog[xmAux=true] QPushButton[xmPrimary=true]:hover:enabled { background:#394dee; }
QDialog[xmAux=true] QPushButton:disabled { color:#929cb0; background:#eef1f6; border-color:#e2e6ef; }
QDialog[xmAux=true] QTabWidget::pane { border:1px solid #dde2ee; border-radius:11px; background:#fff; }
QDialog[xmAux=true] QTabBar::tab {background:transparent;border:0;border-bottom:2px solid transparent;
    color:#545f73;padding:7px 13px;margin-right:3px;}
QDialog[xmAux=true] QTabBar::tab:selected { color:#3b50ea; border-bottom-color:#5264ff; }
QDialog[xmAux=true] QTabBar::tab:hover { background:#e9edff; }
QDialog[xmAux=true] QTabBar::tab:disabled { color:#9ca5b7; }
QDialog[xmAux=true] QListView,QDialog[xmAux=true] QTreeView,QDialog[xmAux=true] QTableView {
    border:1px solid #e0e4ec; background:white; alternate-background-color:#f7f8fb; outline:0;
    selection-color:#212ea9; selection-background-color:#e6eaff; border-radius:8px;gridline-color:#e2e6ee; }
QDialog[xmAux=true] QHeaderView::section { border:0; background:#eef1f7;
    color:#49536a; padding:4px 6px; }
QDialog[xmAux=true] QProgressBar { border:0; background:#e9ecf4; text-align:center; border-radius:6px; }
QDialog[xmAux=true] QProgressBar::chunk { background:#97a9ff; border-radius:6px; }
QDialog[xmAux=true] QScrollBar:vertical { background:transparent; width:8px; margin:0; }
QDialog[xmAux=true] QScrollBar:horizontal { background:transparent; height:8px; margin:0; }
QDialog[xmAux=true] QScrollBar::handle { background:#bec7db; border-radius:4px; min-height:22px; min-width:22px; }
QDialog[xmAux=true] QScrollBar::add-line, QDialog[xmAux=true] QScrollBar::sub-line { width:0; height:0; }
QDialog[xmAux=true] QScrollBar::add-page, QDialog[xmAux=true] QScrollBar::sub-page { background:transparent; }

QDialog[xmAux=true] QAbstractSpinBox::up-button, QDialog[xmAux=true] QAbstractSpinBox::down-button {
    subcontrol-origin:border; width:19px; border:0; background:transparent; }
QDialog[xmAux=true] QAbstractSpinBox::up-button { subcontrol-position:top right; }
QDialog[xmAux=true] QAbstractSpinBox::down-button { subcontrol-position:bottom right; }
QDialog[xmAux=true] QAbstractSpinBox::up-arrow { image:url("@assets/ui-up.svg"); width:11px; height:7px; }
QDialog[xmAux=true] QAbstractSpinBox::down-arrow { image:url("@assets/ui-down.svg"); width:11px; height:7px; }
QDialog[xmAux=true] QComboBox::drop-down { width:22px; border:0; background:transparent; }
QDialog[xmAux=true] QComboBox::down-arrow { image:url("@assets/ui-down.svg"); width:13px; height:8px; }
QDialog[xmAux=true] QCheckBox::indicator, QDialog[xmAux=true] QRadioButton::indicator {
    width:14px; height:14px; border:1px solid #aeb8cc; border-radius:4px; background:white; }
QDialog[xmAux=true] QRadioButton::indicator { border-radius:8px; }
QDialog[xmAux=true] QCheckBox::indicator:checked, QDialog[xmAux=true] QRadioButton::indicator:checked {
    image:url("@assets/ui-check.svg"); background:#5063ff; border-color:#5063ff; }
QDialog[xmAux=true] QCheckBox::indicator:disabled, QDialog[xmAux=true] QRadioButton::indicator:disabled {
    border-color:#d7deec; background:#e9edf5; }
QDialog[xmAux=true] QCheckBox::indicator:disabled:checked, QDialog[xmAux=true] QRadioButton::indicator:disabled:checked {
    image:url("@assets/ui-check.svg"); background:#a0acc6; }
QDialog[xmAux=true] QSlider::groove:horizontal { border:none; height:5px; border-radius:2px; background:#e5e9f6; }
QDialog[xmAux=true] QSlider::sub-page:horizontal { background:#5869ff; border-radius:2px; }
QDialog[xmAux=true] QSlider::handle:horizontal {
    width:14px; height:14px; border:1px solid #c2cbdc; background:white; margin:-6px 0; border-radius:8px; }
QDialog[xmAux=true] QScrollArea { background:transparent; border:0; }
QDialog[xmAux=true] QScrollArea>QWidget>QWidget { background:transparent; }
QDialog[xmAux=true] QPushButton[xmSmall=true] {padding:1px 3px; font-size:12px; border-radius:6px;}
""".replace("@assets", Path(__file__).with_name("assets").as_posix())
FORM="""
QDialog[xmAux=true][roomy=true] QWidget { font:15px "Microsoft YaHei UI"; }
QDialog[xmAux=true][roomy=true] QPushButton {padding:6px 12px;}
QDialog[xmAux=true][roomy=true] QGroupBox {font-weight:600;}
QDialog[xmAux=true][roomy=true] QAbstractSpinBox, QDialog[xmAux=true][roomy=true] QComboBox,
QDialog[xmAux=true][roomy=true] QLineEdit { padding:5px 7px; }
QDialog[xmAux=true][roomy=true] QAbstractSpinBox QLineEdit,
QDialog[xmAux=true][roomy=true] QComboBox QLineEdit {padding:0;}
"""

SPACIOUS={"DelayIntervalSettingsDialog","DataRelaySettingsDialog","StabilityDialog",
          "CallDialog","ReturnDialog","ProgressDialog","RenameDialog","QInputDialog","QMessageBox",
          "QDialog","PolicyRule","RuleEditor","CallPanel","InterfaceDialog","LibraryDialog",
          "Captions","SceneDialog","RecordingPanel","WindowBindingPickerDialog"}


def style_dialog(dialog):
    if (isinstance(dialog,(QFileDialog,QColorDialog,QFontDialog)) or
            dialog.testAttribute(Qt.WA_TranslucentBackground) or
            dialog.windowFlags() & Qt.FramelessWindowHint or "/* xm-aux */" in dialog.styleSheet()):
        return
    roomy=type(dialog).__name__ in SPACIOUS
    dialog.setProperty("xmAux",True)
    dialog.setProperty("roomy",roomy)
    if not getattr(dialog,"_xm_initialized",False):
        dialog._xm_initialized=True
        for key in ("apply_btn","btn_apply","btn_build","btn_save_draft"):
            item=getattr(dialog,key,None)
            if isinstance(item,QAbstractButton):
                item.setProperty("xmPrimary",True)
        for button in dialog.findChildren(QPushButton):
            if button.maximumWidth()<86:
                button.setProperty("xmSmall",True)
        for box in dialog.findChildren(QDialogButtonBox):
            for button in box.buttons():
                if box.buttonRole(button) in (QDialogButtonBox.AcceptRole,QDialogButtonBox.ApplyRole):
                    button.setProperty("xmPrimary",True)
        if roomy and QWidget.layout(dialog) and not isinstance(dialog,QMessageBox):
            QWidget.layout(dialog).setContentsMargins(18,16,18,16)
            QWidget.layout(dialog).setSpacing(12)
    dialog.setStyleSheet(dialog.styleSheet()+DIALOG+(FORM if roomy else ""))
    for combo in dialog.findChildren(QComboBox):
        if hasattr(combo,"use_stylesheet_arrow"):
            combo.use_stylesheet_arrow=True


def fit_form(dialog,limits=None):
    """Give long native forms a scrollable viewport on short or high-DPI screens."""
    if (not dialog.property("xmAux") or not QWidget.layout(dialog) or isinstance(dialog,QMessageBox) or
            getattr(dialog,"_xm_scroll",None) is not None):
        return
    screen=QWidget.screen(dialog).availableGeometry()
    width,height=limits or (max(440,screen.width()-36),max(340,screen.height()-78))
    layout=QWidget.layout(dialog)
    layout.activate()
    minimum=dialog.minimumSizeHint().expandedTo(dialog.minimumSize())
    hint=dialog.sizeHint().expandedTo(minimum)
    if minimum.width()<=width and minimum.height()<=height:
        if dialog.width()>width or dialog.height()>height:
            dialog.resize(min(width,dialog.width()),min(height,dialog.height()))
        return
    # Transfer only the layout, preserving all editor controls, validators and signal connections.
    # Qt reparents layout children and keeps dialogs and shortcut objects with the window itself.
    body=QWidget()
    body.setObjectName("xmScrollForm")
    body.setLayout(layout)
    body.setMinimumSize(minimum)
    scroll=QScrollArea(dialog)
    scroll.setFrameShape(QFrame.NoFrame)
    scroll.setWidgetResizable(True)
    scroll.setWidget(body)
    dialog._xm_scroll=scroll
    dialog.setMinimumSize(0,0)
    dialog.setMaximumSize(16777215,16777215)
    outer=QVBoxLayout(dialog)
    outer.setContentsMargins(3,3,3,3)
    outer.addWidget(scroll)
    dialog.resize(min(width,max(hint.width(),dialog.width())+17),
                  min(height,max(hint.height(),dialog.height())+15))
    if not limits:
        x=min(max(dialog.x(),screen.left()),screen.right()-dialog.width()-15)
        y=min(max(dialog.y(),screen.top()),screen.bottom()-dialog.height()-52)
        QWidget.move(dialog,x,y)


class DialogTheme(QObject):
    """Only inspect actual dialogs/menus. Never style in-process games or the Qt Quick canvas."""
    def __init__(self,owner):
        super().__init__(owner)
        self.owner=owner
        QApplication.instance().installEventFilter(self)

    def stop(self):
        QApplication.instance().removeEventFilter(self)

    def eventFilter(self,obj,event):
        if not isinstance(obj,(QDialog,QMenu)) or event.type() not in (QEvent.Polish,QEvent.Show):
            return False
        if not (self.owner.isAncestorOf(obj) or (obj.parentWidget() and obj.parentWidget().window() is self.owner) or
                type(obj).__module__.startswith("mainapp.") or obj.windowModality()==Qt.ApplicationModal):
            return False
        if isinstance(obj,QMenu):
            if "/* xm-menu */" not in obj.styleSheet():
                obj.setStyleSheet(obj.styleSheet()+MENU)
        else:
            style_dialog(obj)
            if event.type()==QEvent.Show:
                # Changing parents while Qt is iterating showChildren can invalidate its list.
                QTimer.singleShot(0,obj,lambda:fit_form(obj) if obj.isVisible() else None)
        return False
