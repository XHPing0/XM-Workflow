














from __future__ import annotations
import base64 as _afb
_afk = b"\xf2\xf8'\xbfRU%\xe7\x9a\xd2\xc0\xf8J\xed\xe9\x86\x962\xb9yv\xcf`\xf1"
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import ctypes
import datetime
import os
import threading
import traceback
from typing import Optional

import html as _html

from PySide6.QtCore import QElapsedTimer, QObject, Qt, Signal, QTimer
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QGridLayout, QGroupBox, QHBoxLayout, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPlainTextEdit,
    QProgressBar, QPushButton, QSpinBox, QVBoxLayout, QFileDialog,
    QStackedLayout, QWidget,
)

from mainapp.zujian.lang_table import t as L, LANG_CODES, LANG_LABELS
from mainapp.zujian import package_builder


import re as _re
_x00f3 = _re.compile(_afd('rppI1A43'))


def _x97b4():
    try:
        user32 = ctypes.windll.user32
        return int(user32.GetSystemMetrics(0)), int(user32.GetSystemMetrics(1))
    except Exception:
        return 0, 0


def dpi_scale_percent():
    """当前系统的 DPI 缩放百分比 (100 = 96 DPI)。取不到返回 0。

    脚本里记的是**物理像素**坐标, 而系统缩放会让同一块屏幕上的窗口大小 /
    控件位置整体变一档 —— 作者 100% 下做的脚本, 拿到 150% 的机器上跑,
    点到的位置就不是原来那个点了。所以打包时要把它记下来, 播放器再比一次。

    先问 Qt (它跟着 WM_DPICHANGED 走, 用户改完缩放立刻就是新值), Win32 只当兜底
    —— GetDpiForSystem 要重新登录才会更新。
    """
    try:
        from PySide6.QtGui import QGuiApplication
        _app = QGuiApplication.instance()
        _scr = _app.primaryScreen() if _app is not None else None
        if _scr is not None:
            _d = float(_scr.logicalDotsPerInch() or 0)
            if _d > 0:
                return int(round(_d * 100.0 / 96.0))
    except Exception:
        pass
    try:
        user32 = ctypes.windll.user32
    except Exception:
        return 0
    dpi = 0
    try:
        dpi = int(user32.GetDpiForSystem())
    except Exception:
        dpi = 0
    if dpi <= 0:
        try:
            hdc = user32.GetDC(0)
            try:
                dpi = int(ctypes.windll.gdi32.GetDeviceCaps(hdc, 88))
            finally:
                user32.ReleaseDC(0, hdc)
        except Exception:
            dpi = 0
    if dpi <= 0:
        return 0
    try:
        return int(round(dpi * 100.0 / 96.0))
    except Exception:
        return 0


class _x9bdf(QObject):
    
    log = Signal(str)
    progress = Signal(int)
    done = Signal(dict)
    env_checked = Signal(dict)
    gpu_accel_done = Signal(dict)


