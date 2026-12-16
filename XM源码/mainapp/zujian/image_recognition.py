"""Image card editor and public storage helpers.

Keep the card settings, load/save methods and input ranges in one place for
the static card catalogue. Rendering and capture are split by responsibility.
"""
import time
import os
import re
import secrets
import sys

from mainapp.zujian.dialog_behavior import setup_dialog_behavior, mark_dirty, mark_clean, _trigger_global_save
from mainapp.zujian.lang_table import t as L
from mainapp.zujian.lang_table import v as lv, v_rev as lv_rev
from mainapp.zujian.window_target_selector import WindowTargetSelector

from PySide6.QtCore import Qt, QPoint, QEvent, QRect, QSize, QTimer, QStandardPaths, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QGuiApplication, QImage, QIntValidator, QPainter, QPalette, QPixmap, QPolygon, QFontMetrics
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QFormLayout,
    QGroupBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QStyle,
    QStyleOptionComboBox,
    QStyledItemDelegate,
    QVBoxLayout,
    QWidget,
)

from .image_parts.batch import BatchCapture
from .image_parts.capture import ImageCapture
from .image_parts.layout import ImageForm
from .image_parts.options import ImageOptions
from .image_parts.preview import ImagePreview
from .image_parts.templates import ImageTemplates
from .image_parts.widgets import (
    _ArrowComboBox, _COMBO_POPUP_ITEM_PAD_H, _COMBO_POPUP_ITEM_PAD_V, _x52ac, _xeb53, _xf3a9,
    _xf7d4,
)


import base64 as _afb
_afk = b'\xd8\xf3\xae\xa7v\x19\x1eJ\xc8\x0e\xe3!\x02J\xd5\xad\xa5\x85sr\x88\xdc\xc8\x17'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


_x5b02 = '<>:"/\\|?*'

def _sanitize_folder_name(s: str) -> str:
    t = str(s or "").strip()
    for ch in _x5b02:
        t = t.replace(ch, '_')
    t = t.strip().strip('.')
    return t or '未命名'

def _x397a(node_item) -> str:
    if node_item is None:
        return ""
    try:
        return str(getattr(node_item, 'card_id', "") or "").strip()
    except Exception:
        return ""

def _node_workflow_name(node_item) -> str:
    if node_item is None:
        return '未命名工作流'
    try:
        wf = str(getattr(node_item, 'workflow_name', "") or "").strip()
    except Exception:
        wf = ""
    if wf:
        return wf
    try:
        sc = node_item.scene() if hasattr(node_item, 'scene') else None
        wf = str(getattr(sc, 'active_workflow_name', "") or "").strip() if sc is not None else ""
    except Exception:
        wf = ""
    return wf or '未命名工作流'

def card_image_base_dir(node_item) -> str:
    """本卡片图片存储的**父目录** —— 与卡片文件夹名无关 (名会随语言变)。"""
    docs = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
    wf = _node_workflow_name(node_item)
    return os.path.join(docs, 'AF自动化工作流', wf, '图片存储')

def card_image_root_dir(node_item) -> str:

    # 先认磁盘上已经在用的那份文件夹 (见 resolve_card_folder_name): 语言一换,
    # 按当前语言算出来的名字就是另一个, 直接用它会在「图片存储」下新开一个空目录。
    base = card_image_base_dir(node_item)
    return os.path.join(base, resolve_card_folder_name(base, node_item))

def card_folder_name(node_item) -> str:

    if node_item is None:
        return '_'
    title = ""
    try:
        title = str(getattr(node_item, '_display_name', "") or "").strip()
    except Exception:
        title = ""
    if not title:
        try:
            from mainapp.zujian.lang_table import spec_title
            spec = getattr(node_item, 'spec', None)
            spec_n = str(getattr(spec, 'name', "") or "").strip()
            if spec_n:
                title = spec_title(spec_n)
        except Exception:
            title = ""
    else:

        try:
            from mainapp.zujian.lang_table import spec_title
            spec = getattr(node_item, 'spec', None)
            spec_n = str(getattr(spec, 'name', "") or "").strip()
            if spec_n and title == spec_n:
                title = spec_title(spec_n)
        except Exception:
            pass
    cid = _x397a(node_item)
    if not cid:
        cid = f"id{id(node_item)}"
    return f"{_sanitize_folder_name(title)}_{cid}"

def resolve_card_folder_name(base_dir: str, node_item) -> str:
    """该卡片在 base_dir 下**已经在用的**文件夹名 (跨语言稳定)。

    文件夹名的形状是「标题_卡片ID」, 而标题在卡片没起过名字时取自
    spec_title() —— 它**跟着界面语言变** (录制 / 錄製 / 녹화 / Record)。
    于是同一张卡切一次语言就换一个文件夹名: 图片卡片是在「图片存储」下多出
    一个空目录, 录制卡片更严重 —— .jslz / .pfz 都按文件夹名找, 换完语言看起来
    就是"录制数据丢了"。

    这里按**卡片ID**把已经在用的那份认回来 (磁盘上以 "_卡片ID" 结尾的目录),
    只有确实一份都没有时, 才用当前语言算出来的新名字。于是老版本用别的语言
    建过的目录照样接着用, 也不会再凭空多出一份。

    万一同一张卡已经留下了两份 (老版本换语言时建的空目录 + 真正录了数据的那份),
    按"**有数据的优先, 都没数据才比最后写入时间**"挑 —— 空目录排在后面, 否则
    用户看到的还是"数据没了"。
    """
    name = card_folder_name(node_item)
    if node_item is None or not base_dir:
        return name
    cid = _x397a(node_item)
    if not cid:
        return name
    suffix = f"_{cid}"
    try:
        entries = os.listdir(str(base_dir))
    except Exception:
        return name
    hits = []
    for entry in entries:
        try:
            item = str(entry)
            if not item.endswith(suffix):
                continue
            if os.path.isdir(os.path.join(str(base_dir), item)):
                hits.append(item)
        except Exception:
            continue
    if not hits:
        return name
    if len(hits) == 1:
        return hits[0]
    best_key = None
    best_name = name
    for item in hits:
        used, newest = _storage_rank(os.path.join(str(base_dir), item))
        key = (-int(used), -float(newest), 0 if item == name else 1, item)
        if best_key is None or key < best_key:
            best_key = key
            best_name = item
    return best_name

