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


class _xeb53:
    

    def __init__(self, text: str, global_pos):
        self._container = QWidget()
        self._container.setWindowFlags(Qt.ToolTip | Qt.FramelessWindowHint)
        self._container.setAttribute(Qt.WA_TranslucentBackground)
        self._container.setAttribute(Qt.WA_ShowWithoutActivating, True)

        layout = QVBoxLayout(self._container)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(0)

        self._label = QLabel(text)
        self._label.setWordWrap(False)
        self._label.setStyleSheet(
            'QLabel {  background: rgba(255, 248, 220, 235);  color: #5D4037;  padding: 8px 14px;  border-radius: 8px;  border: 1px solid #E8D5A3;  font-size: 10pt;}'
        )
        layout.addWidget(self._label)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(0, 0, 0, 80))
        self._container.setGraphicsEffect(shadow)

        fm = QFontMetrics(self._label.font())
        lines = str(text or "").split('\n')
        max_w = 0
        for line in lines:


            w = int(fm.boundingRect(line).width())
            if w > max_w:
                max_w = w
        label_w = max_w + 28 + 2 + 6
        self._label.setFixedWidth(int(label_w))

        self._container.adjustSize()
        self._container.move(QPoint(int(global_pos.x()) - 12, int(global_pos.y()) - 12))
        self._container.show()

    def update_position(self, global_pos):
        try:
            self._container.move(QPoint(int(global_pos.x()) - 12, int(global_pos.y()) - 12))
        except Exception:
            pass

    def destroy(self):
        try:
            self._container.hide()
            self._container.deleteLater()
        except Exception:
            pass






_COMBO_POPUP_ITEM_PAD_V = 4
_COMBO_POPUP_ITEM_PAD_H = 12


class _xf3a9(QStyledItemDelegate):
    






    def __init__(self, pad_v: int = 4, pad_h: int = 12, parent=None):
        super().__init__(parent)
        self._pad_v = int(pad_v)
        self._pad_h = int(pad_h)

    def sizeHint(self, option, index):
        s = super().sizeHint(option, index)
        try:
            return QSize(int(s.width()) + 2 * int(self._pad_h),
                         int(s.height()) + 2 * int(self._pad_v))
        except Exception:
            return s


