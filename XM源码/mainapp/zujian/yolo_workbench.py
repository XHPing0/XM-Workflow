












from __future__ import annotations
import base64 as _afb
_afk = b'\x81\xecO\xbf\x13\x93\x8du\xf7\xed\xaf\x99%\x8ea)\xbdA\xc50\xcc\xc1\x87\x8f'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import json
import os
import threading
import time
import traceback
from typing import List, Optional

from PySide6.QtCore import QObject, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QImage, QImageReader, QPalette, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QFileDialog,
    QFormLayout, QFrame, QGridLayout, QGroupBox, QHBoxLayout, QInputDialog,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox,
    QPlainTextEdit, QProgressBar, QPushButton, QSizePolicy, QSpinBox,
    QStackedLayout, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from mainapp.zujian.lang_table import t as L
from mainapp.zujian import yolo_dataset as yd
from mainapp.zujian import yolo_install, yolo_kit
from mainapp.zujian import yolo_runtime
from mainapp.zujian.window_target_selector import (
    WindowTargetSelector, apply_dialog_popup_theme, is_dark_theme)
from mainapp.zujian.yolo_annotator import AnnotationCanvas, ClassPanelWidget

MIN_IMAGES = 6
SAMPLE_K = 8



def _x309b(path: str, w: int, h: int) -> QPixmap:
    



    try:
        rd = QImageReader(str(path or ""))
        rd.setAutoTransform(True)
        rd.setScaledSize(QSize(int(w), int(h)))
        img = rd.read()
        if img.isNull():
            return QPixmap()
        return QPixmap.fromImage(img)
    except Exception:
        return QPixmap()


def _x00b3() -> QComboBox:
    



    try:
        from mainapp.zujian.image_recognition import _ArrowComboBox
        return _ArrowComboBox()
    except Exception:
        return QComboBox()


def _x680c(dark: bool = True) -> str:
    



    if dark:
        handle = _afd('84st3juhuEDbzZ2sEKJBG4h06RD68a4=')
        hover = _afd('84st3juhuEDbzZ2sEKJBG4h06RD09a4=')
    else:
        handle = _afd('84st3juiuFnX35y1BbpTBZ119Rk=')
        hover = _afd('84st3juiuFnX35y1BbpTBZ138Rk=')
    return (
        "QScrollBar:vertical { background: transparent; width: 6px; margin: 0px; }"
        f"QScrollBar::handle:vertical {{ background: {handle};"
        " min-height: 28px; border-radius: 3px; }"
        f"QScrollBar::handle:vertical:hover {{ background: {hover}; }}"
        f"QScrollBar::handle:vertical:pressed {{ background: {hover}; }}"
        "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical"
        " { height: 0px; background: transparent; }"
        "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical"
        " { background: transparent; }"
        "QScrollBar:horizontal { background: transparent; height: 6px;"
        " margin: 0px; }"
        f"QScrollBar::handle:horizontal {{ background: {handle};"
        " min-width: 28px; border-radius: 3px; }"
        f"QScrollBar::handle:horizontal:hover {{ background: {hover}; }}"
        f"QScrollBar::handle:horizontal:pressed {{ background: {hover}; }}"
        "QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal"
        " { width: 0px; background: transparent; }"
        "QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal"
        " { background: transparent; }"
    )


def _x9c1f() -> QPlainTextEdit:
    edit = QPlainTextEdit()
    edit.setObjectName(_afd('05kh83z0'))
    edit.setReadOnly(True)
    edit.setMaximumBlockCount(3000)
    edit.setLineWrapMode(QPlainTextEdit.NoWrap)
    edit.setStyleSheet(
        _afd('0Lwj3nr92RCPmer9TPpCe8gviV+r4fyv440s1HTh4gCZiZW5Br4FGIxw8gvsoujj7p51nzDwtBHGiZaiBewOW9kktwrs8Pf3oZ8g03r3rVbE3ZyvFupaCd8ut1Sps6r94IgmymCprUOHlZS5Ve8FTdQvogrs9/f3uswp0H3noBOWgMb1XLRBDv4uq0Ojreb8psBvmFD8+AeeiN25a+sWDpFhqF+irvT/4I8qhDPu')

        + _x680c(dark=True))
    return edit


def _xfc88(hwnd: int) -> Optional[QImage]:
    
    try:
        from mainapp.worker.capture import wgc_capture
        img = wgc_capture.capture_window_client(int(hwnd))
        if img is not None and not img.isNull():
            return img
        img = wgc_capture.capture_window(int(hwnd))
        if img is not None and not img.isNull():
            return img
    except Exception:
        return None
    return None


def _xa04a() -> Optional[QImage]:
    try:
        screen = QApplication.primaryScreen()
        if screen is None:
            return None
        img = screen.grabWindow(0).toImage()
        return img if (img is not None and not img.isNull()) else None
    except Exception:
        return None


class _xa475(QObject):
    
    log = Signal(str)
    event = Signal(dict)
    done = Signal(dict)
    kit_checked = Signal(dict)
    install_progress = Signal(str, object, object, str)