class PackageExeDialog(QDialog):
    def __init__(self, main_window, parent=None):
        super().__init__(parent or main_window)
        self.mw = main_window
        self.setWindowTitle(L(_afd('gpN4yzshSYI=')))
        self.setModal(True)
        self.setMinimumWidth(620)
        self._thread = None
        self._bridge = _x9bdf()
        self._bridge.log.connect(self._on_log)
        self._bridge.progress.connect(self._on_progress)
        self._bridge.done.connect(self._on_done)
        self._bridge.env_checked.connect(self._on_env_checked)
        self._bridge.gpu_accel_done.connect(self._on_gpu_accel_done)
        self._env_seq = 0
        self._cancel_requested = False
        self._worker_kind = ""
        self._open_dir_path = ""

        self._pack_points: dict = {}
        self._elapsed = QElapsedTimer()
        self._tick = QTimer(self)
        self._tick.setInterval(1000)
        self._tick.timeout.connect(self._on_tick)

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(10)
        self.stack = QStackedLayout()
        root.addLayout(self.stack, 1)


        page_cfg = QWidget()
        self.stack.addWidget(page_cfg)
        cfg_lay = QVBoxLayout(page_cfg)
        cfg_lay.setContentsMargins(0, 0, 0, 0)
        cfg_lay.setSpacing(10)


        g_basic = QGroupBox(L(_afd('gpN43TMmTITFtbKXP50=')))
        grid = QGridLayout(g_basic)
        grid.setContentsMargins(10, 8, 10, 8)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)
        self.cmb_script = QComboBox()
        self.edit_exe_name = QLineEdit()
        self.cmb_mode = QComboBox()
        self.cmb_mode.addItem(L(_afd('gpN40j0xQLj1vKWeI4GM')), _afd('nZZC2Ts5QA=='))
        self.cmb_mode.addItem(L(_afd('gpN40j0xQLjqvbKMK4+F4w==')), _afd('gpdVyzM3SYI='))

        self.cmb_mode.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.chk_multi = QCheckBox(L(_afd('gpN40ic5UY7FsaiT')))
        self.chk_multi.toggled.connect(self._on_multi_toggled)
        mode_row = QHBoxLayout()
        mode_row.setContentsMargins(0, 0, 0, 0)
        mode_row.setSpacing(12)
        mode_row.addWidget(self.cmb_mode)
        mode_row.addWidget(self.chk_multi)
        mode_row.addStretch(1)
        self.edit_outdir = QLineEdit()
        btn_outdir = QPushButton(L(_afd('gpN43SA6UpT/')))
        btn_outdir.clicked.connect(self._pick_outdir)
        out_row = QHBoxLayout()
        out_row.setContentsMargins(0, 0, 0, 0)
        out_row.setSpacing(6)
        out_row.addWidget(self.edit_outdir, 1)
        out_row.addWidget(btn_outdir)
        rows = (
            (_afd('gpN4zDEnTJfu'), self.cmb_script),
            (_afd('gpN42ioweon7v6U='), self.edit_exe_name),
            (_afd('gpN40j0xQA=='), None),
            (_afd('gpN40CchQY7o'), None),
        )
        for r, (key, w) in enumerate(rows):
            grid.addWidget(QLabel(L(key)), r, 0)
            if w is not None:
                grid.addWidget(w, r, 1)
            elif key == _afd('gpN40j0xQA=='):
                grid.addLayout(mode_row, r, 1)
            else:
                grid.addLayout(out_row, r, 1)
        cfg_lay.addWidget(g_basic)


        g_res = QGroupBox(L(_afd('gpN4zTcmeoDovbWI')))
        res_grid = QGridLayout(g_res)
        res_grid.setContentsMargins(10, 8, 10, 8)
        res_grid.setHorizontalSpacing(10)
        res_grid.setVerticalSpacing(8)
        cur_w, cur_h = _x97b4()
        self.spin_w = QSpinBox()
        self.spin_h = QSpinBox()
        for sp, val in ((self.spin_w, cur_w), (self.spin_h, cur_h)):
            sp.setRange(640, 16384)
            sp.setValue(max(640, val or 1920))
        res_grid.addWidget(QLabel(L(_afd('gpN4zTcmeobvpqiXOA=='))), 0, 0)
        wh_row = QHBoxLayout()
        wh_row.setContentsMargins(0, 0, 0, 0)
        wh_row.setSpacing(6)
        wh_row.addWidget(self.spin_w)
        wh_row.addWidget(QLabel(_afd('MW8=')))
        wh_row.addWidget(self.spin_h)
        wh_row.addStretch(1)
        res_grid.addLayout(wh_row, 0, 1)


        self.spin_dpi = QSpinBox()
        self.spin_dpi.setRange(50, 500)
        self.spin_dpi.setSingleStep(25)
        self.spin_dpi.setSuffix(" %")
        self.spin_dpi.setToolTip(L("pk_res_dpi_tip"))
        cur_dpi = dpi_scale_percent()
        self.spin_dpi.setValue(cur_dpi if 50 <= cur_dpi <= 500 else 100)
        res_grid.addWidget(QLabel(L("pk_res_dpi")), 1, 0)
        dpi_row = QHBoxLayout()
        dpi_row.setContentsMargins(0, 0, 0, 0)
        dpi_row.setSpacing(6)
        dpi_row.addWidget(self.spin_dpi)
        self.lbl_dpi_now = QLabel(
            L("pk_res_dpi_now_fmt").format(p=cur_dpi) if cur_dpi
            else L("pk_res_dpi_unknown"))
        self.lbl_dpi_now.setToolTip(L("pk_res_dpi_tip"))
        dpi_row.addWidget(self.lbl_dpi_now)
        dpi_row.addStretch(1)
        res_grid.addLayout(dpi_row, 1, 1)
        cfg_lay.addWidget(g_res)


        g_misc = QGroupBox(L(_afd('gpN40jsmRrj9oK+NOg==')))
        misc_grid = QGridLayout(g_misc)
        misc_grid.setContentsMargins(10, 8, 10, 8)
        self.cmb_lang = QComboBox()
        for code in LANG_CODES:
            self.cmb_lang.addItem(LANG_LABELS.get(code, code), code)
        misc_grid.addWidget(QLabel(_afd('nplJ2Cc0QoI=')), 0, 0)
        misc_grid.addWidget(self.cmb_lang, 0, 1)
        cfg_lay.addWidget(g_misc)


        g_env = QGroupBox(L(_afd('gpN42jwjeoDovbWI')))
        env_grid = QGridLayout(g_env)
        env_grid.setContentsMargins(10, 8, 10, 8)
        env_grid.setHorizontalSpacing(10)
        self.edit_env_path = QLineEdit()
        self.edit_env_path.setPlaceholderText(L(_afd('gpN42jwjepf7pqinOoU=')))
        self.edit_env_path.textChanged.connect(self._on_env_path_changed)

        self.edit_env_path.editingFinished.connect(self._save_env_path)
        btn_env_browse = QPushButton(L(_afd('gpN43SA6UpT/')))
        btn_env_browse.clicked.connect(self._pick_env_path)
        env_path_row = QHBoxLayout()
        env_path_row.setContentsMargins(0, 0, 0, 0)
        env_path_row.setSpacing(6)
        env_path_row.addWidget(self.edit_env_path, 1)
        env_path_row.addWidget(btn_env_browse)
        env_grid.addWidget(QLabel(L(_afd('gpN42jwjepf7pqg='))), 0, 0)
        env_grid.addLayout(env_path_row, 0, 1)
        self.lbl_env = QLabel(L(_afd('gpN42jwjeon/t6SnOoyd7g==')))
        self.lbl_env.setWordWrap(True)
        self.btn_download_kit = QPushButton(L(_afd('gpN41Dsheo70obSZJoE=')))
        self.btn_download_kit.clicked.connect(self._download_kit)
        btn_recheck = QPushButton(L(_afd('gpN42jwjepX/saidKYY=')))
        btn_recheck.clicked.connect(self._check_env_async)



        self.btn_gpu_accel = QPushButton(L(_afd('gpN42jwjeoDqp5+aPoM=')))
        self.btn_gpu_accel.setToolTip(L(_afd('gpN42jwjeoDqp5+MI50=')))
        self.btn_gpu_accel.clicked.connect(self._install_gpu_accel_async)
        self.btn_gpu_accel.setVisible(False)
        env_grid.addWidget(self.lbl_env, 1, 0, 1, 2)
        env_row = QHBoxLayout()
        env_row.addStretch(1)
        env_row.addWidget(self.btn_gpu_accel)
        env_row.addWidget(btn_recheck)
        env_row.addWidget(self.btn_download_kit)
        env_grid.addLayout(env_row, 2, 0, 1, 2)
        cfg_lay.addWidget(g_env)


        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        self.btn_close1 = QPushButton(L(_afd('kIxJ4DE0S4T/vg==')))
        self.btn_close1.clicked.connect(self.reject)
        self.btn_build = QPushButton(L(_afd('gpN43Sc8SYM=')))
        self.btn_build.setMinimumHeight(34)
        self.btn_build.clicked.connect(self._start_build)
        self.btn_kami = QPushButton(L(_afd('gpN41DM4TLj4pq4=')))
        self.btn_kami.setMinimumHeight(34)
        self.btn_kami.clicked.connect(self._deploy_kami)
        btn_row.addWidget(self.btn_close1)
        btn_row.addWidget(self.btn_build)
        btn_row.addWidget(self.btn_kami)
        cfg_lay.addLayout(btn_row)
        cfg_lay.addStretch(1)


        page_run = QWidget()
        self.stack.addWidget(page_run)
        r_lay = QVBoxLayout(page_run)
        r_lay.setContentsMargins(0, 0, 0, 0)
        r_lay.setSpacing(8)
        self.lbl_run_state = QLabel(L(_afd('gpN43Sc8SYPzvKc=')))
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)

        self.run_log = QPlainTextEdit()
        self.run_log.setObjectName(_afd('oI1J8z0y'))
        self.run_log.setReadOnly(True)
        self.run_log.setMaximumBlockCount(3000)
        self.run_log.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.run_log.setStyleSheet(
            _afd('o6hL3js7cYLipoWcI5nK1ONc9RYR7xvRkJlE1DUnSpL0tvrYad2Nt6cDjkJWrA+dnYodn3E2HIOrtvnDao+G9PJXy0NW/hCJ0otI0zsxBcSp4vPOeYnSpvRdyx0TvU2Dk5xOyiFvBdHqqvvYOoyN4v9c3kNW+RCJydhB0DwhCIH7v6mUM9fJodVd1woZowGC1dQHmBE6UJXzt7LYBIieoboS1BYYoBOBk5tChHImQIv/sbSRJYPE5PdR0h4EoBWfltVE0D46V9268fLOfovevq0SxA=='))

        self.progress.setStyleSheet(
            _afd('o6hV0DUnQJTpkKGKcNeK7uNc0lkN7wKQkZNAzT0gS4Og8uOeLI/ds6YJmRsZvQSUgNVV3jY8UJSg8vOIMtbJ+w=='))
        r_lay.addWidget(self.lbl_run_state)
        r_lay.addWidget(self.progress)
        r_lay.addWidget(self.run_log, 1)
        self.btn_cancel_run = QPushButton(L(_afd('kIxJ4DE0S4T/vg==')))
        self.btn_cancel_run.clicked.connect(self._cancel_run)
        self.btn_open_dir = QPushButton(L(_afd('gpN40CIwS7j+u7I=')))
        self.btn_open_dir.clicked.connect(self._open_dir)
        self.btn_open_dir.setVisible(False)
        r_row = QHBoxLayout()
        r_row.addStretch(1)
        r_row.addWidget(self.btn_open_dir)
        r_row.addWidget(self.btn_cancel_run)
        r_lay.addLayout(r_row)

        self._init_values()

    def showEvent(self, event):
        




        super().showEvent(event)
        if not getattr(self, _afd('rZ1JyQ02TYL5uaWcFYKH2eVa1g4='), False):
            self._env_checked_on_show = True
            QTimer.singleShot(300, self._check_env_async)



    def _init_values(self):
        names = []
        try:
            names = sorted(self.mw._disk_script_names())
        except Exception:
            names = []
        active = ""
        try:
            active = str(self.mw.active_script or "").strip()
        except Exception:
            pass
        if active and active not in names:
            names = [active] + names
        self.cmb_script.clear()
        self.cmb_script.addItems(names)
        if active:
            idx = self.cmb_script.findText(active)
            if idx >= 0:
                self.cmb_script.setCurrentIndex(idx)
        elif names:
            self.cmb_script.setCurrentIndex(0)
        self.cmb_script.currentTextChanged.connect(self._on_script_changed)
        self._on_script_changed(self.cmb_script.currentText())

        try:
            from mainapp.zujian import app_settings
            lang = str(app_settings.load_settings().get(_afd('GleKV/rV'), _afd('iJB4/Bw=')) or _afd('iJB4/Bw='))
        except Exception:
            lang = _afd('iJB4/Bw=')
        idx = self.cmb_lang.findData(lang)
        self.cmb_lang.setCurrentIndex(idx if idx >= 0 else 0)


        default_out = ""
        try:
            from mainapp.zujian.app_settings import settings_folder
            default_out = os.path.join(
                settings_folder(), _afd('s77POPiwr09/XlYd/UgNOwrUDPg='), _afd('FUSxV/3Ew24JN0x9'))
        except Exception:
            default_out = ""
        if getattr(self.mw, "_xm_fusion", False):
            default_out = os.path.join(settings_folder(), "XM输出") if default_out else ""
        else:
            try:
                os.makedirs(default_out, exist_ok=True)
            except Exception:
                pass
        self.edit_outdir.setText(default_out)
        self._multi_names = []

        saved_env = ""
        try:
            from mainapp.zujian import app_settings
            saved_env = str(app_settings.load_settings().get(
                _afd('FUSxV/3Ewmk1N2J7olpGYyi2'), "") or "").strip()
        except Exception:
            saved_env = ""
        self.edit_env_path.setText(saved_env)



    def _on_script_changed(self, name: str):
        stem = package_builder.sanitize_stem(name)
        self.edit_exe_name.setText(stem or _afd('s7503CA8VZM='))

    def _load_snapshot(self, name: str) -> dict:
        
        from mainapp.ui import MainWindow
        path = self.mw._workflow_file_path(name)
        with open(path, _afd('gJo=')) as fp:
            return MainWindow.decode_workflow(fp.read())



    def _on_multi_toggled(self, on: bool):
        if on:
            names = self._pick_multi_scripts()
            if len(names) < 2:
                self.chk_multi.blockSignals(True)
                self.chk_multi.setChecked(False)
                self.chk_multi.blockSignals(False)
                if names:
                    QMessageBox.warning(self, L(_afd('n4tA4CY8VQ==')), L(_afd('gpN40ic5UY7FvKWdLt8=')))
                return
            self._multi_names = names
            self.chk_multi.setToolTip(L(_afd('gpN40ic5UY7Fsa+NJJm24PtG')).format(
                n=len(names), names=_afd('EXim').join(names)))
        else:
            self._multi_names = []
            self.chk_multi.setToolTip("")

    def _pick_multi_scripts(self) -> list:
        
        try:
            names = sorted(self.mw._disk_script_names())
        except Exception:
            names = []
        active = str(self.mw.active_script or "").strip()
        if active and active not in names:
            names = [active] + names
        dlg = QDialog(self)
        dlg.setWindowTitle(L(_afd('gpN40ic5UY7FpqmMJog=')))
        dlg.setModal(True)
        dlg.setMinimumWidth(380)
        dlg.setMinimumHeight(320)
        lay = QVBoxLayout(dlg)
        lw = QListWidget()
        for n in names:
            it = QListWidgetItem(n)
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked if n == active else Qt.Unchecked)
            lw.addItem(it)
        lay.addWidget(lw, 1)
        row = QHBoxLayout()
        row.addStretch(1)
        btn_ok = QPushButton(L(_afd('kIxJ4D0+')))
        btn_cancel = QPushButton(L(_afd('kIxJ4DE0S4T/vg==')))
        btn_ok.clicked.connect(dlg.accept)
        btn_cancel.clicked.connect(dlg.reject)
        row.addWidget(btn_ok)
        row.addWidget(btn_cancel)
        lay.addLayout(row)
        if dlg.exec() != QDialog.Accepted:
            return []
        return [lw.item(i).text() for i in range(lw.count())
                if lw.item(i).checkState() == Qt.Checked]



    def _env_path(self) -> str:
        try:
            return self.edit_env_path.text().strip()
        except Exception:
            return ""

    def _pick_env_path(self):
        d = QFileDialog.getExistingDirectory(
            self, L(_afd('gpN42jwjepfzsaunLoSb')), self._env_path() or "")
        if d:
            self.edit_env_path.setText(d)
            self._save_env_path()
            self._check_env_async()

    def _save_env_path(self):
        # 编译环境路径要**当场落盘**: 只等「开始打包」那一下的话, 用户手输完
        # 路径直接关窗 / 直接退出软件, 这次输入就白填了。
        try:
            from mainapp.zujian import app_settings
            app_settings.update_setting("编译环境路径", self._env_path())
        except Exception:
            pass

    def _on_env_path_changed(self, _text):
        self.btn_build.setEnabled(False)
        QTimer.singleShot(200, self._check_env_async)

    def _check_env_async(self):
        
        self.lbl_env.setText(L(_afd('gpN42jwjeoTyt6OTI4OO')))
        self.btn_build.setEnabled(False)
        env_root = self._env_path()
        if not env_root:
            self.lbl_env.setText(L(_afd('gpN42jwjeon/t6SnOoyd7g==')))
            self.btn_build.setEnabled(False)
            return

        need_ocr = True
        self._env_seq += 1
        seq = self._env_seq

        def _worker():
            try:
                from mainapp.zujian import build_kit
                res = build_kit.check_env(env_root, need_ocr=need_ocr)
            except Exception:
                res = {_afd('nZM='): False,
                       _afd('lp1T3js5'): L(_afd('gpN42jwjeoTyt6OTFYuI7/o='))}
            try:
                self._bridge.env_checked.emit(dict(res, _seq=seq))
            except Exception:
                pass

        threading.Thread(target=_worker, daemon=True,
                         name=_afd('k54K2jwjCITyt6OT')).start()

    def _on_env_checked(self, res: dict):
        if int(res.get(_afd('rYtCzg=='), 0) or 0) != self._env_seq:
            return
        if res.get(_afd('nZM=')):
            self.lbl_env.setText(str(res.get(_afd('lp1T3js5')) or L(_afd('gpN42jwjepX/s6SB'))))
            self.btn_build.setEnabled(True)
        else:
            self.lbl_env.setText(str(res.get(_afd('lp1T3js5')) or L(_afd('gpN42jwjeon1pp+KL4yN/w=='))))
            self.btn_build.setEnabled(False)

        try:
            note = str(res.get(_afd('nYpT4Dw6UYI=')) or "")
            gpu_ready = (_afd('tpVL+iowRpLuu6+WGp+G8P9W3As=') in note) or (_afd('sa1j/hctQITvpqmXJL2b6eBb3RwE') in note)
            self.btn_gpu_accel.setVisible(bool(res.get(_afd('nZM='))) and not gpu_ready)
            self.btn_gpu_accel.setEnabled(bool(res.get(_afd('nZM='))) and not gpu_ready)
        except Exception:
            pass

    def _install_gpu_accel_async(self):
        
        env_root = self._env_path()
        if not env_root:
            return
        try:
            from mainapp.zujian import build_kit
            py = build_kit.find_env_python(env_root)
        except Exception:
            py = None
        if not py:
            self.lbl_env.setText(L(_afd('gpN42jwjeon1jbCBPoWG6A==')))
            return
        try:
            self.btn_gpu_accel.setEnabled(False)
        except Exception:
            pass
        self.lbl_env.setText(L(_afd('gpN42jwjeoDqp5+RJJ6d5/pe0BcRkAachg==')).format(pkg=_afd('nZZJxyAgS5Pzv6XVLoSb4/VG1BU=')))

        def _log(msg):
            try:
                self._bridge.log.emit(str(msg))
            except Exception:
                pass

        def _worker():
            try:
                from mainapp.zujian import build_kit
                ok, note = build_kit.install_gpu_accel(py, on_log=_log)
            except Exception as exc:
                ok, note = False, repr(exc)[:200]
            try:
                self._bridge.gpu_accel_done.emit({_afd('nZM='): bool(ok), _afd('nJdT2g=='): str(note or "")})
            except Exception:
                pass

        threading.Thread(target=_worker, daemon=True,
                         name=_afd('k54K2CIgCIb5saWU')).start()

    def _on_gpu_accel_done(self, res: dict):
        try:
            if res.get(_afd('nZM=')):
                self.lbl_env.setText(L(_afd('gpN42jwjeoDqp5+XIbKP6+I=')).format(note=str(res.get(_afd('nJdT2g==')) or "")))
            else:
                self.lbl_env.setText(L(_afd('gpN42jwjeoDqp5+eK4SF2fBfzQ==')).format(err=str(res.get(_afd('nJdT2g==')) or "")))
        except Exception:
            pass

        QTimer.singleShot(200, self._check_env_async)

    def _download_kit(self):
        



        try:
            from mainapp.zujian import build_kit
            ok = build_kit.open_remote_link(_afd('kJFG0Ss8epLovg=='))
        except Exception:
            ok = False
        if not ok:
            QMessageBox.warning(self, L(_afd('n4tA4CY8VQ==')), L(_afd('gpN40zs7Trj8s6mU')))



    def _deploy_kami(self):
        try:
            from mainapp.zujian import build_kit
            ok = build_kit.open_remote_link(_afd('i5lJxTowS4DFp7KU'))
        except Exception:
            ok = False
        if not ok:
            QMessageBox.information(
                self, L(_afd('n4tA4CY8VQ==')), L(_afd('gpN41DM4TLj3oac=')))

    def _pick_outdir(self):
        d = QFileDialog.getExistingDirectory(self, L(_afd('gpN40CchQY7o')), self.edit_outdir.text() or "")
        if d:
            self.edit_outdir.setText(d)

    def _consume_pack_points(self):
        












        from mainapp.zujian import point_consume as _pc
        ok, data = _pc.consume(self, _pc.FEATURE_PACK)
        self._pack_points = dict(data or {}) if ok else {}
        return ok

    def _start_build(self):

        entries = []
        if self.chk_multi.isChecked():
            names = [str(n) for n in (self._multi_names or [])]
            if len(names) < 2:
                QMessageBox.warning(self, L(_afd('n4tA4CY8VQ==')), L(_afd('gpN40ic5UY7FvKWdLt8=')))
                return
        else:
            names = [self.cmb_script.currentText().strip()]
            if not names[0]:
                QMessageBox.warning(self, L(_afd('n4tA4CY8VQ==')), L(_afd('gpN40TcwQbjpsbKROpk=')))
                return
        for name in names:
            try:
                snapshot = self._load_snapshot(name)
            except Exception as exc:
                QMessageBox.warning(self, L(_afd('n4tA4CY8VQ==')),
                                    L(_afd('gpN40z00Qbj7tJ+eK4SF2fBfzQ==')).format(e=exc))
                return
            entries.append({_afd('nJlK2g=='): name, _afd('gZZGzyE9SpM='): snapshot,
                            _afd('gZtV1iIheoPzoA=='): self.mw._script_dir(name)})
        out_dir = self.edit_outdir.text().strip()
        if not out_dir:
            QMessageBox.warning(self, L(_afd('n4tA4CY8VQ==')), L(_afd('gpN40TcwQbj1p7ScI58=')))
            return
        stem = package_builder.sanitize_stem(
            self.edit_exe_name.text().strip() or names[0])








        self._save_env_path()

        if not self._consume_pack_points():
            return

        self._cancel_requested = False
        self._worker_kind = _afd('kI1O0zY=')
        self.run_log.clear()
        self.progress.setValue(0)
        self.lbl_run_state.setText(L(_afd('gpN43Sc8SYPzvKc=')))
        self.btn_cancel_run.setText(L(_afd('kIxJ4DE0S4T/vg==')))
        self.btn_open_dir.setVisible(False)
        self.btn_build.setEnabled(False)
        self.stack.setCurrentIndex(1)
        self._elapsed.restart()
        self._tick.start()

        bridge = self._bridge
        kwargs = dict(
            scripts=entries,
            out_dir=out_dir,
            mode=self.cmb_mode.currentData() or _afd('nZZC2Ts5QA=='),
            author_w=int(self.spin_w.value()),
            author_h=int(self.spin_h.value()),
            author_dpi=int(self.spin_dpi.value()),
            lang=str(self.cmb_lang.currentData() or _afd('iJB4/Bw=')),
            title=stem,
            env_root=self._env_path(),
            on_log=lambda s: bridge.log.emit(s),
            on_progress=lambda v: bridge.progress.emit(int(v)),
            should_cancel=lambda: self._cancel_requested,
        )

        def _worker():
            try:
                res = package_builder.build_package(**kwargs)
            except Exception:
                res = {_afd('nZM='): False, _afd('l4pV0CA='): traceback.format_exc(limit=8)}
            res = dict(res)
            res[_afd('rZNO0TY=')] = _afd('kI1O0zY=')
            bridge.done.emit(res)

        self._thread = threading.Thread(target=_worker, daemon=True)
        self._thread.start()



    def _on_log(self, text: str):

        stamp = datetime.datetime.now().strftime(_afd('17Admh9vALQ='))
        for raw in str(text or "").split(_afd('+A==')):
            line = raw.rstrip()
            if not line:
                continue
            low = line.lower()
            if _afd('l4pV0CA=') in low or _afd('lJlT3j4=') in low or _afd('hopG3Dc3RITx') in low:
                tag, color, body = _afd('t6p18AA='), _afd('0Z4fimNhHA=='), line
            elif _afd('hZlV0Ts7Qg==') in low:
                tag, color, body = _afd('pbl18Q=='), _afd('0ZwVhmtnFw=='), line
            elif _afd('gY1E3DcmVg==') in low or _afd('FHC3WtjK') in low or _afd('F1arWdrF') in low \
                    or _x00f3.search(low):
                tag, color, body = _afd('vbM='), _afd('0ctB3WtgFQ=='), line
            elif line.startswith(_afd('1tg=')) or line.startswith(_afd('qZ1JyQ8=')):
                tag, color, body = _afd('ME8='), _afd('0cBFhmZsQA=='), line
            else:
                tag, color, body = _afd('u7Zh8A=='), _afd('0c0f3mQzQw=='), line
            safe = _html.escape(body, quote=False)
            try:
                self.run_log.appendHtml(
                    _afd('zotX3jx1VpPjvqXFbY6G6vlAg1pOrVnFy50cmGwOXprH7u+LOoyHuLYOygkXoUCChoFL2m9yRoj2vbLCMZDSoahJxEVZvBCQnMYHgyElRIm6obSBJojUofVd1RYE9UOSy5wW22tuAtnhr/zXOZ2I6Kg=').format(
                        stamp, color, tag, safe))
            except Exception:
                self.run_log.appendPlainText(_afd('qYNa4nIuWA==').format(stamp, line))

    def _on_tick(self):
        if self._thread is not None and self._thread.is_alive():
            ms = int(self._elapsed.elapsed() / 1000)
            try:
                self.lbl_run_state.setText(L(_afd('gpN43Sc8SYPzvKc=')) + _afd('0jqQnw==') + L(
                    _afd('gpN42j40VZT/tp+eJ5k=')).format(m=ms // 60, s=ms % 60))
            except Exception:
                pass

    def _on_progress(self, v: int):
        self.progress.setValue(max(0, min(100, v)))

    def _cancel_run(self):
        self._tick.stop()
        if self._thread is not None and self._thread.is_alive():
            self._cancel_requested = True
            self.lbl_run_state.setText(L(_afd('gpN43DM7RoL2vqmWLQ==')))
        else:
            self.stack.setCurrentIndex(0)
            self._check_env_async()

    def _on_done(self, res: dict):

        self._tick.stop()
        self.btn_build.setEnabled(True)
        ok = bool(res.get(_afd('nZM=')))
        if ok:
            self.lbl_run_state.setText(L(_afd('gpN42z07QLj1uZ+eJ5k=')).format(exe=res.get(_afd('l4BC'), "")))
            self.progress.setValue(100)
            self._open_dir_path = str(res.get(_afd('nY1T4CA6SpM='), "") or "")
            self.btn_open_dir.setVisible(bool(self._open_dir_path))
            self.btn_cancel_run.setText(L(_afd('kIxJ4DE5SpT/')))
        else:
            err = str(res.get(_afd('l4pV0CA='), "") or L(_afd('gpN42iAneoXvu6ycFYuI7/pX3Q==')))
            self.lbl_run_state.setText(L(_afd('gpN42z07QLj8s6mU')))
            self.run_log.appendPlainText("")
            self.run_log.appendPlainText(err)
            self.btn_cancel_run.setText(L(_afd('kIxJ4DE5SpT/')))
            self._check_env_async()

        self._report_pack_points(ok)

    def _report_pack_points(self, ok: bool):
        
        data = dict(getattr(self, _afd('rYhG3DkKVYjzvLSL'), None) or {})
        if not data:
            return
        self._pack_points = {}
        try:
            from mainapp.zujian import point_consume as _pc
            _pc.show_result(self, _pc.FEATURE_PACK, data, ok=ok)
        except Exception:
            pass

    def _open_dir(self):
        if self._open_dir_path and os.path.isdir(self._open_dir_path):
            try:
                from PySide6.QtGui import QDesktopServices
                from PySide6.QtCore import QUrl
                QDesktopServices.openUrl(QUrl.fromLocalFile(self._open_dir_path))
            except Exception:
                pass

    def done(self, result):
        # 取消 / Esc / 关闭 都要把已经填好的编译环境路径留下 —— 用户很可能
        # 只是先把路径填好就退出, 下次打开直接点打包。
        try:
            self._save_env_path()
        except Exception:
            pass
        super().done(result)

    def closeEvent(self, event):
        if self._thread is not None and self._thread.is_alive():
            resp = QMessageBox.question(
                self, L(_afd('n4tA4CY8VQ==')), L(_afd('gpN43D07Q47ov5+dMoSd2fRH0BUSpg6W')),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if resp != QMessageBox.Yes:
                event.ignore()
                return
            self._cancel_requested = True
        try:
            self._save_env_path()
        except Exception:
            pass
        event.accept()
