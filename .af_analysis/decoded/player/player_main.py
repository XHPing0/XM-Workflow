





























from __future__ import annotations
import base64 as _afb
_afk = b'/\\Ck\x19)\x8b\xc5\x8e\xb1r\xac\xf4\xdea\xfb8\x82e\x86e\xa3~\xb0'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import copy
import ctypes
import html as _html
import json
import os
import sys
import threading
import traceback




if not getattr(sys, 'frozen', False):
    _here = os.path.dirname(os.path.abspath(__file__))
    _root = os.path.dirname(_here)
    if _root not in sys.path:
        sys.path.insert(0, _root)


def _x7f77() -> str:
    





    try:
        from mainapp.zujian.driver_setup import exe_anchor_dirs
        dirs = exe_anchor_dirs()
        if dirs:
            return dirs[0]
    except Exception:
        pass
    if getattr(sys, 'frozen', False):
        try:
            return os.path.dirname(os.path.abspath(sys.executable))
        except Exception:
            pass
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _xec0d():
    
    try:
        user32 = ctypes.windll.user32
        return int(user32.GetSystemMetrics(0)), int(user32.GetSystemMetrics(1))
    except Exception:
        return 0, 0


_SELFTEST = False


def _dpi_percent() -> int:
    """当前系统的 DPI 缩放百分比 (100 = 96 DPI)。取不到返回 0。

    脚本里存的坐标是**物理像素**。系统缩放一变, 同一块屏幕上窗口的大小与
    控件的位置整体变一档 —— 所以"能不能用"取决于分辨率和缩放**都对得上**,
    打包时把这个值写进 config, 这里再比一次。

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


def _x5fe7() -> bool:
    
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            'Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize')
        try:
            value, _typ = winreg.QueryValueEx(key, 'AppsUseLightTheme')
        finally:
            winreg.CloseKey(key)
        return int(value) == 1
    except Exception:
        return False


def _xf038(base: str, *rel) -> str:
    


    base = os.path.abspath(str(base or '.'))
    parts: list = []
    for piece in rel:
        piece = str(piece or "").strip().replace('\\', '/')
        parts.extend(seg for seg in piece.split('/') if seg not in ("", '.'))
    if not parts:
        return base
    cand = os.path.abspath(os.path.join(base, *parts))
    if cand == base or cand.startswith(base + os.sep):
        return cand
    return base


def _x83a2() -> str:
    

    from mainapp.zujian import driver_setup
    return driver_setup.locate_lib_root()


def _x3ceb():
    try:
        docs = os.path.join(os.path.expanduser('~'), 'Documents')
        return os.path.join(docs, 'AF自动化工作流')
    except Exception:
        return ""



try:
    import winsound as _winsound
    _HAS_WINSOUND = True
except Exception:
    _winsound = None
    _HAS_WINSOUND = False
















_x87cd = (

    'mainapp.script_engine.services.input_actions',
    'mainapp.script_engine.compiler',
    'mainapp.script_engine.coord_scale',
    'mainapp.script_engine.hotkeys',
    'mainapp.script_engine.executors.default',

    'mainapp.worker.shibiecesi.mouse_test',
    'mainapp.worker.shibiecesi.keyboard_test',
    'mainapp.worker.shibiecesi.interception_driver',
    'mainapp.worker.shibiecesi.driver_init',

    'mainapp.zujian.run_prechecks',
    'mainapp.zujian.window_binding',
    'mainapp.zujian.window_target_store',

    'mainapp.zujian.highres',
)

_xdf8c = (

    'mainapp.script_engine.services.recognition',
    'mainapp.script_engine.services.capture',

    'mainapp.worker.capture.wgc_capture',

    'mainapp.worker.shibiecesi.image_test',
    'mainapp.worker.shibiecesi.ocr_test',
    'mainapp.worker.shibiecesi.color_test',
    'mainapp.worker.shibiecesi.template_index',

    'mainapp.zujian.recording_playback',
    'mainapp.zujian.hardware_detect',
    'mainapp.zujian.ocr_recognition',
    'mainapp.zujian.driver_setup',
    'mainapp.zujian.net_download',
)


_xef26 = threading.Event()


def warmup_critical_ready() -> bool:
    
    return bool(_xef26.is_set())


def warmup_runtime_modules() -> None:
    





    try:
        import ctypes
        try:
            ctypes.windll.ole32.CoInitializeEx(None, 0x2)
        except Exception:
            pass
    except Exception:
        pass
    try:
        for _mod in _x87cd:
            try:
                __import__(_mod)
            except Exception:
                pass
    finally:
        try:
            _xef26.set()
        except Exception:
            pass
    for _mod in _xdf8c:
        try:
            __import__(_mod)
        except Exception:
            pass
    try:
        import ctypes
        try:
            ctypes.windll.ole32.CoUninitialize()
        except Exception:
            pass
    except Exception:
        pass












_xf351 = threading.Event()


def recognition_warmup_ready() -> bool:
    
    return bool(_xf351.is_set())


def _x5bbc(snapshot) -> set:
    
    types = set()
    for node in (snapshot or {}).get('nodes') or []:
        if not isinstance(node, dict):
            continue
        t = str(node.get('type', node.get('node_type', "")) or "")
        if t:
            types.add(t)
        params = node.get('params')
        if isinstance(params, dict):
            for m in (params.get('成员设置') or []):
                if isinstance(m, dict):
                    mt = str(m.get('type', m.get('node_type', "")) or "")
                    if mt:
                        types.add(mt)
    return types


def _x0b9d(snapshot) -> list:
    
    out: list = []
    seen = set()
    try:
        from mainapp.zujian.window_target_store import (
            PARAM_ENABLED, card_target_window,
        )
        from mainapp.zujian.window_binding import resolve_bound_hwnd
    except Exception:
        return out
    for node in (snapshot or {}).get('nodes') or []:
        if not isinstance(node, dict):
            continue
        params = node.get('params')
        if not isinstance(params, dict):
            continue
        cands = [params]
        for m in (params.get('成员设置') or []):
            if isinstance(m, dict):
                cands.append(m)
        for p in cands:
            try:
                if not bool(p.get(PARAM_ENABLED, False)):
                    continue
                info = card_target_window(p)
                if info is None:
                    continue
                hwnd = int(resolve_bound_hwnd(info) or 0)
            except Exception:
                hwnd = 0
            if hwnd > 0 and hwnd not in seen:
                seen.add(hwnd)
                out.append(hwnd)
    return out


def warmup_recognition_pipeline(snapshot, on_done=None) -> None:
    




    try:
        import ctypes
        try:
            ctypes.windll.ole32.CoInitializeEx(None, 0x2)
        except Exception:
            pass
    except Exception:
        pass
    try:

        try:
            from mainapp.worker.shibiecesi import image_test
        except Exception:
            pass
        try:
            from mainapp.worker.shibiecesi import ocr_test
        except Exception:
            pass






        try:
            from mainapp.zujian.hardware_detect import get_hardware_info
            get_hardware_info()
        except Exception:
            pass

        try:
            from mainapp.zujian import window_binding
            window_binding.prewarm_foreground_service()
        except Exception:
            pass
        try:
            types = _x5bbc(snapshot)
        except Exception:
            types = set()


        if types & {'图片', 'OCR', '颜色'}:
            try:
                import cv2
                import numpy


                try:
                    import numpy as _np
                    _bg = _np.zeros((64, 64, 3), _np.uint8)
                    _tpl = _np.zeros((8, 8, 3), _np.uint8)
                    cv2.matchTemplate(_bg, _tpl, cv2.TM_CCOEFF_NORMED)
                except Exception:
                    pass
            except Exception:
                pass

        if 'OCR' in types:
            try:
                from mainapp.zujian.ocr_recognition import preload_ocr_engine_global
                preload_ocr_engine_global()
            except Exception:
                pass

        try:
            from mainapp.worker.capture.wgc_capture import ensure_stream_ready
            for hwnd in _x0b9d(snapshot):
                try:
                    ensure_stream_ready(int(hwnd), timeout_s=1.5)
                except Exception:
                    pass
        except Exception:
            pass

        try:
            from mainapp.script_engine.services.capture import grab_region_image
            grab_region_image(0, 0, 8, 8)
        except Exception:
            pass
    finally:
        try:
            _xf351.set()
        except Exception:
            pass
        try:
            if callable(on_done):
                on_done()
        except Exception:
            pass
        try:
            import ctypes
            try:
                ctypes.windll.ole32.CoUninitialize()
            except Exception:
                pass
        except Exception:
            pass


_x1f0e = {
    'script_start': 'kaishi.mp3',
    'script_stop': 'jieshu.mp3',
}


def _x4f3b(kind: str) -> None:
    
    audio = _x1f0e.get(str(kind or ""))
    if audio:
        try:
            from mainapp.zujian.sound_effects import play_cue_file
            if play_cue_file(audio):
                return
        except Exception:
            pass

    if not _HAS_WINSOUND:
        return
    pattern = {
        'start': ((880, 90), (1175, 130)),
        'stop': ((740, 110), (494, 170)),
        'fail': ((196, 320),),
        'script_start': ((880, 90), (1175, 130)),
        'script_stop': ((740, 110), (494, 170)),
    }.get(kind)
    if not pattern:
        return

    def _run():
        try:
            for freq, dur in pattern:
                _winsound.Beep(int(freq), int(dur))
        except Exception:
            pass

    threading.Thread(target=_run, daemon=True).start()




def load_embedded_payload():
    



    try:
        import embedded_script
        name = str(getattr(embedded_script, 'SCRIPT_NAME', "") or "")
        snapshot = getattr(embedded_script, 'SNAPSHOT', None)
        config = getattr(embedded_script, 'CONFIG', None)
        if name and isinstance(snapshot, dict) and isinstance(config, dict):
            scripts = getattr(embedded_script, 'SCRIPTS', None)
            if not isinstance(scripts, dict) or not scripts:
                scripts = {name: snapshot}
            clean = {str(k): v for k, v in scripts.items() if isinstance(v, dict)}
            scripts = clean or {name: snapshot}
            return name, snapshot, dict(config), scripts
    except Exception:
        pass
    return None






_AF_MAGIC = b"AF01"
_AF_VERSION = 1
_AF_FLAG_ENCRYPTED = 0x0001


def _derive_key() -> bytes:
    import hashlib
    h = hashlib.sha256()
    h.update(b'\x41\x46\x5f\x41\x75\x74\x6f\x46\x6c\x6f\x77')
    h.update(b'\x57\x6f\x72\x6b\x66\x6c\x6f\x77\x5f\x32\x30\x32\x35')
    h.update(b'\x73\x61\x6c\x74\x5f\x61\x66\x5f\x76\x31')
    return h.digest()


def _xor_stream(data: bytes, key: bytes) -> bytes:
    key_len = len(key)
    return bytes(b ^ key[i % key_len] for i, b in enumerate(data))


def decode_af(raw: bytes) -> dict:
    import gzip
    if len(raw) < 8:
        raise ValueError('文件太短，不是有效的 .af 格式')
    if raw[:4] != _AF_MAGIC:
        raise ValueError('文件魔数不匹配，不是有效的 .af 格式')
    import struct
    version, flags = struct.unpack('<HH', raw[4:8])
    if version != _AF_VERSION:
        raise ValueError(f".af 版本 {version} 不受支持（当前版本 {_AF_VERSION}）")
    payload = raw[8:]
    if flags & _AF_FLAG_ENCRYPTED:
        payload = _xor_stream(payload, _derive_key())
    return json.loads(gzip.decompress(payload).decode('utf-8'))




_x944e = "\nQGroupBox {\n    border-radius: 8px;\n    margin-top: 20px;\n    font-weight: 600;\n}\nQGroupBox::title {\n    subcontrol-origin: margin;\n    subcontrol-position: top left;\n    left: 10px;\n    padding: 0 6px;\n}\nQPushButton#DrvInitBtn {\n    background: #e8590c;\n    border: 1px solid #c74a08;\n    color: #ffffff;\n    font-weight: 700;\n}\nQPushButton#DrvInitBtn:hover { background: #d9480f; }\nQPushButton#DrvInitBtn:pressed { background: #b93a0a; }\nQPushButton#DrvInitBtn:disabled { background: #8a4a30; color: #dccfc8; border-color: #7a4230; }\nQScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }\nQScrollBar::handle:vertical { background: #888888; border-radius: 4px; min-height: 30px; }\nQScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }\nQScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }\nQPlainTextEdit#RunLog {\n    background: #0d1117;\n    color: #c9d1d9;\n    border: 1px solid #30363d;\n    border-radius: 6px;\n    padding: 6px;\n    font-family: 'Consolas', 'Courier New', monospace;\n    selection-background-color: #264f78;\n}\n"

_xf77c = '\nQMainWindow, QDialog { background: #2a2a2a; }\nQGroupBox { background: #3a3a3a; border: 1px solid #6a6a6a; color: #dddddd; }\nQGroupBox::title { color: #ffb450; }\nQLabel { color: #dddddd; background: transparent; }\nQLabel#StatLabel { color: #9ca3af; }\nQLabel#StateLabel { color: #f3f4f6; }\nQComboBox, QLineEdit, QSpinBox {\n    background: #2f2f2f; color: #dddddd;\n    border: 1px solid #6a6a6a; border-radius: 4px; padding: 4px 8px;\n}\nQComboBox:focus, QLineEdit:focus { border-color: #ffb450; }\nQComboBox QAbstractItemView {\n    background: #3a3a3a; color: #dddddd;\n    border: 1px solid #6a6a6a; selection-background-color: #5a4d3d;\n}\nQPushButton {\n    background: #3a3a3a; color: #dddddd;\n    border: 1px solid #6a6a6a; border-radius: 4px; padding: 6px 10px;\n}\nQPushButton:hover { background: #5a4d3d; border-color: #ffb450; }\nQPushButton:pressed { background: #7a5c45; }\nQPushButton:disabled { background: #3a3a3a; color: #6a6a6a; border-color: #555555; }\nQPushButton#StartBtn { background: #10b981; border-color: #0e9f6e; color: #ffffff; font-weight: 600; }\nQPushButton#StartBtn:hover { background: #0ea371; }\nQPushButton#StartBtn:disabled { background: #2c5447; border-color: #3a6b5c; color: #9fb8ad; }\nQPushButton#StopBtn { background: #ef4444; border-color: #d03838; color: #ffffff; font-weight: 600; }\nQPushButton#StopBtn:hover { background: #e03636; }\nQCheckBox { color: #dddddd; spacing: 6px; }\nQCheckBox::indicator { width: 14px; height: 14px; border-radius: 3px; }\nQCheckBox::indicator:unchecked { border: 1px solid #6a6a6a; background: #2f2f2f; }\nQCheckBox::indicator:checked { border: 1px solid #10b981; background: #10b981; }\nQProgressBar { border: 1px solid #6a6a6a; border-radius: 4px; color: #dddddd; background: #2f2f2f; }\nQProgressBar::chunk { background: #ffb450; border-radius: 3px; }\n' + _x944e

_x9023 = '\nQMainWindow, QDialog { background: #f3f4f6; }\nQGroupBox { background: #ffffff; border: 1px solid #e5e7eb; color: #1f2937; }\nQGroupBox::title { color: #d97706; }\nQLabel { color: #1f2937; background: transparent; }\nQLabel#StatLabel { color: #6b7280; }\nQLabel#StateLabel { color: #111827; }\nQComboBox, QLineEdit, QSpinBox {\n    background: #ffffff; color: #1f2937;\n    border: 1px solid #d1d5db; border-radius: 4px; padding: 4px 8px;\n}\nQComboBox:focus, QLineEdit:focus { border-color: #60a5fa; }\nQComboBox QAbstractItemView {\n    background: #ffffff; color: #1f2937;\n    border: 1px solid #d1d5db; selection-background-color: #dbeafe;\n}\nQPushButton {\n    background: #ffffff; color: #1f2937;\n    border: 1px solid #d1d5db; border-radius: 4px; padding: 6px 10px;\n}\nQPushButton:hover { background: #dbeafe; border-color: #60a5fa; }\nQPushButton:pressed { background: #bfdbfe; }\nQPushButton:disabled { background: #f3f4f6; color: #9ca3af; border-color: #e5e7eb; }\nQPushButton#StartBtn { background: #10b981; border-color: #0e9f6e; color: #ffffff; font-weight: 600; }\nQPushButton#StartBtn:hover { background: #0ea371; }\nQPushButton#StartBtn:disabled { background: #a7d8c6; border-color: #bce0d2; color: #f3f4f6; }\nQPushButton#StopBtn { background: #ef4444; border-color: #d03838; color: #ffffff; font-weight: 600; }\nQPushButton#StopBtn:hover { background: #e03636; }\nQCheckBox { color: #1f2937; spacing: 6px; }\nQCheckBox::indicator { width: 14px; height: 14px; border-radius: 3px; }\nQCheckBox::indicator:unchecked { border: 1px solid #d1d5db; background: #ffffff; }\nQCheckBox::indicator:checked { border: 1px solid #10b981; background: #10b981; }\nQProgressBar { border: 1px solid #d1d5db; border-radius: 4px; color: #1f2937; background: #ffffff; }\nQProgressBar::chunk { background: #f59e0b; border-radius: 3px; }\n' + _x944e





def _x5366() -> dict:
    
    import tempfile
    from PySide6.QtCore import Qt, QSize
    from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
    out_dir = os.path.join(tempfile.gettempdir(), 'af_player_assets')
    result = {}
    try:
        os.makedirs(out_dir, exist_ok=True)
    except Exception:
        return result

    def _finish(name, pm):
        path = os.path.join(out_dir, name)
        if pm.save(path):
            result[name] = path.replace('\\', '/')


    pm = QPixmap(QSize(16, 16))
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    try:
        p.setRenderHint(QPainter.Antialiasing, True)
        pen = QPen(QColor(255, 255, 255, 255))
        pen.setWidth(3)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.drawLine(3, 9, 6, 12)
        p.drawLine(6, 12, 13, 4)
    finally:
        p.end()
    _finish('check.png', pm)


    pm = QPixmap(QSize(14, 14))
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    try:
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(130, 130, 130, 255))
        p.drawEllipse(2, 2, 10, 10)
        p.setPen(QPen(QColor(255, 255, 255, 255), 2))
        p.drawLine(4, 6, 7, 9)
        p.drawLine(7, 9, 10, 6)
    finally:
        p.end()
    _finish('arrow.png', pm)
    return result


def _xe3b7() -> str:
    
    assets = _x5366()
    qss = (
        'QComboBox::drop-down {subcontrol-origin: padding; subcontrol-position: top right;width: 26px; border: none; background: transparent; }QComboBox::down-arrow { width: 14px; height: 14px; }'
    )
    if 'arrow.png' in assets:
        qss += 'QComboBox::down-arrow { image: url("%s"); }' % assets['arrow.png']
    if 'check.png' in assets:
        qss += 'QCheckBox::indicator:checked { image: url("%s"); }' % assets['check.png']
    return qss




def _x5791(ok: bool, detail: str = "") -> None:
    
    import tempfile
    try:
        path = os.path.join(tempfile.gettempdir(), 'af_player_selftest.result')
        with open(path, 'w', encoding='utf-8') as fp:
            fp.write(('OK' if ok else 'FAIL') + ('\n' + detail if detail else ""))
    except Exception:
        pass


def _xe7e2(code: int) -> None:
    





    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
    os._exit(code)


class _xfba7:
    

    def __init__(self, owner):
        from PySide6.QtCore import QObject, Signal

        class _Bridge(QObject):
            fired = Signal(str)

        self._impl = _Bridge(owner)
        self.fired = self._impl.fired


class _x9d00:
    

    def __init__(self, owner):
        from PySide6.QtCore import QObject, Signal

        class _Bridge(QObject):
            finished_op = Signal(str, int, str)

        self._impl = _Bridge(owner)
        self.finished_op = self._impl.finished_op

    def start(self, op_name: str, fn) -> None:
        def _run():
            try:
                code, out = fn()
                code = int(code)
            except Exception:
                code, out = 1, traceback.format_exc(limit=4)
            self.finished_op.emit(op_name, code, str(out or ""))

        threading.Thread(target=_run, daemon=True, name='af-driver-op').start()


class _x8bf8:
    











    _COLORS = {
        'idle': (107, 114, 128),
        'armed': (245, 158, 11),
        'running': (16, 185, 129),
        'stopped': (59, 130, 246),
        'failed': (239, 68, 68),
    }

    def __init__(self, initial_pos=None, on_moved=None):
        from PySide6.QtCore import Qt, QTimer, QPoint
        from PySide6.QtGui import QGuiApplication
        from PySide6.QtWidgets import QWidget
        self._Qt = Qt
        w = QWidget()
        w.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
            | Qt.WindowTransparentForInput)
        w.setAttribute(Qt.WA_TranslucentBackground, True)
        w.setAttribute(Qt.WA_ShowWithoutActivating, True)
        w.resize(52, 52)
        w.paintEvent = self._paint
        self.widget = w
        self._phase = 0.0
        self._state = 'idle'
        self._dragging = False
        self._drag_off = None
        self._on_moved = on_moved
        self._timer = QTimer(w)
        self._timer.setInterval(60)
        self._timer.timeout.connect(self._tick)

        self._drag_timer = QTimer(w)
        self._drag_timer.setInterval(16)
        self._drag_timer.timeout.connect(self._drag_tick)
        try:
            if initial_pos is not None:
                w.move(QPoint(int(initial_pos[0]), int(initial_pos[1])))
            else:
                screen = QGuiApplication.primaryScreen()
                geo = screen.availableGeometry() if screen else None
                if geo is not None:
                    w.move(geo.right() - w.width() - 22, geo.bottom() - w.height() - 14)
        except Exception:
            pass

    def _tick(self) -> None:
        self._phase = (self._phase + 0.09) % 1.0
        self.widget.update()



    def _drag_tick(self) -> None:
        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            ctrl = bool(user32.GetAsyncKeyState(0x11) & 0x8000)
            lmb = bool(user32.GetAsyncKeyState(0x01) & 0x8000)
            pt = wintypes.POINT(0, 0)
            if not user32.GetCursorPos(ctypes.byref(pt)):
                return
        except Exception:
            return
        if not self._dragging:
            if ctrl and lmb and self.widget.frameGeometry().contains(int(pt.x), int(pt.y)):
                self._dragging = True
                self._drag_off = (int(pt.x) - self.widget.x(),
                                  int(pt.y) - self.widget.y())
        elif ctrl and lmb:
            self.widget.move(int(pt.x) - self._drag_off[0],
                             int(pt.y) - self._drag_off[1])
        else:
            self._dragging = False
            self._drag_off = None
            pos = self.widget.pos()
            if self._on_moved is not None:
                try:
                    self._on_moved(int(pos.x()), int(pos.y()))
                except Exception:
                    pass

    def _paint(self, ev) -> None:
        from PySide6.QtGui import QColor, QPainter, QPen
        import math
        p = QPainter(self.widget)
        try:
            p.setRenderHint(QPainter.Antialiasing, True)
            r, g, b = self._COLORS.get(self._state, self._COLORS['idle'])
            cx = self.widget.width() / 2.0
            cy = self.widget.height() / 2.0

            if self._state in ('running', 'armed'):
                alpha = 90 + int(110 * (0.5 + 0.5 * math.sin(self._phase * 2 * math.pi)))
            else:
                alpha = 170
            pen = QPen(QColor(r, g, b, alpha))
            pen.setWidth(3)
            p.setPen(pen)
            p.setBrush(self._Qt.BrushStyle.NoBrush)
            p.drawEllipse(int(cx - 19), int(cy - 19), 38, 38)

            p.setPen(self._Qt.PenStyle.NoPen)
            p.setBrush(QColor(r, g, b, 235))
            p.drawEllipse(int(cx - 9), int(cy - 9), 18, 18)

            if self._state == 'running':
                pen2 = QPen(QColor(255, 255, 255, 210))
                pen2.setWidth(3)
                pen2.setCapStyle(self._Qt.PenCapStyle.RoundCap)
                p.setPen(pen2)
                start_deg = int(self._phase * 360 * 16)
                p.drawArc(int(cx - 19), int(cy - 19), 38, 38, -start_deg, -70 * 16)
        finally:
            p.end()

    def set_state(self, state: str) -> None:
        self._state = str(state or 'idle')
        if not self._timer.isActive() and self._state in ('running', 'armed'):
            self._timer.start()
        elif self._timer.isActive() and self._state not in ('running', 'armed'):
            self._timer.stop()
        self.widget.update()

    def show(self) -> None:
        self.widget.show()
        if not self._drag_timer.isActive():
            self._drag_timer.start()

    def hide(self) -> None:
        self._timer.stop()
        self._drag_timer.stop()
        self.widget.hide()

    def close(self) -> None:
        self._timer.stop()
        self._drag_timer.stop()
        self.widget.close()


def run_player() -> int:

    global _SELFTEST
    selftest = ('--selftest' in sys.argv
                or str(os.environ.get('AF_PLAYER_SELFTEST', "") or "") == '1')
    _SELFTEST = bool(selftest)
    if selftest:
        _x5791(True, 'argv=' + repr(sys.argv))
    os.environ.setdefault('QT_ENABLE_HIGHDPI_SCALING', '1')
    os.environ.setdefault('QT_SCALE_FACTOR_ROUNDING_POLICY', 'PassThrough')

    from PySide6.QtWidgets import QApplication
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)
    try:
        from PySide6.QtGui import QIcon
        icon_path = os.path.join(_x7f77(), 'icons', '软件图标.ico')
        if os.path.isfile(icon_path):
            app.setWindowIcon(QIcon(icon_path))
    except Exception:
        pass

    win = PlayerWindow()
    try:
        app.setStyleSheet((_xf77c if win.is_dark else _x9023) + _xe3b7())
    except Exception:
        pass
    if win.fatal_error:
        if selftest:
            _x5791(False, 'payload missing: ' + repr(sys.argv))
            _xe7e2(1)
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.critical(None, 'AF Player', '工作流数据缺失：请把 exe 与同名「_数据」文件夹放在一起后再运行。')
        _xe7e2(1)

    if selftest:
        try:
            win._manager.shutdown_all(timeout=2.0)
        except Exception:
            pass
        try:
            from mainapp.zujian import driver_setup as _ds
            _lib = _ds.locate_lib_root()
        except Exception as _e:
            _lib = 'locate failed: {!r}'.format(_e)

        _ov = 'n/a'
        try:
            from PySide6.QtWidgets import QApplication as _QApp
            _o = _x8bf8(initial_pos=(80, 80))
            _o.show()
            _QApp.processEvents()
            _ov = 'visible' if _o.widget.isVisible() else 'hidden'
            _o.close()
        except Exception as _e:
            _ov = 'failed: {!r}'.format(_e)
        _x5791(True, 'window constructed; lib={}; scripts={}; overlay={}'.format(
            _lib, len(getattr(win, 'scripts', {}) or {}), _ov))
        try:
            print('PLAYER_SELFTEST_OK')
        except Exception:
            pass
        _xe7e2(0)
    win.show()
    _xe7e2(app.exec())


class PlayerWindow(object):
    

    def __init__(self):
        self.fatal_error = ""
        self.is_dark = not _x5fe7()
        from PySide6.QtWidgets import (
            QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
            QGroupBox, QLabel, QComboBox, QLineEdit, QPushButton,
            QPlainTextEdit, QMessageBox, QProgressDialog, QCheckBox,
        )
        self._QMessageBox = QMessageBox
        self._QProgressDialog = QProgressDialog


        payload = load_embedded_payload()
        if payload is None:
            payload = self._load_dev_payload(QMessageBox)
        if payload is None:
            self.fatal_error = 'no payload'
            return
        self.script_name, self.snapshot, self.config, self.scripts = payload
        self.base_config = copy.deepcopy(self.config)


        from mainapp.zujian.lang_table import get_text
        self._get_text = get_text
        self.lang = str(self.config.get('lang', 'zh_CN') or 'zh_CN')

        def T(key):
            return get_text(self.lang, key)
        self.T = T


        self.script_dir = self._resolve_script_dir()


        self.overrides = self._load_overrides()


        self._state = 'idle'
        self._master = False
        self._overlay = None
        self._monitor = None
        self._hk_handles = []
        self._float_pos = None
        pos = self.overrides.get('悬浮图标位置')
        if isinstance(pos, (list, tuple)) and len(pos) == 2:
            try:
                self._float_pos = [int(pos[0]), int(pos[1])]
            except Exception:
                self._float_pos = None
        self._driver_busy = False
        self._drv_init_busy = False


        self.window = QMainWindow()
        self.window.setWindowTitle(str(self.config.get('title', "") or T('pl_title')))

        try:
            from PySide6.QtGui import QGuiApplication
            _avail = QGuiApplication.primaryScreen().availableGeometry()
            self.window.resize(min(520, _avail.width() - 40),
                               min(860, _avail.height() - 40))
        except Exception:
            self.window.resize(520, 860)
        root = QWidget()
        root.setObjectName('PlayerRoot')
        self.window.setCentralWidget(root)
        lay = QVBoxLayout(root)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)


        state_row = QHBoxLayout()
        state_row.setSpacing(8)
        self.lbl_state_dot = QLabel('●')
        self.lbl_state = QLabel(T('pl_state_idle'))
        f = self.lbl_state.font()
        f.setPointSize(max(10, f.pointSize() + 1))
        f.setBold(True)
        self.lbl_state.setFont(f)
        self.lbl_state.setObjectName('StateLabel')
        state_row.addWidget(self.lbl_state_dot)
        state_row.addWidget(self.lbl_state)
        state_row.addStretch(1)
        lay.addLayout(state_row)


        self.cmb_script = None
        if len(self.scripts) > 1:
            script_row = QHBoxLayout()
            self.cmb_script = QComboBox()
            self.cmb_script.addItems(list(self.scripts.keys()))
            self.cmb_script.currentTextChanged.connect(self._on_script_selected)
            script_row.addWidget(QLabel(T('pl_script_label')))
            script_row.addWidget(self.cmb_script, 1)
            lay.addLayout(script_row)


        g_info = QGroupBox(T('pl_info_group'))
        info_grid = QGridLayout(g_info)
        info_grid.setContentsMargins(12, 8, 12, 10)
        info_grid.setHorizontalSpacing(14)
        info_grid.setVerticalSpacing(6)
        self.lbl_summary = QLabel(self._summary_line1())
        self.lbl_summary.setWordWrap(True)
        self.lbl_summary.setObjectName('StatLabel')
        self.lbl_stats = QLabel(self._summary_line2())
        self.lbl_stats.setWordWrap(True)
        self.lbl_stats.setObjectName('StatLabel')
        cur_w, cur_h = _xec0d()
        _author_res = f'{self.config.get("author_w", "?")}×{self.config.get("author_h", "?")}'
        _author_dpi = int(self.config.get("author_dpi", 0) or 0)
        if _author_dpi:
            self.lbl_res = QLabel(T("pl_env_info_fmt").format(
                author=_author_res, author_dpi=f"{_author_dpi}%",
                current=f"{cur_w}×{cur_h}", current_dpi=f"{_dpi_percent() or '?'}%"))
        else:
            self.lbl_res = QLabel(T('pl_res_info_fmt').format(
                author=_author_res, current=f"{cur_w}×{cur_h}"))
        self.lbl_res.setObjectName('StatLabel')
        self.lbl_env_warn = QLabel("")
        self.lbl_env_warn.setWordWrap(True)
        self.lbl_env_warn.setObjectName('StatLabel')
        self.lbl_env_warn.setStyleSheet("color: #dc2626;")
        self.lbl_env_warn.setVisible(False)
        info_grid.addWidget(self.lbl_summary, 0, 0, 1, 2)
        info_grid.addWidget(self.lbl_stats, 1, 0, 1, 2)
        info_grid.addWidget(self.lbl_res, 2, 0, 1, 2)
        info_grid.addWidget(self.lbl_env_warn, 3, 0, 1, 2)
        lay.addWidget(g_info)

        _env_warn = self._env_mismatch_text()
        if _env_warn:
            self.lbl_env_warn.setText(_env_warn)
            self.lbl_env_warn.setVisible(True)
            try:
                from PySide6.QtCore import QTimer as _QTimer
                _QTimer.singleShot(400, self._warn_env_mismatch)
            except Exception:
                pass


        g_start = QGroupBox(T('pl_start_group'))
        start_grid = QGridLayout(g_start)
        start_grid.setContentsMargins(12, 8, 12, 10)
        start_grid.setHorizontalSpacing(10)
        start_grid.setVerticalSpacing(8)

        self.cmb_control = QComboBox()
        self._fill_option_combo(self.cmb_control, 'iv_direct', 'iv_hotkey',
                                values=('直接启动', '热键控制'))
        self.cmb_mode = QComboBox()
        self._fill_option_combo(self.cmb_mode, 'iv_click', 'iv_hold',
                                values=('点击', '按住'))
        self.cmb_hotkey = QComboBox()


        self._fill_option_combo(self.cmb_hotkey, 'iv_lmb', 'iv_rmb', 'iv_mmb',
                                'iv_fwd', 'iv_back', 'iv_key', 'iv_key_combo',
                                values=('左键', '右键', '中键', '前侧键', '后侧键',
                                        '键盘单键', '键盘组合键'))
        self.edit_keys = QLineEdit()
        self.edit_keys.setPlaceholderText(T('pl_keys_ph'))
        rows = (
            ('pl_control', self.cmb_control),
            ('pl_mode', self.cmb_mode),
            ('pl_hotkey', self.cmb_hotkey),
            ('pl_keys', self.edit_keys),
        )
        for r, (key, w) in enumerate(rows):
            start_grid.addWidget(QLabel(T(key)), r, 0)
            start_grid.addWidget(w, r, 1)
        lay.addWidget(g_start)




        g_ctrl = QGroupBox(T('pl_hk_group'))
        ctrl_grid = QGridLayout(g_ctrl)
        ctrl_grid.setContentsMargins(12, 8, 12, 10)
        ctrl_grid.setHorizontalSpacing(8)
        ctrl_grid.setVerticalSpacing(8)
        self.edit_start_hk = QLineEdit()
        self.edit_start_hk.setPlaceholderText(T('pl_hk_ph'))
        self.edit_stop_hk = QLineEdit()
        self.edit_stop_hk.setPlaceholderText(T('pl_hk_ph'))
        self.btn_clr_start = QPushButton(T('pl_hk_clear'))
        self.btn_clr_stop = QPushButton(T('pl_hk_clear'))
        self.btn_clr_start.clicked.connect(lambda: self._clear_hotkey('start'))
        self.btn_clr_stop.clicked.connect(lambda: self._clear_hotkey('stop'))
        ctrl_grid.addWidget(QLabel(T('pl_start_hotkey')), 0, 0)
        ctrl_grid.addWidget(self.edit_start_hk, 0, 1)
        ctrl_grid.addWidget(self.btn_clr_start, 0, 2)
        ctrl_grid.addWidget(QLabel(T('pl_stop_hotkey')), 1, 0)
        ctrl_grid.addWidget(self.edit_stop_hk, 1, 1)
        ctrl_grid.addWidget(self.btn_clr_stop, 1, 2)
        self.edit_start_hk.editingFinished.connect(lambda: self._on_hotkey_edited('start'))
        self.edit_stop_hk.editingFinished.connect(lambda: self._on_hotkey_edited('stop'))
        self.chk_sound = QCheckBox(T('pl_sound'))
        self.chk_sound.setToolTip(T('pl_sound_tip'))
        self.chk_float = QCheckBox(T('pl_float'))
        self.chk_float.setToolTip(T('pl_float_tip'))
        opt_row = QHBoxLayout()
        opt_row.setSpacing(18)
        opt_row.addWidget(self.chk_sound)
        opt_row.addWidget(self.chk_float)
        opt_row.addStretch(1)
        ctrl_grid.addLayout(opt_row, 2, 0, 1, 3)
        lay.addWidget(g_ctrl)





        g_drv = QGroupBox(T('pl_drv_group'))
        drv_grid = QGridLayout(g_drv)
        drv_grid.setContentsMargins(12, 8, 12, 10)
        drv_grid.setHorizontalSpacing(8)
        drv_grid.setVerticalSpacing(8)
        self.btn_drv_install = QPushButton(T('pl_drv_install'))
        self.btn_drv_uninstall = QPushButton(T('pl_drv_uninstall'))
        self.btn_drv_install_ic = QPushButton(T('pl_drv_install_ic'))
        self.btn_drv_uninstall_ic = QPushButton(T('pl_drv_uninstall_ic'))
        self.btn_drv_init = QPushButton(T('pl_drv_init'))

        self.btn_drv_init.setObjectName('DrvInitBtn')
        self.btn_drv_install_logi = QPushButton(T('pl_drv_install_logi'))



        drv_grid.addWidget(self.btn_drv_install, 0, 0)
        drv_grid.addWidget(self.btn_drv_install_ic, 0, 1)
        drv_grid.addWidget(self.btn_drv_install_logi, 0, 2)
        drv_grid.addWidget(self.btn_drv_uninstall, 1, 0)
        drv_grid.addWidget(self.btn_drv_uninstall_ic, 1, 1)
        drv_grid.addWidget(self.btn_drv_init, 1, 2)

        self.lbl_drv_state = QLabel("")
        self.lbl_drv_state.setObjectName('StatLabel')
        drv_grid.addWidget(self.lbl_drv_state, 2, 0, 1, 3)
        self.btn_drv_install.clicked.connect(lambda: self._run_driver_op('dd_install'))
        self.btn_drv_uninstall.clicked.connect(lambda: self._run_driver_op('dd_uninstall'))
        self.btn_drv_install_ic.clicked.connect(lambda: self._run_driver_op('ic_install'))
        self.btn_drv_uninstall_ic.clicked.connect(lambda: self._run_driver_op('ic_uninstall'))
        self.btn_drv_init.clicked.connect(self._init_drivers)
        self.btn_drv_install_logi.clicked.connect(self._open_logi_driver_page)
        lay.addWidget(g_drv)


        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        self.btn_start = QPushButton(T('pl_start'))
        self.btn_stop = QPushButton(T('pl_stop'))
        self.btn_start.setObjectName('StartBtn')
        self.btn_stop.setObjectName('StopBtn')
        self.btn_start.setMinimumHeight(40)
        self.btn_stop.setMinimumHeight(40)
        btn_row.addWidget(self.btn_start, 1)
        btn_row.addWidget(self.btn_stop, 1)
        lay.addLayout(btn_row)


        lay.addWidget(QLabel(T('pl_log_group')), 0)
        self.log = QPlainTextEdit()
        self.log.setObjectName('RunLog')
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(2000)
        self.log.setLineWrapMode(QPlainTextEdit.NoWrap)
        lay.addWidget(self.log, 1)


        self._apply_defaults()


        self.btn_start.clicked.connect(self._on_start_button)
        self.btn_stop.clicked.connect(self._on_stop_button)
        self.cmb_control.currentIndexChanged.connect(self._on_control_changed)
        self._apply_master_ui()
        self.chk_sound.toggled.connect(self._on_sound_toggled)
        self.chk_float.toggled.connect(self._on_float_toggled)
        self.window.closeEvent = self._close_event


        self._hk_bridge = _xfba7(self.window)
        self._hk_bridge.fired.connect(self._on_player_hotkey)
        self._driver_bridge = _x9d00(self.window)
        self._driver_bridge.finished_op.connect(self._on_driver_op_done)


        from mainapp.script_engine import EngineManager, EngineEvent, SessionState
        from mainapp.script_engine.signals import EngineSignalBridge
        self.SessionState = SessionState
        self._manager = EngineManager(workers=8)
        self._engine_bridge = EngineSignalBridge(self.window)
        self._engine_bridge.attach(self._manager)
        self._engine_bridge.event_received.connect(self._on_engine_event)

        try:
            from mainapp.script_engine.services.audio import warm_up
            warm_up()
        except Exception:
            pass
        self._running_states = {
            SessionState.STARTING, SessionState.RUNNING,
            SessionState.STOPPING, SessionState.FINALIZING,
        }


        from PySide6.QtCore import QTimer
        QTimer.singleShot(200, self._apply_player_hotkeys)
        QTimer.singleShot(400, self._sync_overlay)
        QTimer.singleShot(800, self._init_drivers)


        QTimer.singleShot(500, self._start_warmup)


        QTimer.singleShot(900, self._start_recognition_warmup)



    def _start_warmup(self) -> None:
        
        if getattr(self, '_warmup_started', False):
            return
        self._warmup_started = True
        try:
            threading.Thread(
                target=warmup_runtime_modules,
                name='af-player-warmup',
                daemon=True,
            ).start()
        except Exception:

            try:
                _xef26.set()
            except Exception:
                pass

    def _start_recognition_warmup(self, snapshot=None) -> None:
        




        if getattr(self, '_rec_warmup_busy', False):
            return
        self._rec_warmup_busy = True
        snap = snapshot if snapshot is not None else (getattr(self, 'snapshot', None) or {})
        try:
            _xf351.clear()
        except Exception:
            pass

        def _done():
            try:
                self._rec_warmup_busy = False
            except Exception:
                pass

        try:
            threading.Thread(
                target=warmup_recognition_pipeline,
                args=(snap, _done),
                name='af-player-rec-warmup',
                daemon=True,
            ).start()
        except Exception:

            self._rec_warmup_busy = False
            try:
                _xf351.set()
            except Exception:
                pass



    def _load_dev_payload(self, QMessageBoxCls):
        
        if '--dev' not in sys.argv:
            return None
        try:
            idx = sys.argv.index('--dev')
            name = str(sys.argv[idx + 1]).strip()
        except Exception:
            return None
        base = _x3ceb()
        af = os.path.join(base, name, f"{name}.af")
        old = os.path.join(base, name, 'workflow.af')
        path = af if os.path.isfile(af) else (old if os.path.isfile(old) else af)
        try:
            with open(path, 'rb') as fp:
                snapshot = decode_af(fp.read())
        except Exception as exc:
            QMessageBoxCls.critical(None, 'AF Player', f"load .af failed:\n{exc}")
            return None
        cur_w, cur_h = _xec0d()
        return name, snapshot, {
            'author_w': cur_w, 'author_h': cur_h,
            "author_dpi": _dpi_percent(),
            'lang': 'zh_CN', 'title': name,
        }, {name: snapshot}






    _DATA_MARKERS = ('图片存储', '录制存储', 'YOLO模型')

    def _resolve_script_dir(self) -> str:
        



        base = _x7f77()
        data_folder = str(self.config.get('data_folder', "") or "").strip()
        candidates = []
        if data_folder:

            candidates.append(os.path.join(base, data_folder, self.script_name))

            candidates.append(os.path.join(base, data_folder))
        candidates.append(os.path.join(base, f"{self.script_name}_数据"))
        candidates.append(os.path.join(base, '数据', self.script_name))
        candidates.append(os.path.join(base, '数据'))
        candidates.append(base)

        def has_data_marker(d):
            for m in self._DATA_MARKERS:
                try:
                    if os.path.isdir(os.path.join(d, m)):
                        return True
                except Exception:
                    continue
            return False

        for c in candidates:
            try:
                if has_data_marker(c):
                    return os.path.abspath(c)
            except Exception:
                continue




        if data_folder:
            for c in (os.path.join(base, data_folder, self.script_name),
                      os.path.join(base, data_folder)):
                try:
                    if os.path.isdir(c):
                        return os.path.abspath(c)
                except Exception:
                    continue

        std = os.path.join(_x3ceb(), self.script_name)
        if os.path.isdir(std):
            return os.path.abspath(std)



        for c in candidates:
            try:
                if os.path.isdir(c):
                    return os.path.abspath(c)
            except Exception:
                continue
        return os.path.abspath(base)

    def _load_overrides(self) -> dict:
        try:
            p = os.path.join(_x7f77(), 'player_settings.json')
            if os.path.isfile(p):
                with open(p, 'r', encoding='utf-8') as fp:
                    obj = json.load(fp)
                if isinstance(obj, dict):
                    return obj
        except Exception:
            pass
        return {}

    def _save_overrides(self) -> None:
        try:
            p = os.path.join(_x7f77(), 'player_settings.json')
            with open(p, 'w', encoding='utf-8') as fp:
                json.dump(self._collect_overrides(), fp, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _collect_overrides(self) -> dict:
        data = {
            '启停控制': self._combo_value(self.cmb_control),
            '启停模式': self._combo_value(self.cmb_mode),
            '启停热键': self._combo_value(self.cmb_hotkey),
            '启停按键': self.edit_keys.text().strip(),
            '播放器启动热键': self.edit_start_hk.text().strip(),
            '播放器停止热键': self.edit_stop_hk.text().strip(),
            '声音提示': bool(self.chk_sound.isChecked()),
            '悬浮图标': bool(self.chk_float.isChecked()),
        }
        if self._float_pos is not None:
            data['悬浮图标位置'] = [int(self._float_pos[0]), int(self._float_pos[1])]
        return data

    def _on_control_changed(self, _index: int) -> None:
        




        try:
            if getattr(self, '_suppress_control_warn', False):
                return
            if self._combo_value(self.cmb_control) == '直接启动':
                if not self.edit_stop_hk.text().strip():
                    self._QMessageBox.warning(
                        self.window, self.T('msg_tip'),
                        self.T('pl_direct_need_stop_hk'))
        except Exception:
            pass




    _LEGACY_HOTKEY = {'前进键': '后侧键', '后退键': '前侧键'}

    def _apply_defaults(self) -> None:
        


        self._suppress_control_warn = True
        try:
            node = self._find_start_node(self.snapshot)
            params = node.get('params') if isinstance(node, dict) else {}
            if not isinstance(params, dict):
                params = {}
            merged = {
                '启停控制': str(params.get('启停控制', '热键控制') or '热键控制'),
                '启停模式': str(params.get('启停模式', '点击') or '点击'),
                '启停热键': str(params.get('启停热键', '键盘组合键') or '键盘组合键'),
                '启停按键': str(params.get('启停按键', "") or ""),
                '播放器启动热键': "",
                '播放器停止热键': "",
                '声音提示': False,
                '悬浮图标': False,
            }
            ov = self.overrides
            for k in ('启停控制', '启停模式', '启停热键',
                      '播放器启动热键', '播放器停止热键'):
                v = str(ov.get(k, "") or "").strip()
                if v:
                    merged[k] = v
            if str(ov.get('启停按键', "") or "").strip():
                merged['启停按键'] = str(ov['启停按键']).strip()
            for k in ('声音提示', '悬浮图标'):
                if k in ov:
                    merged[k] = bool(ov[k])
            merged['启停热键'] = self._LEGACY_HOTKEY.get(
                merged['启停热键'], merged['启停热键'])
            self._select_combo(self.cmb_control, merged['启停控制'])
            self._select_combo(self.cmb_mode, merged['启停模式'])
            self._select_combo(self.cmb_hotkey, merged['启停热键'])
            self.edit_keys.setText(merged['启停按键'])
            self.edit_start_hk.setText(merged['播放器启动热键'])
            self.edit_stop_hk.setText(merged['播放器停止热键'])
            self.chk_sound.setChecked(bool(merged['声音提示']))
            self.chk_float.setChecked(bool(merged['悬浮图标']))
        finally:
            self._suppress_control_warn = False



    def _fill_option_combo(self, combo, *lang_keys, values=()):
        from mainapp.zujian.lang_table import get_text
        for key, val in zip(lang_keys, values):
            combo.addItem(get_text(self.lang, key), val)

    def _combo_value(self, combo) -> str:
        idx = combo.currentIndex()
        return str(combo.itemData(idx) if idx >= 0 else "")

    def _select_combo(self, combo, value: str) -> None:
        idx = combo.findData(value)
        if idx < 0:
            idx = 0
        combo.setCurrentIndex(idx)



    def _iter_nodes(self):
        for n in self.snapshot.get('nodes') or []:
            if isinstance(n, dict):
                yield n

    def _summary_line1(self) -> str:
        try:
            nodes = list(self._iter_nodes())
            types = {}
            for n in nodes:
                t = str(n.get('type', n.get('node_type', "")) or '?')
                types[t] = types.get(t, 0) + 1
            parts = '  '.join(f"{k}×{v}" for k, v in sorted(types.items()))
            return self.T('pl_summary_fmt').format(count=len(nodes), detail=parts)
        except Exception:
            return ""

    def _summary_line2(self) -> str:
        T = self.T
        try:

            graph = {}
            edges = []
            for e in self.snapshot.get('edges') or []:
                if not isinstance(e, dict):
                    continue
                frm = e.get('from') if isinstance(e.get('from'), dict) else e.get('source')
                to = e.get('to') if isinstance(e.get('to'), dict) else e.get('target')
                u = str((frm or {}).get('node') or "")
                v = str((to or {}).get('node') or "")
                if u and v:
                    edges.append((u, v))
                    graph.setdefault(u, []).append(v)

            loops = 0
            for u, v in edges:
                if u == v:
                    loops += 1
                    continue
                seen = {v}
                stack = [v]
                found = False
                while stack and not found:
                    x = stack.pop()
                    for y in graph.get(x, ()):
                        if y == u:
                            found = True
                            break
                        if y not in seen:
                            seen.add(y)
                            stack.append(y)
                if found:
                    loops += 1
            types = {}
            members = 0
            rec_loops = 0
            for n in self._iter_nodes():
                t = str(n.get('type', n.get('node_type', "")) or '?')
                types[t] = types.get(t, 0) + 1
                params = n.get('params') if isinstance(n.get('params'), dict) else {}
                if t == '组合' and isinstance(params.get('成员'), list):
                    members += len(params['成员'])
                if t == '录制':
                    try:
                        rec_loops += int(params.get('循环次数', 1) or 1)
                    except Exception:
                        rec_loops += 1
            recogn = sum(types.get(k, 0) for k in ('图片', 'OCR', '颜色'))
            actions = sum(types.get(k, 0) for k in ('鼠标', '键盘', '录制'))
            stats = [T('pl_stat_edges').format(n=len(edges)),
                     T('pl_stat_loops').format(n=loops)]
            if members:
                stats.append(T('pl_stat_members').format(n=members))
            if recogn:
                stats.append(T('pl_stat_recogn').format(n=recogn))
            if actions:
                stats.append(T('pl_stat_actions').format(n=actions))
            if types.get('录制'):
                stats.append(T('pl_stat_rec_loops').format(n=rec_loops))
            return ' · '.join(stats)
        except Exception:
            return ""



    def _clear_hotkey(self, which: str) -> None:
        edit = self.edit_start_hk if which == 'start' else self.edit_stop_hk
        edit.clear()
        self._apply_player_hotkeys()
        self._save_overrides()

    def _on_hotkey_edited(self, which: str) -> None:
        
        from mainapp.script_engine.hotkeys import _VK_FROM_NAME
        edit = self.edit_start_hk if which == 'start' else self.edit_stop_hk
        other = self.edit_stop_hk if which == 'start' else self.edit_start_hk
        text = edit.text().strip()
        if text:
            keys = self._parse_hotkey_text(text)
            if not keys or any(k not in _VK_FROM_NAME for k in keys):
                edit.clear()
                self._QMessageBox.warning(self.window, self.T('msg_tip'),
                                          self.T('pl_hk_bad_key'))
                return
            if text == other.text().strip():
                self._QMessageBox.warning(self.window, self.T('msg_tip'),
                                          self.T('pl_hk_dup'))
                return
        self._apply_player_hotkeys()
        self._save_overrides()

    def _apply_player_hotkeys(self) -> None:
        
        try:
            from mainapp.script_engine.hotkeys import (
                GlobalInputMonitor, HotkeySpec)
            start = self._parse_hotkey_text(self.edit_start_hk.text())
            stop = self._parse_hotkey_text(self.edit_stop_hk.text())
            if self._monitor is not None:
                for h in self._hk_handles:
                    try:
                        self._monitor.unsubscribe(h)
                    except Exception:
                        pass
                self._hk_handles = []
            if not start and not stop:
                self._log(self.T('pl_log_hotkey_off'), 'dim')
                return
            if self._monitor is None:
                self._monitor = GlobalInputMonitor()
                self._monitor.start()
            for keys, kind in ((start, 'start'), (stop, 'stop')):
                if not keys:
                    continue

                def _cb(edge, spec, _kind=kind):


                    if edge != 'down':
                        return
                    self._hk_bridge.fired.emit(_kind)

                # 播放器的启停热键本来是给"看着游戏按"用的 —— 命中就吞掉,
                # 别让前台游戏也吃一遍 (软件设置里的「快捷键独占」总开关管着)。
                self._hk_handles.append(
                    self._monitor.subscribe(
                        HotkeySpec('keyboard', tuple(keys), ""), _cb, swallow=True))
            self._log(self.T('pl_log_hotkey_on_fmt').format(
                start=self.edit_start_hk.text().strip() or '—',
                stop=self.edit_stop_hk.text().strip() or '—'), 'info')
        except Exception as exc:
            self._log(f"hotkey: {exc}", 'warn')

    @staticmethod
    def _parse_hotkey_text(text: str):
        from mainapp.script_engine.hotkeys import _normalize_key
        keys = []
        for part in str(text or "").split('+'):
            part = str(part).strip()
            if part:
                keys.append(_normalize_key(part))
        return keys

    def _on_player_hotkey(self, kind: str) -> None:
        
        if kind == 'start':
            if not self._master:
                self.on_start()
        else:
            if self._master:
                self.on_stop()



    def _on_sound_toggled(self, on: bool) -> None:
        self._save_overrides()
        self._log(self.T('pl_log_sound_on' if on else 'pl_log_sound_off'), 'dim')

    def _on_float_toggled(self, on: bool) -> None:
        self._sync_overlay()
        self._save_overrides()
        self._log(self.T('pl_log_float_on' if on else 'pl_log_float_off'), 'dim')

    def _sync_overlay(self) -> None:
        want = bool(self.chk_float.isChecked())
        try:
            if want and self._overlay is None:
                pos = self._float_pos
                if pos is None:

                    try:
                        from PySide6.QtCore import QPoint
                        pt = self.chk_float.mapToGlobal(QPoint(
                            self.chk_float.width() + 16,
                            self.chk_float.height() // 2 - 26))
                        pos = (int(pt.x()), int(pt.y()))
                    except Exception:
                        pos = None
                self._overlay = _x8bf8(
                    initial_pos=pos, on_moved=self._on_overlay_moved)
            if self._overlay is not None:
                self._overlay.set_state(self._state)
                if want:
                    self._overlay.show()
                else:
                    self._overlay.hide()
        except Exception:
            pass

    def _on_overlay_moved(self, x: int, y: int) -> None:
        self._float_pos = [int(x), int(y)]
        self._save_overrides()



    def _set_driver_buttons_enabled(self, on: bool) -> None:
        for btn in (self.btn_drv_install, self.btn_drv_uninstall,
                    self.btn_drv_install_ic, self.btn_drv_uninstall_ic,
                    self.btn_drv_init):
            btn.setEnabled(on)

    def _run_driver_op(self, op: str) -> None:
        if self._driver_busy:
            return
        from mainapp.zujian import driver_setup
        T = self.T
        lib_root = _x83a2()
        title = ""
        fn = None
        if op == 'dd_install':
            title = T('pl_drv_install')
            ps, err = driver_setup.build_install_dd_ps(driver_setup.dd_driver_paths(lib_root))
            if err:
                self._QMessageBox.warning(self.window, T('msg_tip'), err)
                return
            elevate = not driver_setup.is_windows_admin()
            fn = lambda: driver_setup.run_powershell(ps, elevate=elevate)
        elif op == 'dd_uninstall':
            title = T('pl_drv_uninstall')
            ps, err = driver_setup.build_uninstall_dd_ps(driver_setup.dd_driver_paths(lib_root))
            if err:
                self._QMessageBox.warning(self.window, T('msg_tip'), err)
                return
            elevate = not driver_setup.is_windows_admin()
            fn = lambda: driver_setup.run_powershell(ps, elevate=elevate)
        elif op in ('ic_install', 'ic_uninstall'):
            if not driver_setup.is_windows():
                self._QMessageBox.warning(self.window, T('msg_tip'), T('ui_ic_win_only'))
                return
            ic_dir, ic_exe = driver_setup.interception_paths(lib_root)
            if not ic_exe or not os.path.isfile(ic_exe):
                self._QMessageBox.critical(
                    self.window, T('ui_error'),
                    T('ui_ic_installer_missing').format(path=ic_exe))
                return
            title = T('pl_drv_install_ic' if op == 'ic_install' else 'pl_drv_uninstall_ic')
            ps = driver_setup.build_ic_ps(ic_dir, ic_exe,
                                          'install' if op == 'ic_install' else 'uninstall')
            elevate = not driver_setup.is_windows_admin()
            fn = lambda: driver_setup.run_powershell(ps, elevate=elevate)
        if fn is None:
            return
        self._driver_busy = True
        self._set_driver_buttons_enabled(False)
        self._log(T('pl_drv_running_fmt').format(title=title), 'info')
        self._driver_bridge.start(op, fn)

    def _on_driver_op_done(self, op: str, code: int, out: str) -> None:
        from mainapp.zujian import driver_setup
        T = self.T
        self._driver_busy = False
        self._set_driver_buttons_enabled(True)
        if op == 'init':


            try:
                self._drv_init_busy = False
            except Exception:
                pass
            try:
                self._refresh_driver_state()
            except Exception:
                pass
            try:
                self._log(T('pl_log_driver_init_done'), 'ok')
            except Exception:
                pass


            try:
                self._maybe_schedule_dd_retry()
            except Exception:
                pass
            return
        if op == 'dd_install':
            ok = (code == 0) or driver_setup.dd_device_present()
            if ok:
                box = self._QMessageBox(self.window)
                box.setWindowTitle(T('msg_tip'))
                box.setIcon(self._QMessageBox.Information)
                box.setText(T('ui_hid_install_ok'))
                restart_btn = box.addButton(T('ui_restart_app'), self._QMessageBox.AcceptRole)
                logoff_btn = box.addButton(T('ui_logoff_pc'), self._QMessageBox.AcceptRole)
                later_btn = box.addButton(T('ui_later'), self._QMessageBox.RejectRole)
                box.setDefaultButton(later_btn)
                box.exec()
                clicked = box.clickedButton()
                if clicked == restart_btn:
                    self._restart_player()
                elif clicked == logoff_btn:
                    self._logoff_computer()
            else:
                self._QMessageBox.critical(
                    self.window, T('ui_error'),
                    T('ui_hid_install_fail').format(out=str(out or "").strip()))
            warn = driver_setup.collect_device_warnings()
            if warn:
                self._QMessageBox.warning(
                    self.window, T('msg_tip'), T('ui_device_warn').format(warn=warn))
        elif op == 'dd_uninstall':
            if code == 0:
                self._QMessageBox.information(self.window, T('msg_tip'),
                                              T('ui_hid_uninstall_ok'))
            else:
                self._QMessageBox.critical(
                    self.window, T('ui_error'),
                    T('ui_hid_uninstall_fail').format(out=str(out or "").strip()))
        elif op in ('ic_install', 'ic_uninstall'):
            if code == 0:
                box = self._QMessageBox(self.window)
                box.setWindowTitle(T('msg_tip'))
                box.setIcon(self._QMessageBox.Information)
                box.setText(T('ui_ic_install_ok' if op == 'ic_install'
                              else 'ui_ic_uninstall_ok'))
                restart_pc_btn = box.addButton(T('ui_restart_pc'), self._QMessageBox.AcceptRole)
                later_btn = box.addButton(T('ui_later'), self._QMessageBox.RejectRole)
                box.setDefaultButton(later_btn)
                box.exec()
                if box.clickedButton() == restart_pc_btn:
                    self._restart_computer()
            else:
                key = 'ui_ic_install_fail' if op == 'ic_install' else 'ui_ic_uninstall_fail'
                self._QMessageBox.critical(
                    self.window, T('ui_error'),
                    T(key).format(msg=str(out or "").strip() or 'unknown'))
        self._init_drivers()

    def _init_drivers(self) -> None:
        












        if self._drv_init_busy:
            return
        self._drv_init_busy = True
        try:
            self._log(self.T('pl_log_driver_init'), 'info')
        except Exception:
            pass

        def _init_job():
            from mainapp.worker.shibiecesi import driver_init

            if getattr(self, '_drv_init_first', True):
                self._drv_init_first = False
                driver_init.initialize_all_drivers(force=False)
            else:
                driver_init.initialize_failed_drivers_only()


            try:
                from mainapp.worker.shibiecesi.keyboard_test import warmup_lazy_states
                warmup_lazy_states()
            except Exception:
                pass
            return 0, ""

        try:
            self._driver_bridge.start('init', _init_job)
        except Exception:

            try:
                self._drv_init_busy = False
            except Exception:
                pass

    def _maybe_schedule_dd_retry(self) -> None:
        

        try:
            from mainapp.worker.shibiecesi.driver_init import get_driver_statuses
            st = get_driver_statuses()
        except Exception:
            return
        hid = st.get('hid') or {}
        if bool(hid.get('ok')):
            return
        err = str(hid.get('err') or "")
        if 'device_present' not in err:
            return
        n = int(getattr(self, '_dd_retry_count', 0) or 0)
        if n >= 10:
            return
        self._dd_retry_count = n + 1
        try:
            from PySide6.QtCore import QTimer
            QTimer.singleShot(3000, self._retry_dd_init)
        except Exception:
            pass

    def _retry_dd_init(self) -> None:
        
        self._init_drivers()

    def _refresh_driver_state(self) -> None:
        
        try:
            from mainapp.worker.shibiecesi.driver_init import get_driver_status_text_lines
            lines = get_driver_status_text_lines()
        except Exception:
            lines = []
        if lines:
            for line in lines:
                self._log(line, 'dim')
            self.lbl_drv_state.setText(' · '.join(
                self._short_driver_line(str(l)) for l in lines))
            self.lbl_drv_state.setToolTip('\n'.join(str(l) for l in lines))
        else:
            self.lbl_drv_state.setText("")
            self.lbl_drv_state.setToolTip("")

    @staticmethod
    def _short_driver_line(line: str) -> str:
        
        name, sep, rest = line.partition('：')
        if not sep:
            return line
        for full, short in (('初始化成功', '成功'), ('初始化失败', '失败')):
            if rest.startswith(full):
                return f"{name}：{short}"
        if rest.startswith('未初始化'):
            return f"{name}：未初始化"
        if rest.startswith('未安装'):
            return f"{name}：未安装"
        return line
        self._log(T('pl_log_driver_init_done'), 'ok')




    def _open_logi_driver_page(self) -> None:
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        from mainapp.zujian import net_download
        T = self.T
        url = net_download.fetch_remote_link('luoji')
        if not url:
            self._log(T('pl_drv_logi_open_fail'), 'error')
            self._QMessageBox.warning(
                self.window, T('msg_tip'), T('pl_drv_logi_open_fail'))
            return
        try:
            QDesktopServices.openUrl(QUrl(url))
        except Exception:
            self._log(T('pl_drv_logi_open_fail'), 'error')
            self._QMessageBox.warning(
                self.window, T('msg_tip'), T('pl_drv_logi_open_fail'))

    def _restart_player(self) -> None:
        try:
            import subprocess
            DETACHED_PROCESS = 0x00000008
            CREATE_NEW_PROCESS_GROUP = 0x00000200


            a0 = sys.argv[0] if sys.argv else ""
            if a0.lower().endswith('.exe') and os.path.isfile(a0):
                cmd = [os.path.abspath(a0)]
            else:
                cmd = [sys.executable] + list(sys.argv)
            subprocess.Popen(cmd,
                             creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP,
                             close_fds=True)
        except Exception:
            pass
        try:
            from PySide6.QtWidgets import QApplication
            QApplication.quit()
        except Exception:
            pass

    def _logoff_computer(self) -> None:
        try:
            import subprocess
            subprocess.Popen(['shutdown', '/l'])
        except Exception:
            pass

    def _restart_computer(self) -> None:
        try:
            import subprocess
            subprocess.Popen(['shutdown', '/r', '/t', '0', '/f'])
        except Exception:
            pass



    def _on_script_selected(self, name: str) -> None:
        
        self._select_script(str(name or "").strip())

    def _select_script(self, name: str) -> None:
        if not name or name == self.script_name:
            return
        if name not in self.scripts:
            return
        if self._master:
            self.on_stop()
        self.script_name = name
        self.snapshot = self.scripts[name]
        self.script_dir = self._resolve_script_dir()
        self._apply_defaults()
        self.lbl_summary.setText(self._summary_line1())
        self.lbl_stats.setText(self._summary_line2())
        self._set_state(self.T('pl_state_idle'), 'idle')
        self._log(self.T('pl_log_script_fmt').format(name=name), 'info')



    _DRIVER_PARAM_KEY = '注入模型'
    _DRIVER_STATUS_KEY = {'HID驱动': 'hid', '罗技驱动': 'logi', '虚拟驱动': 'ic'}

    def _iter_card_params(self):
        
        for node in self._iter_nodes():
            params = node.get('params')
            if isinstance(params, dict):
                yield params
                members = params.get('成员设置')
                if isinstance(members, list):
                    for m in members:
                        if isinstance(m, dict):
                            yield m

    def _required_drivers(self) -> list:
        req = []
        for params in self._iter_card_params():
            v = str(params.get(self._DRIVER_PARAM_KEY, "") or "")
            if v in self._DRIVER_STATUS_KEY and v not in req:
                req.append(v)
        return req

    def _missing_required_drivers(self) -> list:
        
        required = self._required_drivers()
        if not required:
            return []
        try:
            from mainapp.worker.shibiecesi.driver_init import get_driver_statuses
            st = get_driver_statuses()
        except Exception:
            st = {}
        missing = []
        for drv in required:
            info = st.get(self._DRIVER_STATUS_KEY.get(drv, "")) or {}
            if not bool(info.get('ok')):
                missing.append(drv)
        return missing

    def _find_start_node(self, snapshot: dict):
        for n in snapshot.get('nodes') or []:
            if isinstance(n, dict) and str(n.get('type', n.get('node_type', ""))) == '启停':
                return n
        return None

    def _prepare_snapshot(self) -> dict:
        snap = copy.deepcopy(self.snapshot)
        node = self._find_start_node(snap)
        if node is not None:
            params = node.get('params')
            if not isinstance(params, dict):
                params = {}
                node['params'] = params
            params['启停控制'] = self._combo_value(self.cmb_control)
            params['启停模式'] = self._combo_value(self.cmb_mode)
            params['启停热键'] = self._combo_value(self.cmb_hotkey)
            if params['启停热键'] in ('键盘单键', '键盘组合键'):
                params['启停按键'] = self.edit_keys.text().strip()
        return snap

    def _env_mismatch_text(self) -> str:
        """分辨率和 DPI 缩放**都对得上**才算和制作时同一套坐标环境。

        没有 author_dpi 的是老包 (打包界面还没有这一项), 这种情况不提示 ——
        老包本来就只有分辨率一条可比, 硬报"不一致"只会让人以为软件坏了。
        """
        try:
            author_dpi = int(self.config.get("author_dpi", 0) or 0)
            aw = int(self.config.get("author_w", 0) or 0)
            ah = int(self.config.get("author_h", 0) or 0)
        except Exception:
            return ""
        if not author_dpi or not aw or not ah:
            return ""
        try:
            cur_w, cur_h = _xec0d()
            cur_dpi = _dpi_percent()
        except Exception:
            return ""
        if (cur_w, cur_h) == (aw, ah) and cur_dpi == author_dpi:
            return ""
        try:
            return self.T("pl_env_warn_fmt").format(
                author=f"{aw}×{ah}", author_dpi=f"{author_dpi}%",
                current=f"{cur_w}×{cur_h}", current_dpi=f"{cur_dpi or '?'}%")
        except Exception:
            return ""

    def _warn_env_mismatch(self) -> None:
        """开窗后弹一次"环境不一致"。只弹一次, 不拦启动 —— 用户可能就是要先试。

        打包时的产物自检 (offscreen, --selftest) 必须绕开: 弹窗会把 --selftest
        卡在那儿, 外层等超时就把整个打包判成失败。
        """
        if _SELFTEST or getattr(self, "_env_warned", False):
            return
        self._env_warned = True
        body = self._env_mismatch_text()
        if not body:
            return
        try:
            author_dpi = int(self.config.get("author_dpi", 0) or 0)
            cur_w, cur_h = _xec0d()
            body = self.T("pl_env_warn_body_fmt").format(
                author=f'{self.config.get("author_w", "?")}×{self.config.get("author_h", "?")}',
                author_dpi=f"{author_dpi}%",
                current=f"{cur_w}×{cur_h}",
                current_dpi=f"{_dpi_percent() or '?'}%")
        except Exception:
            pass
        try:
            self._QMessageBox.warning(
                self.window, self.T("pl_env_warn_title"), body)
        except Exception:
            pass
        try:
            self._log(body.replace("\n", " "), "warn")
        except Exception:
            pass

    def _apply_resolution_policy(self) -> bool:
        
        # 分辨率适配体系已移除: 打包出来的 exe 一律按脚本原始坐标运行,
        # 不再按屏幕分辨率换算坐标 / 识别范围 / 录制回放坐标。
        try:
            from mainapp.script_engine import coord_scale
            coord_scale.clear()
        except Exception:
            pass
        return True

    def _on_start_button(self) -> None:
        
        if self.chk_sound.isChecked():
            _x4f3b('start')
        self._btn_start_click = True
        self.on_start()

    def _on_stop_button(self) -> None:
        
        if self.chk_sound.isChecked():
            _x4f3b('stop')
        self._btn_stop_click = True
        self.on_stop()

    def on_start(self) -> None:
        
        from PySide6.QtWidgets import QApplication
        if self._master:
            return
        _from_btn = bool(getattr(self, '_btn_start_click', False))
        try:
            self._btn_start_click = False
        except Exception:
            pass



        try:
            if self._required_drivers():
                _deadline = time.monotonic() + 8.0
                while getattr(self, '_drv_init_busy', False):
                    if time.monotonic() >= _deadline:
                        break
                    QApplication.processEvents()
                    time.sleep(0.02)
        except Exception:
            pass


        try:
            from mainapp.zujian import run_prechecks
            problems = run_prechecks.collect_all_problems(self.snapshot)
            if problems:
                body = run_prechecks.format_problems(problems, self.lang)
                self._log(body.replace('\n', ' '), 'warn')
                self._QMessageBox.warning(
                    self.window, self.T('ui_cannot_run'), body)
                self._set_state(self.T('pl_state_failed'), 'failed')
                return
        except Exception:


            try:
                missing = self._missing_required_drivers()
                if missing:
                    self._log(self.T('pl_need_driver_fmt').format(
                        drivers='、'.join(missing)).replace('\n', ' '), 'warn')
                    self._QMessageBox.warning(
                        self.window, self.T('pl_need_driver_title'),
                        self.T('pl_need_driver_fmt').format(drivers='、'.join(missing)))
                    self._set_state(self.T('pl_state_failed'), 'failed')
                    return
            except Exception:
                pass



        try:
            from mainapp.zujian import run_prechecks as _rp
            elev = _rp.collect_elevation_problems(self.snapshot)
            if elev:
                title = self.T('ui_block_elev_title')
                body = _rp.format_elevation_problems(elev, self.lang)
                self._log(body.replace('\n', ' '), 'warn')
                box = self._QMessageBox(self.window)
                box.setWindowTitle(title)
                box.setText(body)
                box.setIcon(self._QMessageBox.Warning)
                relaunch_btn = box.addButton(
                    self.T('ui_elev_relaunch'), self._QMessageBox.AcceptRole)
                cont_btn = box.addButton(
                    self.T('ui_elev_continue'), self._QMessageBox.RejectRole)
                box.setDefaultButton(relaunch_btn)
                box.exec()
                if box.clickedButton() == relaunch_btn:
                    try:
                        _rp.relaunch_as_admin()
                    except Exception:
                        pass
                    return
        except Exception:
            pass


        if (self._combo_value(self.cmb_control) == '直接启动'
                and not self.edit_stop_hk.text().strip()):
            box = self._QMessageBox(self.window)
            box.setWindowTitle(self.T('msg_tip'))
            box.setText(self.T('pl_direct_need_stop_hk'))
            box.setIcon(self._QMessageBox.Warning)
            go_set = box.addButton(self.T('pl_go_set'), self._QMessageBox.AcceptRole)
            keep = box.addButton(self.T('pl_start_anyway'), self._QMessageBox.RejectRole)
            box.setDefaultButton(go_set)
            box.exec()
            if box.clickedButton() == go_set:
                self._log(self.T('pl_log_need_stop_hk'), 'warn')
                return
        control = self._combo_value(self.cmb_control)
        hotkey = self._combo_value(self.cmb_hotkey)
        keys = self.edit_keys.text().strip()
        if control == '热键控制' and hotkey in ('键盘单键', '键盘组合键') and not keys:
            self._QMessageBox.warning(self.window, self.T('msg_tip'),
                                      self.T('pl_need_keys'))
            return
        self._save_overrides()
        if not self._apply_resolution_policy():
            return
        snapshot = self._prepare_snapshot()
        try:
            from mainapp.script_engine.compiler import compile_workflow
            compile_workflow(snapshot, self.script_name, self.script_dir)
        except Exception as exc:
            self._log(self.T('pl_log_compile_fail_fmt').format(e=exc))
            self._set_state(self.T('pl_state_failed'), 'failed')
            return
        progress = self._QProgressDialog(
            self.T('pl_loading'), self.T('btn_cancel'), 0, 100, self.window)
        progress.setWindowTitle(self.T('pl_loading_title'))
        progress.setMinimumDuration(0)
        progress.show()
        QApplication.processEvents()






        try:
            if not getattr(self, '_warmup_started', False):
                self._start_warmup()
            _deadline = time.monotonic() + 5.0
            while not warmup_critical_ready():
                if time.monotonic() >= _deadline:
                    break
                QApplication.processEvents()
                time.sleep(0.02)
        except Exception:
            pass






        try:
            _deadline = time.monotonic() + 8.0
            while getattr(self, '_rec_warmup_busy', False):
                if time.monotonic() >= _deadline:
                    break
                QApplication.processEvents()
                time.sleep(0.02)
            self._start_recognition_warmup(snapshot)
            _deadline = time.monotonic() + 8.0
            while not recognition_warmup_ready():
                if time.monotonic() >= _deadline:
                    break
                QApplication.processEvents()
                time.sleep(0.02)
        except Exception:
            pass






        def _prog(done, total):
            try:
                value = int(done) if total else 100
            except Exception:
                value = 100
            progress.setValue(max(0, min(100, value)))
            QApplication.processEvents()

        self._suppress_script_start = _from_btn
        try:
            session = self._manager.run_script(
                snapshot, self.script_name, self.script_dir, _prog)
        except Exception as exc:
            progress.close()
            self._suppress_script_start = False
            self._log(self.T('pl_log_start_fail_fmt').format(e=exc))
            self._set_state(self.T('pl_state_failed'), 'failed')
            return
        progress.close()
        self._set_master(True)
        if session is None:
            self._suppress_script_start = False
            self._set_state(self.T('pl_state_armed'), 'armed')
            self._log(self.T('pl_log_armed_fmt').format(
                hotkey=self._hotkey_display()), 'info')
        else:
            self._set_state(self.T('pl_state_running'), 'running')

    def on_stop(self) -> None:
        
        self._suppress_script_stop = bool(getattr(self, '_btn_stop_click', False)) and bool(self._master)
        try:
            self._btn_stop_click = False
        except Exception:
            pass
        self._set_master(False)
        self._set_state(self.T('pl_state_idle'), 'idle')
        try:
            self._manager.stop_script(self.script_name)
        except Exception:
            pass

    def _set_master(self, on: bool) -> None:
        self._master = bool(on)
        self._apply_master_ui()

    def _apply_master_ui(self) -> None:
        
        self.btn_start.setEnabled(not self._master)
        self.btn_stop.setEnabled(self._master)

    def _hotkey_display(self) -> str:
        hotkey = self._combo_value(self.cmb_hotkey)
        if hotkey in ('键盘单键', '键盘组合键'):
            return self.edit_keys.text().strip() or hotkey
        return hotkey



    def _on_engine_event(self, event) -> None:
        try:
            state = getattr(event, 'state', "")
            name = getattr(event, 'script_name', "")
            if name and name != self.script_name:
                return
            SS = self.SessionState
            sound = self.chk_sound.isChecked()
            kind = str(getattr(event, 'kind', "") or "")
            sm_state = state if kind == 'state' else ""


            try:
                if kind == 'system_timer':
                    details = getattr(event, 'details', None) or {}
                    from mainapp.zujian.timer_overlay import show_timer_overlay
                    show_timer_overlay(details)
                elif kind == 'yolo_overlay':
                    details = getattr(event, 'details', None) or {}
                    from mainapp.zujian.yolo_overlay import show_yolo_overlay
                    show_yolo_overlay(details)
            except Exception:
                pass
            if sm_state == SS.STARTING:


                try:
                    self._started_mono = time.monotonic()
                except Exception:
                    pass
                self._set_state(self.T('pl_state_running'), 'running')
                self._log(self.T('pl_state_running'), 'ok')
                if sound:
                    if getattr(self, '_suppress_script_start', False):
                        self._suppress_script_start = False
                    else:
                        _x4f3b('script_start')
            elif sm_state == SS.RUNNING:
                self._set_state(self.T('pl_state_running'), 'running')
            elif sm_state == SS.ARMED:
                self._set_state(self.T('pl_state_armed'), 'armed')
            elif sm_state == SS.COMPLETED:
                self._set_state(self.T('pl_state_idle'), 'idle')
                self._log(self.T('pl_log_completed'), 'ok')
                if sound:
                    if getattr(self, '_suppress_script_stop', False):
                        self._suppress_script_stop = False
                    else:
                        _x4f3b('script_stop')


                if self._combo_value(self.cmb_control) != '热键控制':
                    self._set_master(False)
            elif sm_state == SS.STOPPED:
                self._set_state(self.T('pl_state_stopped'), 'stopped')
                self._log(self.T('pl_log_stopped'), 'warn')
                if sound:
                    if getattr(self, '_suppress_script_stop', False):
                        self._suppress_script_stop = False
                    else:
                        _x4f3b('script_stop')
            elif sm_state == SS.FAILED:
                self._set_state(self.T('pl_state_failed'), 'failed')
                msg = str(getattr(event, 'message', "") or "")
                self._log(self.T('pl_log_failed_fmt').format(e=msg), 'error')
                if sound:
                    _x4f3b('fail')
                try:
                    self._suppress_script_start = False
                    self._suppress_script_stop = False
                except Exception:
                    pass
                if self._combo_value(self.cmb_control) != '热键控制':
                    self._set_master(False)
            if sm_state in (SS.COMPLETED, SS.STOPPED, SS.FAILED):

                try:
                    from mainapp.zujian.timer_overlay import hide_timer_overlay
                    hide_timer_overlay()
                except Exception:
                    pass
                try:
                    from mainapp.zujian.yolo_overlay import hide_yolo_overlay
                    hide_yolo_overlay()
                except Exception:
                    pass
            kind = str(getattr(event, 'kind', "") or "")
            if kind == 'node' and state == SS.FAILED:
                msg = str(getattr(event, 'message', "") or "")
                node_id = str(getattr(event, 'node_id', "") or "")
                self._log(f"[{node_id}] {msg}", 'error')
            if kind == 'node_started':

                try:
                    node_id = str(getattr(event, 'node_id', "") or "")
                    nd = getattr(event, 'node', None)
                    dn = ""
                    try:
                        dn = str(getattr(nd, 'display_name', "") or "") or str(getattr(nd, 'node_type', "") or "")
                    except Exception:
                        pass
                    _rel = ""
                    try:
                        _base = getattr(self, '_started_mono', None)
                        if _base:
                            _rel = f" (启动后 {int((time.monotonic() - _base) * 1000)}ms)"
                    except Exception:
                        pass
                    self._log(f"[{node_id or '?'}] {dn}{_rel} ...", 'dim')
                except Exception:
                    pass
            if kind == 'node_elapsed':

                try:
                    node_id = str(getattr(event, 'node_id', "") or "")
                    nd = getattr(event, 'node', None)
                    dn = ""
                    try:
                        dn = str(getattr(nd, 'display_name', "") or "") or str(getattr(nd, 'node_type', "") or "")
                    except Exception:
                        pass
                    details = getattr(event, 'details', None) or {}
                    ms = int(dict(details).get('elapsed_ms', -1))
                    if ms >= 0:

                        self._log(f"[{node_id or '?'}] {dn} 耗时 {ms}ms",
                                  'warn' if ms >= 300 else 'info')
                except Exception:
                    pass
        except Exception:
            pass



    _STATE_DOTS = {
        'idle': '#6b7280',
        'armed': '#f59e0b',
        'running': '#10b981',
        'stopped': '#3b82f6',
        'failed': '#ef4444',
    }

    def _set_state(self, text: str, state: str = 'idle') -> None:
        self._state = state
        self.lbl_state.setText(f"{self.T('pl_state_prefix')} {text}")
        self.lbl_state_dot.setText(
            f"<span style='color:{self._STATE_DOTS.get(state, '#6b7280')};'>●</span>")
        self._sync_overlay()

    def _log(self, text: str, level: str = 'info') -> None:
        import datetime
        stamp = datetime.datetime.now().strftime('%H:%M:%S')
        safe = _html.escape(str(text), quote=False)
        levels = {
            'info': ('INFO', '#58a6ff'),
            'ok': ('OK', '#3fb950'),
            'warn': ('WARN', '#d29922'),
            'error': ('ERROR', '#f85149'),
            'dim': ('·', '#8b949e'),
        }
        tag, color = levels.get(level, ('INFO', '#58a6ff'))
        try:
            self.log.appendHtml(
                f"<span style='color:#8b949e;'>[{stamp}]</span> "
                f"<span style='color:{color};'>{tag}</span> "
                f"<span style='color:#c9d1d9;'>{safe}</span>")
        except Exception:
            self.log.appendPlainText(f"[{stamp}] {text}")

    def _close_event(self, event):
        self._save_overrides()
        try:
            if self._overlay is not None:
                self._overlay.close()
        except Exception:
            pass
        try:
            if self._monitor is not None:
                self._monitor.stop()
        except Exception:
            pass
        try:
            from mainapp.script_engine import coord_scale
            coord_scale.clear()
        except Exception:
            pass
        try:
            self._manager.shutdown_all(timeout=2.0)
        except Exception:
            pass
        event.accept()

    def show(self):
        self.window.show()


def main() -> int:
    try:
        return run_player()
    except Exception:
        traceback.print_exc()
        try:
            from PySide6.QtWidgets import QApplication, QMessageBox
            app = QApplication.instance() or QApplication([])
            QMessageBox.critical(None, 'AF Player', traceback.format_exc())
        except Exception:
            pass

        _xe7e2(1)


if __name__ == '__main__':
    sys.exit(main())