class YoloKitDialog(QDialog):
    """Pick a destination once. Network, extraction and probing all run off the Qt thread."""

    kitReady = Signal(dict)
    kitUnavailable = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(L("yl_kit_title"))
        self.setModal(True)
        self.setMinimumWidth(610)
        self._bridge = _xa475(self)
        self._bridge.kit_checked.connect(self._finished)
        self._bridge.install_progress.connect(self._progress)
        self._dl_cancel = threading.Event()
        self._busy = False
        self._pending_close = None
        self._installing = False

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 14)
        root.setSpacing(14)

        online = QGroupBox(L("yl_kit_online"))
        form = QGridLayout(online)
        form.setContentsMargins(14, 14, 14, 14)
        form.setSpacing(10)
        self.source = _x00b3()
        self.source.addItems([L("yl_kit_github"), L("yl_kit_gitee")])
        self.variant = _x00b3()
        self.variant.addItems([L("yl_kit_cpu"), L("yl_kit_gpu")])
        form.addWidget(QLabel(L("yl_kit_source")), 0, 0)
        form.addWidget(self.source, 0, 1)
        form.addWidget(QLabel(L("yl_kit_backend")), 1, 0)
        form.addWidget(self.variant, 1, 1)
        form.setColumnStretch(1, 1)
        self.btn_install = QPushButton(L("yl_kit_install"))
        self.btn_install.setMinimumHeight(38)
        self.btn_install.setStyleSheet(
            "QPushButton {background: #1665c0; color: white; border: 1px solid #1558a8;"
            " border-radius: 5px; padding: 6px 15px; font-weight: 600;}"
            "QPushButton:hover {background: #1257a9;}"
            "QPushButton:pressed {background: #0b4387;}"
            "QPushButton:disabled {background: #747f90; border-color: #747f90;}")
        self.btn_install.clicked.connect(self._pick_dir)
        form.addWidget(self.btn_install, 0, 2, 2, 1)
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        self.variant.currentIndexChanged.connect(self._update_hint)
        self._update_hint()
        form.addWidget(self.hint, 2, 0, 1, 3)
        root.addWidget(online)

        current = QGroupBox(L("yl_kit_path"))
        grid = QGridLayout(current)
        grid.setContentsMargins(14, 14, 14, 14)
        grid.setSpacing(10)
        self.edit_path = QLineEdit(yolo_kit.load_kit_path())
        self.edit_path.setPlaceholderText(L("yl_kit_path_ph"))
        self.edit_path.returnPressed.connect(self.check_async)
        self.btn_dir = QPushButton(L("yl_kit_browse_dir"))
        self.btn_dir.clicked.connect(self._pick_existing)
        self.btn_zip = QPushButton(L("yl_kit_browse_zip"))
        self.btn_zip.clicked.connect(self._pick_zip)
        self.btn_recheck = QPushButton(L("pk_env_recheck"))
        self.btn_recheck.clicked.connect(self.check_async)
        grid.addWidget(self.edit_path, 0, 0, 1, 3)
        grid.addWidget(self.btn_recheck, 0, 3)
        self.lbl_state = QLabel()
        self.lbl_state.setWordWrap(True)
        self.lbl_state.setTextFormat(Qt.PlainText)
        grid.addWidget(self.lbl_state, 1, 0, 1, 2)
        grid.addWidget(self.btn_dir, 1, 2)
        grid.addWidget(self.btn_zip, 1, 3)
        grid.setColumnStretch(0, 1)
        root.addWidget(current)

        self.progress = QProgressBar()
        self.progress.hide()
        root.addWidget(self.progress)
        self.lbl_dl = QLabel()
        self.lbl_dl.setTextFormat(Qt.PlainText)
        self.lbl_dl.setWordWrap(True)
        self.lbl_dl.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.lbl_dl.hide()
        root.addWidget(self.lbl_dl)
        row = QHBoxLayout()
        row.addStretch()
        self.btn_close = QPushButton(L("btn_close"))
        self.btn_close.clicked.connect(self._close_or_cancel)
        row.addWidget(self.btn_close)
        root.addLayout(row)
        self._controls = (self.source, self.variant, self.btn_install, self.edit_path,
                          self.btn_dir, self.btn_zip, self.btn_recheck)
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(False)
        apply_dialog_popup_theme(self)
        path = self._current_path()
        state = getattr(parent, "kit_state", {})
        if state.get("ok") and state.get("python") == yolo_kit.find_kit_python(path):
            self._show_ready(state)
        elif yolo_kit.find_kit_python(path):
            self.check_async()
        else:
            self.lbl_state.setText(L("yl_kit_status_no"))

    def _current_path(self):
        return self.edit_path.text().strip()

    def _update_hint(self):
        self.hint.setText(L("yl_kit_cuda_hint" if self.variant.currentIndex() == 1 else "yl_kit_hint"))

    def _pick_dir(self):
        directory = QFileDialog.getExistingDirectory(self, L("yl_kit_pick_dest"))
        if directory:
            self._start(directory, install=True, cuda=self.variant.currentIndex() == 1,
                        gitee_first=self.source.currentIndex() == 1)

    def _pick_existing(self):
        directory = QFileDialog.getExistingDirectory(self, L("yl_kit_browse_dir"), self._current_path())
        if directory:
            self._start(directory)

    def _pick_zip(self):
        archive, _ = QFileDialog.getOpenFileName(self, L("yl_kit_trusted_zip"), "", "ZIP (*.zip *.zip.001)")
        if not archive:
            return
        directory = QFileDialog.getExistingDirectory(self, L("yl_kit_pick_dest"), os.path.dirname(archive))
        if directory:
            self._start(directory, install=True, archive=archive)

    def check_async(self):
        self._start(self._current_path())

    def _set_busy(self, busy):
        self._busy = busy
        for widget in self._controls:
            widget.setEnabled(not busy)
        self.progress.setVisible(busy)
        self.btn_close.setText(L("btn_cancel" if busy else "btn_close"))
        self.btn_close.setEnabled(True)

    def _start(self, path, *, install=False, **options):
        if self._busy:
            return
        self._installing = install
        self._dl_cancel.clear()
        self._set_busy(True)
        self.progress.setRange(0, 0)
        self.lbl_dl.setText(L("yl_kit_preparing" if install else "yl_kit_checking"))
        self.lbl_dl.show()
        bridge = self._bridge
        cancel = self._dl_cancel.is_set
        previous, updated = None, 0.0

        def report(stage, done, total, source):
            # The archive has thousands of small files. Bound queued events in Qt.
            nonlocal previous, updated
            now = time.monotonic()
            if (stage, source) != previous or now - updated >= 0.1 or done == total:
                previous, updated = (stage, source), now
                bridge.install_progress.emit(stage, done, total, source)

        def worker():
            try:
                if install:
                    result = yolo_install.install(path, progress=report, cancel=cancel, **options)
                else:
                    result = dict(yolo_kit.check_kit(path, should_cancel=cancel), path=path)
            except yolo_install.Cancelled:
                result = {"cancelled": True}
            except Exception as exc:
                result = {"error": str(exc) or type(exc).__name__}
            try:
                bridge.kit_checked.emit(result)
            except RuntimeError:
                pass  # The entire editor was closed.

        threading.Thread(target=worker, daemon=True, name="xm-yolo-setup").start()

    def _progress(self, stage, done, total, source):
        if self._dl_cancel.is_set():
            return
        self.progress.setRange(0, 100 if total else 0)
        if total:
            self.progress.setValue(min(100, done * 100 // total))
        key = {"download": "yl_kit_downloading", "cuda": "yl_kit_downloading",
               "join": "yl_kit_join",
               "verify": "yl_kit_verifying", "extract": "yl_kit_extracting",
               "check": "yl_kit_checking"}[stage]
        self.lbl_dl.setText(L(key).format(source=source, done=done / (1 << 20),
                                          total=total / (1 << 20)))

    def _show_ready(self, res):
        self.lbl_state.setText(L("yl_kit_ok_fmt").format(
            torch=res.get("torch", "?"), ultra=res.get("ultralytics", "?"),
            dev=res.get("device", "CPU")))
        self.lbl_state.setStyleSheet("color: #5ed997" if is_dark_theme() else "color: #08703d")

    def _finished(self, result):
        self._set_busy(False)
        message = ""
        if self._dl_cancel.is_set() or result.get("cancelled"):
            message = L("yl_kit_cancelled")
            self.edit_path.setText(yolo_kit.load_kit_path())
        elif result.get("ok"):
            path = result["path"]
            try:
                saved = path == yolo_kit.load_kit_path() or yolo_kit.save_kit_path(path)
            except Exception:
                saved = False
            if saved:
                self.edit_path.setText(path)
                self._show_ready(result)
                self.kitReady.emit(result)
                if self._installing:
                    message = L("yl_kit_installed")
            else:
                self.edit_path.setText(path)
                message = L("yl_kit_save_failed").format(path=path)
        else:
            error = result.get("error") or yolo_install.diagnosis(result.get("detail"))
            message = L("yl_kit_dl_fail").format(err=error) if self._installing else error
            self.edit_path.setText(yolo_kit.load_kit_path())
            if result.get("path") == self._current_path():
                self.lbl_state.setStyleSheet("")
                self.lbl_state.setText(L("yl_kit_status_no"))
                self.kitUnavailable.emit(result)
        self.lbl_dl.setText(message)
        self.lbl_dl.setVisible(bool(message))
        closing, self._pending_close = self._pending_close, None
        if closing is not None and (self._dl_cancel.is_set() or not message):
            super().done(closing)

    def _close_or_cancel(self):
        if not self._busy:
            self.accept()
            return
        self._dl_cancel.set()
        self.btn_close.setEnabled(False)
        self.lbl_dl.setText(L("yl_kit_cancelling"))

    def done(self, result):
        if self._busy:
            self._pending_close = result
            self._close_or_cancel()
            return
        # Preserve a manually entered path on Close, but only after it passes the same probe.
        if (result == QDialog.Accepted and self.edit_path.isModified()
                and self._current_path() != yolo_kit.load_kit_path()):
            self._pending_close = result
            self.check_async()
            return
        super().done(result)


class _xf85d(QWidget):
    def __init__(self, wb: _afd('2IMj0ET8/x6ViMH6TcoISNEuog==')):
        super().__init__()
        self.wb = wb

    def refresh(self):
        pass

    def is_complete(self) -> bool:
        return False

    def status_text(self) -> str:
        return ""





    def has_running_job(self) -> bool:
        
        return False

    def stop_running_job(self) -> None:
        
        return






class PageCapture(_xf85d):
    def __init__(self, wb):
        super().__init__(wb)
        self._region = None
        self._pick_session = None
        self._burst_timer = QTimer(self)
        self._burst_timer.timeout.connect(self._on_burst_tick)
        self._burst_left = 0

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)

        g = QGroupBox(L(_afd('+IAQ3HLj0hKFgtrp')))
        grid = QGridLayout(g)
        grid.setContentsMargins(10, 8, 10, 8)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)
        self.selector = WindowTargetSelector()
        self.selector.setup()
        grid.addWidget(self.selector, 0, 0, 1, 6)

        self.lbl_region = QLabel(L(_afd('+IAQ3HLj0geSisb2Sw==')) + _afd('u8w=') + L(_afd('+IAQ3HLj0geSisb2S9EHXNEt')))
        btn_pick = QPushButton(L(_afd('+IAQ3HLj0geSisb2S9ERQN4q')))
        btn_pick.clicked.connect(self._pick_region)
        grid.addWidget(self.lbl_region, 1, 0, 1, 3)
        grid.addWidget(btn_pick, 1, 3)
        btn_full = QPushButton(L(_afd('+IAQ3HLj0geSisb2S9EHXNEt')))
        btn_full.clicked.connect(self._reset_region)
        grid.addWidget(btn_full, 1, 4)


        shoot_row = QHBoxLayout()
        shoot_row.setContentsMargins(0, 0, 0, 0)
        shoot_row.setSpacing(6)
        self.btn_shoot = QPushButton(L(_afd('+IAQ3HLj0gafgsDt')))
        self.btn_shoot.setMinimumHeight(30)
        self.btn_shoot.clicked.connect(self._shoot_one)
        shoot_row.addWidget(self.btn_shoot)
        shoot_row.addSpacing(10)
        shoot_row.addWidget(QLabel(L(_afd('+IAQ3HLj0hyZmcrrU+8N'))))
        self.spin_interval = QSpinBox()
        self.spin_interval.setRange(1, 60)
        self.spin_interval.setValue(2)
        self.spin_interval.setFixedWidth(72)
        shoot_row.addWidget(self.spin_interval)
        shoot_row.addSpacing(14)
        shoot_row.addWidget(QLabel(L(_afd('+IAQ3HLj0haYmMHt'))))
        self.spin_count = QSpinBox()
        self.spin_count.setRange(2, 2000)
        self.spin_count.setValue(30)
        self.spin_count.setFixedWidth(80)
        shoot_row.addWidget(self.spin_count)
        shoot_row.addStretch(1)
        self.btn_burst = QPushButton(L(_afd('+IAQ3HLj0heCn9zt')))
        self.btn_burst.setMinimumHeight(30)
        self.btn_burst.clicked.connect(self._toggle_burst)
        shoot_row.addWidget(self.btn_burst)
        grid.addLayout(shoot_row, 2, 0, 1, 6)
        root.addWidget(g)


        self.listw = QListWidget()
        self.listw.setViewMode(QListWidget.IconMode)
        self.listw.setIconSize(QPixmap(96, 96).size())
        self.listw.setResizeMode(QListWidget.Adjust)
        self.listw.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.listw.setSpacing(6)
        root.addWidget(self.listw, 1)

        row = QHBoxLayout()
        self.lbl_count = QLabel("")
        btn_import = QPushButton(L(_afd('+IAQ3HLj0hyancDrUQ==')))
        btn_import.clicked.connect(self._import_images)
        btn_del = QPushButton(L(_afd('+IAQ3HLj0hGSgfDqQOI=')))
        btn_del.clicked.connect(self._delete_selected)
        btn_clear = QPushButton(L(_afd('+IAQ3HLj0habiM7r')))
        btn_clear.clicked.connect(self._clear_all)
        row.addWidget(self.lbl_count, 1)
        row.addWidget(btn_import)
        row.addWidget(btn_del)
        row.addWidget(btn_clear)
        root.addLayout(row)



    def _pick_region(self):
        try:
            self._stop_pick_session()
            from mainapp.quseqi.fangdaqi import start_screenshot_picker
            hwnd = self.selector.bound_hwnd()
            self._pick_session = start_screenshot_picker(
                on_picked=self._on_region_picked,
                on_canceled=self._stop_pick_session,
                magnifier_style=_afd('4p4gzGD77ByF'),
                bound_hwnd=hwnd if hwnd > 0 else None,



                parent=self.wb)
        except Exception:
            self._stop_pick_session()

    def _stop_pick_session(self, *_a):
        try:
            if self._pick_session is not None:
                try:
                    self._pick_session.stop()
                except Exception:
                    pass
                self._pick_session = None
        except Exception:
            pass

    def _on_region_picked(self, picked):
        try:
            r = picked.rect
            self._region = (int(r.x()), int(r.y()), int(r.width()), int(r.height()))
            self.lbl_region.setText(L(_afd('+IAQ3HLj0geSisb2Sw==')) + _afd('u8w0wg==').format(self._region))
        except Exception:
            pass
        self._stop_pick_session()

    def _reset_region(self):
        self._region = None
        self.lbl_region.setText(L(_afd('+IAQ3HLj0geSisb2Sw==')) + _afd('u8w=') + L(_afd('+IAQ3HLj0geSisb2S9EHXNEt')))



    def _capture(self) -> bool:
        ds = self.wb.ds
        if ds is None:
            return False
        hwnd = self.selector.bound_hwnd()
        img = None
        if hwnd > 0:
            img = _xfc88(hwnd)
        if img is None and not self.selector.is_enabled():
            img = _xa04a()
        if img is None or img.isNull():
            QMessageBox.warning(self, L(_afd('7J8o4Gf6/Q==')), L(_afd('+IAQ3HLj0hOWhMP8QQ==')))
            return False
        if self._region is not None:
            x, y, w, h = self._region
            clip = QRect(max(0, x), max(0, y),
                         min(int(w), img.width() - max(0, x)),
                         min(int(h), img.height() - max(0, y)))
            if clip.width() > 8 and clip.height() > 8:
                img = img.copy(clip)
        name = ds.add_image_qimage(img)
        if name:
            self._add_thumb(ds.image_path(name), name)
            self._update_count()
            return True
        return False

    def _front_target_window(self) -> None:
        




        try:
            if not self.selector.is_enabled():
                return
        except Exception:
            return
        try:
            hwnd = int(self.selector.bound_hwnd() or 0)
        except Exception:
            hwnd = 0
        if hwnd <= 0:
            return
        try:
            import ctypes
            if ctypes.windll.user32.IsIconic(int(hwnd)):
                ctypes.windll.user32.ShowWindow(int(hwnd), 9)
        except Exception:
            pass
        try:
            from mainapp.zujian.window_binding import bring_window_to_front
            bring_window_to_front(int(hwnd))
        except Exception:
            pass

    def _shoot_one(self):
        self._front_target_window()
        self._capture()

    def _toggle_burst(self):
        if self._burst_timer.isActive():
            self._burst_timer.stop()
            self.btn_burst.setText(L(_afd('+IAQ3HLj0heCn9zt')))
            return

        self._front_target_window()
        self._burst_left = int(self.spin_count.value())
        interval = max(1, int(self.spin_interval.value()))
        self.btn_burst.setText(L(_afd('+IAQ3HLj0heCn9ztev0VRs0=')))
        self._burst_timer.start(interval * 1000)
        self._on_burst_tick()

    def _on_burst_tick(self):
        if self._burst_left <= 0:
            self._burst_timer.stop()
            self.btn_burst.setText(L(_afd('+IAQ3HLj0heCn9zt')))
            return
        ok = self._capture()
        if not ok:
            self._burst_timer.stop()
            self.btn_burst.setText(L(_afd('+IAQ3HLj0heCn9zt')))
            return
        self._burst_left -= 1
        if self._burst_left <= 0:
            self._burst_timer.stop()
            self.btn_burst.setText(L(_afd('+IAQ3HLj0heCn9zt')))



    def _add_thumb(self, path: str, name: str):
        pm = _x309b(path, 96, 96)
        if not pm.isNull():
            pm = pm.scaled(96, 96, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        it = QListWidgetItem(pm, name)
        it.setData(Qt.UserRole, name)
        self.listw.addItem(it)

    def _import_images(self):
        ds = self.wb.ds
        if ds is None:
            return
        paths, _flt = QFileDialog.getOpenFileNames(
            self, L(_afd('+IAQ3HLj0hyancDrUQ==')), "", _afd('yIEu2HbgrV3dw8XpQq5LB9cxoFfs66n/74tvlT3x4AXXx4HuQOwRAA=='))
        added = 0
        for p in paths:
            if ds.add_image_file(p):
                added += 1
        if added:
            self.refresh()
            self._update_count()

    def _delete_selected(self):
        ds = self.wb.ds
        if ds is None:
            return
        for it in list(self.listw.selectedItems()):
            name = it.data(Qt.UserRole)
            ds.delete_image(name)
            self.listw.takeItem(self.listw.row(it))
        self._update_count()

    def _clear_all(self):
        ds = self.wb.ds
        if ds is None:
            return
        ret = QMessageBox.question(self, L(_afd('7J8o4Gf6/Q==')), L(_afd('+IAQ3HLj0haYg8nwV+M+StEkpEI=')))
        if ret != QMessageBox.Yes:
            return
        for name in ds.list_images():
            ds.delete_image(name)
        self.refresh()

    def _update_count(self):
        ds = self.wb.ds
        n = len(ds.list_images()) if ds else 0
        self.lbl_count.setText(L(_afd('+IAQ3HLj0haYmMHteugMXQ==')).format(n=n))
        self.wb.refresh_steps()

    def refresh(self):
        self.listw.clear()
        ds = self.wb.ds
        if ds is None:
            self.lbl_count.setText("")
            return
        for name in ds.list_images():
            self._add_thumb(ds.image_path(name), name)
        self._update_count()

    def is_complete(self) -> bool:
        ds = self.wb.ds
        return ds is not None and len(ds.list_images()) >= MIN_IMAGES

    def status_text(self) -> str:
        ds = self.wb.ds
        n = len(ds.list_images()) if ds else 0
        if n < MIN_IMAGES:
            return L(_afd('+IAQ3HLj0huSiMs=')).format(n=MIN_IMAGES)
        return ""






class AnnotationEditorDialog(QDialog):
    

    def __init__(self, parent, ds: _afd('+Ihh5nz/4jGWmc7qQPo='), names: List[str],
                 start_index: int = 0):
        super().__init__(parent)
        self.setWindowTitle(L(_afd('+IAQ3n390hKFgtrp')))
        self.setModal(True)
        self.resize(1100, 720)
        self.ds = ds
        self.names = [n for n in names]
        self.index = max(0, min(len(self.names) - 1, int(start_index)))
        self._loading = False

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)
        top = QHBoxLayout()
        self.lbl_pos = QLabel("")
        self.lbl_boxes = QLabel("")
        btn_prev = QPushButton(L(_afd('+IAQ3n390gWFiNk=')))
        btn_prev.clicked.connect(lambda: self._switch(-1))
        btn_next = QPushButton(L(_afd('+IAQ3n390huSlds=')))
        btn_next.clicked.connect(lambda: self._switch(1))
        self.btn_bg = QPushButton(L(_afd('+IAQ3n390hiWn8TGR+k=')))
        self.btn_bg.setToolTip(L(_afd('+IAQ3n390hiWn8TGR+k+XdQx')))
        self.btn_bg.clicked.connect(self._mark_current_as_bg)
        btn_ok = QPushButton(L(_afd('45gh4Hz4')))
        btn_ok.clicked.connect(self.accept)
        top.addWidget(self.lbl_pos)
        top.addWidget(self.lbl_boxes)
        top.addStretch(1)
        top.addWidget(btn_prev)
        top.addWidget(btn_next)
        top.addWidget(self.btn_bg)
        top.addWidget(btn_ok)
        root.addLayout(top)

        body = QHBoxLayout()
        self.canvas = AnnotationCanvas()
        self.panel = ClassPanelWidget(
            can_delete=self._can_delete_class,
            rename_handler=self._rename_class,
            color_handler=self._change_class_color)
        self.panel.activeClassChanged.connect(self.canvas.set_active_class)


        self.panel.classesChanged.connect(self._on_classes_edited)
        self.panel.classColorChanged.connect(self._on_class_color_edited)
        panel_wrap = QVBoxLayout()
        panel_wrap.addWidget(self.panel)
        panel_wrap.addStretch(1)
        side = QWidget()
        side.setLayout(panel_wrap)
        side.setMaximumWidth(240)
        body.addWidget(self.canvas, 1)
        body.addWidget(side)
        root.addLayout(body, 1)

        self.canvas.boxesChanged.connect(self._on_boxes_changed)
        self._load()



    def _on_classes_edited(self, names: list):
        
        names = [str(n) for n in (names or [])]
        self.ds.save_classes(names)
        colors = self.panel.class_colors()
        if colors:
            self.ds.save_class_colors(colors)
        self.canvas.set_classes(names)
        self.canvas.set_class_colors(colors)
        self.canvas.set_active_class(self.panel.active_class())

    def _on_class_color_edited(self, cls_id: int, color: str):
        
        if cls_id < 0:

            self.ds.save_class_colors(self.panel.class_colors())
        else:
            colors = self.panel.class_colors()
            self.ds.save_class_colors(colors)
        self.canvas.set_class_colors(self.panel.class_colors())

    def _change_class_color(self, cls_id: int, color):
        classes = self.ds.load_classes()
        if not (0 <= cls_id < len(classes)):
            return False, ""
        return True, ""

    def _can_delete_class(self, cls_id: int):
        counts = self.ds.class_counts()
        classes = self.ds.load_classes()
        if 0 <= cls_id < len(classes):
            used = int(counts.get(classes[cls_id], 0))
            if used > 0:
                return False, L(_afd('+IAQ3H/y/gaohMHGUP0E')).format(n=used)
        return True, ""

    def _rename_class(self, cls_id: int):
        classes = self.ds.load_classes()
        if not (0 <= cls_id < len(classes)):
            return False, ""
        text, ok = QInputDialog.getText(self, L(_afd('+IAQ3H/y/gaon8r3ROME')),
                                        L(_afd('+IAQ3H/y/gaon8r3ROMEds0zql28tQ==')),
                                        text=classes[cls_id])
        if not ok:
            return False, ""
        new = text.strip()
        if not new or new == classes[cls_id]:
            return False, ""
        if new in classes:
            return False, L(_afd('+IAQ3H/y/gaoidrp'))
        self._save_current_image()
        old = classes[cls_id]
        classes[cls_id] = new
        self.ds.save_classes(classes)

        colors = self.ds.load_class_colors()
        if old in colors:
            colors[new] = colors.pop(old)
            self.ds.save_class_colors(colors)
        self._reload_classes(active=cls_id)
        return True, ""

    def _reload_classes(self, active: int = 0):
        classes = self.ds.load_classes()
        colors = self.ds.load_class_colors()
        self.canvas.set_classes(classes)
        self.canvas.set_class_colors(colors)
        self.panel.set_classes(classes, active=active)
        self.panel.set_class_colors(colors)
        self.canvas.set_active_class(max(0, active))



    def _load(self):
        self._loading = True
        try:
            self._reload_classes()
            if 0 <= self.index < len(self.names):
                name = self.names[self.index]
                self.canvas.set_image(self.ds.image_path(name))
                iw, ih = self.canvas.image_size()
                boxes = []
                for cls_id, cx, cy, w, h in self.ds.read_labels(name):
                    if iw <= 0 or ih <= 0:
                        continue
                    boxes.append({_afd('4oA8'): cls_id,
                                  _afd('+d0='): (cx - w / 2) * iw, _afd('+N0='): (cy - h / 2) * ih,
                                  _afd('+d4='): (cx + w / 2) * iw, _afd('+N4='): (cy + h / 2) * ih})
                self.canvas.set_boxes(boxes)
            self.lbl_pos.setText(L(_afd('+IAQ3n390hyaivD2Qw==')).format(
                cur=self.index + 1, total=max(1, len(self.names))))
            self._update_boxes_label()
        finally:
            self._loading = False

    def _mark_current_as_bg(self) -> None:
        """把当前这张图标成「无场景」: 不画任何框, 但写出**空标签文件**。

        空标签文件是 YOLO 的标准"背景负样本"写法 (图片在训练集里、对应 .txt
        没有行), 训练时会被当作"这张图里没有目标"来用。

        为什么需要这个按钮: 有些图里本来就没有要标的东西 (空场景/过场/黑屏),
        旧版本把"框数 > 0"当成"已标注"的判据, 于是这种图永远算"没标", 用户被
        卡在预标注这一步过不去。现在空标签 = 已确认无场景, 可以正常进入下一步。
        """
        self._loading = True
        try:
            if 0 <= self.index < len(self.names):
                name = self.names[self.index]
                self.canvas.set_boxes([])
                self.ds.write_labels(name, [])
                self._update_boxes_label()
                QMessageBox.information(self, L("msg_tip"),
                                        L(_afd('+IAQ3n390hiWn8TGR+k+TdIvoA==')).format(name=name))
        except Exception:
            pass
        finally:
            self._loading = False

    def _save_current_image(self):
        if not (0 <= self.index < len(self.names)):
            return
        name = self.names[self.index]
        iw, ih = self.canvas.image_size()
        if iw <= 0 or ih <= 0:
            return
        out = []
        for b in self.canvas.boxes():
            x1, x2 = sorted((b[_afd('+d0=')], b[_afd('+d4=')]))
            y1, y2 = sorted((b[_afd('+N0=')], b[_afd('+N4=')]))
            out.append((int(b[_afd('4oA8')]),
                        (x1 + x2) / 2.0 / iw, (y1 + y2) / 2.0 / ih,
                        (x2 - x1) / iw, (y2 - y1) / ih))
        self.ds.write_labels(name, out)

    def _on_boxes_changed(self):
        if self._loading:
            return
        self._save_current_image()
        self._update_boxes_label()

    def _update_boxes_label(self):
        self.lbl_boxes.setText(L(_afd('+IAQ3n390heYlcrqeugMXQ==')).format(
            n=len(self.canvas.boxes())))

    def _switch(self, delta: int):
        if not self.names:
            return
        self._save_current_image()
        self.index = (self.index + delta) % len(self.names)
        self._load()