_RANK_MAX_FILES = 200

def _storage_rank(path: str):
    """给候选存储目录打分: (里面有没有真数据, 最近一次写数据的时间)。

    只数**文件**: 图片卡片建目录时就会生成「单张截图 / 批量截图」两个空子目录,
    把子目录也算成"有数据"就分不出哪份是空的。
    """
    files = 0
    newest = 0.0
    try:
        for root, _dirs, names in os.walk(str(path)):
            for nm in names:
                files += 1
                try:
                    newest = max(newest, os.path.getmtime(os.path.join(root, nm)))
                except Exception:
                    pass
                if files >= int(_RANK_MAX_FILES):
                    return (1, newest)
    except Exception:
        pass
    return (1 if files else 0, newest)

def card_single_dir(node_item) -> str:
    return os.path.join(card_image_root_dir(node_item), '单张截图')

def card_batch_dir(node_item) -> str:
    return os.path.join(card_image_root_dir(node_item), '批量截图')

def ensure_card_image_storage(node_item) -> str:

    if node_item is None:
        return ""
    spec_name = ""
    try:
        spec_name = str(getattr(getattr(node_item, 'spec', None), 'name', "") or "").strip()
    except Exception:
        spec_name = ""
    if spec_name == '鼠标':

        return ""
    root = card_image_root_dir(node_item)
    if spec_name in ('图片', '变化'):
        try:
            os.makedirs(card_single_dir(node_item), exist_ok=True)
        except Exception:
            pass
        try:
            os.makedirs(card_batch_dir(node_item), exist_ok=True)
        except Exception:
            pass
    return root

def _card_subdir(node_item, sub: str) -> str:

    if sub == '批量截图':
        return card_batch_dir(node_item)
    return card_single_dir(node_item)

def _x5f2d(node_item, subfolder: str, file_base: str) -> str:

    if not file_base:
        return ""
    try:
        sub_dir = _card_subdir(node_item, subfolder)
    except Exception:
        return ""
    if not sub_dir:
        return ""
    direct = os.path.join(sub_dir, f"{file_base}.png")
    if os.path.isfile(direct):
        return direct
    try:
        import glob
        for pat in (f"{file_base}_*.png", f"{file_base}.*"):
            hits = sorted(glob.glob(os.path.join(sub_dir, pat)))
            if hits:
                return hits[0]
    except Exception:
        pass
    return ""

def cleanup_card_image_storage(node_item) -> bool:

    if node_item is None:
        return False
    root = card_image_root_dir(node_item)
    if not root:
        return False
    try:
        import shutil
        if os.path.isdir(root):
            shutil.rmtree(root, ignore_errors=True)
        return True
    except Exception:
        return False

def cleanup_card_storage_by_id(workflow_name: str, card_id: str) -> int:

    cid = str(card_id or "").strip()
    try:
        import re as _re
        if not _re.fullmatch('[A-Za-z0-9]{3,16}', cid):
            return 0
    except Exception:
        return 0
    docs = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
    if not docs:
        return 0
    wf = str(workflow_name or "").strip() or '未命名工作流'
    import shutil
    removed = 0
    for store in ('图片存储', '录制存储'):
        base = os.path.join(str(docs), 'AF自动化工作流', wf, store)
        try:
            entries = os.listdir(base)
        except Exception:
            continue
        for entry in entries:
            if not entry.endswith('_' + cid):
                continue
            full = os.path.join(base, entry)
            try:
                if os.path.isdir(full):
                    shutil.rmtree(full, ignore_errors=True)
                    removed += 1
            except Exception:
                pass
    return removed

def card_root_dir_for_folder(workflow_name: str, folder: str) -> str:

    docs = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
    wf = str(workflow_name or "").strip() or '未命名工作流'
    return os.path.join(docs, 'AF自动化工作流', wf, '图片存储', str(folder or ""))

def relocate_image_list_saved_paths(images, old_root: str, new_root: str) -> list:

    out = []
    for it in list(images or []):
        if not isinstance(it, dict):
            out.append(it)
            continue
        d = dict(it)
        saved = str(d.get('saved_path', "") or "").strip()
        if saved and old_root and new_root:
            try:
                rel = os.path.relpath(saved, old_root)
                if rel != '..' and not rel.startswith('..' + os.sep):
                    cand = os.path.normpath(os.path.join(new_root, rel))
                    d['saved_path'] = cand if os.path.isfile(cand) else ""
            except Exception:
                d['saved_path'] = ""
        out.append(d)
    return out

def rename_card_image_storage(node_item, old_folder: str) -> bool:

    if node_item is None:
        return False
    if not old_folder:
        return False
    wf = _node_workflow_name(node_item)
    old_root = card_root_dir_for_folder(wf, old_folder)
    # 改名/搬家要的是**算出来的新名字**, 不能走 card_image_root_dir(): 那一刻
    # 老目录还在磁盘上, 认领逻辑会把老名字还给我们 -> 等于原地不动。
    new_root = os.path.join(card_image_base_dir(node_item), card_folder_name(node_item))
    if not os.path.isdir(old_root):
        return False
    if os.path.normpath(old_root) == os.path.normpath(new_root):
        return True
    try:
        import shutil
        if os.path.exists(new_root):
            return False
        shutil.move(old_root, new_root)
        return True
    except Exception:
        return False