class _ArrowComboBox(QComboBox):
    #: 主题样式表里已经有箭头图片时置 True —— 这时 paintEvent 不再自绘,
    #: 否则会和样式表的箭头叠成"两个箭头"(看起来偏粗/错位)。
    use_stylesheet_arrow = False

    def __init__(self, parent=None):
        super().__init__(parent)
        self._arrow_color = None
        self._popup_pad_v = int(_COMBO_POPUP_ITEM_PAD_V)
        self._popup_pad_h = int(_COMBO_POPUP_ITEM_PAD_H)
        try:

            self.setItemDelegate(_xf3a9(
                self._popup_pad_v, self._popup_pad_h, self))
        except Exception:
            pass

    def set_arrow_color(self, color: QColor | None):
        self._arrow_color = QColor(color) if color is not None else None
        try:
            self.update()
        except Exception:
            pass







    def showPopup(self):
        super().showPopup()
        try:
            self._fix_popup_geometry()
        except Exception:
            pass

    def _fix_popup_geometry(self):
        view = self.view()
        if view is None:
            return
        try:
            container = view.window()
        except Exception:
            container = None
        if container is None or container is self:
            return
        rows = int(self.count())
        try:
            rows = min(rows, max(1, int(self.maxVisibleItems())))
        except Exception:
            pass
        if rows <= 0:
            return
        try:
            row_h = int(view.sizeHintForRow(0) or 0)
        except Exception:
            row_h = 0
        if row_h <= 0:
            try:
                row_h = int(view.fontMetrics().height())
            except Exception:
                row_h = 16


        if int(row_h) <= 0:
            row_h = 16
        if not isinstance(view.itemDelegate(), _xf3a9):
            row_h = int(row_h) + 2 * int(getattr(self, '_popup_pad_v', 0) or 0)
        try:
            frame = int(view.frameWidth() or 0) * 2
        except Exception:
            frame = 2
        need_h = int(row_h) * int(rows) + int(frame) + 2
        try:
            col_w = int(view.sizeHintForColumn(0) or 0)
            if not isinstance(view.itemDelegate(), _xf3a9):
                col_w += 2 * int(getattr(self, '_popup_pad_h', 0) or 0)
            need_w = max(int(self.width()), int(col_w) + int(frame) + 2)
        except Exception:
            need_w = int(self.width())

        scr_geo = None
        try:
            scr = self.screen() or QGuiApplication.primaryScreen()
            if scr is not None:
                scr_geo = scr.availableGeometry()
        except Exception:
            scr_geo = None
        if scr_geo is not None:
            try:
                avail_h = max(80, int(scr_geo.height()) - 24)
                need_h = min(int(need_h), int(avail_h))
            except Exception:
                pass
        try:
            g = container.geometry()
        except Exception:
            return
        new_w = int(max(g.width(), need_w))
        new_h = int(max(g.height(), need_h))
        new_x = int(g.x())
        new_y = int(g.y())
        if scr_geo is not None:
            try:
                if new_y + new_h > int(scr_geo.bottom()):
                    new_y = max(int(scr_geo.top()), int(scr_geo.bottom()) - new_h)
                if new_x + new_w > int(scr_geo.right()):
                    new_x = max(int(scr_geo.left()), int(scr_geo.right()) - new_w)
                if new_x < int(scr_geo.left()):
                    new_x = int(scr_geo.left())
                if new_y < int(scr_geo.top()):
                    new_y = int(scr_geo.top())
            except Exception:
                pass
        if (new_w, new_h, new_x, new_y) == (int(g.width()), int(g.height()),
                                            int(g.x()), int(g.y())):
            return
        try:
            container.setGeometry(int(new_x), int(new_y), int(new_w), int(new_h))
        except Exception:
            pass

    def paintEvent(self, event):
        super().paintEvent(event)
        if getattr(self, "use_stylesheet_arrow", False):
            return
        try:
            opt = QStyleOptionComboBox()
            try:
                self.initStyleOption(opt)
            except Exception:
                pass
            r = self.style().subControlRect(QStyle.CC_ComboBox, opt, QStyle.SC_ComboBoxArrow, self)
            if not r.isValid():
                return
            c = self._arrow_color
            if c is None:
                try:
                    c = self.palette().color(QPalette.ButtonText)
                except Exception:
                    return
            try:
                is_popup_open = bool(self.view().isVisible())
            except Exception:
                is_popup_open = False
            try:
                is_active = bool(self.hasFocus()) or bool(is_popup_open)
            except Exception:
                is_active = bool(is_popup_open)
            if is_active:
                try:
                    factor = 120 if is_popup_open else 115
                    if c.lightness() > 128:
                        c = c.darker(factor)
                    else:
                        c = c.lighter(factor)
                except Exception:
                    pass
            painter = QPainter(self)
            try:
                painter.setRenderHint(QPainter.Antialiasing, True)
                painter.setPen(Qt.NoPen)
                painter.setBrush(c)
                s = max(1, min(int(r.width()), int(r.height())))
                half = max(3, int(s * 0.22))
                height = max(2, int(s * 0.18))
                cx = int(r.center().x())
                cy = int(r.center().y())
                pts = QPolygon(
                    [
                        QPoint(cx - half, cy - max(1, height // 2)),
                        QPoint(cx + half, cy - max(1, height // 2)),
                        QPoint(cx, cy + height),
                    ]
                )
                painter.drawPolygon(pts)
            finally:
                try:
                    painter.end()
                except Exception:
                    pass
        except Exception:
            pass


class _xf7d4(QLabel):
    def __init__(self, owner, image_index=None, parent=None, object_name=""):
        super().__init__("", parent)
        self._owner = owner
        self._image_index = image_index
        if object_name:
            try:
                self.setObjectName(object_name)
            except Exception:
                pass
        try:
            self.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        except Exception:
            pass

    def set_image_index(self, idx):
        self._image_index = idx

    def image_index(self):
        return self._image_index

    def mousePressEvent(self, event):
        try:
            if event.button() == Qt.LeftButton:
                self._owner._select_image_by_label(self)
                try:
                    event.accept()
                except Exception:
                    pass
                return
        except Exception:
            pass
        return super().mousePressEvent(event)

    def contextMenuEvent(self, event):
        try:
            try:
                self._owner._select_image_by_label(self)
            except Exception:
                pass
            self._owner._show_image_context_menu(self, event.globalPos())
            return
        except Exception:
            pass
        return super().contextMenuEvent(event)


class _x52ac(QFrame):
    


    BORDER_W = 2
    clicked = Signal(int)

    def __init__(self, idx: int, owner, side: int = 50, parent=None):
        super().__init__(parent)
        self._idx = int(idx)
        self._owner = owner
        self._side = max(20, int(side))
        self.setObjectName('BatchCell')
        try:
            self.setFrameShape(QFrame.NoFrame)
        except Exception:
            pass
        try:
            self.setFixedSize(self._side, self._side)
        except Exception:
            pass
        try:
            self.setProperty('selected', False)
        except Exception:
            pass
        try:
            self.setProperty('empty', True)
        except Exception:
            pass
        self._img_lab = QLabel(self)
        try:
            self._img_lab.setAlignment(Qt.AlignCenter)
            self._img_lab.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            self._img_lab.setGeometry(self.BORDER_W, self.BORDER_W,
                                      self._side - 2 * self.BORDER_W,
                                      self._side - 2 * self.BORDER_W)
        except Exception:
            pass
        self._empty_text = ""

    def mousePressEvent(self, event):
        try:
            if event is not None and event.button() == Qt.LeftButton:
                real_idx = int(self._idx)
                try:
                    real_idx = int(self.image_index())
                except Exception:
                    pass
                try:
                    self.clicked.emit(int(real_idx))
                except Exception:
                    pass
                try:
                    event.accept()
                except Exception:
                    pass
                return
        except Exception:
            pass
        try:
            super().mousePressEvent(event)
        except Exception:
            pass

    def set_empty_text(self, text: str):
        self._empty_text = str(text or "")
        try:
            if self.property('empty'):
                self._img_lab.setText(self._empty_text)
                self._img_lab.setAlignment(Qt.AlignCenter)
        except Exception:
            pass

    def set_image_index(self, idx: int):
        self._idx = int(idx)

    def image_index(self) -> int:
        return self._idx

    def set_pixmap(self, pm):
        try:
            self.setProperty('empty', False)
        except Exception:
            pass
        try:
            self._img_lab.setText("")
        except Exception:
            pass
        if pm is None:
            return
        try:
            iw = max(1, int(pm.width() or 1))
            ih = max(1, int(pm.height() or 1))
            avail = max(1, self._side - 2 * self.BORDER_W)
            scaled = pm.scaled(avail, avail, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self._img_lab.setPixmap(scaled)
        except Exception:
            pass

    def clear_image(self):
        try:
            self._img_lab.clear()
            self._img_lab.setText(self._empty_text)
        except Exception:
            pass
        try:
            self.setProperty('empty', True)
        except Exception:
            pass

    def set_selected(self, selected: bool):
        try:
            self.setProperty('selected', bool(selected))
            self.style().unpolish(self)
            self.style().polish(self)
        except Exception:
            pass

    def mousePressEvent(self, event):
        try:
            is_empty = bool(self.property('empty'))
        except Exception:
            is_empty = False
        if is_empty:
            try:
                event.accept()
            except Exception:
                pass
            return
        try:
            btn = event.button()
            mods = QApplication.keyboardModifiers()
            if btn == Qt.LeftButton:
                if mods & Qt.ControlModifier:
                    self._owner._toggle_image_selection(int(self._idx))
                else:
                    self._owner._select_only(int(self._idx))
                try:
                    event.accept()
                except Exception:
                    pass
                return
            if btn == Qt.RightButton:
                self._owner._on_batch_cell_right_clicked(int(self._idx), event.globalPos())
                try:
                    event.accept()
                except Exception:
                    pass
                return
        except Exception:
            pass
        return super().mousePressEvent(event)


class ImageRecognitionSettingsDialog(QDialog):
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


        target_group = QGroupBox(L('dlg_target_window'))
        target_layout = QVBoxLayout()
        target_layout.setContentsMargins(8, 8, 8, 8)
        target_layout.setSpacing(6)
        self.target_selector = WindowTargetSelector()
        self.target_selector.setup(
            position_keys=['识别范围', '图片范围', '图片列表'],
            has_data_callback=self._has_position_data,
            clear_callback=self._clear_position_controls,
            dirty_callback=lambda: mark_dirty(self),
            align_ref=lambda: self.screenshot_btn,
        )
        target_layout.addWidget(self.target_selector)
        target_group.setLayout(target_layout)
        root.addWidget(target_group)

        try:
            self.target_selector.checkbox.toggled.connect(
                lambda _=False: self._update_whole_window_btn_state())
            self.target_selector.combo.currentIndexChanged.connect(
                lambda _=0: self._update_whole_window_btn_state())
        except Exception:
            pass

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


        self._top_mode_row = QHBoxLayout()
        self._top_mode_row.setContentsMargins(0, 0, 0, 0)
        self._top_mode_row.setSpacing(6)
        mode_lab = QLabel(L('dlg_img_shot_mode'))
        mode_lab.setFixedWidth(60)
        self.shot_mode_combo = _ArrowComboBox()
        self.shot_mode_combo.addItems([lv(x) for x in ['单张截图', '批量截图', 'YOLO模型']])
        self.shot_mode_combo.setFixedWidth(120)
        try:
            self.shot_mode_combo.setToolTip(L('dlg_img_shot_mode_yolo_tip'))
        except Exception:
            pass
        self._top_mode_row.addWidget(mode_lab)
        self._top_mode_row.addWidget(self.shot_mode_combo)



        self.whole_window_btn = QPushButton(L('yl_cap_region_full'))
        self.whole_window_btn.setFixedWidth(72)
        self.whole_window_btn.setFixedHeight(28)
        try:
            self.whole_window_btn.setToolTip(L('dlg_img_whole_window_tip'))
        except Exception:
            pass
        self.pick_range_btn = QPushButton(L('dlg_range'))
        # 宽度按文案自适应: 挂上快捷键后缀以后是「范围（Ctrl+Shift+F12）」这种长
        # 文案, 固定 72 会被切掉; 72 = 老设计宽, 只当最小宽度。
        self.pick_range_btn.setMinimumWidth(72)
        self.pick_range_btn.setFixedHeight(28)
        self.screenshot_btn = QPushButton(L('dlg_img_screenshot'))
        self.screenshot_btn.setMinimumWidth(72)
        self.screenshot_btn.setFixedHeight(28)


        self._top_mode_row.addStretch(1)
        self._top_mode_row.addWidget(self.whole_window_btn)
        self._top_mode_row.addWidget(self.pick_range_btn)
        self._top_mode_row.addWidget(self.screenshot_btn)





        self._top_row_container = QWidget()
        _top_row_wrap = QHBoxLayout()
        _top_row_wrap.setContentsMargins(0, 0, 0, 0)
        _top_row_wrap.setSpacing(0)
        _top_row_wrap.addLayout(self._top_mode_row)
        self._top_row_container.setLayout(_top_row_wrap)
        try:
            self._top_row_container.setMaximumWidth(int(content_w))
        except Exception:
            pass
        shot_layout.addWidget(self._top_row_container)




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
        self.batch_start_btn = QPushButton(L('dlg_start'))
        try:
            self.batch_start_btn.setCheckable(True)
        except Exception:
            pass
        try:
            self.batch_start_btn.setMinimumWidth(72)
        except Exception:
            pass
        try:
            # 文案要带快捷键后缀 (开始（F10） / 停止（F10）), 所以走统一那支方法。
            self.batch_start_btn.toggled.connect(
                lambda _on=False: self._update_batch_start_btn_text())
        except Exception:
            pass


        batch_row.addWidget(self.batch_start_btn, 0, Qt.AlignRight | Qt.AlignVCenter)
        shot_layout.addWidget(self._batch_row_container)


        self._progress_container = QWidget()
        progress_row = QHBoxLayout(self._progress_container)
        progress_row.setContentsMargins(0, 0, 0, 0)
        progress_row.setSpacing(6)
        self.progress_label = QLabel(L('dlg_img_preparing'))
        try:
            self.progress_label.setFixedWidth(96)
        except Exception:
            pass
        progress_row.addWidget(self.progress_label, 0, Qt.AlignLeft | Qt.AlignVCenter)
        self.progress_bar = QProgressBar()
        try:
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(0)
            self.progress_bar.setFixedHeight(16)
            self.progress_bar.setTextVisible(True)
        except Exception:
            pass
        progress_row.addWidget(self.progress_bar, 1)
        try:
            self._progress_container.setVisible(False)
        except Exception:
            pass
        shot_layout.addWidget(self._progress_container)

        rec_row = QHBoxLayout()
        rec_row.setContentsMargins(0, 0, 0, 0)
        rec_row.setSpacing(6)
        rec_lab = QLabel(L('dlg_rec_range'))
        rec_lab.setFixedWidth(60)
        self.rec_range_edit = QLineEdit()
        try:
            self.rec_range_edit.setPlaceholderText('x,y,w,h')
        except Exception:
            pass
        rec_row.addWidget(rec_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        try:
            self.rec_range_edit.setFixedWidth(content_w - 66)
        except Exception:
            pass
        rec_row.addWidget(self.rec_range_edit, 0, Qt.AlignLeft | Qt.AlignVCenter)
        rec_row.addStretch(1)
        shot_layout.addLayout(rec_row)


        self._rec_range_label = rec_lab
        self._shot_row_labels = []

        img_row = QHBoxLayout()
        img_row.setContentsMargins(0, 0, 0, 0)
        img_row.setSpacing(6)
        img_lab = QLabel(L('dlg_img_range'))
        img_lab.setFixedWidth(60)
        self.img_range_edit = QLineEdit()
        try:
            self.img_range_edit.setPlaceholderText('x,y,w,h')
        except Exception:
            pass
        img_row.addWidget(img_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        try:
            self.img_range_edit.setFixedWidth(content_w - 66)
        except Exception:
            pass
        img_row.addWidget(self.img_range_edit, 0, Qt.AlignLeft | Qt.AlignVCenter)
        img_row.addStretch(1)
        shot_layout.addLayout(img_row)
        self._shot_row_labels.append(img_lab)

        name_row = QHBoxLayout()
        name_row.setContentsMargins(0, 0, 0, 0)
        name_row.setSpacing(6)
        name_lab = QLabel(L('dlg_img_name'))
        name_lab.setFixedWidth(60)
        self.image_names_edit = QLineEdit()
        try:
            self.image_names_edit.setPlaceholderText(L('dlg_img_names_ph'))
        except Exception:
            pass
        name_row.addWidget(name_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        try:
            self.image_names_edit.setFixedWidth(content_w - 66)
        except Exception:
            pass
        name_row.addWidget(self.image_names_edit, 0, Qt.AlignLeft | Qt.AlignVCenter)
        name_row.addStretch(1)
        shot_layout.addLayout(name_row)
        self._shot_row_labels.append(name_lab)

        preview_lab = QLabel(L('dlg_img_preview'))
        self.preview_lab = preview_lab
        shot_layout.addWidget(preview_lab, 0, Qt.AlignLeft)
        preview_row = QHBoxLayout()
        preview_row.setContentsMargins(0, 0, 0, 0)
        preview_row.setSpacing(8)

        self.preview_frame = QFrame()
        self.preview_frame.setObjectName('PreviewFrameSingle')
        try:
            self.preview_frame.setFrameShape(QFrame.NoFrame)
        except Exception:
            pass
        preview_layout = QVBoxLayout()
        preview_layout.setContentsMargins(6, 6, 6, 6)
        preview_layout.setSpacing(0)
        self.preview_label = _xf7d4(self, image_index=None, object_name='SingleImage')
        self.preview_label.setText(L('dlg_img_no_preview'))
        try:
            self.preview_label.setProperty('placeholder', True)
        except Exception:
            pass
        try:
            self.preview_label.setAlignment(Qt.AlignCenter)
        except Exception:
            pass
        try:
            self.preview_label.setWordWrap(True)
        except Exception:
            pass
        self.preview_scroll = QScrollArea()
        try:
            self.preview_scroll.setWidgetResizable(False)
            self.preview_scroll.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        except Exception:
            pass
        try:
            self.preview_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            self.preview_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        except Exception:
            pass
        try:
            self.preview_scroll.setFrameShape(QFrame.NoFrame)
        except Exception:
            pass
        try:
            self.preview_scroll.setFixedSize(preview_panel_w - 12, preview_panel_h - 12)
        except Exception:
            pass
        self.preview_label.setMinimumSize(1, 1)
        self.preview_scroll.setWidget(self.preview_label)
        try:
            self.preview_scroll.viewport().installEventFilter(self)
        except Exception:
            pass
        preview_layout.addWidget(self.preview_scroll)
        self.preview_frame.setLayout(preview_layout)
        self.preview_frame.setFixedSize(preview_panel_w, preview_panel_h)
        preview_row.addWidget(self.preview_frame, 0, Qt.AlignLeft)
        try:
            QTimer.singleShot(0, self._update_preview_placeholder_geometry)
        except Exception:
            pass

        self._batch_panel_w = int(preview_panel_w)
        self._batch_panel_h = int(preview_panel_h)

        self.batch_frame = QFrame()
        self.batch_frame.setObjectName('PreviewFrameBatch')
        try:
            self.batch_frame.setFrameShape(QFrame.NoFrame)
        except Exception:
            pass

        batch_layout = QVBoxLayout()
        batch_layout.setContentsMargins(6, 6, 6, 6)
        batch_layout.setSpacing(0)

        self.batch_scroll = QScrollArea()
        self.batch_scroll.setObjectName('BatchPreviewScroll')
        try:
            self.batch_scroll.setWidgetResizable(True)
            self.batch_scroll.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        except Exception:
            pass
        try:
            self.batch_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            self.batch_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        except Exception:
            pass
        try:
            self.batch_scroll.setFrameShape(QFrame.NoFrame)
        except Exception:
            pass
        try:
            self.batch_scroll.setFixedSize(preview_panel_w - 12, preview_panel_h - 12)
        except Exception:
            pass

        self.batch_canvas = QFrame()
        self.batch_canvas.setObjectName('BatchPreviewCanvas')
        self.batch_grid = QGridLayout()
        self.batch_grid.setContentsMargins(6, 6, 6, 6)
        self.batch_grid.setSpacing(6)
        self.batch_canvas.setLayout(self.batch_grid)
        try:
            self.batch_scroll.setWidgetResizable(False)
        except Exception:
            pass
        self.batch_scroll.setWidget(self.batch_canvas)
        try:
            self.batch_canvas.installEventFilter(self)
        except Exception:
            pass
        try:
            self.batch_scroll.viewport().installEventFilter(self)
        except Exception:
            pass
        batch_layout.addWidget(self.batch_scroll)
        self.batch_frame.setLayout(batch_layout)
        self.batch_frame.setFixedSize(preview_panel_w, preview_panel_h)

        preview_row.addWidget(self.batch_frame, 0, Qt.AlignLeft)
        preview_row.addStretch(1)

        shot_layout.addLayout(preview_row)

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
        yclass_row = QHBoxLayout()
        yclass_row.setSpacing(6)
        self.yolo_class_list = QListWidget()
        self.yolo_class_list.setSelectionMode(QAbstractItemView.NoSelection)
        self.yolo_class_list.setMaximumHeight(96)
        try:
            self.yolo_class_list.setMinimumWidth(150)
        except Exception:
            pass
        self.yolo_class_label = QLabel(L('dlg_img_yolo_any'))
        self.yolo_class_label.setWordWrap(True)
        yclass_row.addWidget(self.yolo_class_list, 1)
        yclass_row.addWidget(self.yolo_class_label)
        yclass_row.setAlignment(self.yolo_class_label, Qt.AlignTop)
        yl.addRow(L('dlg_img_yolo_classes'), yclass_row)



        self.yolo_show_box_cb = QCheckBox(L('dlg_img_yolo_show_box'))
        self.yolo_show_name_cb = QCheckBox(L('dlg_img_yolo_show_name'))
        self.yolo_show_conf_cb = QCheckBox(L('dlg_img_yolo_show_conf'))
        self.yolo_show_all_cb = QCheckBox(L('dlg_img_yolo_show_all'))
        self.yolo_overlay_cb = QCheckBox(L('dlg_img_yolo_overlay'))
        try:
            self.yolo_overlay_cb.setToolTip(L('dlg_img_yolo_overlay_tip'))
        except Exception:
            pass


        for _cb, _on in ((self.yolo_show_box_cb, True),
                         (self.yolo_show_name_cb, True),
                         (self.yolo_show_conf_cb, True),
                         (self.yolo_show_all_cb, True),
                         (self.yolo_overlay_cb, True)):
            try:
                _cb.setChecked(bool(_on))
            except Exception:
                pass
        show_row = QHBoxLayout()
        show_row.setSpacing(10)
        for _cb in (self.yolo_show_box_cb, self.yolo_show_name_cb,
                    self.yolo_show_conf_cb):
            show_row.addWidget(_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)
        show_row.addStretch(1)
        yl.addRow(L('dlg_img_yolo_display'), show_row)
        show_row2 = QHBoxLayout()
        show_row2.setSpacing(10)
        for _cb in (self.yolo_show_all_cb, self.yolo_overlay_cb):
            show_row2.addWidget(_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)
        show_row2.addStretch(1)
        yl.addRow("", show_row2)
        engine_layout.addWidget(self.yolo_widget)
        engine_group.setLayout(engine_layout)
        try:


            engine_group.setSizePolicy(QSizePolicy.Preferred,
                                       QSizePolicy.Maximum)
        except Exception:
            pass
        self.engine_group = engine_group
        root.addWidget(engine_group)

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

        data_group = QGroupBox(L('dlg_img_data_group'))
        try:
            data_group.setMinimumWidth(group_w)
        except Exception:
            pass
        self.data_group = data_group
        data_layout = QVBoxLayout()
        data_layout.setContentsMargins(8, 8, 8, 8)
        data_layout.setSpacing(6)

        self.data_transfer_cb = QCheckBox(L('dlg_param_transfer'))
        data_layout.addWidget(self.data_transfer_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)

        self.data_transfer_options = QWidget()
        opt_layout = QHBoxLayout()
        opt_layout.setContentsMargins(18, 0, 0, 0)
        opt_layout.setSpacing(10)
        self.transfer_rec_range_cb = QCheckBox(L('dlg_rec_range'))
        self.transfer_result_img_range_cb = QCheckBox(L('dlg_img_result_range'))
        self.transfer_result_img_center_cb = QCheckBox(L('dlg_img_result_center'))
        opt_layout.addWidget(self.transfer_rec_range_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)
        opt_layout.addWidget(self.transfer_result_img_range_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)
        opt_layout.addWidget(self.transfer_result_img_center_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)
        opt_layout.addStretch(1)
        self.data_transfer_options.setLayout(opt_layout)
        self._data_transfer_options_opacity = None
        try:
            self._data_transfer_options_opacity = QGraphicsOpacityEffect(self.data_transfer_options)
            self._data_transfer_options_opacity.setOpacity(1.0)
            self.data_transfer_options.setGraphicsEffect(self._data_transfer_options_opacity)
        except Exception:
            self._data_transfer_options_opacity = None
        data_layout.addWidget(self.data_transfer_options, 0)

        data_group.setLayout(data_layout)
        root.addWidget(data_group)

        # ---- 正则点击: 识别命中后自动在结果中心点一下 (可选注入通道) ----------
        self.regex_group = QGroupBox(L('dlg_regex_click_group'))
        try:
            self.regex_group.setMinimumWidth(group_w)
        except Exception:
            pass
        regex_layout = QVBoxLayout()
        regex_layout.setContentsMargins(8, 8, 8, 8)
        regex_layout.setSpacing(6)

        self.regex_click_cb = QCheckBox(L('dlg_regex_click'))
        try:
            self.regex_click_cb.setToolTip(L('dlg_regex_click_tip'))
        except Exception:
            pass
        regex_layout.addWidget(self.regex_click_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)

        self.regex_options = QWidget()
        regex_opt = QGridLayout()
        regex_opt.setContentsMargins(18, 0, 0, 0)
        regex_opt.setHorizontalSpacing(8)
        regex_opt.setVerticalSpacing(6)
        self.regex_input_mode_combo = _ArrowComboBox()
        self.regex_input_mode_combo.addItems([lv(x) for x in ['前台模式', '后台模式']])
        self.regex_input_mode_combo.setFixedWidth(130)
        self.regex_inject_combo = _ArrowComboBox()
        self.regex_inject_combo.addItems([lv(x) for x in ['普通键鼠', 'HID驱动', '罗技驱动', '虚拟驱动']])
        self.regex_inject_combo.setFixedWidth(130)
        self.regex_in_lab = QLabel(L('dlg_key_input_mode'))
        self.regex_in_lab.setFixedWidth(60)
        self.regex_inject_lab = QLabel(L('dlg_key_inject_mode'))
        self.regex_inject_lab.setFixedWidth(60)
        regex_opt.addWidget(self.regex_in_lab, 0, 0, 1, 1, Qt.AlignLeft | Qt.AlignVCenter)
        regex_opt.addWidget(self.regex_input_mode_combo, 0, 1, 1, 1, Qt.AlignLeft | Qt.AlignVCenter)
        regex_opt.addWidget(self.regex_inject_lab, 0, 2, 1, 1, Qt.AlignLeft | Qt.AlignVCenter)
        regex_opt.addWidget(self.regex_inject_combo, 0, 3, 1, 1, Qt.AlignLeft | Qt.AlignVCenter)
        regex_opt.setColumnStretch(4, 1)
        self.regex_options.setLayout(regex_opt)
        self._regex_options_opacity = None
        try:
            self._regex_options_opacity = QGraphicsOpacityEffect(self.regex_options)
            self._regex_options_opacity.setOpacity(1.0)
            self.regex_options.setGraphicsEffect(self._regex_options_opacity)
        except Exception:
            self._regex_options_opacity = None
        regex_layout.addWidget(self.regex_options, 0)
        self.regex_group.setLayout(regex_layout)
        root.addWidget(self.regex_group)

        action_row = QHBoxLayout()
        action_row.setContentsMargins(0, 0, 0, 0)
        action_row.setSpacing(6)
        action_row.addStretch(1)
        self.btn_recognize_test = QPushButton(L('dlg_recognize_test'))
        self.btn_apply = QPushButton(L('btn_apply'))
        self.btn_close = QPushButton(L('btn_close'))
        self.btn_recognize_test.setFixedWidth(84)
        self.btn_apply.setFixedWidth(84)
        self.btn_close.setFixedWidth(84)
        action_row.addWidget(self.btn_recognize_test)
        action_row.addWidget(self.btn_apply)
        action_row.addWidget(self.btn_close)
        root.addLayout(action_row)

        self.setLayout(root)
        try:
            for e in self.findChildren(QLineEdit):
                try:
                    e.installEventFilter(self)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            for b in self.findChildren(QPushButton):
                try:
                    b.setAutoDefault(False)
                except Exception:
                    pass
                try:
                    b.setDefault(False)
                except Exception:
                    pass
        except Exception:
            pass

        self.pick_range_btn.clicked.connect(self._start_pick_rec_range)
        self.whole_window_btn.clicked.connect(self._on_whole_window_clicked)
        self.screenshot_btn.clicked.connect(self._start_pick_img_range)
        self.btn_close.clicked.connect(self.close)
        try:
            self.btn_apply.clicked.connect(self._on_apply_clicked)
            self.btn_apply.clicked.connect(lambda: mark_clean(self))
            self.btn_apply.clicked.connect(lambda: _trigger_global_save(self))
        except Exception:
            pass
        try:
            self.btn_recognize_test.clicked.connect(self._on_recognize_test_clicked)
        except Exception:
            pass

        try:
            self.btn_yolo_refresh.clicked.connect(self._refresh_yolo_models)
        except Exception:
            pass
        try:
            self.btn_yolo_browse.clicked.connect(self._on_yolo_model_browse)
        except Exception:
            pass
        try:
            self.yolo_model_combo.currentIndexChanged.connect(
                self._on_yolo_model_changed)
        except Exception:
            pass
        try:
            self.yolo_conf_spin.valueChanged.connect(lambda _v: mark_dirty(self))
        except Exception:
            pass

        for _show_cb in (getattr(self, 'yolo_show_box_cb', None),
                         getattr(self, 'yolo_show_name_cb', None),
                         getattr(self, 'yolo_show_conf_cb', None),
                         getattr(self, 'yolo_show_all_cb', None),
                         getattr(self, 'yolo_overlay_cb', None)):
            try:
                if _show_cb is not None:
                    _show_cb.toggled.connect(lambda _=False: mark_dirty(self))
            except Exception:
                pass
        self._refresh_yolo_models()
        self._apply_engine_ui()
        try:
            self.batch_start_btn.toggled.connect(self._on_batch_start_toggled)
        except Exception:
            pass
        try:
            self.image_names_edit.textChanged.connect(self._on_image_names_text_changed)
        except Exception:
            pass
        try:
            self.img_range_edit.textChanged.connect(self._on_img_range_text_changed)
        except Exception:
            pass
        self.rec_range_edit.textChanged.connect(lambda _: mark_dirty(self))
        self.img_range_edit.textChanged.connect(lambda _: mark_dirty(self))
        try:
            self.batch_threshold_input.valueChanged.connect(lambda _v=0: mark_dirty(self))
        except Exception:
            pass
        try:
            self.batch_duration_edit.textChanged.connect(lambda _: mark_dirty(self))
        except Exception:
            pass
        try:
            self.shot_mode_combo.currentTextChanged.connect(self._on_shot_mode_changed)
        except Exception:
            pass


        self._screenshot_btn_opacity = None
        self._batch_row_opacity = None
        try:
            self._screenshot_btn_opacity = QGraphicsOpacityEffect(self.screenshot_btn)
            self._screenshot_btn_opacity.setOpacity(1.0)
            self.screenshot_btn.setGraphicsEffect(self._screenshot_btn_opacity)
        except Exception:
            self._screenshot_btn_opacity = None
        try:
            self._batch_row_opacity = QGraphicsOpacityEffect(self._batch_row_container)
            self._batch_row_opacity.setOpacity(1.0)
            self._batch_row_container.setGraphicsEffect(self._batch_row_opacity)
        except Exception:
            self._batch_row_opacity = None
        self._apply_shot_mode_ui()
        try:
            self.data_transfer_cb.toggled.connect(self._on_data_transfer_toggled)
        except Exception:
            pass
        try:
            self.reverse_judge_cb.toggled.connect(lambda _=False: mark_dirty(self))
        except Exception:
            pass
        try:
            self.mode_combo.currentTextChanged.connect(self._on_mode_changed)
        except Exception:
            pass
        try:
            self.transfer_rec_range_cb.toggled.connect(lambda _=False: mark_dirty(self))
        except Exception:
            pass
        try:
            self.transfer_result_img_range_cb.toggled.connect(lambda _=False: mark_dirty(self))
        except Exception:
            pass
        try:
            self.transfer_result_img_center_cb.toggled.connect(lambda _=False: mark_dirty(self))
        except Exception:
            pass
        try:
            self.regex_click_cb.toggled.connect(self._on_regex_click_toggled)
        except Exception:
            pass
        try:
            self.regex_input_mode_combo.currentTextChanged.connect(
                lambda _=None: self._on_regex_input_mode_changed())
        except Exception:
            pass
        try:
            self.regex_inject_combo.currentTextChanged.connect(lambda _=None: mark_dirty(self))
        except Exception:
            pass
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

    # ---- 正则点击 ---------------------------------------------------------
    def _regex_input_mode(self) -> str:
        try:
            return lv_rev(str(self.regex_input_mode_combo.currentText() or ""),
                          ['前台模式', '后台模式']) or '前台模式'
        except Exception:
            return '前台模式'

    def _regex_inject_mode(self) -> str:
        try:
            return lv_rev(str(self.regex_inject_combo.currentText() or ""),
                          ['普通键鼠', 'HID驱动', '罗技驱动', '虚拟驱动']) or '普通键鼠'
        except Exception:
            return '普通键鼠'

    def _set_regex_inject_options_for_input_mode(self, input_mode: str):
        # 和键盘/鼠标卡片同一条规矩: 后台输入只走普通键鼠通道。
        options = (['普通键鼠'] if str(input_mode) == '后台模式'
                   else ['普通键鼠', 'HID驱动', '罗技驱动', '虚拟驱动'])
        try:
            cur = str(self.regex_inject_combo.currentText() or "")
        except Exception:
            cur = ""
        try:
            self.regex_inject_combo.blockSignals(True)
            try:
                self.regex_inject_combo.clear()
                self.regex_inject_combo.addItems([lv(x) for x in options])
                idx = self.regex_inject_combo.findText(cur)
                if idx < 0:
                    idx = self.regex_inject_combo.findText(lv('普通键鼠'))
                if idx < 0 and self.regex_inject_combo.count() > 0:
                    idx = 0
                if idx >= 0:
                    self.regex_inject_combo.setCurrentIndex(int(idx))
            finally:
                self.regex_inject_combo.blockSignals(False)
        except Exception:
            pass

    def _on_regex_input_mode_changed(self):
        self._set_regex_inject_options_for_input_mode(self._regex_input_mode())
        mark_dirty(self)

    def _on_regex_click_toggled(self, _checked=False):
        self._update_regex_click_ui()
        mark_dirty(self)

    def _update_regex_click_ui(self):
        try:
            enabled = bool(self.regex_click_cb.isChecked())
        except Exception:
            enabled = False
        self._set_regex_inject_options_for_input_mode(self._regex_input_mode())
        try:
            self.regex_options.setVisible(True)
            self.regex_options.setEnabled(bool(enabled))
        except Exception:
            pass
        try:
            eff = getattr(self, '_regex_options_opacity', None)
            if eff is not None:
                eff.setOpacity(1.0 if bool(enabled) else 0.45)
        except Exception:
            pass

    def _on_img_range_text_changed(self, text=""):
        
        self._clear_img_range_error()

    def _highlight_img_range_error(self):
        
        try:
            self.img_range_edit.setStyleSheet('border: 2px solid #e74c3c;')
        except Exception:
            pass

    def _clear_img_range_error(self):
        
        try:
            self.img_range_edit.setStyleSheet("")
        except Exception:
            pass

    def _on_apply_clicked(self):
        try:
            self._save_images_to_disk()
        except Exception:
            pass
        self._save_to_node()

    def _on_recognize_test_clicked(self):

        try:
            w = getattr(self, '_image_recognition_test_window', None)
            if w is not None:
                try:
                    if callable(getattr(w, '_refresh_settings_view', None)):
                        w._refresh_settings_view()
                except Exception:
                    pass
                try:
                    if callable(getattr(w, '_reposition_to_left', None)):
                        w._reposition_to_left()
                except Exception:
                    pass
                try:
                    w.raise_()
                except Exception:
                    pass
                try:
                    w.activateWindow()
                except Exception:
                    pass
                try:
                    w.show()
                except Exception:
                    pass
                try:
                    host = self.parentWidget()
                    if host is None:
                        app = QApplication.instance()
                        host = getattr(app, '_af_main_window', None)
                    if host is not None and hasattr(host, 'register_follow_window'):
                        host.register_follow_window(w)
                except Exception:
                    pass
                return
        except Exception:
            pass
        try:
            from mainapp.worker.shibiecesi.image_test import ImageRecognitionTestWindow
        except Exception:
            return
        try:
            w = ImageRecognitionTestWindow(settings_dialog=self, parent=self)
        except Exception:
            try:
                w = ImageRecognitionTestWindow(self, self)
            except Exception:
                return
        try:
            self._image_recognition_test_window = w
        except Exception:
            pass
        try:
            w.destroyed.connect(lambda *_: setattr(self, '_image_recognition_test_window', None))
        except Exception:
            pass
        try:
            w.show()
        except Exception:
            pass
        try:
            w.raise_()
        except Exception:
            pass
        try:
            w.activateWindow()
        except Exception:
            pass
        try:
            host = self.parentWidget()
            if host is None:
                app = QApplication.instance()
                host = getattr(app, '_af_main_window', None)
            if host is not None and hasattr(host, 'register_follow_window'):
                host.register_follow_window(w)
        except Exception:
            pass



    def _yolo_engine_on(self) -> bool:


        try:
            return self._shot_mode() == 'YOLO模型'
        except Exception:
            return False

    def _apply_engine_ui(self):
        
        yolo_on = self._yolo_engine_on()
        try:
            self.yolo_widget.setEnabled(yolo_on)
        except Exception:
            pass
        template_widgets = (
            getattr(self, 'tolerance_slider', None),
            getattr(self, 'tolerance_input', None),
            getattr(self, 'img_range_edit', None),
            getattr(self, 'image_names_edit', None),
            getattr(self, 'preview_frame', None),
            getattr(self, 'batch_frame', None),
            getattr(self, 'screenshot_btn', None),
        )
        for w in template_widgets:
            try:
                if w is not None:
                    w.setEnabled(not yolo_on)
            except Exception:
                pass

    def _refresh_yolo_models(self, select: str = ""):
        




        try:
            from mainapp.zujian import yolo_dataset as _yd
            try:
                _yd.autoregister_trained_models()
            except Exception:
                pass
            models = _yd.list_models(include_scanned=True)
        except Exception:
            models = []
        combo = getattr(self, 'yolo_model_combo', None)
        if combo is None:
            return
        want = str(select or "")
        combo.blockSignals(True)
        combo.clear()
        if not models:
            combo.addItem(L('yl_use_none'), "")
        else:
            for m in models:
                meta = m.get('meta') or {}
                classes = meta.get('classes') or []
                _label = '{} · {}类'.format(m.get('name'), len(classes))
                combo.addItem(_label, str(m.get('name')))
                try:

                    combo.setItemData(combo.count() - 1,
                                      '{}\n{}'.format(_label,
                                                       str(m.get('dir') or "")),
                                      Qt.ToolTipRole)
                except Exception:
                    pass


        if want and combo.findData(want) < 0:
            try:
                from mainapp.zujian import yolo_dataset as _yd2
                resolved = _yd2.resolve_model_reference(want)
            except Exception:
                resolved = None
            if resolved:
                base = os.path.basename(os.path.dirname(str(resolved))) or want
                combo.addItem(str(base), want)
                try:
                    combo.setItemData(combo.count() - 1, str(resolved),
                                      Qt.ToolTipRole)
                except Exception:
                    pass
        combo.blockSignals(False)
        if want:
            idx = combo.findData(want)
            if idx >= 0:
                combo.setCurrentIndex(idx)
        self._on_yolo_model_changed()

    def _on_yolo_model_browse(self):
        
        start = ""
        try:
            cur = str(self.yolo_model_combo.currentData() or "")
        except Exception:
            cur = ""
        if cur:
            try:
                from mainapp.zujian import yolo_dataset as _yd
                p = _yd.resolve_model_reference(cur)
                if p:
                    start = os.path.dirname(str(p))
            except Exception:
                start = ""
        try:
            path, _sel = QFileDialog.getOpenFileName(
                self, L('dlg_img_yolo_browse'), start,
                'YOLO ONNX (*.onnx);;所有文件 (*)')
        except Exception:
            return
        if not path:
            return
        picked = ""
        try:
            from mainapp.zujian import yolo_dataset as _yd
            m = _yd.import_model_path(str(path))
            if m:
                picked = str(m.get('name') or "")
        except Exception:
            picked = ""
        if not picked:
            try:
                QMessageBox.warning(self, L('msg_tip'),
                                    L('dlg_img_yolo_import_fail').format(err=path))
            except Exception:
                pass
            return
        self._refresh_yolo_models(select=picked)
        try:
            mark_dirty(self)
        except Exception:
            pass

    def _on_yolo_model_changed(self, *_a):
        
        lst = getattr(self, 'yolo_class_list', None)
        if lst is None:
            return
        classes: list = []
        name = ""
        try:
            name = str(self.yolo_model_combo.currentData() or "")
        except Exception:
            name = ""
        if name:
            try:
                from mainapp.zujian import yolo_dataset as _yd
                meta = _yd.load_model_meta(name)
                raw = meta.get('classes') or []
                if isinstance(raw, list):
                    classes = [str(c) for c in raw]
            except Exception:
                classes = []
        lst.blockSignals(True)
        lst.clear()
        for c in classes:
            it = QListWidgetItem(c)
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Unchecked)
            lst.addItem(it)
        lst.blockSignals(False)
        try:
            if not classes:
                self.yolo_class_label.setText(L('dlg_img_yolo_any'))
            else:
                self.yolo_class_label.setText(L('dlg_img_yolo_classes'))
        except Exception:
            pass

    def _yolo_selected_classes(self) -> list:
        lst = getattr(self, 'yolo_class_list', None)
        out = []
        if lst is None:
            return out
        for i in range(lst.count()):
            it = lst.item(i)
            if it.checkState() == Qt.Checked:
                out.append(it.text())
        return out

    def _yolo_selected_class_ids(self):
        
        names = self._yolo_selected_classes()
        if not names:
            return None
        try:
            name = str(self.yolo_model_combo.currentData() or "")
            from mainapp.zujian import yolo_dataset as _yd
            meta = _yd.load_model_meta(name)
            classes = [str(c) for c in (meta.get('classes') or [])]
        except Exception:
            classes = []
        ids = []
        for n in names:
            if n in classes:
                ids.append(classes.index(n))
        return ids or None

    def _on_mode_changed(self, _=None):
        if bool(getattr(self, '_loading', False)):
            return
        try:
            mode = lv_rev(str(self.mode_combo.currentText() or ""), ['前台模式', '后台模式'])
        except Exception:
            mode = ""
        if mode == '后台模式':
            try:
                has_target = bool(
                    self.target_selector.is_enabled()
                    and self.target_selector.selected_info() is not None
                )
            except Exception:
                has_target = False
            if not has_target:
                try:
                    QMessageBox.warning(self, L('msg_tip'), L('dlg_img_backend_need_target'))
                except Exception:
                    pass
                try:
                    idx = self.mode_combo.findText(lv('前台模式'))
                except Exception:
                    idx = -1
                if idx >= 0:
                    try:
                        self.mode_combo.blockSignals(True)
                        self.mode_combo.setCurrentIndex(int(idx))
                    except Exception:
                        pass
                    finally:
                        try:
                            self.mode_combo.blockSignals(False)
                        except Exception:
                            pass
                return
        mark_dirty(self)

    def _on_shot_mode_changed(self, _text: str = ""):
        
        if getattr(self, '_loading', False):
            self._apply_shot_mode_ui()
            return
        if bool(getattr(self, '_batch_running', False)):
            try:
                QMessageBox.information(self, L('msg_tip'), L('dlg_img_batch_running'))
            except Exception:
                pass
            cur = '单张截图'
            try:
                if bool(getattr(self, '_batch_active', False)):
                    cur = '批量截图'
            except Exception:
                cur = '单张截图'
            try:
                self.shot_mode_combo.blockSignals(True)
                idx = self.shot_mode_combo.findText(lv(cur))
                if idx >= 0:
                    self.shot_mode_combo.setCurrentIndex(int(idx))
            except Exception:
                pass
            finally:
                try:
                    self.shot_mode_combo.blockSignals(False)
                except Exception:
                    pass
            return
        self._apply_shot_mode_ui()
        mark_dirty(self)

    def _shot_mode(self) -> str:
        
        try:
            mode = lv_rev(str(self.shot_mode_combo.currentText() or ""),
                          ['单张截图', '批量截图', 'YOLO模型'])
        except Exception:
            mode = '单张截图'
        return mode if mode in ('单张截图', '批量截图', 'YOLO模型') else '单张截图'

    def _apply_shot_mode_ui(self):
        



        mode = self._shot_mode()
        is_single = (mode == '单张截图')
        is_yolo = (mode == 'YOLO模型')

        shot_visible = not is_yolo
        is_batch = (mode == '批量截图')
        for w in (
            getattr(self, 'screenshot_btn', None),
            getattr(self, '_batch_row_container', None),
            getattr(self, 'img_range_edit', None),
            getattr(self, 'image_names_edit', None),
            getattr(self, 'preview_lab', None),
            getattr(self, 'preview_frame', None),
            getattr(self, 'batch_frame', None),
        ):
            try:
                if w is not None:
                    w.setVisible(shot_visible)
            except Exception:
                pass
        for lab in list(getattr(self, '_shot_row_labels', []) or []):
            try:
                lab.setVisible(shot_visible)
            except Exception:
                pass

        # 进度行只在**批量截图**里出现: 单张截图根本不产生进度, 常显一行
        # 「准备中… 0%」会让用户以为是坏掉的控件 (现场就是这么问的)。
        # 批量模式下的三种状态: 未开始 ->「准备中…」; 进行中 -> 阶段/张数 + 忙碌条;
        # 结束 -> 由 _on_batch_capture_finished 隐藏并清零。
        try:
            self._progress_container.setVisible(bool(is_batch))
        except Exception:
            pass
        try:
            _batch_running = bool(getattr(self, '_batch_running', False))
        except Exception:
            _batch_running = False
        if not is_batch:
            try:
                self.progress_bar.setValue(0)
            except Exception:
                pass
            try:
                self.progress_label.setText("")
            except Exception:
                pass
        elif not _batch_running:
            # 批量模式但还没开始: 给一句「准备中…」, 而不是一条空白进度条
            try:
                if not str(self.progress_label.text() or "").strip():
                    self.progress_label.setText(L('dlg_img_preparing'))
            except Exception:
                pass



        for w in (getattr(self, '_rec_range_label', None),
                  getattr(self, 'rec_range_edit', None),
                  getattr(self, 'pick_range_btn', None)):
            try:
                if w is not None:
                    w.setVisible(True)
            except Exception:
                pass
        try:
            self.pick_range_btn.setEnabled(True)
        except Exception:
            pass


        try:
            self.whole_window_btn.setVisible(bool(is_yolo))
        except Exception:
            pass
        try:
            self._update_whole_window_btn_state()
        except Exception:
            pass

        try:
            self._align_row_right_edges()
        except Exception:
            pass
        try:
            self.rec_range_edit.setToolTip(
                L('dlg_img_yolo_range_tip') if is_yolo else "")
        except Exception:
            pass

        try:
            for w in (
                getattr(self, 'batch_threshold_input', None),
                getattr(self, 'batch_duration_edit', None),
                getattr(self, 'batch_start_btn', None),
            ):
                if w is None:
                    continue
                w.setEnabled(not is_single)
        except Exception:
            pass
        try:
            eff = getattr(self, '_batch_row_opacity', None)
            if eff is not None:
                eff.setOpacity(0.45 if is_single else 1.0)
        except Exception:
            pass



        try:
            self.screenshot_btn.setEnabled(True)
        except Exception:
            pass
        try:
            eff2 = getattr(self, '_screenshot_btn_opacity', None)
            if eff2 is not None:
                eff2.setOpacity(1.0)
        except Exception:
            pass


        try:
            self.engine_group.setVisible(is_yolo)
        except Exception:
            pass
        try:
            self.yolo_widget.setVisible(True)
            self.yolo_widget.setEnabled(is_yolo)
        except Exception:
            pass


        try:
            self._apply_mode_sizing(is_yolo)
        except Exception:
            pass

    def _apply_mode_sizing(self, is_yolo: bool):
        




        gw = int(getattr(self, '_design_group_w', 0) or 0)
        dw = int(getattr(self, '_design_dialog_w', 0) or 0)
        for name in ('shot_group', 'settings_group', 'data_group'):
            w = getattr(self, name, None)
            try:
                if w is not None and gw > 0:
                    w.setMinimumWidth(0 if is_yolo else int(gw))
            except Exception:
                pass
        try:
            if dw > 0:
                self.setMinimumWidth(0 if is_yolo else int(dw))
        except Exception:
            pass
        try:
            QTimer.singleShot(0, self._fit_dialog_size)
        except Exception:
            pass

    def _fit_dialog_size(self):
        









        try:
            if not self.isVisible():
                return
        except Exception:
            return
        try:
            hint = self.sizeHint()
            minh = self.minimumSizeHint()
        except Exception:
            return
        try:
            w = int(self.width())
            h = int(self.height())
            tw = min(int(minh.width()), w)
            th = max(int(minh.height()), min(int(hint.height()), h))
            if tw < w or th < h:
                self.resize(int(tw), int(th))
        except Exception:
            pass

    def yolo_display_options(self) -> dict:
        



        def _on(attr: str, default: bool) -> bool:
            w = getattr(self, attr, None)
            try:
                return bool(w.isChecked()) if w is not None else bool(default)
            except Exception:
                return bool(default)

        return {
            'box': _on('yolo_show_box_cb', True),
            'name': _on('yolo_show_name_cb', True),
            'conf': _on('yolo_show_conf_cb', True),
            'all': _on('yolo_show_all_cb', True),
            'overlay': _on('yolo_overlay_cb', False),
        }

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

    def _on_post_show_init(self):
        
        try:
            try:
                self._update_preview_placeholder_geometry()
            except Exception:
                pass
            try:
                self._align_row_right_edges()
            except Exception:
                pass
            try:
                self._update_whole_window_btn_state()
            except Exception:
                pass
            try:
                self._refresh_previews_after_show()
            except Exception:
                pass
            try:


                self._fit_dialog_size()
            except Exception:
                pass
        finally:
            try:
                self.setUpdatesEnabled(True)
            except Exception:
                pass

    def _align_row_right_edges(self):
        














        cw = int(getattr(self, '_preview_content_w', 0) or 0)
        if cw <= 0:
            return
        for name in ('_top_row_container', '_batch_row_container'):
            w = getattr(self, name, None)
            if w is None:
                continue



            try:
                need = int(w.minimumSizeHint().width())
            except Exception:
                need = 0
            try:
                w.setMaximumWidth(max(int(cw), int(need)))
            except Exception:
                pass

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

    def _active_workflow_name(self) -> str:
        ni = getattr(self, '_node_item', None)
        name = None
        if ni is not None:
            try:
                name = getattr(ni, 'workflow_name', None)
            except Exception:
                name = None
            if not name:
                try:
                    sc = ni.scene()
                    name = getattr(sc, 'active_workflow_name', None) if sc is not None else None
                except Exception:
                    name = None
        name = str(name or "").strip()
        return name if name else '未命名工作流'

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

    def _image_store_dir(self) -> str:
        return ""

    def _ensure_batch_image_store_dir(self) -> str:
        return ""

    def _effective_image_store_dir(self) -> str:
        return ""

    def _generate_af_basename(self) -> str:
        alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
        return 'AF_' + "".join(secrets.choice(alphabet) for _ in range(6))

    def _sanitize_file_base(self, s: str) -> str:
        t = str(s or "").strip()
        if not t:
            return self._generate_af_basename()
        for ch in '<>:"/\\|?*':
            t = t.replace(ch, '_')
        t = t.strip().strip('.')
        return t if t else self._generate_af_basename()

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

    def _update_data_transfer_ui(self):
        try:
            enabled = bool(self.data_transfer_cb.isChecked())
        except Exception:
            enabled = False
        try:
            self.data_transfer_options.setVisible(True)
        except Exception:
            pass
        try:
            self.data_transfer_options.setEnabled(bool(enabled))
        except Exception:
            pass
        try:
            eff = getattr(self, '_data_transfer_options_opacity', None)
            if eff is not None:
                eff.setOpacity(1.0 if bool(enabled) else 0.45)
        except Exception:
            pass

    def _on_data_transfer_toggled(self, _checked=False):
        self._update_data_transfer_ui()
        mark_dirty(self)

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

    def _preview_viewport_size(self):
        scroll = getattr(self, 'preview_scroll', None)
        if scroll is None:
            return 0, 0
        try:
            vp = scroll.viewport()
        except Exception:
            vp = None
        w = 0
        h = 0
        try:
            if vp is not None:
                w = int(vp.width() or 0)
                h = int(vp.height() or 0)
        except Exception:
            w = 0
            h = 0
        if w <= 0 or h <= 0:
            try:
                w = int(scroll.width() or 0)
                h = int(scroll.height() or 0)
            except Exception:
                w = 0
                h = 0
        return max(1, int(w)), max(1, int(h))

    def _batch_viewport_size(self):
        scroll = getattr(self, 'batch_scroll', None)
        if scroll is None:
            return 0, 0
        try:
            vp = scroll.viewport()
        except Exception:
            vp = None
        w = 0
        h = 0
        try:
            if vp is not None:
                w = int(vp.width() or 0)
                h = int(vp.height() or 0)
        except Exception:
            w = 0
            h = 0
        if w <= 0 or h <= 0:
            try:
                w = int(scroll.width() or 0)
                h = int(scroll.height() or 0)
            except Exception:
                w = 0
                h = 0
        return max(1, int(w)), max(1, int(h))

    def _refresh_previews_after_show(self):
        self._refresh_single_preview_scaled()
        self._refresh_batch_preview_scaled()

    def _refresh_single_preview_scaled(self):
        lab = getattr(self, 'preview_label', None)
        if lab is None:
            return
        try:
            is_ph = bool(lab.property('placeholder'))
        except Exception:
            is_ph = False
        if is_ph:
            return
        pm = getattr(self, '_preview_source_pixmap', None)
        if pm is None:
            return
        self._apply_preview_pixmap(pm)

    def _calc_batch_thumb_side(self, cols: int):
        cols = int(cols or 0)
        if cols <= 0:
            cols = 3
        grid = getattr(self, 'batch_grid', None)
        m = grid.contentsMargins() if grid is not None else None
        spacing = 0
        try:
            spacing = int(grid.spacing() or 0) if grid is not None else 0
        except Exception:
            spacing = 0
        ml = int(m.left()) if m is not None else 0
        mr = int(m.right()) if m is not None else 0
        w, _h = self._batch_viewport_size()
        avail = int(w) - int(ml) - int(mr) - int(spacing) * max(0, int(cols) - 1)
        side = int(avail // cols) if cols > 0 else 48
        side = max(32, min(80, int(side)))
        return int(side)

    def _refresh_batch_preview_scaled(self):
        try:
            self._rebuild_batch_canvas()
        except Exception:
            pass
        try:
            self._recalc_batch_canvas_size()
        except Exception:
            pass

    def _update_preview_placeholder_geometry(self):
        lab = getattr(self, 'preview_label', None)
        scroll = getattr(self, 'preview_scroll', None)
        if lab is None or scroll is None:
            return
        try:
            is_ph = bool(lab.property('placeholder'))
        except Exception:
            is_ph = False
        if not is_ph:
            return
        vp = None
        try:
            vp = scroll.viewport()
        except Exception:
            vp = None
        if vp is None:
            return
        try:
            lab.setAlignment(Qt.AlignCenter)
        except Exception:
            pass
        try:
            lab.setWordWrap(True)
        except Exception:
            pass
        try:
            sz = vp.size()
            w = int(sz.width() or 0)
            h = int(sz.height() or 0)
        except Exception:
            w = 0
            h = 0
        w = max(1, w)
        h = max(1, h)
        try:
            lab.setMinimumSize(w, h)
            lab.resize(w, h)
        except Exception:
            pass

    def _request_theme_apply(self):
        try:
            self._apply_theme_now()
            return
        except Exception:
            pass
        if getattr(self, '_theme_apply_pending', False):
            return
        self._theme_apply_pending = True
        try:
            QTimer.singleShot(0, self._apply_theme_now)
        except Exception:
            self._apply_theme_now()

    def _apply_theme_now(self):
        self._theme_apply_pending = False
        if getattr(self, '_theme_apply_running', False):
            return
        self._theme_apply_running = True
        try:
            self._apply_theme_style()
        except Exception:
            pass
        self._theme_apply_running = False

    def _apply_theme_style(self):
        is_dark = False
        try:
            app = QApplication.instance()
            ss = (app.styleSheet() if app is not None else "") or ""
            if ('background: #2a2a2a' in ss) or ('#2a2a2a' in ss):
                is_dark = True
        except Exception:
            is_dark = False
        if not is_dark:
            try:
                c = self.palette().color(QPalette.Window)
                is_dark = c.lightness() < 128
            except Exception:
                is_dark = False

        if is_dark:
            popup_bg = '#2a2a2a'
            popup_border = '#6a6a6a'
            popup_text = '#dddddd'
            popup_hover_bg = '#5a4d3d'
            popup_hover_text = '#dddddd'
            combo_bg = '#1f1f1f'
            combo_border = 'rgba(255, 255, 255, 80)'
            combo_border_hover = 'rgba(255, 255, 255, 120)'
            combo_border_focus = 'rgba(255, 255, 255, 140)'
            combo_drop_hover = 'rgba(255, 255, 255, 18)'
            combo_arrow = QColor(221, 221, 221)
            preview_bg = '#1f1f1f'
            batch_canvas_bg = '#2a2a2a'
            batch_cell_bg = '#2a2a2a'
            frame_border = '#6a6a6a'
            selected_border = '#ff0000'
            sb_handle = 'rgba(255, 255, 255, 60)'
            sb_handle_hover = 'rgba(255, 255, 255, 84)'
            group_ss = (
                'QGroupBox { border: 1px solid #8f8f8f; border-radius: 4px; margin-top: 10px; }QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; left: 8px; padding: 0 6px; }'
            )
        else:
            popup_bg = '#ffffff'
            popup_border = '#bfc5ce'
            popup_text = '#232629'
            popup_hover_bg = '#eaf3ff'
            popup_hover_text = '#232629'
            combo_bg = '#ffffff'
            combo_border = '#bfc5ce'
            combo_border_hover = '#9aa3b2'
            combo_border_focus = '#9aa3b2'
            combo_drop_hover = 'rgba(15, 23, 42, 8)'
            combo_arrow = QColor(0x89, 0x89, 0x8A)
            preview_bg = '#e5e7eb'
            batch_canvas_bg = '#e5e7eb'
            batch_cell_bg = '#d8dde3'
            frame_border = '#bfc5ce'
            selected_border = '#ff0000'
            sb_handle = 'rgba(15, 23, 42, 40)'
            sb_handle_hover = 'rgba(15, 23, 42, 64)'
            group_ss = (
                'QGroupBox { border: 1px solid #bfc5ce; border-radius: 4px; margin-top: 10px; }QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; left: 8px; padding: 0 6px; }'
            )

        theme_key = (is_dark, popup_bg, popup_border, popup_text, popup_hover_bg, popup_hover_text, preview_bg, batch_canvas_bg, batch_cell_bg)
        if getattr(self, '_last_theme_key', None) == theme_key:
            return
        self._last_theme_key = theme_key

        ss = (
            "QComboBox {"
            f" background: {combo_bg};"
            f" color: {popup_text};"
            f" border: 1px solid {combo_border};"
            " border-radius: 3px;"
            " padding: 2px 26px 2px 8px;"
            " min-height: 22px;"
            " }"
            f"QComboBox:hover {{ border: 1px solid {combo_border_hover}; }}"
            f"QComboBox:focus {{ border: 1px solid {combo_border_focus}; }}"
            "QComboBox::drop-down {"
            " subcontrol-origin: padding;"
            " subcontrol-position: top right;"
            " width: 22px;"
            f" border-left: 1px solid {combo_border};"
            " background: transparent;"
            " }"
            f"QComboBox::drop-down:hover {{ background: {combo_drop_hover}; }}"
            "QComboBox::down-arrow { image: none; }"
            "QComboBox QAbstractItemView {"
            f" background: {popup_bg};"
            f" color: {popup_text};"
            f" border: 1px solid {popup_border};"
            " outline: 0;"
            " }"
            "QComboBox QAbstractItemView::item {"
            f" padding: {_COMBO_POPUP_ITEM_PAD_V}px {_COMBO_POPUP_ITEM_PAD_H}px; }}"
            f"QComboBox QAbstractItemView::item:hover {{ background: {popup_hover_bg}; color: {popup_hover_text}; }}"
            f"QComboBox QAbstractItemView::item:selected {{ background: {popup_hover_bg}; color: {popup_hover_text}; }}"
            f"QMenu {{ background: {popup_bg}; color: {popup_text}; border: 1px solid {popup_border}; }}"
            "QMenu::item { padding: 5px 22px; }"
            f"QMenu::item:selected {{ background: {popup_hover_bg}; color: {popup_hover_text}; }}"
            "QFrame#PreviewFrameSingle { border: none; background: transparent; }"
            "QFrame#PreviewFrameBatch { border: none; background: transparent; }"
            f"QFrame#BatchPreviewCanvas {{ background: {batch_canvas_bg}; }}"
            f"QFrame#BatchCell {{ border: 1px solid {frame_border}; border-radius: 2px; background: {batch_cell_bg}; }}"
            f"QFrame#BatchCell[empty=\"true\"] {{ background: {batch_cell_bg}; }}"
            f"QFrame#BatchCell[selected=\"true\"] {{ border: 2px solid {selected_border}; }}"
            f"QLabel#SingleImage {{ border: 1px solid {frame_border}; border-radius: 2px; background: {preview_bg}; }}"
            "QLabel#SingleImage[placeholder=\"true\"] { padding: 6px; }"
            f"QLabel#SingleImage[selected=\"true\"] {{ border: 2px solid {selected_border}; }}"
            "QScrollArea { background: transparent; }"
            f"QScrollArea#BatchPreviewScroll > QWidget > QWidget {{ background: {batch_canvas_bg}; }}"
            "QScrollBar:vertical { background: transparent; width: 6px; margin: 0px; }"
            f"QScrollBar::handle:vertical {{ background: {sb_handle}; min-height: 28px; border-radius: 3px; }}"
            f"QScrollBar::handle:vertical:hover {{ background: {sb_handle_hover}; }}"
            f"QScrollBar::handle:vertical:pressed {{ background: {sb_handle_hover}; }}"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; background: transparent; }"
            "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }"
            "QScrollBar:horizontal { background: transparent; height: 6px; margin: 0px; }"
            f"QScrollBar::handle:horizontal {{ background: {sb_handle}; min-width: 28px; border-radius: 3px; }}"
            f"QScrollBar::handle:horizontal:hover {{ background: {sb_handle_hover}; }}"
            f"QScrollBar::handle:horizontal:pressed {{ background: {sb_handle_hover}; }}"
            "QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0px; background: transparent; }"
            "QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }"
            f"{group_ss}"
        )
        # 拼上全软件统一的控件皮肤: 下拉框 / 微调框 / 滚动条 等长得和别处一样
        # (批量截图预览区那条又细又难看的滚动条就是这里收口的)
        _skin_applied = False
        try:
            from login_window import control_skin_qss
            ss = ss + control_skin_qss(bool(is_dark))
            _skin_applied = True
        except Exception:
            pass
        try:
            self.setStyleSheet(ss)
        except Exception:
            pass
        try:
            for cb in self.findChildren(_ArrowComboBox):
                try:
                    # 皮肤里已经带了箭头图片, 再自绘会叠成双箭头
                    cb.use_stylesheet_arrow = bool(_skin_applied)
                    cb.set_arrow_color(None if _skin_applied else combo_arrow)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self.preview_scroll.viewport().setStyleSheet(f"background: {preview_bg};")
        except Exception:
            pass
        try:
            self.batch_scroll.viewport().setStyleSheet(f"background: {batch_canvas_bg};")
        except Exception:
            pass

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

    def _parse_int(self, s: str):
        t = str(s or "").strip()
        if not t:
            return None
        try:
            return int(float(t))
        except Exception:
            return None

    def _parse_rect(self, s: str):
        t = str(s or "").strip()
        if not t:
            return None
        parts = [p.strip() for p in t.split(',')]
        if len(parts) != 4:
            return None
        try:
            x = int(float(parts[0])); y = int(float(parts[1])); w = int(float(parts[2])); h = int(float(parts[3]))
        except Exception:
            return None
        if w <= 0 or h <= 0:
            return None
        return x, y, w, h

    def _get_bound_hwnd(self) -> int:

        try:
            return int(self.target_selector.bound_hwnd() or 0)
        except Exception:
            return 0

    def _bound_client_rect(self):
        





        try:
            hwnd = int(self._get_bound_hwnd() or 0)
        except Exception:
            hwnd = 0
        if hwnd <= 0:
            return None
        try:
            cr = self._get_client_rect_screen(hwnd)
        except Exception:
            cr = None
        try:
            if cr is None or cr.isEmpty():
                return None
        except Exception:
            return None
        return cr

    def _update_whole_window_btn_state(self):
        
        btn = getattr(self, 'whole_window_btn', None)
        if btn is None:
            return
        try:
            cr = self._bound_client_rect()
        except Exception:
            cr = None
        try:
            btn.setEnabled(cr is not None)
        except Exception:
            pass

    def _has_position_data(self):
        
        try:
            if str(self.rec_range_edit.text() or "").strip():
                return True
            if str(self.img_range_edit.text() or "").strip():
                return True
            if str(self.image_names_edit.text() or "").strip():
                return True
            if getattr(self, '_images', None):
                return True
        except Exception:
            pass
        return False

    def _clear_position_controls(self):
        




        try:
            for img in list(getattr(self, '_images', None) or []):
                try:
                    path = str(img.get('saved_path', "") or "").strip()
                except Exception:
                    path = ""
                if path and os.path.isfile(path):
                    try:
                        os.remove(path)
                    except Exception:
                        pass
        except Exception:
            pass
        try:
            self.rec_range_edit.setText("")
        except Exception:
            pass
        try:
            self.img_range_edit.setText("")
        except Exception:
            pass
        try:
            self._images = []
        except Exception:
            pass
        try:
            self._display_index = None
        except Exception:
            pass
        try:
            self.image_names_edit.setText("")
        except Exception:
            pass
        try:
            if callable(getattr(self, '_set_single_preview', None)):
                self._set_single_preview(None)
        except Exception:
            pass
        try:
            if callable(getattr(self, '_update_preview_ui', None)):
                self._update_preview_ui()
        except Exception:
            pass

    def _is_hwnd_foreground(self, hwnd: int) -> bool:
        try:
            if not sys.platform.startswith('win'):
                return True
        except Exception:
            return False
        try:
            import ctypes
            from ctypes import wintypes
        except Exception:
            return False
        try:
            hwnd = int(hwnd or 0)
        except Exception:
            hwnd = 0
        if hwnd <= 0:
            return False
        try:
            fg = ctypes.windll.user32.GetForegroundWindow()
        except Exception:
            fg = 0
        try:
            return int(fg) == int(hwnd)
        except Exception:
            return False

    def _get_client_rect_screen(self, hwnd: int) -> QRect | None:
        try:
            import ctypes
            from ctypes import wintypes
        except Exception:
            return None
        try:
            hwnd = int(hwnd or 0)
        except Exception:
            hwnd = 0
        if hwnd <= 0:
            return None
        try:
            user32 = ctypes.windll.user32
            rect = wintypes.RECT()
            ok = bool(user32.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(rect)))
            if not ok:
                return None
            w = int(rect.right - rect.left)
            h = int(rect.bottom - rect.top)
            if w <= 0 or h <= 0:
                return None
            p1 = wintypes.POINT(0, 0)
            p2 = wintypes.POINT(w, h)
            user32.MapWindowPoints(wintypes.HWND(hwnd), None, ctypes.byref(p1), 1)
            user32.MapWindowPoints(wintypes.HWND(hwnd), None, ctypes.byref(p2), 1)
            left = int(p1.x)
            top = int(p1.y)
            right = int(p2.x)
            bottom = int(p2.y)
            if right <= left or bottom <= top:
                return None
            return QRect(int(left), int(top), int(right - left), int(bottom - top))
        except Exception:
            return None

    def _grab_pixmap_from_screen_rect(self, rect: QRect) -> QPixmap | None:
        
        try:
            rect = QRect(rect).normalized()
        except Exception:
            return None
        if rect.isEmpty():
            return None
        x, y, w, h = int(rect.x()), int(rect.y()), int(rect.width()), int(rect.height())
        if w <= 0 or h <= 0:
            return None
        try:
            import ctypes as _c
            from ctypes import wintypes as _w
            user32 = _c.windll.user32
            gdi32 = _c.windll.gdi32
            SRCCOPY = 0x00CC0020
            DIB_RGB_COLORS = 0
            hdc_screen = int(user32.GetDC(0) or 0)
            if not hdc_screen:
                return None
            try:
                hdc_mem = int(gdi32.CreateCompatibleDC(_w.HDC(hdc_screen)) or 0)
                if not hdc_mem:
                    return None
                try:
                    hbmp = int(gdi32.CreateCompatibleBitmap(_w.HDC(hdc_screen), w, h) or 0)
                    if not hbmp:
                        return None
                    try:
                        hbmp_old = int(gdi32.SelectObject(_w.HDC(hdc_mem), _w.HGDIOBJ(hbmp)) or 0)
                        if not gdi32.BitBlt(_w.HDC(hdc_mem), 0, 0, w, h, _w.HDC(hdc_screen), x, y, SRCCOPY):
                            return None
                        class _BIH(_c.Structure):
                            _fields_ = [
                                ('biSize', _w.DWORD), ('biWidth', _w.LONG), ('biHeight', _w.LONG),
                                ('biPlanes', _w.WORD), ('biBitCount', _w.WORD),
                                ('biCompression', _w.DWORD), ('biSizeImage', _w.DWORD),
                                ('biXPelsPerMeter', _w.LONG), ('biYPelsPerMeter', _w.LONG),
                                ('biClrUsed', _w.DWORD), ('biClrImportant', _w.DWORD),
                            ]
                        bmi = _BIH()
                        bmi.biSize = _c.sizeof(bmi)
                        bmi.biWidth = w
                        bmi.biHeight = -h
                        bmi.biPlanes = 1
                        bmi.biBitCount = 32
                        bmi.biCompression = 0
                        buf = _c.create_string_buffer(w * h * 4)
                        if not gdi32.GetDIBits(_w.HDC(hdc_mem), _w.HBITMAP(hbmp), 0, h, buf, _c.byref(bmi), DIB_RGB_COLORS):
                            return None
                        img = QImage(buf, w, h, QImage.Format_ARGB32).copy()
                        if img.isNull():
                            return None
                        return QPixmap.fromImage(img)
                    finally:
                        if hbmp_old:
                            gdi32.SelectObject(_w.HDC(hdc_mem), _w.HGDIOBJ(hbmp_old))
                        gdi32.DeleteObject(_w.HGDIOBJ(hbmp))
                finally:
                    gdi32.DeleteDC(_w.HDC(hdc_mem))
            finally:
                user32.ReleaseDC(0, _w.HDC(hdc_screen))
        except Exception:
            return None



    def _parse_name_tokens(self, raw: str):
        return [p.strip() for p in str(raw or "").split(',') if p.strip()]

    def _split_name_similarity(self, name: str):
        s = str(name or "").strip()
        if not s:
            return "", 100
        if '-' not in s:
            return s, 100
        base, tail = s.rsplit('-', 1)
        tail = tail.strip()
        if tail.isdigit():
            try:
                v = int(tail)
            except Exception:
                v = 0
            return base.strip(), max(0, min(100, v))
        return s, 100

    def _make_unique_name_with_similarity(self, base: str, sim: int, exclude_index: int | None = None):
        b = str(base or "").strip()
        if not b:
            b = 'img'
        sim = max(0, min(100, int(sim)))
        existing = set()
        for i, it in enumerate(list(getattr(self, '_images', []) or [])):
            if exclude_index is not None and int(i) == int(exclude_index):
                continue
            n = str(it.get('name', "") or "").strip()
            if n:
                existing.add(n)
        if sim <= 0:
            if b not in existing:
                return b
            k = 2
            while True:
                cand = f"{b}_{k}"
                if cand not in existing:
                    return cand
                k += 1
        cand0 = f"{b}-{sim}"
        if cand0 not in existing:
            return cand0
        k = 2
        while True:
            cand = f"{b}_{k}-{sim}"
            if cand not in existing:
                return cand
            k += 1

    def _sync_names_edit_from_images(self):
        try:
            self._names_sync_lock = True
            names = [str(it.get('name', "") or "") for it in list(getattr(self, '_images', []) or [])]
            names = [n for n in names if n.strip()]
            try:
                self.image_names_edit.setText(', '.join(names))
            except Exception:
                pass
        finally:
            self._names_sync_lock = False

    def _sync_similarity_slider_from_selected(self):
        imgs = list(getattr(self, '_images', []) or [])
        sel = set()
        try:
            sel = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set()))
        except Exception:
            sel = set()
        sel = {i for i in sel if 0 <= i < len(imgs)}

        legacy = getattr(self, '_selected_index', None)
        if not sel and legacy is not None:
            try:
                li = int(legacy)
                if 0 <= li < len(imgs):
                    sel = {li}
            except Exception:
                pass
        try:
            self._similarity_sync_lock = True
            if not imgs or not sel:
                self.tolerance_slider.setValue(90)
                self.tolerance_input.setValue(90)
                self.tolerance_slider.setEnabled(False)
                self.tolerance_input.setEnabled(False)
                return
            self.tolerance_slider.setEnabled(True)
            self.tolerance_input.setEnabled(True)
            sims = []
            for i in sel:
                try:
                    _, s = self._split_name_similarity(str(imgs[i].get('name', "") or ""))
                    imgs[i]['similarity'] = int(s)
                    sims.append(int(s))
                except Exception:
                    pass
            sim = min(sims) if sims else 100
            self.tolerance_slider.setValue(int(sim))
            self.tolerance_input.setValue(int(sim))
            self._images = imgs
        except Exception:
            pass
        finally:
            try:
                self._similarity_sync_lock = False
            except Exception:
                pass

    def _on_similarity_spin_changed(self, v: int):
        
        if getattr(self, '_similarity_sync_lock', False):
            return
        v = max(0, min(100, int(v)))
        try:
            self.tolerance_slider.setValue(int(v))
        except Exception:
            pass

    def _on_similarity_changed(self, v):
        mark_dirty(self)
        sim = max(0, min(100, int(v)))
        try:
            self.tolerance_input.setValue(int(sim))
        except Exception:
            pass
        try:
            sel = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set()))
        except Exception:
            sel = set()
        if not sel:
            legacy = getattr(self, '_selected_index', None)
            if legacy is not None:
                try:
                    sel = {int(legacy)}
                except Exception:
                    sel = set()
        imgs = list(getattr(self, '_images', []) or [])
        if not imgs or not sel:
            return
        if getattr(self, '_similarity_sync_lock', False):
            return
        for idx in list(sel):
            if idx < 0 or idx >= len(imgs):
                continue
            cur_name = str(imgs[idx].get('name', "") or "")
            base, _ = self._split_name_similarity(cur_name)
            new_name = self._make_unique_name_with_similarity(base, sim, exclude_index=idx)
            try:
                imgs[idx]['name'] = new_name
                imgs[idx]['similarity'] = int(sim)
            except Exception:
                continue
        self._images = imgs
        self._sync_names_edit_from_images()

    def _ensure_unique_name(self, desired: str, exclude_index: int | None = None):
        base = str(desired or "").strip()
        if not base:
            base = 'img'
        existing = set()
        for i, it in enumerate(list(getattr(self, '_images', []) or [])):
            if exclude_index is not None and int(i) == int(exclude_index):
                continue
            n = str(it.get('name', "") or "").strip()
            if n:
                existing.add(n)
        if base not in existing:
            return base
        k = 2
        while True:
            cand = f"{base}_{k}"
            if cand not in existing:
                return cand
            k += 1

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

    def _next_image_name(self):
        items = self._parse_name_tokens(self.image_names_edit.text() if hasattr(self, 'image_names_edit') else "")
        cur_len = len(list(getattr(self, '_images', []) or []))
        if len(items) > cur_len:
            return self._ensure_unique_name(items[cur_len])
        existing = {str(it.get('name', "") or "") for it in list(getattr(self, '_images', []) or [])}
        while True:
            cand = self._generate_af_basename()
            if cand not in existing:
                return cand

    def _clear_batch_canvas(self):
        layout = getattr(self, 'batch_grid', None)
        if layout is None:
            return
        while layout.count():
            it = layout.takeAt(0)
            w = it.widget() if it is not None else None
            if w is not None:
                try:
                    w.setParent(None)
                except Exception:
                    pass
                try:
                    w.deleteLater()
                except Exception:
                    pass
        self._batch_cells = []

    def _recalc_batch_canvas_size(self):
        
        canvas = getattr(self, 'batch_canvas', None)
        grid = getattr(self, 'batch_grid', None)
        scroll = getattr(self, 'batch_scroll', None)
        if canvas is None or grid is None or scroll is None:
            return
        try:
            viewport_w = int(scroll.viewport().width() or 0)
        except Exception:
            viewport_w = 0
        try:
            viewport_h = int(scroll.viewport().height() or 0)
        except Exception:
            viewport_h = 0

        cell_count = len(getattr(self, '_batch_cells', []) or [])
        if cell_count <= 0:
            total_w = int(viewport_w) if viewport_w > 0 else 0
            total_h = int(viewport_h) if viewport_h > 0 else 0
            try:
                canvas.setMinimumSize(int(total_w), int(total_h))
            except Exception:
                pass
            try:
                if total_w > 0:
                    canvas.setMaximumSize(16777215, 16777215)
            except Exception:
                pass
            try:
                if total_w > 0:
                    canvas.resize(int(total_w), canvas.height() if canvas.height() > 0 else int(total_h))
            except Exception:
                pass
            return

        side = int(getattr(self, '_thumb_side', 60) or 60)
        cols = 3
        rows = max(1, (int(cell_count) + cols - 1) // cols)
        m = grid.contentsMargins()
        spacing = int(grid.spacing() or 0)
        total_w = int(m.left()) + int(m.right()) + cols * side + spacing * (cols - 1)
        total_h = int(m.top()) + int(m.bottom()) + rows * side + spacing * (rows - 1)
        if viewport_w > 0:
            total_w = max(total_w, viewport_w)
        try:
            canvas.setMinimumSize(int(total_w), int(total_h))
        except Exception:
            pass
        try:
            canvas.setMaximumSize(int(total_w), 16777215)
        except Exception:
            pass
        try:
            canvas.resize(int(total_w), int(total_h))
        except Exception:
            pass

    def _rebuild_batch_canvas(self):
        layout = getattr(self, 'batch_grid', None)
        if layout is None:
            return

        imgs_all = list(getattr(self, '_images', []) or [])
        batch_imgs = [it for it in imgs_all if str(it.get('subfolder', "") or "") == '批量截图']
        cur_signature = (len(batch_imgs), tuple(id(it) for it in batch_imgs))
        prev_signature = getattr(self, '_batch_canvas_signature', None)
        prev_cell_count = len(getattr(self, '_batch_cells', []) or [])
        if prev_signature == cur_signature and prev_cell_count == len(batch_imgs):
            try:
                self._refresh_batch_cell_selection()
            except Exception:
                pass
            try:
                self._recalc_batch_canvas_size()
            except Exception:
                pass
            return
        self._batch_canvas_signature = cur_signature
        self._clear_batch_canvas()
        if not batch_imgs:
            try:
                self._recalc_batch_canvas_size()
            except Exception:
                pass
            return
        side = int(getattr(self, '_thumb_side', 50) or 50)
        cols = 3

        sel = set()
        try:
            sel = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set()))
        except Exception:
            sel = set()
        self._batch_cells = []
        for slot, it in enumerate(batch_imgs):
            real_idx = imgs_all.index(it)
            cell = _x52ac(slot, self, side=side, parent=self.batch_canvas)
            cell.set_image_index(int(real_idx))
            pm = it.get('pixmap', None)
            cell.set_pixmap(pm)
            cell.set_selected(int(real_idx) in sel)
            try:
                cell.clicked.connect(self._on_batch_cell_clicked)
            except Exception:
                pass
            row = slot // cols
            col = slot % cols
            layout.addWidget(cell, row, col, Qt.AlignLeft | Qt.AlignTop)
            self._batch_cells.append(cell)
        try:
            self._recalc_batch_canvas_size()
        except Exception:
            pass

    def _refresh_batch_cell_selection(self):
        
        sel = set()
        try:
            sel = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set()))
        except Exception:
            sel = set()
        for cell in list(getattr(self, '_batch_cells', []) or []):
            try:
                real_idx = int(cell.image_index())
            except Exception:
                continue
            try:
                cell.set_selected(real_idx in sel)
            except Exception:
                pass

    def _on_batch_cell_clicked(self, real_idx: int):
        
        try:
            real_idx = int(real_idx)
        except Exception:
            return
        imgs_all = list(getattr(self, '_images', []) or [])
        batch_imgs = [it for it in imgs_all if str(it.get('subfolder', "") or "") == '批量截图']
        if not batch_imgs:
            return
        try:
            target_item = imgs_all[real_idx]
        except Exception:
            return
        if str(target_item.get('subfolder', "") or "") != '批量截图':
            return
        self._select_only(int(real_idx))

    def _set_single_preview(self, idx: int | None):
        imgs = list(getattr(self, '_images', []) or [])
        if idx is None or idx < 0 or idx >= len(imgs):
            try:
                self.preview_label.setPixmap(QPixmap())
                self.preview_label.setText(L('dlg_img_no_preview'))
                self.preview_label.set_image_index(None)
            except Exception:
                pass
            try:
                self.preview_label.setProperty('placeholder', True)
            except Exception:
                pass
            try:
                self.preview_label.setProperty('selected', False)
            except Exception:
                pass
            try:
                self.preview_label.setAlignment(Qt.AlignCenter)
            except Exception:
                pass
            try:
                self.preview_label.setWordWrap(True)
            except Exception:
                pass
            try:
                pv = getattr(self, 'preview_scroll', None)
                vp = pv.viewport() if pv is not None else None
                sz = vp.size() if vp is not None else None
                w = int(sz.width() or 0) if sz is not None else 0
                h = int(sz.height() or 0) if sz is not None else 0
                w = max(1, w)
                h = max(1, h)
                self.preview_label.setMinimumSize(w, h)
                self.preview_label.resize(w, h)
            except Exception:
                pass
            try:
                self._update_preview_placeholder_geometry()
            except Exception:
                pass
            try:
                self.preview_label.style().unpolish(self.preview_label)
                self.preview_label.style().polish(self.preview_label)
            except Exception:
                pass
            return
        pm = imgs[idx].get('pixmap', None)
        if pm is not None:
            try:
                self.preview_label.setText("")
            except Exception:
                pass
            try:
                self.preview_label.setProperty('placeholder', False)
            except Exception:
                pass
            try:
                self.preview_label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
            except Exception:
                pass
            self._apply_preview_pixmap(pm)
        try:
            self.preview_label.set_image_index(int(idx))
            self.preview_label.setProperty('selected', bool(getattr(self, '_selected_index', None) == idx))
        except Exception:
            pass
        try:
            self.preview_label.style().unpolish(self.preview_label)
            self.preview_label.style().polish(self.preview_label)
        except Exception:
            pass

    def _select_image(self, idx: int | None):
        
        if idx is None:
            self._selected_indices = set()
            self._selected_index = None
            imgs = list(getattr(self, '_images', []) or [])
            disp = getattr(self, '_display_index', None)
            try:
                disp = int(disp) if disp is not None else 0
            except Exception:
                disp = 0
            disp = max(0, min(len(imgs) - 1, disp)) if imgs else None
            self._display_index = disp
            self._set_single_preview(disp)
            try:
                self._rebuild_batch_canvas()
            except Exception:
                pass
            try:
                self._sync_similarity_slider_from_selected()
            except Exception:
                pass
            return
        self._select_only(int(idx))

    def _select_only(self, idx: int):
        imgs = list(getattr(self, '_images', []) or [])
        if not imgs:
            self._selected_indices = set()
            self._selected_index = None
            self._display_index = None
            self._set_single_preview(None)
            try:
                self._rebuild_batch_canvas()
            except Exception:
                pass
            try:
                self._sync_similarity_slider_from_selected()
            except Exception:
                pass
            return
        try:
            idx = int(idx)
        except Exception:
            idx = 0
        idx = max(0, min(len(imgs) - 1, idx))
        self._selected_indices = {idx}
        self._selected_index = idx
        self._display_index = idx
        self._set_single_preview(idx)
        try:
            self._rebuild_batch_canvas()
        except Exception:
            pass
        try:
            self._sync_similarity_slider_from_selected()
        except Exception:
            pass

    def _toggle_image_selection(self, idx: int):
        imgs = list(getattr(self, '_images', []) or [])
        if not imgs:
            return
        try:
            idx = int(idx)
        except Exception:
            return
        if idx < 0 or idx >= len(imgs):
            return
        sel = set()
        try:
            sel = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set()))
        except Exception:
            sel = set()
        if idx in sel:
            sel.discard(idx)
        else:
            sel.add(idx)
        self._selected_indices = sel

        if len(sel) == 1:
            self._selected_index = next(iter(sel))
        elif len(sel) == 0:
            self._selected_index = None
        else:
            self._selected_index = None

        self._display_index = idx
        self._set_single_preview(idx)
        try:
            self._rebuild_batch_canvas()
        except Exception:
            pass
        try:
            self._sync_similarity_slider_from_selected()
        except Exception:
            pass

    def _select_all_images(self):
        imgs = list(getattr(self, '_images', []) or [])
        if not imgs:
            self._selected_indices = set()
            self._selected_index = None
            self._display_index = None
            self._set_single_preview(None)
        else:
            self._selected_indices = set(range(len(imgs)))
            self._selected_index = None
            self._display_index = len(imgs) - 1
            self._set_single_preview(self._display_index)
        try:
            self._rebuild_batch_canvas()
        except Exception:
            pass
        try:
            self._sync_similarity_slider_from_selected()
        except Exception:
            pass

    def _on_batch_cell_right_clicked(self, idx: int, global_pos):
        
        imgs = list(getattr(self, '_images', []) or [])
        if not imgs:
            return
        try:
            idx = int(idx)
        except Exception:
            return
        if idx < 0 or idx >= len(imgs):
            return
        try:
            sel = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set())
                      if 0 <= int(i) < len(imgs))
        except Exception:
            sel = set()
        if idx not in sel:
            sel.add(int(idx))
            self._selected_indices = sel
            self._selected_index = int(idx)
            try:
                self._display_index = int(idx)
            except Exception:
                pass
            try:
                self._set_single_preview(int(idx))
            except Exception:
                pass
            try:
                self._rebuild_batch_canvas()
            except Exception:
                pass
            try:
                self._sync_similarity_slider_from_selected()
            except Exception:
                pass
        self._show_image_context_menu(None, global_pos)

    def _select_image_by_label(self, label):
        try:
            idx = label.image_index()
        except Exception:
            idx = None
        if idx is None and label is getattr(self, 'preview_label', None):
            try:
                idx = self.preview_label.image_index()
            except Exception:
                idx = None
        if idx is None:
            return
        try:
            idx = int(idx)
        except Exception:
            return

        cur = set()
        try:
            cur = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set()))
        except Exception:
            cur = set()
        if len(cur) == 1 and int(next(iter(cur))) == idx:
            self._select_image(None)
            return
        self._select_only(idx)

    def _delete_image(self, idx: int):
        imgs = list(getattr(self, '_images', []) or [])
        if idx < 0 or idx >= len(imgs):
            return
        try:
            imgs.pop(int(idx))
        except Exception:
            return
        self._images = imgs
        sel = getattr(self, '_selected_index', None)
        if sel is not None:
            try:
                sel = int(sel)
            except Exception:
                sel = None
        if sel is not None:
            if sel == idx:
                sel = min(idx, len(imgs) - 1) if imgs else None
            elif sel > idx:
                sel = sel - 1
        self._selected_index = sel

        sel_multi = set()
        try:
            sel_multi = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set()))
        except Exception:
            sel_multi = set()
        if idx in sel_multi:
            sel_multi.discard(idx)
        sel_multi = {i - 1 if i > idx else i for i in sel_multi}
        sel_multi = {i for i in sel_multi if 0 <= i < len(imgs)}
        self._selected_indices = sel_multi
        if sel_multi and self._selected_index is None and len(sel_multi) == 1:
            self._selected_index = next(iter(sel_multi))
        disp = getattr(self, '_display_index', None)
        if disp is not None:
            try:
                disp = int(disp)
            except Exception:
                disp = None
        if disp is not None:
            if disp == idx:
                disp = min(idx, len(imgs) - 1) if imgs else None
            elif disp > idx:
                disp = disp - 1
        self._display_index = disp
        self._sync_names_edit_from_images()
        if not imgs:
            self._display_index = None
            self._selected_index = None
            self._selected_indices = set()
            self._set_single_preview(None)
            self._rebuild_batch_canvas()
            try:
                self._sync_similarity_slider_from_selected()
            except Exception:
                pass
            return
        if sel is not None:
            self._select_image(sel)
            return
        if self._display_index is None:
            self._display_index = 0
        self._set_single_preview(int(self._display_index))
        self._rebuild_batch_canvas()
        try:
            self._sync_similarity_slider_from_selected()
        except Exception:
            pass

    def _delete_selected_images(self):
        
        imgs = list(getattr(self, '_images', []) or [])
        if not imgs:
            return
        sel = set()
        try:
            sel = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set())
                      if 0 <= int(i) < len(imgs))
        except Exception:
            sel = set()
        if not sel:
            disp = getattr(self, '_display_index', None)
            if disp is not None:
                try:
                    di = int(disp)
                    if 0 <= di < len(imgs):
                        sel = {di}
                except Exception:
                    pass
        if not sel:
            return
        for idx in sorted(sel, reverse=True):
            self._delete_image(int(idx))

    def _rename_image(self, idx: int, new_name: str):
        imgs = list(getattr(self, '_images', []) or [])
        if idx < 0 or idx >= len(imgs):
            return
        fixed = self._ensure_unique_name(new_name, exclude_index=int(idx))
        try:
            imgs[int(idx)]['name'] = fixed
        except Exception:
            return
        self._images = imgs
        self._sync_names_edit_from_images()
        try:
            self._sync_similarity_slider_from_selected()
        except Exception:
            pass

    def _show_image_context_menu(self, label, global_pos):
        
        idx = None
        if label is not None:
            try:
                idx = label.image_index()
            except Exception:
                idx = None
            if idx is None and label is getattr(self, 'preview_label', None):
                try:
                    idx = self.preview_label.image_index()
                except Exception:
                    idx = None
        imgs = list(getattr(self, '_images', []) or [])
        sel_count = 0
        try:
            sel_count = len(set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set())
                                if 0 <= int(i) < len(imgs)))
        except Exception:
            sel_count = 0
        if idx is None and sel_count == 0:
            return
        target_idx = None
        if idx is not None and 0 <= int(idx) < len(imgs):
            target_idx = int(idx)
        elif sel_count == 1:
            try:
                only = next(iter(int(i) for i in list(getattr(self, '_selected_indices', set()) or set())
                                 if 0 <= int(i) < len(imgs)))
                target_idx = int(only)
            except Exception:
                target_idx = None
        menu = QMenu(self)
        act_select_all = None
        if sel_count < len(imgs):
            act_select_all = menu.addAction(L('dlg_img_select_all').format(count=len(imgs)))
        act_del_selected = None
        if sel_count > 0:
            act_del_selected = menu.addAction(L('dlg_img_delete_selected').format(count=sel_count))
        elif idx is not None and 0 <= int(idx) < len(imgs):
            act_del_selected = menu.addAction(L('dlg_img_delete'))
        act_rename = None
        if idx is not None and 0 <= int(idx) < len(imgs):
            act_rename = menu.addAction(L('dlg_rename_title'))
        act_open_folder = None
        if target_idx is not None and 0 <= int(target_idx) < len(imgs):
            act_open_folder = menu.addAction(L('dlg_img_open_folder'))
        act_wand = None
        if target_idx is not None and 0 <= int(target_idx) < len(imgs):
            act_wand = menu.addAction(L('dlg_img_magic_wand'))
        chosen = menu.exec(global_pos)
        if chosen is None:
            return
        if chosen == act_select_all:
            self._select_all_images()
            return
        if chosen == act_del_selected:
            if sel_count > 0:
                self._delete_selected_images()
            elif idx is not None:
                self._delete_image(int(idx))
            return
        if chosen == act_rename and idx is not None and 0 <= int(idx) < len(imgs):
            cur = str(imgs[int(idx)].get('name', "") or "")
            from mainapp.zujian.dialog_behavior import ask_rename
            val, ok = ask_rename(self, L('dlg_rename_title'), L('dlg_img_name_label'), text=cur)
            if ok:
                self._rename_image(int(idx), str(val or ""))
            return
        if chosen == act_open_folder and target_idx is not None:
            self._open_image_in_explorer(int(target_idx), global_pos)
            return
        if chosen == act_wand and target_idx is not None:
            self._open_magic_wand(int(target_idx))

    def _image_is_saved(self, item) -> bool:
        try:
            sp = str((item or {}).get('saved_path', "") or "").strip()
        except Exception:
            sp = ""
        if not sp:
            return False
        try:
            return bool(os.path.exists(sp))
        except Exception:
            return False

    def _open_image_in_explorer(self, idx: int, global_pos):
        imgs = list(getattr(self, '_images', []) or [])
        try:
            idx = int(idx)
        except Exception:
            return
        if idx < 0 or idx >= len(imgs):
            return
        item = imgs[idx]
        if not self._image_is_saved(item):
            try:
                self._show_annotation_tooltip(L('dlg_img_not_saved'), global_pos)
            except Exception:
                pass
            return
        sp = ""
        try:
            sp = str(item.get('saved_path', "") or "").strip()
        except Exception:
            sp = ""
        if not sp:
            try:
                self._show_annotation_tooltip(L('dlg_img_not_saved'), global_pos)
            except Exception:
                pass
            return
        try:
            folder = os.path.dirname(sp)
        except Exception:
            folder = ""
        if not folder or not os.path.isdir(folder):
            return
        try:
            if sys.platform.startswith('win'):
                try:
                    os.startfile(folder)
                except Exception:
                    try:
                        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))
                    except Exception:
                        pass
            else:
                try:
                    QDesktopServices.openUrl(QUrl.fromLocalFile(folder))
                except Exception:
                    pass
        except Exception:
            pass

    def _open_magic_wand(self, idx: int):
        




        try:
            idx = int(idx)
        except Exception:
            return
        imgs = list(getattr(self, '_images', []) or [])
        if idx < 0 or idx >= len(imgs):
            return
        item = imgs[idx]
        try:
            from mainapp.zujian.magic_wand import MagicWandDialog
        except Exception as e:
            try:
                self._show_annotation_tooltip(f"魔棒抠图模块不可用: {e}", None)
            except Exception:
                pass
            return
        path = str(item.get('saved_path', "") or "").strip()
        src = item.get('pixmap', None)
        dlg = None
        if path and os.path.exists(path):
            try:
                dlg = MagicWandDialog(path=path, parent=self)
            except Exception:
                dlg = None
        if dlg is None and src is not None:
            try:
                dlg = MagicWandDialog(image=src, parent=self)
            except Exception:
                dlg = None
        if dlg is None:
            try:
                self._show_annotation_tooltip('当前模板无可编辑的图片', None)
            except Exception:
                pass
            return
        try:
            ok = bool(dlg.exec())
        except Exception:
            ok = False
        if not ok:
            return



        try:
            rp = dlg.result_pixmap()
            if rp is not None and not rp.isNull():
                item['pixmap'] = rp
        except Exception:
            pass
        self._images = imgs
        try:
            self._set_single_preview(idx)
        except Exception:
            pass
        try:
            self._rebuild_batch_canvas()
        except Exception:
            pass
        try:
            mark_dirty(self)
        except Exception:
            pass

    def _show_annotation_tooltip(self, text: str, global_pos):
        try:
            old = getattr(self, '_annotation_tooltip', None)
            if old is not None:
                try:
                    old.destroy()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            tip = _xeb53(str(text or ""), global_pos)
        except Exception:
            return
        try:
            self._annotation_tooltip = tip
        except Exception:
            pass
        try:
            QTimer.singleShot(2200, lambda t=tip: t.destroy())
        except Exception:
            pass

    def _on_image_names_text_changed(self, text: str):
        if getattr(self, '_names_sync_lock', False):
            return
        mark_dirty(self)
        try:
            self._pending_names_text = str(text or "")
        except Exception:
            self._pending_names_text = ""
        try:
            self._names_debounce_timer.start()
        except Exception:
            self._apply_pending_names_text()

    def _apply_pending_names_text(self):
        if getattr(self, '_names_sync_lock', False):
            return
        tokens = self._parse_name_tokens(getattr(self, '_pending_names_text', "") or "")
        imgs = list(getattr(self, '_images', []) or [])
        if not imgs:
            return
        name_to_indices = {}
        for i, it in enumerate(imgs):
            n = str(it.get('name', "") or "")
            name_to_indices.setdefault(n, []).append(i)
        used = set()
        new_imgs = []
        for t in tokens:
            if t in name_to_indices and name_to_indices[t]:
                cand_i = None
                for i in list(name_to_indices[t]):
                    if i not in used:
                        cand_i = i
                        break
                if cand_i is None:
                    continue
                used.add(cand_i)
                new_imgs.append(imgs[cand_i])
        if not new_imgs:
            self._images = []
            self._selected_index = None
            self._selected_indices = set()
            self._display_index = None
            self._sync_names_edit_from_images()
            self._select_image(None)
            return
        old_selected_name = None
        old_display_name = None
        try:
            sel = getattr(self, '_selected_index', None)
            if sel is not None and 0 <= int(sel) < len(imgs):
                old_selected_name = str(imgs[int(sel)].get('name', "") or "")
        except Exception:
            old_selected_name = None
        try:
            disp = getattr(self, '_display_index', None)
            if disp is not None and 0 <= int(disp) < len(imgs):
                old_display_name = str(imgs[int(disp)].get('name', "") or "")
        except Exception:
            old_display_name = None
        self._images = new_imgs
        self._sync_names_edit_from_images()
        new_sel = None
        if old_selected_name:
            for i, it in enumerate(new_imgs):
                if str(it.get('name', "") or "") == old_selected_name:
                    new_sel = i
                    break
        new_disp = None
        if old_display_name:
            for i, it in enumerate(new_imgs):
                if str(it.get('name', "") or "") == old_display_name:
                    new_disp = i
                    break
        if new_sel is not None:
            self._select_image(new_sel)
            return
        self._selected_index = None
        self._selected_indices = set()
        self._display_index = new_disp if new_disp is not None else 0
        self._set_single_preview(int(self._display_index))
        self._rebuild_batch_canvas()
        try:
            self._sync_similarity_slider_from_selected()
        except Exception:
            pass

    def _grab_pixmap_via_printwindow(self, hwnd, x, y, w, h):
        
        try:
            import ctypes as _c
            from ctypes import wintypes as _w
        except Exception:
            return None
        try:
            client_rect = self._get_client_rect_screen(int(hwnd))
        except Exception:
            client_rect = None
        if client_rect is None or client_rect.isEmpty():
            return None
        cw = max(1, int(client_rect.width() or 0))
        ch = max(1, int(client_rect.height() or 0))
        try:
            from mainapp.worker.batch_capture import grab_pixmap_via_printwindow
        except Exception:
            return None
        try:
            return grab_pixmap_via_printwindow(int(hwnd), int(x), int(y), int(w), int(h), cw, ch)
        except Exception:
            return None

    def _grab_pixmap_from_img_range(self):
        r = self._parse_rect(self.img_range_edit.text())
        if r is None:
            return None
        x, y, w, h = r
        try:
            hwnd = int(self._get_bound_hwnd() or 0)
        except Exception:
            hwnd = 0
        if hwnd > 0:
            result = self._grab_pixmap_via_printwindow(hwnd, x, y, w, h)
            if result is not None:
                return result
            client_rect = self._get_client_rect_screen(int(hwnd))
            if client_rect is None or client_rect.isEmpty():
                return None
            rect = QRect(int(client_rect.left() + x), int(client_rect.top() + y), int(w), int(h))
            try:
                rect = rect.intersected(QRect(client_rect))
            except Exception:
                pass
        else:
            rect = QRect(int(x), int(y), int(w), int(h))
        if rect.isEmpty():
            return None
        return self._grab_pixmap_from_screen_rect(rect)

    def _apply_preview_pixmap(self, pm: QPixmap | None):
        if pm is None:
            return
        self._preview_source_pixmap = pm
        try:
            vw, vh = self._preview_viewport_size()
        except Exception:
            vw, vh = 1, 1
        try:
            iw = int(pm.width() or 0)
            ih = int(pm.height() or 0)
        except Exception:
            iw = 0
            ih = 0
        w = max(int(vw), int(iw), 1)
        h = max(int(vh), int(ih), 1)
        try:
            self.preview_label.setPixmap(pm)
        except Exception:
            pass
        try:
            self.preview_label.setMinimumSize(int(w), int(h))
            self.preview_label.resize(int(w), int(h))
        except Exception:
            pass

    def _capture_once_to_ui(self, pixmap: QPixmap | None = None, change_display: bool = False, skip_ui: bool = False):
        
        pm = pixmap if pixmap is not None else self._grab_pixmap_from_img_range()
        if pm is None:
            return
        name = self._with_default_single_shot_similarity(self._next_image_name())
        file_base = ""
        try:
            file_base = str(name or "").split('-', 1)[0].strip()
        except Exception:
            file_base = ""
        if not file_base:
            file_base = self._generate_af_basename()
        if not skip_ui:
            try:
                if isinstance(getattr(self, '_images', None), list) and self._images:
                    self._images = []
                    self._selected_index = None
                    self._selected_indices = set()
                    self._display_index = None
            except Exception:
                pass
        try:
            self._images.append({'name': str(name), 'pixmap': pm, 'file_base': file_base, 'subfolder': '单张截图'})
        except Exception:
            self._images = [{'name': str(name), 'pixmap': pm, 'file_base': file_base, 'subfolder': '单张截图'}]
        if skip_ui:
            return
        self._sync_names_edit_from_images()
        imgs = list(getattr(self, '_images', []) or [])
        if getattr(self, '_display_index', None) is None:
            self._display_index = 0
        elif change_display:
            self._display_index = len(imgs) - 1
        disp = getattr(self, '_display_index', 0)
        try:
            disp = int(disp)
        except Exception:
            disp = 0
        disp = max(0, min(len(imgs) - 1, disp))
        self._display_index = disp
        self._set_single_preview(disp)
        self._rebuild_batch_canvas()

    def _stop_pick_session(self):
        try:
            if self._pick_session is not None:
                try:
                    self._pick_session.stop()
                except Exception:
                    pass
                self._pick_session = None
        except Exception:
            pass

    def _whole_client_range_text(self) -> str:
        """绑定窗口的整个客户区 -> "0,0,w,h"; 没绑定/拿不到就返回 ""。

        与「范围」按钮同一口径 (识别范围是客户区相对坐标)。
        """
        try:
            cr = self._bound_client_rect()
        except Exception:
            cr = None
        if cr is None:
            return ""
        try:
            return "0,0,{},{}".format(int(max(1, cr.width())), int(max(1, cr.height())))
        except Exception:
            return ""

    def _start_pick_rec_range(self):
        self._stop_pick_session()
        try:
            from mainapp.quseqi.fangdaqi import start_screenshot_picker
        except Exception:
            return
        bound_hwnd = 0
        try:
            bound_hwnd = int(self._get_bound_hwnd() or 0)
        except Exception:
            bound_hwnd = 0





        def _on_picked(region):
            try:
                r = getattr(region, 'rect', None)
                if r is None:
                    return
                # 只是点了一下(没拖动) -> 记下来就是 "x,y,1,1" 这样一个点。
                # 绑定了窗口时默认给整个客户区 (与「范围」按钮同一口径)。
                _whole = ""
                try:
                    if int(r.width()) <= 4 or int(r.height()) <= 4:
                        _whole = self._whole_client_range_text()
                except Exception:
                    _whole = ""
                if _whole:
                    self._last_rect = None
                    try:
                        self.rec_range_edit.setText(_whole)
                    except Exception:
                        pass
                    # 整窗 = "0,0,w,h" = 客户区相对坐标
                    self._rec_range_space = '客户区'
                else:
                    self._last_rect = r
                    try:
                        self.rec_range_edit.setText(f"{r.x()},{r.y()},{r.width()},{r.height()}")
                    except Exception:
                        pass
                    # 框选器知道自己有没有减客户区原点, 把它记下来随参数一起存
                    try:
                        self._rec_range_space = str(getattr(region, 'space', '') or '')
                    except Exception:
                        self._rec_range_space = ''
            except Exception:
                pass
            try:
                self.raise_()
                self.activateWindow()
            except Exception:
                pass

        def _on_canceled():
            try:
                self.raise_()
                self.activateWindow()
            except Exception:
                pass

        self._pick_session = start_screenshot_picker(
            on_picked=_on_picked,
            on_canceled=_on_canceled,
            magnifier_style='crosshair',
            bound_hwnd=bound_hwnd,
        )

    def _on_whole_window_clicked(self):
        







        cr = self._bound_client_rect()
        if cr is None:

            try:
                self._update_whole_window_btn_state()
            except Exception:
                pass
            try:
                QMessageBox.information(self, L('msg_tip'),
                                        L('dlg_img_whole_window_need_bind'))
            except Exception:
                pass
            return
        try:
            w = max(1, int(cr.width()))
            h = max(1, int(cr.height()))
        except Exception:
            return
        try:
            self.rec_range_edit.setText('0,0,{},{}'.format(int(w), int(h)))
        except Exception:
            pass
        self._rec_range_space = '客户区'

    def _start_pick_img_range(self):
        self._stop_pick_session()
        try:
            from mainapp.quseqi.fangdaqi import start_screenshot_picker
        except Exception:
            return
        bound_hwnd = 0
        try:
            bound_hwnd = int(self._get_bound_hwnd() or 0)
        except Exception:
            bound_hwnd = 0




        try:
            is_batch_mode = (lv_rev(str(self.shot_mode_combo.currentText() or ""), ['单张截图', '批量截图']) == '批量截图')
        except Exception:
            is_batch_mode = False

        def _on_picked(region):
            try:
                try:
                    self._stop_batch_capture()
                except Exception:
                    pass
                try:
                    self._batch_active = False
                except Exception:
                    pass
                r = getattr(region, 'rect', None)
                if r is None:
                    return
                # 只点了一下(没拖动) -> 默认整个客户区 (拿不到绑定窗口时保持原样)
                _whole = ""
                try:
                    if int(r.width()) <= 4 or int(r.height()) <= 4:
                        _whole = self._whole_client_range_text()
                except Exception:
                    _whole = ""
                if _whole:
                    self._last_rect = None
                    try:
                        self.img_range_edit.setText(_whole)
                    except Exception:
                        pass
                    self._img_range_space = '客户区'
                else:
                    self._last_rect = r
                    try:
                        self.img_range_edit.setText(f"{r.x()},{r.y()},{r.width()},{r.height()}")
                    except Exception:
                        pass
                    # 记下这串坐标的坐标系 (框选时有没有减客户区原点)
                    try:
                        self._img_range_space = str(getattr(region, 'space', '') or '')
                    except Exception:
                        self._img_range_space = ''
                if is_batch_mode:
                    return
                img = None if _whole else getattr(region, 'image', None)
                pm = None
                if img is not None:
                    try:
                        pm = QPixmap.fromImage(img)
                    except Exception:
                        pm = None
                try:
                    self._capture_once_to_ui(pixmap=pm, change_display=True)
                except Exception:
                    try:
                        self._capture_once_to_ui(change_display=True)
                    except Exception:
                        pass
            except Exception:
                pass
            try:
                self.raise_()
                self.activateWindow()
            except Exception:
                pass

        def _on_canceled():
            try:
                self.raise_()
                self.activateWindow()
            except Exception:
                pass

        self._pick_session = start_screenshot_picker(
            on_picked=_on_picked,
            on_canceled=_on_canceled,
            magnifier_style='crosshair',
            bound_hwnd=bound_hwnd,
        )

    def _start_batch_pick_img_range(self):
        self._start_pick_img_range()

    def _on_batch_start_toggled(self, on: bool):
        if on:
            self._start_batch_capture()
        else:
            self._stop_batch_capture()

    def _hotkey_toggle_batch_capture(self):
        """快捷键触发「开始 / 停止」(批量截图那颗按钮): 直接翻按钮, 走它原来的分支。"""
        try:
            self.batch_start_btn.setChecked(not bool(self.batch_start_btn.isChecked()))
        except Exception:
            pass

    def _update_batch_start_btn_text(self, values=None):
        """「开始 / 停止」那颗按钮的文案 = 当前状态 + 配的快捷键。"""
        try:
            on = bool(self.batch_start_btn.isChecked())
        except Exception:
            on = False
        try:
            base = L('dlg_stop') if on else L('dlg_start')
        except Exception:
            return
        try:
            # 文案与最小宽度一起上: 只 setText 的话布局会把按钮压扁, 长文案被切掉。
            from mainapp.zujian.card_hotkeys import set_hotkey_label
            from mainapp.zujian.hotkey_config import HK_CARD_IMG_START
            set_hotkey_label(self.batch_start_btn, base, HK_CARD_IMG_START, values)
        except Exception:
            try:
                self.batch_start_btn.setText(base)
            except Exception:
                pass

    def _refresh_card_hotkey_labels(self, values=None):
        """软件设置里改过图片卡片的快捷键 -> 三颗按钮的文案 + 行宽跟着刷。"""
        try:
            from mainapp.zujian.card_hotkeys import set_hotkey_label
            from mainapp.zujian.hotkey_config import HK_CARD_IMG_RANGE, HK_CARD_IMG_SHOT
            set_hotkey_label(self.pick_range_btn,
                             L('dlg_range'), HK_CARD_IMG_RANGE, values)
            set_hotkey_label(self.screenshot_btn,
                             L('dlg_img_screenshot'), HK_CARD_IMG_SHOT, values)
        except Exception:
            pass
        try:
            self._update_batch_start_btn_text(values)
        except Exception:
            pass
        # 文案变长 -> 那两行容器的宽度上限要重新算一次 (原来卡在 content_w,
        # 长文案会被右边缘切掉; _align_row_right_edges 会按 minimumSizeHint 放宽),
        # 窗口本身也要跟着撑开。
        try:
            self._align_row_right_edges()
        except Exception:
            pass
        try:
            from mainapp.zujian.card_hotkeys import fit_dialog_to_content
            fit_dialog_to_content(self)
        except Exception:
            pass

    def _start_batch_capture(self):
        if getattr(self, '_batch_running', False):
            return

        try:
            if isinstance(getattr(self, '_images', None), list) and self._images:
                kept = [it for it in self._images if str(it.get('subfolder', "") or "") != '批量截图']
                if len(kept) != len(self._images):
                    self._images = kept
                    self._selected_index = None
                    self._selected_indices = set()
                    self._display_index = 0 if kept else None
                    try:
                        self._sync_names_edit_from_images()
                    except Exception:
                        pass
                    try:
                        self._rebuild_batch_canvas()
                    except Exception:
                        pass
                    try:
                        if kept:
                            self._set_single_preview(0)
                        else:
                            self._set_single_preview(None)
                    except Exception:
                        pass
        except Exception:
            pass

        img_range_text = self.img_range_edit.text() if hasattr(self, 'img_range_edit') else ""
        if self._parse_rect(img_range_text) is None:
            self._highlight_img_range_error()
            try:
                self.img_range_edit.setToolTip(L('dlg_img_fill_range_first'))
            except Exception:
                pass
            try:
                self.batch_start_btn.setChecked(False)
            except Exception:
                pass
            try:
                self.img_range_edit.setFocus()
            except Exception:
                pass
            return
        self._clear_img_range_error()

        threshold_pct = 10
        try:
            threshold_pct = int(self.batch_threshold_input.value())
        except Exception:
            threshold_pct = 10
        if threshold_pct < 1:
            threshold_pct = 1
        elif threshold_pct > 50:
            threshold_pct = 50
        change_threshold = float(threshold_pct) / 100.0

        duration_sec = 0
        try:
            dur_text = str(self.batch_duration_edit.text() or "").strip()
            if dur_text:
                duration_sec = max(1, int(dur_text))
        except Exception:
            duration_sec = 0
        timed_mode = duration_sec > 0

        if timed_mode and duration_sec > 120:
            try:
                box = QMessageBox(self)
                box.setWindowTitle(L('dlg_img_confirm'))
                box.setIcon(QMessageBox.Question)
                box.setText(L('dlg_img_long_duration').format(sec=duration_sec))
                yes_btn = box.addButton(L('btn_ok'), QMessageBox.AcceptRole)
                no_btn = box.addButton(L('btn_cancel'), QMessageBox.RejectRole)
                box.setDefaultButton(no_btn)
                box.exec()
                ans = box.clickedButton()
                proceed = (ans == yes_btn)
            except Exception:
                proceed = True
            if not proceed:
                try:
                    self.batch_start_btn.setChecked(False)
                except Exception:
                    pass
                return
        if not bool(getattr(self, '_batch_active', False)):
            try:
                self._images = []
                self._selected_indices = set()
                self._selected_index = None
                self._display_index = None
            except Exception:
                pass
            try:
                self._sync_names_edit_from_images()
            except Exception:
                pass
            try:
                self._set_single_preview(None)
            except Exception:
                pass
            try:
                self._clear_batch_canvas()
            except Exception:
                pass
        self._batch_active = True
        self._batch_running = True
        self._batch_timed_mode = bool(timed_mode)
        self._batch_duration_sec = int(duration_sec)

        try:
            self.progress_bar.setRange(0, 0)
            if timed_mode:
                self.progress_label.setText(L('dlg_img_capturing_timed').format(sec=duration_sec))
            else:
                self.progress_label.setText(L('dlg_img_capturing_manual'))
            self._progress_container.setVisible(True)
        except Exception:
            pass

        try:
            from mainapp.worker.batch_capture import BatchCaptureThread
            from PySide6.QtCore import QThread
        except Exception:
            self.progress_label.setText(L('dlg_img_thread_unavailable'))
            try:
                self.batch_start_btn.setChecked(False)
            except Exception:
                pass
            return
        r = self._parse_rect(img_range_text)
        img_x, img_y, img_w, img_h = (r if r else (0, 0, 0, 0))
        try:
            hwnd = int(self._get_bound_hwnd() or 0)
        except Exception:
            hwnd = 0
        client_w, client_h = 0, 0
        if hwnd > 0:
            try:
                cr = self._get_client_rect_screen(hwnd)
                if cr is not None and not cr.isEmpty():
                    client_w = int(cr.width())
                    client_h = int(cr.height())
            except Exception:
                pass
        try:
            self._batch_worker_thread = QThread(self)
            self._batch_worker = BatchCaptureThread()
            self._batch_worker.moveToThread(self._batch_worker_thread)
            self._batch_worker.frame_captured.connect(self._on_batch_frame_captured)
            self._batch_worker.capture_finished.connect(self._on_batch_capture_finished)
            try:
                self._batch_worker.progress_changed.connect(self._on_batch_progress)
            except Exception:
                pass
            try:
                self._batch_worker_thread.started.connect(self._batch_worker.run_capture)
            except Exception:
                _worker_ref = self._batch_worker
                self._batch_worker_thread.started.connect(
                    lambda w=_worker_ref: w.run_capture()
                )
            self._batch_worker.configure(
                img_x, img_y, img_w, img_h, hwnd, client_w, client_h,
                change_threshold,
                80,
                int(duration_sec),
            )
            self._batch_worker_thread.start()
        except Exception:
            self._batch_worker_thread = None
            self._batch_worker = None

        try:
            self._batch_ui_refresh_timer.start()
        except Exception:
            pass

    def _stop_batch_capture(self):
        self._batch_running = False

        try:
            worker = getattr(self, '_batch_worker', None)
            if worker is not None:
                worker.stop()
        except Exception:
            pass
        try:
            thread = getattr(self, '_batch_worker_thread', None)
            if thread is not None and thread.isRunning():
                thread.quit()
                thread.wait(1000)
        except Exception:
            pass
        try:
            worker = getattr(self, '_batch_worker', None)
            if worker is not None:
                try:
                    worker.frame_captured.disconnect()
                except Exception:
                    pass
                try:
                    worker.capture_finished.disconnect()
                except Exception:
                    pass
                try:
                    worker.progress_changed.disconnect()
                except Exception:
                    pass
                try:
                    worker.capture_progress.disconnect()
                except Exception:
                    pass
        except Exception:
            pass
        self._batch_worker = None
        self._batch_worker_thread = None

        try:
            self._batch_ui_refresh_timer.stop()
        except Exception:
            pass
        try:
            self._batch_frames_since_ui = 0
        except Exception:
            pass
        try:
            self._batch_timed_mode = False
        except Exception:
            pass
        try:
            self._batch_duration_sec = 0
        except Exception:
            pass
        try:
            if hasattr(self, 'batch_start_btn') and self.batch_start_btn.isChecked():
                self.batch_start_btn.setChecked(False)
        except Exception:
            pass

        try:
            self._progress_container.setVisible(False)
        except Exception:
            pass
        try:
            self.progress_bar.setValue(0)
        except Exception:
            pass
        try:
            self.progress_label.setText("")
        except Exception:
            pass

        try:
            self._on_batch_ui_refresh()
        except Exception:
            pass

    def _on_batch_ui_refresh(self):
        
        imgs = list(getattr(self, '_images', []) or [])
        if not imgs:
            return
        try:
            self._batch_frames_since_ui = 0
        except Exception:
            pass
        self._sync_names_edit_from_images()

        try:
            self._display_index = len(imgs) - 1
        except Exception:
            pass
        try:
            self._set_single_preview(self._display_index if self._display_index is not None else 0)
        except Exception:
            pass
        self._append_batch_cells()

    def _append_batch_cells(self):
        

        layout = getattr(self, 'batch_grid', None)
        if layout is None:
            return
        imgs_all = list(getattr(self, '_images', []) or [])
        batch_imgs = [it for it in imgs_all if str(it.get('subfolder', "") or "") == '批量截图']
        if not batch_imgs:
            return
        cells = list(getattr(self, '_batch_cells', []) or [])
        existing = len(cells)
        if existing >= len(batch_imgs):
            return
        cols = 3
        side = int(getattr(self, '_thumb_side', 50) or 50)
        sel = set()
        try:
            sel = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set()))
        except Exception:
            sel = set()
        for slot in range(existing, len(batch_imgs)):
            it = batch_imgs[slot]
            try:
                real_idx = imgs_all.index(it)
            except Exception:
                continue
            cell = _x52ac(slot, self, side=side, parent=self.batch_canvas)
            cell.set_image_index(int(real_idx))
            try:
                cell.set_pixmap(it.get('pixmap', None))
            except Exception:
                pass
            try:
                cell.set_selected(int(real_idx) in sel)
            except Exception:
                pass
            try:
                cell.clicked.connect(self._on_batch_cell_clicked)
            except Exception:
                pass
            row = slot // cols
            col = slot % cols
            try:
                layout.addWidget(cell, row, col, Qt.AlignLeft | Qt.AlignTop)
            except Exception:
                pass
            cells.append(cell)
        self._batch_cells = cells
        try:
            self._batch_canvas_signature = (len(batch_imgs), tuple(id(it) for it in batch_imgs))
        except Exception:
            pass
        try:
            self._recalc_batch_canvas_size()
        except Exception:
            pass

    def _on_batch_frame_captured(self, frame_index: int, qimage):
        
        try:
            pm = QPixmap.fromImage(qimage)
        except Exception:
            return
        if pm.isNull():
            return
        name = self._next_image_name()
        file_base = ""
        try:
            file_base = str(name or "").split('-', 1)[0].strip()
        except Exception:
            file_base = ""
        if not file_base:
            file_base = self._generate_af_basename()
        try:
            self._images.append({'name': str(name), 'pixmap': pm, 'file_base': file_base, 'subfolder': '批量截图'})
        except Exception:
            self._images = [{'name': str(name), 'pixmap': pm, 'file_base': file_base, 'subfolder': '批量截图'}]
        self._batch_frames_since_ui += 1

    def _on_batch_capture_finished(self, total_frames: int):
        
        self._stop_batch_capture()

    def _on_batch_progress(self, current: int, total: int = 0, phase: str = ""):
        
        try:
            if not bool(getattr(self, '_batch_running', False)):
                return
        except Exception:
            pass
        try:
            self.progress_bar.setRange(0, 0)
        except Exception:
            pass
        try:
            if phase:
                self.progress_label.setText(L('dlg_img_captured_phase').format(phase=phase, count=int(current)))
            else:
                self.progress_label.setText(L('dlg_img_captured_count').format(count=int(current)))
        except Exception:
            pass

    def _start_screenshot(self):
        try:
            self._start_pick_img_range()
        except Exception:
            pass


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