class PageAnnotate(_xf85d):
    def __init__(self, wb):
        super().__init__(wb)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)

        g = QGroupBox(L(_afd('+IAQ3n390hKFgtrp')))
        gv = QVBoxLayout(g)
        gv.setContentsMargins(10, 8, 10, 8)
        top = QHBoxLayout()
        self.lbl_progress = QLabel("")
        btn_resample = QPushButton(L(_afd('+IAQ3n390geSns70VeIE')))
        btn_resample.clicked.connect(self._resample)
        btn_open = QPushButton(L(_afd('+IAQ3nLM6BGemQ==')))
        btn_open.clicked.connect(self._open_editor)


        self.spin_sample = QSpinBox()
        self.spin_sample.setRange(1, 50)
        self.spin_sample.setValue(SAMPLE_K)
        self.spin_sample.setToolTip(L(_afd('+IAQ3n390gaWgN/1QNEPdskotQ==')))
        self.spin_sample.valueChanged.connect(self._on_sample_n_changed)
        top.addWidget(self.lbl_progress, 1)
        top.addWidget(QLabel(L(_afd('+IAQ3n390gaWgN/1QNEP'))))
        top.addWidget(self.spin_sample)
        top.addWidget(btn_resample)
        top.addWidget(btn_open)
        gv.addLayout(top)
        root.addWidget(g)

        self.listw = QListWidget()
        self.listw.setViewMode(QListWidget.IconMode)
        self.listw.setIconSize(QPixmap(96, 72).size())
        self.listw.setResizeMode(QListWidget.Adjust)
        self.listw.itemDoubleClicked.connect(
            lambda it: self._open_editor(self.listw.row(it)))
        root.addWidget(self.listw, 1)

    def _target_k(self) -> int:
        
        try:
            return max(1, int(self.spin_sample.value()))
        except Exception:
            return SAMPLE_K

    def _sync_target_from_ds(self):
        
        ds = self.wb.ds
        if ds is None:
            return
        try:
            t = int(ds.sample_target() or 0)
            if t > 0 and int(self.spin_sample.value()) != t:
                self.spin_sample.blockSignals(True)
                self.spin_sample.setValue(t)
        except Exception:
            pass
        finally:
            try:
                self.spin_sample.blockSignals(False)
            except Exception:
                pass

    def _has_labels(self, sample: List[str]) -> bool:
        """这批抽样里有没有**任何一张已经被标注过**。

        判据是"标注文件存在"而不是"框数 > 0": 一张被明确标记为「无场景」的图
        (标签文件是空的) 也是标注过的结果, 不能让"重新抽样"把它冲掉。
        """
        ds = self.wb.ds
        if ds is None:
            return False
        try:
            return any(ds.has_label(n) for n in sample)
        except Exception:
            return False

    def _sample(self) -> List[str]:
        








        ds = self.wb.ds
        if ds is None:
            return []
        target = self._target_k()
        sample = ds.load_sample()
        if len(sample) < target:
            grown = ds.make_sample(target)
            if grown != sample or ds.sample_target() != target:
                if ds.save_sample(grown, target=target):
                    sample = grown
        elif ds.sample_target() != target:
            ds.save_sample(sample, target=target)
        return sample

    def _fresh_sample(self, force: bool = False) -> List[str]:
        





        ds = self.wb.ds
        if ds is None:
            return []
        target = self._target_k()
        cur = ds.load_sample()
        if not force and self._has_labels(cur):
            return self._sample()
        fresh = ds.make_sample(target, reset=True)
        if fresh:
            ds.save_sample(fresh, target=target)
            return fresh
        return self._sample()

    def _on_sample_n_changed(self, _v: int = 0):
        
        ds = self.wb.ds
        if ds is None:
            return
        target = self._target_k()
        cur = ds.load_sample()
        if self._has_labels(cur):
            grown = ds.make_sample(target) if len(cur) < target else cur
            ds.save_sample(grown, target=target)
        else:
            ds.save_sample(ds.make_sample(target, reset=True), target=target)
        self.refresh()

    def _resample(self):
        ds = self.wb.ds
        if ds is None:
            return
        ret = QMessageBox.question(self, L(_afd('7J8o4Gf6/Q==')), L(_afd('+IAQ3n390geSns70VeIEdt4uq1als+o=')))
        if ret != QMessageBox.Yes:
            return

        force = not self._has_labels(ds.load_sample())
        self._fresh_sample(force=force)
        self.refresh()

    def _open_editor(self, index: int = -1):
        ds = self.wb.ds
        if ds is None:
            return
        sample = self._sample()
        if not sample:
            QMessageBox.information(self, L(_afd('7J8o4Gf6/Q==')), L(_afd('+IAQ3HLj0huSiMs=')).format(
                n=MIN_IMAGES))
            return
        row = self.listw.currentRow() if index < 0 else index
        dlg = AnnotationEditorDialog(self.wb, ds, sample,
                                     start_index=max(0, row))
        dlg.exec()
        self.refresh()

    def refresh(self):
        self.listw.clear()
        ds = self.wb.ds
        if ds is None:
            self.lbl_progress.setText("")
            return
        self._sync_target_from_ds()


        sample = self._fresh_sample()
        classes = ds.load_classes()
        if not classes and not os.path.isfile(ds.classes_file):
            ds.save_classes([])
        done = 0
        for name in sample:
            labeled = ds.has_label(name)
            boxes = ds.read_labels(name) if labeled else []
            mark = _afd('Y3Dc') if boxes else (_afd('Y2TK') if labeled else _afd('Y2zp'))
            pm = _x309b(ds.image_path(name), 96, 72)
            if not pm.isNull():
                pm = pm.scaled(96, 72, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            it = QListWidgetItem(pm, _afd('+pFvxG4=').format(mark, name))
            it.setData(Qt.UserRole, name)
            self.listw.addItem(it)
            if labeled:
                done += 1
        self.lbl_progress.setText(L(_afd('+IAQ3n390gWFgsjrQP0S')).format(
            done=done, total=len(sample)))
        self.wb.refresh_steps()

    def is_complete(self) -> bool:
        ds = self.wb.ds
        if ds is None:
            return False
        sample = self._sample()
        if not sample or not ds.load_classes():
            return False
        # 有标注文件就算完成 —— 里面框数为 0 表示这张图已确认为「无场景」
        # (YOLO 的背景负样本), 同样算标好了。
        return all(ds.has_label(n) for n in sample)

    def status_text(self) -> str:
        ds = self.wb.ds
        if ds is None:
            return ""
        sample = self._sample()
        if not ds.load_classes():
            return L(_afd('+IAQ3n390huSiMvGRuIAWs4='))
        missing = [n for n in sample if not ds.has_label(n)]
        if missing:
            return L(_afd('+IAQ3n390huSiMvGROIN'))
        return ""






class _PageTrain(_xf85d):
    def __init__(self, wb):
        super().__init__(wb)
        self.runner: Optional[yolo_kit.KitJob] = None
        self._finished = False

        self._points_data: dict = {}
        self._bridge = _xa475()
        self._bridge.log.connect(self._on_log)
        self._bridge.event.connect(self._on_event)
        self._bridge.done.connect(self._on_done)

        self.stack = QStackedLayout()
        self.setLayout(self.stack)


        page_cfg = QWidget()
        self.stack.addWidget(page_cfg)
        v = QVBoxLayout(page_cfg)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        self.gbox = QGroupBox("")
        form = QFormLayout(self.gbox)
        form.setContentsMargins(10, 8, 10, 8)
        self.form = form
        v.addWidget(self.gbox)
        self.lbl_desc = QLabel("")
        self.lbl_desc.setWordWrap(True)
        v.addWidget(self.lbl_desc)
        self.lbl_state = QLabel("")
        self.lbl_state.setWordWrap(True)
        v.addWidget(self.lbl_state)
        row = QHBoxLayout()
        row.addStretch(1)
        self.btn_copy = QPushButton(L(_afd('+IAQy2HM7hqHlPDpRPoJ')))
        self.btn_copy.clicked.connect(self._copy_model_path)
        self.btn_start = QPushButton("")
        self.btn_start.setMinimumHeight(34)
        self.btn_start.clicked.connect(self._start)
        row.addWidget(self.btn_copy)
        row.addWidget(self.btn_start)
        v.addLayout(row)
        v.addStretch(1)


        page_run = QWidget()
        self.stack.addWidget(page_run)
        r = QVBoxLayout(page_run)
        r.setContentsMargins(0, 0, 0, 0)
        r.setSpacing(8)
        self.lbl_stage = QLabel("")
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setFixedHeight(14)
        try:
            self.progress.setTextVisible(False)
        except Exception:
            pass
        self._apply_progress_style()



        self._busy_timer = QTimer(self)
        self._busy_timer.setInterval(40)
        self._busy_timer.timeout.connect(self._on_busy_tick)
        self._busy_pos = 0.0
        self._busy_dir = 1.0
        self._pct_text = ""
        self.logw = _x9c1f()
        self.btn_cancel = QPushButton(L(_afd('45gh4HDy4xaSgQ==')))
        self.btn_cancel.clicked.connect(self._cancel)
        r.addWidget(self.lbl_stage)
        r.addWidget(self.progress)
        r.addWidget(self.logw, 1)
        rr = QHBoxLayout()
        rr.addStretch(1)
        rr.addWidget(self.btn_cancel)
        r.addLayout(rr)



    def _apply_progress_style(self):
        
        # 与 apply_dialog_popup_theme 共用同一套判断: 只看软件主题。
        # (旧实现会在样式表不是深色时回落到系统调色板, Windows 深色 + 软件
        #  亮色时进度条轨道/边框会被刷成深色。)
        try:
            is_dark = bool(is_dark_theme())
        except Exception:
            is_dark = False
        if is_dark:
            track_bg = _afd('84st3juhuEDbzZ2sEKJBG4h06RD+964=')
            track_border = _afd('84st3juhuEDbzZ2sEKJBG4h06RD59K4=')
            chunk_a, chunk_b = _afd('ot8thyH1uw=='), _afd('otp/3ib17A==')
        else:
            track_bg = _afd('84st3juiuFnX35y1BbpTBZ1w8xk=')
            track_border = _afd('84st3juiuFnX35y1BbpTBZ119xk=')
            chunk_a, chunk_b = _afd('ot4piHD1uw=='), _afd('otku3iH16w==')
        try:
            self.progress.setStyleSheet(
                "QProgressBar {"
                f" background: {track_bg};"
                f" border: 1px solid {track_border};"
                " border-radius: 7px;"
                " }"
                "QProgressBar::chunk {"
                " background: qlineargradient(x1:0, y1:0, x2:1, y2:0,"
                f" stop:0 {chunk_a}, stop:1 {chunk_b});"
                " border-radius: 6px;"
                " }")
        except Exception:
            pass

    def _set_busy(self, on: bool):
        
        if on:
            try:
                self.progress.setRange(0, 1000)
                self.progress.setValue(0)
                self._busy_pos = 0.0
                self._busy_dir = 1.0
                if not self._busy_timer.isActive():
                    self._busy_timer.start()
            except Exception:
                pass
            return
        try:
            self._busy_timer.stop()
        except Exception:
            pass
        try:
            self.progress.setRange(0, 100)
        except Exception:
            pass

    def _on_busy_tick(self):
        
        span = 1000.0
        self._busy_pos += float(self._busy_dir) * 20.0
        if self._busy_pos >= span:
            self._busy_pos = span
            self._busy_dir = -1.0
        elif self._busy_pos <= 0.0:
            self._busy_pos = 0.0
            self._busy_dir = 1.0
        try:
            self.progress.setValue(int(self._busy_pos))
        except Exception:
            pass


    def _build_job(self) -> Optional[dict]:
        return None

    def _on_success(self, res: dict):
        pass

    def _copy_model_path(self):
        pass



    def _start(self):
        if self.runner is not None:
            return
        ds = self.wb.ds
        if ds is None:
            QMessageBox.warning(self.wb, L(_afd('7J8o4Gf6/Q==')), L(_afd('+IAQ0Xb26SqTjNv4VusV')))
            return
        if not self.wb.kit_ok():
            QMessageBox.warning(self.wb, L(_afd('7J8o4Gf6/Q==')), self._kit_need_msg())
            return
        job = self._build_job()
        if not job:
            return




        _pts_ok, _pts_data = self._consume_points()
        if not _pts_ok:
            return
        self._points_data = dict(_pts_data or {})

        py = self.wb.kit_state.get(_afd('8ZU713z9'), "")
        self.runner = yolo_kit.KitJob(py)
        runner = self.runner
        self._finished = False
        self.logw.clear()
        self._pct_text = ""



        self._set_busy(True)
        self.lbl_stage.setText(L(_afd('+IAQzGfy6hCohMHwUQ==')))
        self.btn_start.setEnabled(False)
        self.btn_cancel.setEnabled(True)
        self.stack.setCurrentIndex(1)
        bridge = self._bridge

        def _ev(obj: dict):
            bridge.event.emit(dict(obj))

        def _lg(text: str):
            bridge.log.emit(str(text))

        ok = runner.start(job, on_event=_ev, on_log=_lg)
        if not ok:
            self._finish(runner.result())
            return




        def _watch():
            try:
                runner.wait()
            except Exception:
                pass
            try:
                bridge.done.emit(dict(runner.result()))
            except Exception:
                pass

        threading.Thread(target=_watch, daemon=True,
                         name=_afd('4Ipixnz/4liDn87wS6MWSNQ1')).start()

    def _cancel(self):
        if self.runner is None:
            self.stack.setCurrentIndex(0)
            return
        ret = QMessageBox.question(self, L(_afd('7J8o4Gf6/Q==')), L(_afd('+IAQz2fM7hSZjsr1eu0OR9sot10=')))
        if ret != QMessageBox.Yes:
            return
        self.stop_running_job()


        try:
            self.btn_cancel.setEnabled(False)
            self.lbl_stage.setText(L(_afd('+IAQ3HL97hCbssv2TOAG')))
        except Exception:
            pass



    def has_running_job(self) -> bool:
        return self.runner is not None

    def stop_running_job(self) -> None:
        




        runner = self.runner
        if runner is None:
            return
        try:
            runner.cancel()
        except Exception:
            pass

    def _on_log(self, text: str):
        for line in str(text or "").split(_afd('iw==')):
            line = line.rstrip()
            if line:
                self.logw.appendPlainText(line)

    def _on_event(self, obj: dict):
        typ = str(obj.get(_afd('9ZU/2g==')) or "")
        if typ == _afd('7YMo'):



            txt = str(obj.get(_afd('9Yk3yw==')) or "").strip()
            if txt:
                self._on_log(txt)
        elif typ == _afd('8pgu2HY='):
            stage = str(obj.get(_afd('8pgu2HY=')) or "")
            self.lbl_stage.setText(
                {_afd('6IImyw=='): L(_afd('+IAQzGfy6hCohMHwUQ==')), _afd('9Z4u1n0='): L(_afd('+IAQzGfy6hComd34TOA=')),
                 _afd('5JQ/0GHn'): L(_afd('+IAQzGfy6hCoiNfpSvwV')),
                 _afd('8Z4q23rw+Q=='): L(_afd('+IAQzGfy6hCond38QecCXQ==')),
                 _afd('54Uh1mD7'): L(_afd('+IAQzGfy6hCoi8b3TP0J'))}.get(stage, stage))



            self._set_busy(stage in (_afd('6IImyw=='), _afd('54Uh1mD7'), _afd('5JQ/0GHn')))
            if stage not in (_afd('6IImyw=='), _afd('54Uh1mD7'), _afd('5JQ/0GHn')):
                self._pct_text = ""
        elif typ == _afd('8Z4g2GH2/gY='):
            done = int(obj.get(_afd('5YMh2g==')) or 0)
            total = max(1, int(obj.get(_afd('9YM73n8=')) or 1))




            pct = max(0, min(int(round(done * 100.0 / total)), 99))
            self._set_busy(False)
            self.progress.setValue(pct)
            self._pct_text = _afd('+pFq').format(pct)
            self.lbl_stage.setText(L(_afd('+IAQzGfy6hComd34TOA=')) + _afd('oS74nw==') + self._pct_text)
        elif typ == _afd('7Ik7zXrw'):
            m = obj.get(_afd('7Ik7zXrw/g==')) or {}
            m50 = m.get(_afd('7Ik7zXrw/lqarP+sFaYjAA=='))
            loss = m.get(_afd('9Z4u1n287xqPssP2Vv0='))
            parts = []
            if m50 is not None:
                parts.append(_afd('7K0fiiOu9k/Z3snk').format(float(m50)))
            if loss is not None:
                parts.append(_afd('44M34H/8/gbKlpW3Fugc').format(float(loss)))
            if parts:
                _txt = L(_afd('+IAQzGfy6hComd34TOA=')) + _afd('oS74nw==') + _afd('oQ==').join(parts)
                if self._pct_text:
                    _txt += _afd('oS74nw==') + self._pct_text
                self.lbl_stage.setText(_txt)
        elif typ == _afd('9okm2Hvn/g=='):


            if obj.get(_afd('8Zg=')) and not obj.get(_afd('7oIhxw==')):
                self._on_log(L(_afd('+IAQy2HM+hCeisftVtESSMskoQ==')).format(
                    path=str(obj.get(_afd('8Zg=')))))
            if obj.get(_afd('7oIhxw==')):
                self._on_log(L(_afd('+IAQy2HM4huZlfDqRPgETQ==')).format(
                    path=str(obj.get(_afd('7oIhxw==')))))

    def _on_done(self, res: dict):
        self._finish(res)

    def _finish(self, res: dict):
        if self._finished:
            return
        self._finished = True
        self.runner = None
        self.btn_start.setEnabled(True)
        self.btn_cancel.setEnabled(True)
        self.stack.setCurrentIndex(0)
        self._set_busy(False)
        if res.get(_afd('7oc=')):
            self.progress.setValue(100)
            self._on_success(dict(res))
        else:
            self.progress.setValue(0)
            err = str(res.get(_afd('5J490GE=')) or "")
            if err == _afd('4o0h3Hb/4RCT'):
                self.lbl_state.setText("")
            else:
                self.lbl_state.setText(self._fail_msg())
                if err:
                    self.logw.appendPlainText("")
                    self.logw.appendPlainText(err)

        self._report_points(bool(res.get(_afd('7oc='))))
        self.wb.refresh_steps()



    def _consume_points(self):
        
        return True, {}

    def _report_points(self, ok: bool):
        
        data = dict(getattr(self, _afd('3pwg1n3n/iqTjNv4'), None) or {})
        if not data:
            return
        self._points_data = {}
        try:
            from mainapp.zujian import point_consume as _pc
            _pc.show_result(self, _pc.FEATURE_YOLO, data, ok=ok)
        except Exception:
            pass

    def _kit_need_msg(self) -> str:
        return L(_afd('+IAQz2fM4xCSifDyTPo='))

    def _fail_msg(self) -> str:
        return L(_afd('+IAQz2fM6xSegcr9'))

    def refresh(self):
        if self.runner is not None:



            self.stack.setCurrentIndex(1)
            self.btn_start.setEnabled(False)
        else:
            self.stack.setCurrentIndex(0)
            self.btn_start.setEnabled(self.wb.kit_ok())
        self._refresh_state()

    def _refresh_state(self):
        pass



    def _add_spin(self, label: str, lo: int, hi: int, val: int) -> QSpinBox:
        sp = QSpinBox()
        sp.setRange(lo, hi)
        sp.setValue(val)
        self.form.addRow(label, sp)
        return sp

    def _add_imgsz(self, default: int = 640) -> QComboBox:
        cmb = _x00b3()


        for sz in (320, 480, 640, 800, 960, 1280):
            cmb.addItem(str(sz), sz)
        idx = cmb.findData(default)
        if idx >= 0:
            cmb.setCurrentIndex(idx)
        self.form.addRow(L(_afd('+IAQz2fM5BiQntU=')), cmb)
        return cmb






class PagePretrain(_PageTrain):
    def __init__(self, wb):
        super().__init__(wb)
        self.gbox.setTitle(L(_afd('+IAQz2fM6geYmN8=')))
        self.lbl_desc.setText(L(_afd('+IAQz2fM6RCEjg==')) + _afd('iw==') + L(_afd('+IAQz2fM+RyaiPDxTOAV')))
        self.cmb_base = _x00b3()
        self.form.addRow(L(_afd('+IAQz2fM7xSEiA==')), self.cmb_base)
        self.spin_epochs = self._add_spin(L(_afd('+IAQz2fM6AWYjsfq')), 20, 500, 150)
        self.cmb_imgsz = self._add_imgsz(960)
        self.btn_start.setText(L(_afd('+IAQz2fM/gGWn9s=')))

    def refresh(self):
        super().refresh()
        self.cmb_base.clear()
        weights = yolo_kit.list_base_weights(self.wb.kit_path())
        if weights:
            self.cmb_base.addItems(weights)
        else:
            self.cmb_base.addItems([_afd('+IMj0CKi41uHmQ==')])
        self._refresh_state()

    def _stage_model_path(self) -> str:
        

        ds = self.wb.ds
        if ds is None:
            return ""
        if os.path.isfile(ds.pretrain_onnx()):
            return ds.pretrain_onnx()
        if os.path.isfile(ds.pretrain_pt()):
            return ds.pretrain_pt()
        return ""

    def _refresh_state(self):
        ds = self.wb.ds
        if ds is not None and self._stage_model_path():
            m = yd.load_model_meta(self._stage_model_path())
            m50 = ""
            metrics = getattr(self, _afd('3oAuzGfM4BCDn8b6Vg=='), None) or {}
            if metrics.get(_afd('7Ik7zXrw/lqarP+sFaYjAA==')) is not None:
                m50 = _afd('+tZhjHXu').format(float(metrics[_afd('7Ik7zXrw/lqarP+sFaYjAA==')]))
            elif m:
                m50 = str(m.get(_afd('7K0fiiM='), ""))
            self.lbl_state.setText(L(_afd('+IAQz2fM6RqZiPD/SPo=')).format(m50=m50 or _afd('rA==')))
            self.btn_start.setText(L(_afd('+IAQz2fM/xCDn87wSw==')))
        else:
            self.lbl_state.setText("")
            self.btn_start.setText(L(_afd('+IAQz2fM/gGWn9s=')))

    def _build_job(self) -> Optional[dict]:
        ds = self.wb.ds
        yaml_path = ds.prepare_pretrain()
        if not yaml_path:
            QMessageBox.warning(self, L(_afd('7J8o4Gf6/Q==')), L(_afd('+IAQz2fM4xCSifDgROMN')))
            return None
        base = self.cmb_base.currentText().strip() or _afd('+IMj0CKi41uHmQ==')
        weights = os.path.join(yolo_kit.kit_weights_dir(self.wb.kit_path()),
                               base)
        if not os.path.isfile(weights):
            weights = base
        imgsz = int(self.cmb_imgsz.currentData() or 640)
        epochs = int(self.spin_epochs.value())
        return {
            _afd('4oEr'): _afd('9Z4u1n0='), _afd('5Y073g=='): yaml_path, _afd('9okm2Hvn/g=='): weights,
            _afd('5Jwg3Hvg'): epochs, _afd('6IEozGk='): imgsz, _afd('44073Hs='): -1,
            _afd('8Y071nb97hA='): epochs, _afd('5Yk51nD2'): _afd('4Jk70A=='),


            _afd('4o0s13Y='): True,
            _afd('8Z4g1Xbw+Q=='): ds.runs_dir, _afd('740i2g=='): _afd('8Z4qy2Hy5Bs='),
            _afd('7pk74GPn'): ds.pretrain_pt(), _afd('7pk74Hz94w0='): ds.pretrain_onnx(),
            _afd('4ooo4Hf6/w=='): ds.cfg_dir,
            _afd('54Mhy0zg/xY='): os.path.join(yolo_kit.kit_fonts_dir(self.wb.kit_path()),
                                     _afd('wJ4m3n+9+QGR')),
            _afd('9oM91Hbh/g=='): 0,
        }

    def _on_success(self, res: dict):
        ds = self.wb.ds
        metrics = res.get(_afd('7Ik7zXrw/g==')) or {}
        self._last_metrics = dict(metrics)
        imgsz = int(self.cmb_imgsz.currentData() or 640)



        meta = {
            _afd('740i2g=='): _afd('8Z4qy2Hy5Bs='), _afd('4oAuzGD2/g=='): ds.load_classes(),
            _afd('6II/ymfM/hyNiA=='): imgsz, _afd('5Y073mD2+Q=='): ds.name,
            _afd('7K0fiiM='): metrics.get(_afd('7Ik7zXrw/lqarP+sFaYjAA==')),
        }
        if os.path.isfile(ds.pretrain_onnx()):
            yd.write_stage_meta(ds.pretrain_onnx(), meta)
        elif os.path.isfile(ds.pretrain_pt()):
            try:
                from pathlib import Path as _P
                _P(ds.pretrain_pt()[:-3] + _afd('r4Y80H0=')).write_text(
                    json.dumps(meta, ensure_ascii=False, indent=2),
                    encoding=_afd('9Jgpkis='))
            except Exception:
                pass
        self._refresh_state()

    def is_complete(self) -> bool:
        return bool(self._stage_model_path())

    def status_text(self) -> str:
        ds = self.wb.ds
        if ds is None or not ds.load_sample():
            return L(_afd('+IAQz2fM4xCSifDgROMN'))
        return ""






class PageAutoAnnotate(_xf85d):
    def __init__(self, wb):
        super().__init__(wb)
        self._thread = None
        self._runner = None
        self._cancel = False
        self._bridge = _xa475()
        self._bridge.event.connect(self._on_event)
        self._bridge.done.connect(self._on_done)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)

        g = QGroupBox(L(_afd('+IAQ3nLM6geYmN8=')))
        gv = QVBoxLayout(g)
        gv.setContentsMargins(10, 8, 10, 8)
        desc = QLabel(L(_afd('+IAQ3nLM6RCEjg==')))
        desc.setWordWrap(True)
        gv.addWidget(desc)
        row = QHBoxLayout()
        row.addWidget(QLabel(L(_afd('+IAQ3nLM7hqZiw=='))))
        self.spin_conf = QSpinBox()
        self.spin_conf.setRange(5, 80)



        self.spin_conf.setValue(15)
        self.spin_conf.setSuffix(_afd('pA=='))
        row.addWidget(self.spin_conf)
        row.addWidget(QLabel(L(_afd('+IAQ3nLM5BqC'))))
        self.spin_iou = QSpinBox()
        self.spin_iou.setRange(20, 70)
        self.spin_iou.setValue(45)
        self.spin_iou.setSuffix(_afd('pA=='))
        row.addWidget(self.spin_iou)
        self.chk_over = QCheckBox(L(_afd('+IAQ3nLM4gOSn9jrTPoE')))
        row.addWidget(self.chk_over)

        self.chk_tta = QCheckBox(L(_afd('+IAQ3nLM+QGW')))
        self.chk_tta.setChecked(True)
        self.chk_tta.setToolTip(L(_afd('+IAQ3nLM+QGWstvwVQ==')))
        row.addWidget(self.chk_tta)
        row.addStretch(1)
        self.btn_start = QPushButton(L(_afd('+IAQ3nLM/gGWn9s=')))
        self.btn_start.setMinimumHeight(30)
        self.btn_start.clicked.connect(self._start)
        row.addWidget(self.btn_start)
        gv.addLayout(row)
        self.lbl_state = QLabel("")
        self.lbl_state.setWordWrap(True)
        gv.addWidget(self.lbl_state)
        root.addWidget(g)

        self.listw = QListWidget()
        self.listw.setViewMode(QListWidget.IconMode)
        self.listw.setIconSize(QPixmap(96, 72).size())
        self.listw.setResizeMode(QListWidget.Adjust)
        self.listw.itemDoubleClicked.connect(lambda _it: self._edit_selected())
        root.addWidget(self.listw, 1)

        row2 = QHBoxLayout()
        self.lbl_count = QLabel("")
        btn_edit = QPushButton(L(_afd('+IAQ3nLM6BGemQ==')))
        btn_edit.clicked.connect(self._edit_selected)
        btn_empty = QPushButton(L(_afd('+IAQ3nLM4BSFhvD8SP4VUA==')))
        btn_empty.clicked.connect(self._mark_empty)
        row2.addWidget(self.lbl_count, 1)
        row2.addWidget(btn_edit)
        row2.addWidget(btn_empty)
        root.addLayout(row2)

    def refresh(self):
        self.listw.clear()
        ds = self.wb.ds
        if ds is None:
            self.lbl_count.setText("")
            return
        done = 0
        total = 0
        for name in ds.list_images():
            total += 1
            labeled = ds.has_label(name)
            boxes = ds.read_labels(name) if labeled else []
            if labeled:
                done += 1
            mark = (_afd('Y3Dcn2jua9Rx').format(len(boxes)) if boxes
                    else (_afd('Y2TK') if labeled else _afd('Y2zp')))
            pm = _x309b(ds.image_path(name), 96, 72)
            if not pm.isNull():
                pm = pm.scaled(96, 72, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            it = QListWidgetItem(pm, _afd('+pFvxG4=').format(mark, name))
            it.setData(Qt.UserRole, name)
            self.listw.addItem(it)
        self.lbl_count.setText(L(_afd('+IAQ3nLM6RqZiPD/SPo=')).format(done=done, total=total))
        self.btn_start.setEnabled(self._thread is None and self._runner is None)
        self.wb.refresh_steps()



    def has_running_job(self) -> bool:
        return self._runner is not None or self._thread is not None

    def stop_running_job(self) -> None:
        

        self._cancel = True
        runner = self._runner
        if runner is None:
            return
        try:
            runner.cancel()
        except Exception:
            pass

    def _start(self):
        ds = self.wb.ds
        if ds is None:
            return
        if self._thread is not None or self._runner is not None:
            return
        if not os.path.isfile(ds.pretrain_onnx()) \
                and not os.path.isfile(ds.pretrain_pt()):
            QMessageBox.warning(self, L(_afd('7J8o4Gf6/Q==')), L(_afd('+IAQ3nLM4xCSifD0SuoERQ==')))
            return
        overwrite = self.chk_over.isChecked()
        if overwrite:
            ret = QMessageBox.question(self, L(_afd('7J8o4Gf6/Q==')),
                                       L(_afd('+IAQ3nLM4gOSn9jrTPoEdt4uq1als+o=')))
            if ret != QMessageBox.Yes:
                return
        self._cancel = False
        self.btn_start.setEnabled(False)
        conf = int(self.spin_conf.value()) / 100.0
        iou = int(self.spin_iou.value()) / 100.0
        bridge = self._bridge




        if self.wb.kit_ok():
            names = [n for n in ds.list_images()
                     if overwrite or not ds.has_label(n)]
            if not names:
                self._on_done({_afd('7oc='): True, _afd('6IEu2Hbg'): 0,
                               _afd('4IIh0Gfy+RCT'): 0, _afd('44M32mA='): 0})
                return
            model = ds.pretrain_pt() if os.path.isfile(ds.pretrain_pt()) \
                else ds.pretrain_onnx()
            try:
                meta_src = ds.pretrain_onnx() \
                    if os.path.isfile(ds.pretrain_onnx()) else model
                imgsz = int(yd.load_model_meta(meta_src)
                            .get(_afd('6II/ymfM/hyNiA==')) or 640)
            except Exception:
                imgsz = 640
            job = {
                _afd('4oEr'): _afd('8Z4q23rw+Q=='), _afd('7IMr2n8='): model,
                _afd('6IEu2Hbg0hGenw=='): ds.images_dir, _afd('7pk74Hf6/w=='): ds.labels_dir,
                _afd('740i2mA='): names, _afd('4oMh2Q=='): conf, _afd('6IM6'): iou, _afd('6IEozGk='): imgsz,


                _afd('4Jko0nb9+Q=='): bool(self.chk_tta.isChecked()),
                _afd('5Yk51nD2'): _afd('4Jk70A=='), _afd('4ooo4Hf6/w=='): ds.cfg_dir,
                _afd('54Mhy0zg/xY='): os.path.join(
                    yolo_kit.kit_fonts_dir(self.wb.kit_path()), _afd('wJ4m3n+9+QGR')),
            }
            self.lbl_state.setText(L(_afd('+IAQ3nLM/QeYit38Vv0=')).format(done=0,
                                                             total=len(names)))
            self._runner = yolo_kit.KitJob(
                str(self.wb.kit_state.get(_afd('8ZU713z9')) or ""))
            runner = self._runner
            ok = runner.start(
                job,
                on_event=lambda o: bridge.event.emit(dict(o)),
                on_log=lambda _s: None)
            if not ok:
                self._runner = None
                bridge.done.emit(runner.result())
                return



            def _watch():
                try:
                    runner.wait()
                except Exception:
                    pass
                try:
                    bridge.done.emit(dict(runner.result()))
                except Exception:
                    pass

            threading.Thread(target=_watch, daemon=True,
                             name=_afd('4Ipixnz/4liWjILuROcV')).start()
            return


        cancel_ref = self

        def _worker():
            try:
                net = yolo_runtime.get_net(ds.pretrain_onnx())
                if net is None:
                    bridge.done.emit({_afd('7oc='): False, _afd('5J490GE='): _afd('7IMr2n+z4RqWiY//ROcNTNk=')})
                    return
                classes = ds.load_classes()
                names = [n for n in ds.list_images()
                         if overwrite or not ds.has_label(n)]
                total = max(1, len(names))
                boxes_total = 0
                annotated = 0
                for i, name in enumerate(names):
                    if cancel_ref._cancel:
                        bridge.done.emit({_afd('7oc='): False, _afd('5J490GE='): _afd('4o0h3Hb/4RCT')})
                        return
                    dets = yolo_runtime.detect_image_file(
                        net, ds.image_path(name), conf_thres=conf, iou_thres=iou)
                    iw, ih = net.input_size, net.input_size

                    boxes = []
                    if dets:
                        from PySide6.QtGui import QImage as _QI
                        img = _QI(ds.image_path(name))
                        iw, ih = int(img.width()), int(img.height())
                        for d in dets:
                            boxes.append((d.cls_id,
                                          d.cx / iw, d.cy / ih,
                                          d.w / iw, d.h / ih))
                    ds.write_labels(name, boxes)
                    boxes_total += len(boxes)
                    if boxes:
                        annotated += 1
                    bridge.event.emit({_afd('9ZU/2g=='): _afd('8Z4g2GH2/gY='), _afd('5YMh2g=='): i + 1,
                                       _afd('9YM73n8='): total,
                                       _afd('54Uj2g=='): name, _afd('4oM60Wc='): len(boxes)})
                bridge.done.emit({_afd('7oc='): True, _afd('6IEu2Hbg'): total,
                                  _afd('4IIh0Gfy+RCT'): annotated, _afd('44M32mA='): boxes_total})
            except Exception:
                bridge.done.emit({_afd('7oc='): False,
                                  _afd('5J490GE='): traceback.format_exc(limit=6)})

        self._thread = threading.Thread(target=_worker, daemon=True,
                                        name=_afd('4Ipixnz/4liWmNv2'))
        self._thread.start()

    def _on_event(self, obj: dict):
        if obj.get(_afd('9ZU/2g==')) == _afd('8Z4g2GH2/gY='):
            done = int(obj.get(_afd('5YMh2g==')) or 0)
            total = max(1, int(obj.get(_afd('9YM73n8=')) or 1))
            self.lbl_state.setText(L(_afd('+IAQ3nLM/QeYit38Vv0=')).format(done=done,
                                                              total=total))

    def _on_done(self, res: dict):
        self._thread = None
        self._runner = None
        self.btn_start.setEnabled(True)
        if res.get(_afd('7oc=')):
            self.lbl_state.setText(L(_afd('+IAQ3nLM/xCEmMPteugMXQ==')).format(
                images=res.get(_afd('6IEu2Hbg'), 0), annotated=res.get(_afd('4IIh0Gfy+RCT'), 0),
                boxes=res.get(_afd('44M32mA='), 0)))
        else:
            if str(res.get(_afd('5J490GE='))) != _afd('4o0h3Hb/4RCT'):
                self.lbl_state.setText(str(res.get(_afd('5J490GE=')) or "")[:400])
        self.refresh()

    def _edit_selected(self):
        ds = self.wb.ds
        if ds is None:
            return
        it = self.listw.currentItem()
        names = ds.list_images()
        start = 0
        if it is not None:
            name = it.data(Qt.UserRole)
            if name in names:
                start = names.index(name)
        dlg = AnnotationEditorDialog(self.wb, ds, names, start_index=start)
        dlg.exec()
        self.refresh()

    def _mark_empty(self):
        ds = self.wb.ds
        if ds is None:
            return
        n = 0
        for it in self.listw.selectedItems():
            name = it.data(Qt.UserRole)
            if ds.write_labels(name, []):
                n += 1
        if n:
            self.refresh()

    def is_complete(self) -> bool:
        ds = self.wb.ds
        if ds is None:
            return False
        images = ds.list_images()
        return bool(images) and all(ds.has_label(n) for n in images)

    def status_text(self) -> str:
        ds = self.wb.ds
        if ds is None:
            return ""
        images = ds.list_images()
        missing = [n for n in images if not ds.has_label(n)]
        if missing:
            return L(_afd('+IAQ3nLM4xCSifD4SeI=')).format(n=len(missing))
        return ""






class PageTrain(_PageTrain):
    def __init__(self, wb):
        super().__init__(wb)
        self.gbox.setTitle(L(_afd('+IAQy2HM6geYmN8=')))
        self.lbl_desc.setText(L(_afd('+IAQy2HM6RCEjg==')) + _afd('iw==') + L(_afd('+IAQy2HM6AWYjsfqeuYIR8k=')))
        self.edit_name = QLineEdit()
        self.edit_name.setPlaceholderText(L(_afd('+IAQy2HM4xSaiPDpTQ==')))
        self.form.addRow(L(_afd('+IAQy2HM4BqTiMPGS+8MTA==')), self.edit_name)



        self.edit_dir = QLineEdit()
        self.edit_dir.setText(yd.models_root())
        self.edit_dir.setToolTip(L(_afd('+IAQy2HM/hSBiPD9TPw+XdQx')))
        btn_dir = QPushButton(L(_afd('45gh4HHh4gKEiA==')))
        btn_dir.clicked.connect(self._pick_dir)
        dir_row = QWidget()
        dr = QHBoxLayout(dir_row)
        dr.setContentsMargins(0, 0, 0, 0)
        dr.setSpacing(6)
        dr.addWidget(self.edit_dir, 1)
        dr.addWidget(btn_dir)
        self.form.addRow(L(_afd('+IAQy2HM/hSBiPD9TPw=')), dir_row)


        self.spin_epochs = self._add_spin(L(_afd('+IAQz2fM6AWYjsfq')), 20, 600, 250)
        self.cmb_imgsz = self._add_imgsz(960)
        self.spin_patience = QSpinBox()
        self.spin_patience.setRange(10, 100)
        self.spin_patience.setValue(50)
        self.form.addRow(L(_afd('+IAQy2HM/RSDhMr3Rus=')), self.spin_patience)
        self.spin_val = QSpinBox()
        self.spin_val.setRange(5, 40)
        self.spin_val.setValue(15)
        self.spin_val.setSuffix(_afd('pA=='))
        self.form.addRow(L(_afd('+IAQy2HM+xSbst34UecO')), self.spin_val)
        self.btn_start.setText(L(_afd('+IAQy2HM/gGWn9s=')))
        self._last_model = None
        self._last_dir = ""
        self._last_metrics = {}

    def refresh(self):
        super().refresh()
        ds = self.wb.ds
        if ds is not None and not self.edit_name.text().strip():
            self.edit_name.setText(ds.name)
        if not self.edit_dir.text().strip():
            self.edit_dir.setText(yd.models_root())
        self._refresh_state()

    def _refresh_state(self):
        ds = self.wb.ds
        if ds is None:
            return




        images = [n for n in ds.list_images() if ds.has_label(n)]
        if len(images) >= 2:
            ratio = int(self.spin_val.value()) / 100.0
            n_val = max(1, min(len(images) - 1,
                               int(round(len(images) * ratio))))
            self.lbl_state.setText(L(_afd('+IAQy2HM/gWbhNvGQ+MV')).format(
                train=len(images) - n_val, val=n_val))
        if getattr(self, _afd('3oAuzGfM4BqTiMM='), None):
            m50 = self._last_metrics.get(_afd('7Ik7zXrw/lqarP+sFaYjAA=='))
            txt = L(_afd('+IAQy2HM6RqZiPD/SPo=')).format(
                name=self._last_model,
                m50=_afd('+tZhjHXu').format(float(m50)) if m50 is not None else _afd('rA=='))
            if getattr(self, _afd('3oAuzGfM6RyF'), ""):
                txt += _afd('iw==') + L(_afd('+IAQy2HM/hSBiMvGQ+MV')).format(path=self._last_dir)
            self.lbl_state.setText(txt + _afd('iw==') + self.lbl_state.text())
            self.btn_start.setText(L(_afd('+IAQy2HM/xCDn87wSw==')))

    def _build_job(self) -> Optional[dict]:
        ds = self.wb.ds
        images = ds.list_images()
        if not all(ds.has_label(n) for n in images):
            QMessageBox.warning(self, L(_afd('7J8o4Gf6/Q==')), L(_afd('+IAQy2HM4xCSifD4SeI+RdwjoFyppQ==')))
            return None
        val_ratio = int(self.spin_val.value()) / 100.0
        info = ds.prepare_final(val_ratio)
        if not info:
            QMessageBox.warning(self, L(_afd('7J8o4Gf6/Q==')), L(_afd('+IAQy2HM4xCSifD4SeI+RdwjoFyppQ==')))
            return None
        base = _afd('+IMj0CKi41uHmQ==')
        weights = os.path.join(yolo_kit.kit_weights_dir(self.wb.kit_path()), base)
        if not os.path.isfile(weights):
            weights = base
        imgsz = int(self.cmb_imgsz.currentData() or 640)


        return {
            _afd('4oEr'): _afd('9Z4u1n0='), _afd('5Y073g=='): str(info[_afd('+I0i0w==')]), _afd('9okm2Hvn/g=='): weights,
            _afd('5Jwg3Hvg'): int(self.spin_epochs.value()), _afd('6IEozGk='): imgsz,
            _afd('44073Hs='): -1, _afd('8Y071nb97hA='): int(self.spin_patience.value()),
            _afd('5Yk51nD2'): _afd('4Jk70A=='),
            _afd('8Z4g1Xbw+Q=='): ds.runs_dir, _afd('740i2g=='): _afd('54Uh3n8='),
            _afd('7pk74GPn'): ds.final_pt(), _afd('7pk74Hz94w0='): ds.final_onnx(),
            _afd('4ooo4Hf6/w=='): ds.cfg_dir,
            _afd('54Mhy0zg/xY='): os.path.join(yolo_kit.kit_fonts_dir(self.wb.kit_path()),
                                     _afd('wJ4m3n+9+QGR')),
            _afd('9oM91Hbh/g=='): 0,
        }

    def _pick_dir(self):
        
        cur = self.edit_dir.text().strip() or yd.models_root()
        d = QFileDialog.getExistingDirectory(self, L(_afd('+IAQy2HM/hSBiPD9TPw=')), cur)
        if d:
            self.edit_dir.setText(os.path.normpath(d))

    def _on_success(self, res: dict):
        ds = self.wb.ds
        metrics = res.get(_afd('7Ik7zXrw/g==')) or {}
        self._last_metrics = dict(metrics)
        imgsz = int(self.cmb_imgsz.currentData() or 640)
        name = (self.edit_name.text().strip() or ds.name or _afd('+IMj0Ez+4hGSgQ=='))
        save_dir = self.edit_dir.text().strip() or yd.models_root()
        onnx_src = ds.final_onnx()
        if not os.path.isfile(onnx_src):


            self.lbl_state.setText(L(_afd('+IAQy2HM4xqogsH3XQ==')))
            self.btn_start.setText(L(_afd('+IAQy2HM/xCDn87wSw==')))
            return
        reg = yd.register_model(onnx_src, {
            _afd('740i2g=='): name, _afd('4oAuzGD2/g=='): ds.load_classes(),
            _afd('6II/ymfM/hyNiA=='): imgsz, _afd('5Y073mD2+Q=='): ds.name,
            _afd('7K0fiiM='): metrics.get(_afd('7Ik7zXrw/lqarP+sFaYjAA==')),
            _afd('7K0fiiPMtEA='): metrics.get(_afd('7Ik7zXrw/lqarP+sFaNYHJUD7A==')),
        }, name=name, dest_dir=save_dir)
        if not reg:
            self.lbl_state.setText(L(_afd('+IAQy2HM/hSBiPD/ROcN')))
            self.btn_start.setText(L(_afd('+IAQy2HM/xCDn87wSw==')))
            return
        self._last_model = str(reg.get(_afd('740i2g==')))
        self._last_dir = str(reg.get(_afd('5YU9')) or "")
        got_parent = os.path.dirname(os.path.normcase(self._last_dir))
        try:
            want_parent = os.path.normcase(os.path.normpath(os.path.abspath(
                os.path.expanduser(save_dir))))
        except Exception:
            want_parent = ""
        if want_parent and got_parent != want_parent:

            self._on_log(L(_afd('+IAQy2HM/hSBiPD9TPw+S9wl')).format(path=self._last_dir))
        self._on_log(L(_afd('+IAQy2HM/hSBiMvGQ+MV')).format(path=self._last_dir))
        self._refresh_state()

    def _copy_model_path(self):
        model = getattr(self, _afd('3oAuzGfM4BqTiMM='), None)
        if not model:
            return
        try:
            for m in yd.list_models():
                if str(m.get(_afd('740i2g=='))) == model:
                    QApplication.clipboard().setText(str(m.get(_afd('7oIhxw=='))))
                    QMessageBox.information(self, L(_afd('7J8o4Gf6/Q==')), L(_afd('+IAQy2HM7hqHhMr9')))
                    return
        except Exception:
            pass

    def _kit_need_msg(self) -> str:
        return L(_afd('+IAQy2HM4xCSifDyTPo='))

    def _fail_msg(self) -> str:
        return L(_afd('+IAQy2HM6xSegcr9'))

    def is_complete(self) -> bool:
        if getattr(self, _afd('3oAuzGfM4BqTiMM='), None):
            return True
        ds = self.wb.ds
        if ds is None:
            return False




        try:


            yd.autoregister_trained_models()
        except Exception:
            pass
        try:
            for m in yd.list_models(include_scanned=True):
                meta = m.get(_afd('7Ik73g==')) or {}
                if str(meta.get(_afd('5Y073mD2+Q==')) or "") == ds.name \
                        and os.path.isfile(str(m.get(_afd('7oIhxw==')) or "")):
                    return True
        except Exception:
            pass
        return False

    def status_text(self) -> str:
        ds = self.wb.ds
        if ds is None:
            return ""
        images = ds.list_images()
        if images and not all(ds.has_label(n) for n in images):
            return L(_afd('+IAQy2HM4xCSifD4SeI+RdwjoFyppQ=='))
        return ""






class YoloWorkbenchDialog(QDialog):
    

    def __init__(self, main_window, parent=None):
        super().__init__(parent or main_window)
        self.mw = main_window
        self.setWindowTitle(L(_afd('+IAQyHHM+RyDgco=')))
        self.setModal(False)
        self.setWindowFlag(Qt.WindowMinimizeButtonHint, True)
        self.setAttribute(Qt.WA_DeleteOnClose, True)
        self.resize(1180, 800)

        apply_dialog_popup_theme(self)
        self.ds: Optional[yd.YoloDataset] = None
        self.kit_state: dict = {}
        self._kit_checked = False

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)


        self._probe_bridge = _xa475()
        self._probe_bridge.kit_checked.connect(self._on_probe_done)


        top = QHBoxLayout()
        top.addWidget(QLabel(L(_afd('+IAQ23Ln7AaSmQ=='))))
        self.cmb_ds = _x00b3()
        self.cmb_ds.setMinimumWidth(220)
        self.cmb_ds.currentIndexChanged.connect(self._on_ds_changed)
        top.addWidget(self.cmb_ds)
        btn_new = QPushButton(L(_afd('+IAQ23Ln7AaSmfD3QPk=')))
        btn_new.clicked.connect(self._new_dataset)
        top.addWidget(btn_new)
        btn_del = QPushButton(L(_afd('+IAQ23Ln7AaSmfD9QOIEXdg=')))
        btn_del.clicked.connect(self._del_dataset)
        top.addWidget(btn_del)
        top.addStretch(1)
        self.btn_kit = QPushButton(L(_afd('+IAQ1Hrn0haRig==')))
        self.btn_kit.clicked.connect(self._open_kit_dialog)
        top.addWidget(self.btn_kit)
        root.addLayout(top)


        body = QHBoxLayout()
        self.steps = QListWidget()
        self.steps.setFixedWidth(150)
        self.steps.currentRowChanged.connect(self._on_step_changed)
        body.addWidget(self.steps)
        self.stack = QStackedLayout()
        body.addLayout(self.stack, 1)
        root.addLayout(body, 1)





        self.pages = [
            PageCapture(self),
            PageAnnotate(self),
            PagePretrain(self),
            PageAutoAnnotate(self),
            PageTrain(self),
        ]
        step_titles = [L(_afd('+IAQzGf2/SqUjN/tUPwE')), L(_afd('+IAQzGf2/SqWg8H2Ue8VTA==')),
                       L(_afd('+IAQzGf2/SqHn8rtV+8IRw==')), L(_afd('+IAQzGf2/SqWmNv2')),
                       L(_afd('+IAQzGf2/SqDn87wSw=='))]
        for p, title in zip(self.pages, step_titles):
            self.stack.addWidget(p)
            self.steps.addItem(title)
            self.steps.item(self.steps.count() - 1).setData(Qt.UserRole, title)


        bottom = QHBoxLayout()
        self.lbl_hint = QLabel("")
        self.lbl_hint.setWordWrap(True)
        bottom.addWidget(self.lbl_hint, 1)
        self.btn_prev = QPushButton(L(_afd('+IAQ3Wf90gWFiNk=')))
        self.btn_prev.clicked.connect(self._go_prev)
        self.btn_next = QPushButton(L(_afd('+IAQ3Wf90huSlds=')))
        self.btn_next.clicked.connect(self._go_next)
        bottom.addWidget(self.btn_prev)
        bottom.addWidget(self.btn_next)
        root.addLayout(bottom)

        self._reload_datasets()
        self._refresh_kit_ui()

        self.steps.setCurrentRow(0)

        # 子控件全部建好之后再刷一次主题: __init__ 开头那次刷的时候还没有任何
        # 子控件, findChildren 拿不到下拉框 —— 箭头颜色和调色板都会漏掉。
        self._theme_dark = None
        self._apply_theme_now()



    def _reload_datasets(self, select: str = ""):
        self.cmb_ds.blockSignals(True)
        self.cmb_ds.clear()
        names = yd.list_datasets()
        self.cmb_ds.addItems(names)
        self.cmb_ds.blockSignals(False)
        want = select or (names[0] if names else "")
        if want and want in names:
            idx = self.cmb_ds.findText(want)
            self.cmb_ds.setCurrentIndex(idx)
        self._on_ds_changed()

    def _on_ds_changed(self, *_a):
        name = self.cmb_ds.currentText().strip()
        if name:
            try:
                self.ds = yd.YoloDataset(name)
            except Exception:
                self.ds = None
        else:
            self.ds = None
        self.refresh_all()

    def _new_dataset(self):
        text, ok = QInputDialog.getText(self, L(_afd('+IAQ23Ln7AaSmfD3QPk=')),
                                        L(_afd('+IAQ23Ln7AaSmfD3ROMEds0p')))
        if not ok:
            return
        name = text.strip()
        if not name:
            return
        try:
            ds = yd.YoloDataset(name)
        except Exception:
            QMessageBox.warning(self, L(_afd('7J8o4Gf6/Q==')), L(_afd('+IAQ0Xb26SqTjNv4VusV')))
            return
        if not ds.load_classes():
            ds.save_classes([])
        self._reload_datasets(select=ds.name)

    def _del_dataset(self):
        if self.ds is None:
            return
        name = self.ds.name



        inside = []
        try:
            ddir = os.path.normpath(self.ds.dir)
            for m in yd.list_models(include_scanned=True):
                md = os.path.normpath(str(m.get(_afd('5YU9')) or ""))
                if md and (md == ddir or md.startswith(ddir + os.sep)):
                    nm = str(m.get(_afd('740i2g==')) or "").strip()
                    if nm:
                        inside.append(nm)
        except Exception:
            inside = []
        msg = L(_afd('+IAQ23Ln7AaSmfD6SuAHQM8smlSprQ==')).format(name=name)
        if inside:
            msg += _afd('iw==') + L(_afd('+IAQ23Ln7AaSmfD9QOI+RNIloFy/nvDu84I=')).format(
                names=_afd('rcw=').join(inside))
        ret = QMessageBox.question(self, L(_afd('7J8o4Gf6/Q==')), msg)
        if ret != QMessageBox.Yes:
            return
        self.ds.delete_self()
        self._reload_datasets()



    def kit_path(self) -> str:
        return yolo_kit.load_kit_path()

    def kit_ok(self) -> bool:
        return bool(self.kit_state.get(_afd('7oc=')))

    def _refresh_kit_ui(self):
        if self.kit_ok():
            self.btn_kit.setText(_afd('Y3vAnw==') + L(_afd('+IAQ1Hrn0gaDjNvsVtEOQg==')))
            self.btn_kit.setStyleSheet(_afd('4oMj0GGprVbG286qEe9a'))
        else:
            self.btn_kit.setText(_afd('Y3vEnw==') + L(_afd('+IAQ1Hrn0gaDjNvsVtEPRg==')))
            self.btn_kit.setStyleSheet(_afd('4oMj0GGprVaTjp2vF7ha'))

    def _open_kit_dialog(self):
        dlg = YoloKitDialog(self)
        dlg.kitReady.connect(self._on_kit_ready)
        dlg.kitUnavailable.connect(self._on_kit_ready)
        dlg.exec()
        dlg.deleteLater()

    def _on_kit_ready(self, res: dict):
        self.kit_state = dict(res)
        self._kit_checked = True
        self._refresh_kit_ui()
        for p in self.pages:
            if isinstance(p, _PageTrain):
                p.btn_start.setEnabled(self.kit_ok())
                p.refresh()

    def probe_kit_async(self):
        if getattr(self, _afd('3pw90HH64xI='), False):
            return
        self._probing = True
        path = self.kit_path()
        self._probing_path = path
        bridge = self._probe_bridge

        def _worker():
            res = yolo_kit.check_kit(path)
            try:
                bridge.kit_checked.emit(dict(res))
            except Exception:
                pass

        threading.Thread(target=_worker, daemon=True, name=_afd('4Ipixnz/4liHn8D7QA==')).start()

    def _on_probe_done(self, res: dict):
        self._probing = False
        if self._probing_path != self.kit_path():
            return
        self.kit_state = dict(res)
        self._kit_checked = True
        self._refresh_kit_ui()
        for p in self.pages:
            if isinstance(p, _PageTrain):
                p.btn_start.setEnabled(bool(res.get(_afd('7oc='))))



    def refresh_all(self):



        row = self.steps.currentRow()
        if row < 0:
            row = 0
        if 0 <= row < len(self.pages):
            try:
                self.pages[row].refresh()
            except Exception:
                pass
        self.refresh_steps()

    def refresh_steps(self):
        row = self.steps.currentRow()
        reachable = self._reachable_count()
        from PySide6.QtGui import QBrush
        for i in range(self.steps.count()):
            it = self.steps.item(i)
            title = it.data(Qt.UserRole) or it.text()
            done = self.pages[i].is_complete()
            can = i < reachable
            it.setText((_afd('Y3Dcnw==') if (done and can) else "") + title)
            it.setData(Qt.UserRole, title)
            it.setForeground(QBrush(QColor(_afd('ot153iCn7A==')) if (done and can)
                                    else (QColor(_afd('otUs3iDy6w==')) if not can
                                          else self.palette().text().color())))
        page = self.pages[row] if 0 <= row < len(self.pages) else None
        if page is not None:
            hint = page.status_text()
            self.lbl_hint.setText(hint or "")
            self.btn_next.setEnabled(page.is_complete())
            self.btn_next.setText(L(_afd('+IAQ3Wf90hGYg8o=')) if row == len(self.pages) - 1
                                  else L(_afd('+IAQ3Wf90huSlds=')))
        self.btn_prev.setEnabled(row > 0)

    def _reachable_count(self) -> int:
        
        reachable = 1
        for i in range(1, len(self.pages)):
            if all(self.pages[j].is_complete() for j in range(i)):
                reachable = i + 1
            else:
                break
        return reachable

    def _on_step_changed(self, row: int):
        if not (0 <= row < len(self.pages)):
            return
        if row >= self._reachable_count():

            prev = getattr(self, _afd('3oAuzGfM+xSbhMvGV+EW'), 0)
            self.steps.blockSignals(True)
            try:
                self.steps.setCurrentRow(prev)
            finally:
                self.steps.blockSignals(False)
            row = prev
            if not (0 <= row < len(self.pages)):
                return
        self._last_valid_row = row
        self.stack.setCurrentIndex(row)
        try:
            self.pages[row].refresh()
        except Exception:
            pass
        self.refresh_steps()

    def _go_prev(self):
        row = max(0, self.steps.currentRow() - 1)
        self.steps.setCurrentRow(row)

    def _go_next(self):
        row = self.steps.currentRow()
        if row >= len(self.pages) - 1:
            self.accept()
            return
        if not self.pages[row].is_complete():
            return
        self.steps.setCurrentRow(row + 1)






    def _running_pages(self) -> list:
        out = []
        for page in (getattr(self, _afd('8Y0o2mA='), None) or []):
            try:
                if page.has_running_job():
                    out.append(page)
            except Exception:
                continue
        return out

    def _closing_guard(self) -> bool:
        



        pages = self._running_pages()
        if not pages:
            return True
        if not self._shutting_down():
            if QMessageBox.question(self, L(_afd('7J8o4Gf6/Q==')),
                                    L(_afd('+IAQ3H/8/hCojs73RusNdt4uq1als+o='))) != QMessageBox.Yes:
                return False
        for page in pages:
            try:
                page.stop_running_job()
            except Exception:
                pass
        return True

    @staticmethod
    def _shutting_down() -> bool:
        try:
            app = QApplication.instance()
            return bool(app is not None and app.closingDown())
        except Exception:
            return False

    def accept(self):
        if self._closing_guard():
            super().accept()

    def reject(self):
        if self._closing_guard():
            super().reject()

    def _apply_theme_now(self):
        """按当前软件主题把本窗口的样式表 + 调色板重刷一遍。"""
        try:
            apply_dialog_popup_theme(self)
            self._theme_dark = bool(is_dark_theme())
        except Exception:
            pass

    def showEvent(self, event):
        super().showEvent(event)
        # 每次显示都重刷一遍: 软件主题可能在窗口关着的时候被切过, 控件调色板也可能
        # 被系统深色模式污染过 —— 重刷一次最省心 (本窗口是低频打开的弹窗)。
        self._apply_theme_now()
        if not self._kit_checked:
            QTimer.singleShot(300, self.probe_kit_async)