class ImageRecognitionSettingsDialog(
    ImageForm, ImageOptions, ImagePreview, ImageCapture, ImageTemplates, BatchCapture, QDialog,
):
    def __init__(self, parent=None, node_item=None):
        super().__init__(parent)
        self._node_item = None
        self._loading = False
        self._pick_session = None
        self._last_rect = None
        self._theme_apply_running = False
        self._theme_apply_pending = False
        self._last_theme_key = None
        self._batch_ui_refresh_timer = QTimer(self)
        self._batch_ui_refresh_timer.setInterval(150)
        self._batch_ui_refresh_timer.timeout.connect(self._on_batch_ui_refresh)
        self._batch_frames_since_ui = 0
        self._batch_worker_thread = None
        self._batch_worker = None
        self._batch_running = False
        self._batch_cols = 3
        self._batch_active = False
        self._images = []
        self._selected_index = None
        self._selected_indices: set[int] = set()
        self._display_index = None
        self._names_sync_lock = False
        self._similarity_sync_lock = False
        self._pending_names_text = ""
        self._names_debounce_timer = QTimer(self)
        self._names_debounce_timer.setSingleShot(True)
        self._names_debounce_timer.setInterval(200)
        self._names_debounce_timer.timeout.connect(self._apply_pending_names_text)
        self._img_seq = 0
        self._preview_source_pixmap = None
        self._batch_cells = []

        self._base_title = L('dlg_img_title')
        self.setWindowTitle(self._base_title)
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass

        root = QVBoxLayout()
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)
        self._build_window_selector(root)

        shot_group = QGroupBox(L('dlg_img_shot_group'))
        shot_layout = QVBoxLayout()
        shot_layout.setContentsMargins(8, 8, 8, 8)
        shot_layout.setSpacing(8)

        # 预览面板宽 (决定整个窗口宽): 200 时窗口只有 442, 识别范围/图片范围/图片名
        # 那几行和「正则点击」的注入通道一行都偏挤 —— 加宽到 232 (窗口 ~504),
        # 预览也跟着大一点, 仍然"只是宽了一点"。
        preview_panel_w = 232
        preview_panel_h = 200
        content_w = (preview_panel_w * 2) + 8
        group_w = content_w + 16
        dialog_w = group_w + 16

        self._design_group_w = int(group_w)
        self._design_dialog_w = int(dialog_w)
        self._preview_panel_w = int(preview_panel_w)
        self._preview_panel_h = int(preview_panel_h)
        self._preview_content_w = int(content_w)
        try:
            shot_group.setMinimumWidth(group_w)
            self.setMinimumWidth(dialog_w)
        except Exception:
            pass
        self.shot_group = shot_group

        self._thumb_side = 50
        self._build_capture_controls(shot_layout, content_w)

        self._batch_row_container = QWidget()
        batch_row = QHBoxLayout(self._batch_row_container)
        batch_row.setContentsMargins(0, 0, 0, 0)
        batch_row.setSpacing(6)
        try:

            self._batch_row_container.setMaximumWidth(int(content_w))
        except Exception:
            pass
        thr_lab = QLabel(L('dlg_img_change_threshold'))
        thr_lab.setFixedWidth(60)
        batch_row.addWidget(thr_lab)
        self.batch_threshold_input = QSpinBox()
        try:
            self.batch_threshold_input.setRange(1, 50)
            self.batch_threshold_input.setValue(10)
            self.batch_threshold_input.setSuffix('%')
            self.batch_threshold_input.setFixedWidth(80)
            self.batch_threshold_input.setFixedHeight(28)
            self.batch_threshold_input.setAlignment(Qt.AlignCenter)
            self.batch_threshold_input.setButtonSymbols(QSpinBox.NoButtons)
            self.batch_threshold_input.setToolTip(L('dlg_img_threshold_tip'))
        except Exception:
            pass
        batch_row.addWidget(self.batch_threshold_input)
        dur_lab = QLabel(L('dlg_duration'))
        dur_lab.setFixedWidth(40)
        batch_row.addWidget(dur_lab)
        self.batch_duration_edit = QLineEdit()
        try:
            self.batch_duration_edit.setPlaceholderText(L('dlg_img_unlimited'))
        except Exception:
            pass
        try:

            self.batch_duration_edit.setFixedWidth(72)
            self.batch_duration_edit.setFixedHeight(28)
            self.batch_duration_edit.setAlignment(Qt.AlignCenter)
            self.batch_duration_edit.setToolTip(L('dlg_img_duration_tip'))
        except Exception:
            pass
        try:
            v = QIntValidator(1, 86400, self.batch_duration_edit)
            self.batch_duration_edit.setValidator(v)
        except Exception:
            pass
        batch_row.addWidget(self.batch_duration_edit)
        self._build_batch_progress(shot_layout, batch_row)

        self._build_range_fields(shot_layout, content_w)

        self._build_previews(shot_layout, preview_panel_w, preview_panel_h)

        shot_group.setLayout(shot_layout)
        root.addWidget(shot_group)

        engine_group = QGroupBox(L('dlg_img_yolo_group'))
        engine_layout = QVBoxLayout()
        engine_layout.setContentsMargins(8, 8, 8, 8)
        engine_layout.setSpacing(6)

        self.yolo_widget = QWidget()
        try:

            self.yolo_widget.setSizePolicy(QSizePolicy.Preferred,
                                           QSizePolicy.Maximum)
        except Exception:
            pass
        yl = QFormLayout(self.yolo_widget)
        yl.setContentsMargins(18, 0, 0, 0)
        yl.setSpacing(6)
        ymodel_row = QHBoxLayout()
        ymodel_row.setSpacing(6)

        self.yolo_model_combo = _ArrowComboBox()

        self.yolo_model_combo.setMinimumWidth(96)
        self.btn_yolo_refresh = QPushButton(L('yl_use_refresh'))

        self.btn_yolo_browse = QPushButton(L('dlg_img_yolo_browse'))
        try:
            self.btn_yolo_browse.setToolTip(L('dlg_img_yolo_browse_tip'))
        except Exception:
            pass
        ymodel_row.addWidget(self.yolo_model_combo, 1)
        ymodel_row.addWidget(self.btn_yolo_refresh)
        ymodel_row.addWidget(self.btn_yolo_browse)

        for _btn, _min_w in ((self.btn_yolo_refresh, 54),
                             (self.btn_yolo_browse, 62)):
            try:
                _w = int(_btn.fontMetrics().horizontalAdvance(_btn.text())) + 26
                _btn.setFixedWidth(max(int(_min_w), int(_w)))
            except Exception:
                pass
        yl.addRow(L('dlg_img_yolo_model'), ymodel_row)

        yconf_row = QHBoxLayout()
        yconf_row.setSpacing(6)
        self.yolo_conf_spin = QSpinBox()
        self.yolo_conf_spin.setRange(5, 90)
        self.yolo_conf_spin.setValue(25)
        self.yolo_conf_spin.setSuffix('%')
        try:
            self.yolo_conf_spin.setFixedWidth(96)
            self.yolo_conf_spin.setAlignment(Qt.AlignCenter)
        except Exception:
            pass
        yconf_row.addWidget(self.yolo_conf_spin, 0,
                            Qt.AlignLeft | Qt.AlignVCenter)
        yconf_row.addStretch(1)
        yl.addRow(L('dlg_img_yolo_conf'), yconf_row)
        self._build_yolo_classes(root, engine_group, engine_layout, yl)

        settings_group = QGroupBox(L('dlg_img_rec_settings'))
        try:
            settings_group.setMinimumWidth(group_w)
        except Exception:
            pass
        self.settings_group = settings_group
        settings_layout = QVBoxLayout()
        settings_layout.setContentsMargins(8, 8, 8, 8)
        settings_layout.setSpacing(8)

        tol_row = QHBoxLayout()
        tol_row.setContentsMargins(0, 0, 0, 0)
        tol_row.setSpacing(6)
        tol_lab = QLabel(L('dlg_img_similarity'))
        tol_lab.setFixedWidth(60)
        self.tolerance_slider = QSlider(Qt.Horizontal)
        self.tolerance_slider.setRange(0, 100)
        self.tolerance_slider.setValue(100)
        self.tolerance_slider.setMinimumWidth(160)
        self.tolerance_input = QSpinBox()
        try:
            self.tolerance_input.setRange(0, 100)
            self.tolerance_input.setValue(100)
            self.tolerance_input.setSuffix('%')
            self.tolerance_input.setFixedWidth(72)
            self.tolerance_input.setFixedHeight(28)
            self.tolerance_input.setAlignment(Qt.AlignCenter)
            self.tolerance_input.setButtonSymbols(QSpinBox.NoButtons)
        except Exception:
            pass
        self.tolerance_slider.valueChanged.connect(self._on_similarity_changed)
        try:
            self.tolerance_input.valueChanged.connect(self._on_similarity_spin_changed)
        except Exception:
            pass
        tol_row.addWidget(tol_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        tol_row.addWidget(self.tolerance_slider, 1, Qt.AlignVCenter)
        tol_row.addWidget(self.tolerance_input, 0, Qt.AlignRight | Qt.AlignVCenter)
        settings_layout.addLayout(tol_row)

        mm_row = QHBoxLayout()
        mm_row.setContentsMargins(0, 0, 0, 0)
        mm_row.setSpacing(6)

        mode_lab = QLabel(L('dlg_img_rec_img_mode'))
        mode_lab.setFixedWidth(60)
        self.mode_combo = _ArrowComboBox()
        self.mode_combo.addItems([lv(x) for x in ['前台模式', '后台模式']])
        self.mode_combo.setFixedWidth(130)
        mm_row.addWidget(mode_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        mm_row.addWidget(self.mode_combo, 0, Qt.AlignLeft | Qt.AlignVCenter)
        mm_row.addStretch(1)
        self.reverse_judge_cb = QCheckBox(L('dlg_reverse_judge'))
        mm_row.addWidget(self.reverse_judge_cb, 0, Qt.AlignRight | Qt.AlignVCenter)
        settings_layout.addLayout(mm_row)

        settings_group.setLayout(settings_layout)
        root.addWidget(settings_group)

        self._build_outputs(root, group_w)

        self._connect_controls()

        self._request_theme_apply()
        if node_item is not None:
            self.set_node_item(node_item)
        self._update_data_transfer_ui()
        self._update_regex_click_ui()
        setup_dialog_behavior(self, self._save_to_node)

        # 软件设置里的「识别卡片快捷键」—— 只在**本窗口打开期间**生效
        # (绑定跟着窗口开/关走, 见 mainapp/zujian/card_hotkeys.py)。
        try:
            from mainapp.zujian.card_hotkeys import bind_card_hotkeys
            from mainapp.zujian.hotkey_config import (
                HK_CARD_IMG_RANGE, HK_CARD_IMG_SHOT, HK_CARD_IMG_START,
            )
            self._card_hotkey_binder = bind_card_hotkeys(
                self,
                (
                    (HK_CARD_IMG_RANGE, self._start_pick_rec_range),
                    (HK_CARD_IMG_SHOT, self._start_pick_img_range),
                    (HK_CARD_IMG_START, self._hotkey_toggle_batch_capture),
                ),
                # 三颗按钮的文案跟着设置走: 范围（F12） / 截图（F11） / 开始（F10）。
                # 同一支回调登记在三个键上, 一次刷全 (刷新时会按身份去重)。
                tuple((_k, self._refresh_card_hotkey_labels) for _k in (
                    HK_CARD_IMG_RANGE, HK_CARD_IMG_SHOT, HK_CARD_IMG_START,
                )),
            )
        except Exception:
            self._card_hotkey_binder = None

    def showEvent(self, event):
        try:
            self._request_theme_apply()
        except Exception:
            pass
        try:
            self.setUpdatesEnabled(False)
            QTimer.singleShot(0, self._on_post_show_init)
        except Exception:
            pass
        super().showEvent(event)

    def changeEvent(self, event):
        try:
            t = event.type()
            theme_ev = getattr(QEvent, 'ThemeChange', None)
            if t in {QEvent.ApplicationPaletteChange, QEvent.PaletteChange, QEvent.StyleChange, theme_ev}:
                self._request_theme_apply()
        except Exception:
            pass
        super().changeEvent(event)

    def set_node_item(self, node_item):
        self._node_item = node_item
        try:
            self.target_selector.set_node_item(node_item)
        except Exception:
            pass
        params = getattr(node_item, 'params', {}) or {}
        self._load_from_params(params)
        self._apply_title_with_card_id()

    def _apply_title_with_card_id(self):
        try:
            card_id = str(getattr(self._node_item, 'card_id', "") or "").strip()
            if card_id:
                self.setWindowTitle(f"{self._base_title} · ID:{card_id}")
        except Exception:
            pass

    def _load_from_params(self, params: dict):
        self._loading = True
        try:
            try:
                self.rec_range_edit.setText(str(params.get('识别范围', "") or ""))
            except Exception:
                pass
            # 这串坐标的坐标系 (客户区/屏幕): 老 .af 里没有, 留空让运行时按老规则推断。
            try:
                from mainapp.worker.capture.rect_space import PARAM_REC_SPACE, PARAM_IMG_SPACE
                self._rec_range_space = str(params.get(PARAM_REC_SPACE, "") or "")
                self._img_range_space = str(params.get(PARAM_IMG_SPACE, "") or "")
            except Exception:
                pass
            try:
                self.img_range_edit.setText(str(params.get('图片范围', "") or ""))
            except Exception:
                pass
            try:
                raw_mode = str(params.get('识图模式', '前台模式') or '前台模式')
            except Exception:
                raw_mode = '前台模式'
            try:
                idx = self.mode_combo.findText(lv(raw_mode))
            except Exception:
                idx = -1
            if idx >= 0:
                try:
                    self.mode_combo.setCurrentIndex(int(idx))
                except Exception:
                    pass
            try:
                thr_raw = params.get('批量截图阈值', None)
                thr_int = None
                try:
                    if thr_raw is not None and str(thr_raw).strip() != "":
                        thr_int = int(float(str(thr_raw).strip()))
                except Exception:
                    thr_int = None
                if thr_int is None:
                    thr_int = 10
                thr_int = max(1, min(50, int(thr_int)))
                self.batch_threshold_input.setValue(int(thr_int))
            except Exception:
                pass
            try:
                dur_raw = params.get('批量截图时长', None)
                dur_int = None
                try:
                    if dur_raw is not None and str(dur_raw).strip() != "":
                        dur_int = int(float(str(dur_raw).strip()))
                except Exception:
                    dur_int = None
                if dur_int is not None and dur_int > 0:
                    self.batch_duration_edit.setText(str(int(dur_int)))
                else:
                    self.batch_duration_edit.setText("")
            except Exception:
                pass
            try:
                shot_mode = str(params.get('截图模式', "") or "").strip()
                if shot_mode not in ('单张截图', '批量截图', 'YOLO模型'):
                    legacy_active = bool(params.get('批量截图启用', False))
                    if legacy_active:
                        shot_mode = '批量截图'
                    elif str(params.get('识别引擎', "") or "").strip() == 'YOLO模型':

                        shot_mode = 'YOLO模型'
                    else:
                        shot_mode = '单张截图'
                sm_idx = self.shot_mode_combo.findText(lv(shot_mode))
                if sm_idx >= 0:
                    self.shot_mode_combo.setCurrentIndex(sm_idx)
                self._batch_active = (shot_mode == '批量截图')
            except Exception:
                self._batch_active = False

            try:
                model_name = str(params.get('YOLO模型', "") or "").strip()
                if model_name:
                    self._refresh_yolo_models(select=model_name)
                conf_raw = params.get('YOLO置信度', None)
                try:
                    conf_int = int(float(str(conf_raw).strip())) if conf_raw not in (None, "") else 25
                except Exception:
                    conf_int = 25
                self.yolo_conf_spin.setValue(max(1, min(99, conf_int)))
                sel_classes = params.get('YOLO目标类别', [])
                if isinstance(sel_classes, list) and sel_classes:
                    sel = {str(c) for c in sel_classes}
                    lst = self.yolo_class_list
                    for i in range(lst.count()):
                        it = lst.item(i)
                        it.setCheckState(Qt.Checked if it.text() in sel
                                         else Qt.Unchecked)
            except Exception:
                pass

            for _key, _attr, _default in (
                ('YOLO显示类别框', 'yolo_show_box_cb', True),
                ('YOLO显示类名', 'yolo_show_name_cb', True),
                ('YOLO显示置信度', 'yolo_show_conf_cb', True),
                ('YOLO显示全部目标', 'yolo_show_all_cb', True),
                ('YOLO屏幕叠加', 'yolo_overlay_cb', True),
            ):
                try:
                    _w = getattr(self, _attr, None)
                    if _w is None:
                        continue
                    _raw = params.get(_key, None)
                    _val = bool(_default) if (_raw is None
                                              or str(_raw).strip() == "") \
                        else bool(_raw)
                    _w.setChecked(bool(_val))
                except Exception:
                    pass
            try:
                self._apply_engine_ui()
            except Exception:
                pass
            try:
                self.data_transfer_cb.setChecked(bool(params.get('参数传出', False)))
            except Exception:
                pass
            try:
                self.reverse_judge_cb.setChecked(bool(params.get('反向判断', False)))
            except Exception:
                pass
            try:
                self.transfer_rec_range_cb.setChecked(bool(params.get('传出识别范围', False)))
            except Exception:
                pass
            try:
                self.transfer_result_img_range_cb.setChecked(bool(params.get('传出结果图片范围', False)))
            except Exception:
                pass
            try:
                self.transfer_result_img_center_cb.setChecked(bool(params.get('传出结果图片中心位置', False)))
            except Exception:
                pass
            try:
                self.regex_click_cb.setChecked(bool(params.get('正则点击', False)))
            except Exception:
                pass
            try:
                _idx = self.regex_input_mode_combo.findText(
                    lv(str(params.get('正则点击输入模式', '前台模式') or '前台模式')))
                if _idx >= 0:
                    self.regex_input_mode_combo.setCurrentIndex(int(_idx))
            except Exception:
                pass
            try:
                self._set_regex_inject_options_for_input_mode(self._regex_input_mode())
                _idx = self.regex_inject_combo.findText(
                    lv(str(params.get('正则点击注入模型', '普通键鼠') or '普通键鼠')))
                if _idx >= 0:
                    self.regex_inject_combo.setCurrentIndex(int(_idx))
            except Exception:
                pass
            try:
                self._load_images_from_params(params)
            except Exception:
                pass
            try:
                self.target_selector.load_from_params(params)
            except Exception:
                pass
        finally:
            self._loading = False
        self._update_data_transfer_ui()
        self._update_regex_click_ui()
        try:
            self._apply_shot_mode_ui()
        except Exception:
            pass
        try:
            self._select_image(getattr(self, '_display_index', None))
        except Exception:
            pass

    def _ensure_stable_image_condition_index(self, params: dict) -> int:
        cur = 0
        try:
            cur = int(params.get('图片条件序号', 0) or 0)
        except Exception:
            cur = 0
        if cur >= 1:
            return int(cur)
        used = set()
        try:
            used |= set(self._scene_image_condition_indices() or set())
        except Exception:
            pass
        i = 1
        while True:
            if i not in used:
                try:
                    params['图片条件序号'] = int(i)
                except Exception:
                    pass
                return int(i)
            i += 1

    def _load_images_from_params(self, params: dict):
        raw = params.get('图片列表', [])
        if not isinstance(raw, list):
            raw = []
        imgs = []
        for it in list(raw or []):
            if not isinstance(it, dict):
                continue
            name = str(it.get('name', "") or "").strip()
            file_base = str(it.get('file_base', "") or "").strip()
            subfolder = str(it.get('subfolder', "") or "").strip()
            saved_path = str(it.get('saved_path', "") or "").strip()
            if subfolder not in ('单张截图', '批量截图'):
                subfolder = '单张截图'
            if not name:
                continue
            if not file_base:
                file_base = name
            item = {'name': name, 'file_base': file_base, 'subfolder': subfolder, 'saved_path': saved_path}
            if saved_path and os.path.exists(saved_path):
                try:
                    pm = QPixmap(saved_path)
                    if not pm.isNull():
                        item['pixmap'] = pm
                except Exception:
                    pass
            else:

                try:
                    found = _x5f2d(self._node_item, subfolder, file_base)
                    if found:
                        pm = QPixmap(found)
                        if not pm.isNull():
                            item['pixmap'] = pm
                            item['saved_path'] = found
                except Exception:
                    pass
            imgs.append(item)
        self._images = imgs
        self._selected_index = None
        self._selected_indices = set()
        self._display_index = 0 if imgs else None
        try:
            self._sync_names_edit_from_images()
        except Exception:
            pass
        try:
            self._rebuild_batch_canvas()
        except Exception:
            pass
        try:
            if imgs:
                self._set_single_preview(0)
            else:
                self._set_single_preview(None)
        except Exception:
            pass

    def _save_images_to_disk(self):

        ni = getattr(self, '_node_item', None)
        if ni is None:
            return
        try:
            ensure_card_image_storage(ni)
        except Exception:
            pass

        groups = {'单张截图': [], '批量截图': []}
        for it in list(getattr(self, '_images', []) or []):
            if not isinstance(it, dict):
                continue
            sub = str(it.get('subfolder', "") or "").strip()
            if sub in groups:
                groups[sub].append(it)

        for sub, items in groups.items():
            sub_dir = _card_subdir(ni, sub)
            try:
                os.makedirs(sub_dir, exist_ok=True)
            except Exception:
                continue
            for it in items:
                existing = str(it.get('saved_path', "") or "").strip()
                if existing and os.path.exists(existing):
                    continue
                pm = it.get('pixmap', None)
                if pm is None:
                    continue
                file_base = str(it.get('file_base', "") or "").strip()
                if not file_base:
                    file_base = self._generate_af_basename()
                path = ""
                for _ in range(40):
                    cand = os.path.join(sub_dir, f"{file_base}.png")
                    if not os.path.exists(cand):
                        path = cand
                        break
                    file_base = self._generate_af_basename()
                if not path:
                    ts = int(time.time() * 1000)
                    path = os.path.join(sub_dir, f"{file_base}_{ts}.png")
                ok = False
                try:
                    ok = bool(pm.save(path, 'PNG'))
                except Exception:
                    try:
                        ok = bool(pm.save(path))
                    except Exception:
                        ok = False
                if not ok:
                    continue
                try:
                    it['file_base'] = file_base
                    it['saved_path'] = path
                except Exception:
                    pass

        for sub in groups:
            sub_dir = _card_subdir(ni, sub)
            if not os.path.isdir(sub_dir):
                continue
            keep = set()
            for it in groups[sub]:
                sp = str(it.get('saved_path', "") or "").strip()
                if sp:
                    keep.add(os.path.normcase(os.path.abspath(sp)))
            try:
                for fn in os.listdir(sub_dir):
                    full = os.path.join(sub_dir, fn)
                    if not os.path.isfile(full):
                        continue
                    if os.path.normcase(os.path.abspath(full)) in keep:
                        continue
                    try:
                        os.remove(full)
                    except Exception:
                        pass
            except Exception:
                pass

    def _save_to_node(self):
        if bool(getattr(self, '_loading', False)):
            return
        ni = getattr(self, '_node_item', None)
        if ni is None:
            return
        params = getattr(ni, 'params', None)
        if params is None:
            try:
                ni.params = {}
            except Exception:
                return
        params = ni.params

        try:
            params['识别范围'] = str(self.rec_range_edit.text() or "")
        except Exception:
            pass
        # 坐标系一起存: 框选时有没有绑定窗口, 决定这串数字是客户区坐标还是屏幕坐标。
        # 不存的话运行时只能靠"现在有没有绑定窗口"猜 —— 先框选后绑定就必然错位。
        try:
            from mainapp.worker.capture.rect_space import PARAM_REC_SPACE, PARAM_IMG_SPACE
            _sp = str(getattr(self, '_rec_range_space', "") or "")
            if _sp:
                params[PARAM_REC_SPACE] = _sp
            else:
                params.pop(PARAM_REC_SPACE, None)
            _sp2 = str(getattr(self, '_img_range_space', "") or "")
            if _sp2:
                params[PARAM_IMG_SPACE] = _sp2
            else:
                params.pop(PARAM_IMG_SPACE, None)
        except Exception:
            pass
        try:
            params['图片范围'] = str(self.img_range_edit.text() or "")
        except Exception:
            pass
        try:
            params['识图模式'] = lv_rev(str(self.mode_combo.currentText() or ""), ['前台模式', '后台模式']) or '前台模式'
        except Exception:
            pass
        try:
            thr_val = int(self.batch_threshold_input.value())
            params['批量截图阈值'] = max(1, min(50, thr_val))
        except Exception:
            params['批量截图阈值'] = 10
        try:
            dur_text = str(self.batch_duration_edit.text() or "").strip()
            dur_int = 0
            if dur_text:
                try:
                    dur_int = max(1, int(dur_text))
                except Exception:
                    dur_int = 0
            params['批量截图时长'] = int(dur_int) if dur_int > 0 else ""
        except Exception:
            params['批量截图时长'] = ""

        mode_text = ""
        try:
            mode_text = str(self._shot_mode() or "").strip()
        except Exception:
            mode_text = ""
        if mode_text not in ('单张截图', '批量截图', 'YOLO模型'):
            try:
                mode_text = str(params.get('截图模式', "") or "").strip()
            except Exception:
                mode_text = ""
        if mode_text in ('单张截图', '批量截图', 'YOLO模型'):
            try:
                params['截图模式'] = mode_text
                self._batch_active = (mode_text == '批量截图')
            except Exception:
                pass

        try:
            if mode_text == 'YOLO模型':
                model_name = str(self.yolo_model_combo.currentData() or "")
                params['识别引擎'] = 'YOLO模型'
                params['YOLO模型'] = model_name
                params['YOLO目标类别'] = self._yolo_selected_classes()
                params['YOLO置信度'] = max(1, min(99, int(self.yolo_conf_spin.value())))
                _opts = self.yolo_display_options()
                params['YOLO显示类别框'] = bool(_opts.get('box'))
                params['YOLO显示类名'] = bool(_opts.get('name'))
                params['YOLO显示置信度'] = bool(_opts.get('conf'))
                params['YOLO显示全部目标'] = bool(_opts.get('all'))
                params['YOLO屏幕叠加'] = bool(_opts.get('overlay'))
            elif mode_text in ('单张截图', '批量截图'):
                params.pop('识别引擎', None)
                params.pop('YOLO模型', None)
                params.pop('YOLO目标类别', None)
                params.pop('YOLO置信度', None)
                params.pop('YOLO显示类别框', None)
                params.pop('YOLO显示类名', None)
                params.pop('YOLO显示置信度', None)
                params.pop('YOLO显示全部目标', None)
                params.pop('YOLO屏幕叠加', None)
        except Exception:
            pass
        try:
            params.pop('批量截图间隔', None)
        except Exception:
            pass
        try:
            params.pop('批量截图时间', None)
        except Exception:
            pass
        try:
            params.pop('批量截图帧率', None)
        except Exception:
            pass
        try:
            params.pop('批量截图启用', None)
        except Exception:
            pass

        try:
            params['参数传出'] = bool(self.data_transfer_cb.isChecked())
        except Exception:
            pass
        try:
            params['反向判断'] = bool(self.reverse_judge_cb.isChecked())
        except Exception:
            pass
        try:
            params['传出识别范围'] = bool(self.transfer_rec_range_cb.isChecked())
        except Exception:
            pass
        try:
            params['传出结果图片范围'] = bool(self.transfer_result_img_range_cb.isChecked())
        except Exception:
            pass
        try:
            params['传出结果图片中心位置'] = bool(self.transfer_result_img_center_cb.isChecked())
        except Exception:
            pass
        # 正则点击: 命中即在结果中心点一下 (执行侧 input_actions 走鼠标单击那条路)
        try:
            params['正则点击'] = bool(self.regex_click_cb.isChecked())
        except Exception:
            pass
        try:
            params['正则点击输入模式'] = self._regex_input_mode()
        except Exception:
            pass
        try:
            params['正则点击注入模型'] = self._regex_inject_mode()
        except Exception:
            pass

        imgs_out = []
        for it in list(getattr(self, '_images', []) or []):
            if not isinstance(it, dict):
                continue
            try:
                name = str(it.get('name', "") or "")
            except Exception:
                name = ""
            try:
                file_base = str(it.get('file_base', "") or "")
            except Exception:
                file_base = ""
            try:
                subfolder = str(it.get('subfolder', "") or "").strip()
            except Exception:
                subfolder = ""
            if subfolder not in ('单张截图', '批量截图'):
                subfolder = '单张截图'
            try:
                saved_path = str(it.get('saved_path', "") or "").strip()
            except Exception:
                saved_path = ""
            if name:
                imgs_out.append({
                    'name': name,
                    'file_base': file_base,
                    'subfolder': subfolder,
                    'saved_path': saved_path,
                })
        try:
            params['图片列表'] = imgs_out
        except Exception:
            pass

        try:
            params['图片存储子文件夹'] = card_folder_name(ni)
        except Exception:
            pass
        try:
            self.target_selector.save_to_params(params)
        except Exception:
            pass

        try:
            ni.update()
        except Exception:
            pass

    def keyPressEvent(self, event):
        try:
            if event is not None and event.key() == Qt.Key_Backspace:
                fw = None
                try:
                    fw = QApplication.focusWidget()
                except Exception:
                    fw = None
                if isinstance(fw, (QLineEdit, QComboBox, QSlider)):
                    return super().keyPressEvent(event)
                idx = getattr(self, '_selected_index', None)
                if idx is None:
                    return super().keyPressEvent(event)
                try:
                    self._delete_image(int(idx))
                except Exception:
                    return super().keyPressEvent(event)
                try:
                    event.accept()
                except Exception:
                    pass
                return
        except Exception:
            pass
        return super().keyPressEvent(event)

    def eventFilter(self, obj, event):
        try:
            if (
                event is not None
                and event.type() == QEvent.KeyPress
                and isinstance(obj, QLineEdit)
                and int(event.key()) in {Qt.Key_Return, Qt.Key_Enter}
            ):
                try:
                    event.accept()
                except Exception:
                    pass
                return True
            if event is not None and event.type() == QEvent.Resize:
                pv = getattr(self, 'preview_scroll', None)
                pv_vp = pv.viewport() if pv is not None else None
                if obj is pv_vp:
                    try:
                        self._update_preview_placeholder_geometry()
                    except Exception:
                        pass
                    try:
                        self._refresh_single_preview_scaled()
                    except Exception:
                        pass
                    return False
                bv = getattr(self, 'batch_scroll', None)
                bv_vp = bv.viewport() if bv is not None else None
                if obj is bv_vp:
                    try:
                        self._refresh_batch_preview_scaled()
                    except Exception:
                        pass
                    return False
            if event is not None and event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
                pv = getattr(self, 'preview_scroll', None)
                pv_vp = pv.viewport() if pv is not None else None
                if obj is getattr(self, 'batch_canvas', None) or obj is pv_vp:
                    self._select_image(None)
                    return True
        except Exception:
            pass
        return super().eventFilter(obj, event)

    def closeEvent(self, event):
        try:
            self._stop_batch_capture()
        except Exception:
            pass
        try:
            sess = getattr(self, '_pick_session', None)
            if sess is not None:
                try:
                    sess.stop()
                except Exception:
                    pass
                self._pick_session = None
        except Exception:
            pass
        super().closeEvent(event)

    def _with_default_single_shot_similarity(self, name):
        # 单张截图的新模板默认容差 = 90 (容差编码在名字后缀 "-N" 里, 没后缀按 100)。
        # 命名框里已经写了 "-N" 的照用户的意思, 不覆盖。
        try:
            s = str(name or "").strip()
            if not s:
                return name
            if '-' in s:
                _tail = s.rsplit('-', 1)[1].strip()
                if _tail.isdigit():
                    return s
            return f"{s}{'-'}90"
        except Exception:
            return name

    def _scene_image_condition_indices(self) -> set[int]:
        used = set()
        ni = getattr(self, '_node_item', None)
        if ni is None or not hasattr(ni, 'scene'):
            return used
        sc = None
        try:
            sc = ni.scene()
        except Exception:
            sc = None
        if sc is None:
            return used
        wf = ""
        try:
            wf = str(getattr(ni, 'workflow_name', "") or "").strip()
        except Exception:
            wf = ""
        try:
            nodes = list(getattr(sc, 'nodes', {}).values())
        except Exception:
            nodes = []
        for n in list(nodes or []):
            if n is None:
                continue
            if wf:
                try:
                    if str(getattr(n, 'workflow_name', "") or "").strip() != wf:
                        continue
                except Exception:
                    pass
            try:
                spec_name = str(getattr(getattr(n, 'spec', None), 'name', "") or "")
            except Exception:
                spec_name = ""
            if spec_name == '图片':
                try:
                    v = int((getattr(n, 'params', {}) or {}).get('图片条件序号', 0) or 0)
                except Exception:
                    v = 0
                if v >= 1:
                    used.add(int(v))
                continue
            if spec_name != '组合':
                continue
            params = getattr(n, 'params', {}) or {}
            titles = params.get('成员', [])
            settings = params.get('成员设置', [])
            if not isinstance(titles, list) or not isinstance(settings, list):
                continue
            for title, mp in zip(list(titles), list(settings)):
                if str(title or "") != '图片':
                    continue
                if not isinstance(mp, dict):
                    continue
                try:
                    v = int(mp.get('图片条件序号', 0) or 0)
                except Exception:
                    v = 0
                if v >= 1:
                    used.add(int(v))
        return used


def ensure_image_condition_storage(host_node_item, member_params: dict | None = None, reserved_indices: set[int] | None = None) -> str:
    if host_node_item is None:
        return ""
    try:
        wf = str(getattr(host_node_item, 'workflow_name', "") or "").strip()
    except Exception:
        wf = ""
    if not wf:
        try:
            sc = host_node_item.scene() if hasattr(host_node_item, 'scene') else None
            wf = str(getattr(sc, 'active_workflow_name', "") or "").strip() if sc is not None else ""
        except Exception:
            wf = ""
    wf = wf if wf else '未命名工作流'

    params = member_params
    if not isinstance(params, dict):
        try:
            params = getattr(host_node_item, 'params', None)
        except Exception:
            params = None
    if params is None:
        try:
            host_node_item.params = {}
            params = host_node_item.params
        except Exception:
            return ""
    if not isinstance(params, dict):
        try:
            params = dict(params)
        except Exception:
            params = {}

    cur = 0
    try:
        cur = int(params.get('图片条件序号', 0) or 0)
    except Exception:
        cur = 0

    used = set(int(x) for x in list(reserved_indices or set()) if int(x) >= 1)
    try:
        sc = host_node_item.scene() if hasattr(host_node_item, 'scene') else None
    except Exception:
        sc = None
    if sc is not None:
        try:
            nodes = list(getattr(sc, 'nodes', {}).values())
        except Exception:
            nodes = []
        for n in list(nodes or []):
            if n is None:
                continue
            try:
                if str(getattr(n, 'workflow_name', "") or "").strip() != wf:
                    continue
            except Exception:
                pass
            try:
                spec_name = str(getattr(getattr(n, 'spec', None), 'name', "") or "")
            except Exception:
                spec_name = ""
            if spec_name == '图片':
                try:
                    v = int((getattr(n, 'params', {}) or {}).get('图片条件序号', 0) or 0)
                except Exception:
                    v = 0
                if v >= 1:
                    used.add(int(v))
                continue
            if spec_name != '组合':
                continue
            comp_params = getattr(n, 'params', {}) or {}
            titles = comp_params.get('成员', [])
            settings = comp_params.get('成员设置', [])
            if not isinstance(titles, list) or not isinstance(settings, list):
                continue
            for title, mp in zip(list(titles), list(settings)):
                if str(title or "") != '图片':
                    continue
                if not isinstance(mp, dict):
                    continue
                try:
                    v = int(mp.get('图片条件序号', 0) or 0)
                except Exception:
                    v = 0
                if v >= 1:
                    used.add(int(v))

    if cur < 1:
        i = 1
        while i in used:
            i += 1
        cur = i
        try:
            params['图片条件序号'] = int(cur)
        except Exception:
            pass

    try:
        if hasattr(host_node_item, 'update'):
            host_node_item.update()
    except Exception:
        pass
    return ""

def show_image_recognition_editor(view, node_item):
    if view is None or node_item is None:
        return
    try:
        from mainapp.zujian.dialog_behavior import close_all_card_editors
        close_all_card_editors(view)
    except Exception:
        pass
    dlg = ImageRecognitionSettingsDialog(parent=view.window() or view, node_item=node_item)
    try:
        dlg.setAttribute(Qt.WA_DeleteOnClose, True)
    except Exception:
        pass
    try:
        view._image_recognition_editor = dlg
    except Exception:
        pass
    try:
        from mainapp.zujian.dialog_behavior import position_editor_inside_view
        position_editor_inside_view(view, dlg)
    except Exception:
        pass
    try:
        host = view.window()
        if host is not None and hasattr(host, 'register_follow_window'):
            host.register_follow_window(dlg)
    except Exception:
        pass
    dlg.show()
    try:
        dlg.raise_()
    except Exception:
        pass
