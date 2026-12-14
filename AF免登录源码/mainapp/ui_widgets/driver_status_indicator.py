import base64 as _afb
_afk = b'Pt$\xaaVO\xc7\xe3@E;7Y\x13\xdd\xbd\xbdU\xd3\x95(\x0cqx'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv





















from PySide6.QtCore import Qt, QPoint, QSize, QTimer
from PySide6.QtGui import QPainter, QColor, QBrush, QPen, QFontMetrics
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QGraphicsDropShadowEffect,
)



_x7af8 = QColor(_afd('c0US62V7hg=='))
_xec61 = QColor(_afd('czFl6GV//w=='))
_xe836 = QColor(_afd('czBnmGB98Q=='))
_xe40b = QColor(0, 0, 0, 30)
_x7f23 = QColor(0, 0, 0, 80)


class _x834e:
    











    def __init__(self, text: str, global_pos: QPoint):
        self._container = QWidget()
        self._container.setWindowFlags(Qt.ToolTip | Qt.FramelessWindowHint)
        self._container.setAttribute(Qt.WA_TranslucentBackground)
        self._container.setAttribute(Qt.WA_ShowWithoutActivating, True)

        self._container.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._container.setAttribute(Qt.WA_NoMousePropagation, True)

        layout = QVBoxLayout(self._container)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(0)

        self._label = QLabel(text)

        self._label.setWordWrap(False)
        self._label.setStyleSheet(
            _afd('AThFyDMj55hgZVlWOni6z9IgvfESLAMfMhUMmGN668NycQMbeSHvjZF14aYdJUpYcBdLxjk9/cNjcH8DaSDqhp11o/RMaBgWN04EkiY359J0NUMMeTO/0s8xtucFfhAcOQFXkHZ3t5t7ZRtVNmG52M9v86RYdFELPxhNznZsgtsEcHoEYjP929I7p7hbZQsdalQVmiY7/J4=')
        )

        self._label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        layout.addWidget(self._label)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(0, 0, 0, 80))
        self._container.setGraphicsEffect(shadow)


        fm = QFontMetrics(self._label.font())
        lines = str(text or "").split(_afd('Wg=='))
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

    def move_to(self, global_pos: QPoint):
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

    def set_text(self, text: str):
        




        try:
            text = str(text or "")
        except Exception:
            text = ""
        try:
            self._label.setText(text)
        except Exception:
            return
        try:
            fm = QFontMetrics(self._label.font())
            lines = text.split(_afd('Wg=='))
            max_w = 0
            for line in lines:


                w = int(fm.boundingRect(line).width())
                if w > max_w:
                    max_w = w
            label_w = max_w + 28 + 2 + 6
            self._label.setFixedWidth(int(label_w))
            self._container.adjustSize()
        except Exception:
            pass


class DriverStatusIndicator(QWidget):
    







    DOT_SIZE = 14
    POPUP_HIDE_DELAY_MS = 200

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(QSize(self.DOT_SIZE + 8, self.DOT_SIZE + 8))
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("")
        self.setMouseTracking(True)
        self._color = _xe836
        self._hovered = False
        self._popup = None
        self._last_status_lines = None

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self._on_hide_timer_timeout)
        self.setAttribute(Qt.WA_StyledBackground, False)

    def sizeHint(self):
        return QSize(self.DOT_SIZE + 8, self.DOT_SIZE + 8)

    def paintEvent(self, event):
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing, True)
            r = self.rect()
            d = self.DOT_SIZE
            cx = int(r.width() / 2)
            cy = int(r.height() / 2)

            circle_rect = (cx - d // 2, cy - d // 2, d, d)
            p.setPen(QPen(_x7f23 if self._hovered else _xe40b, 1))
            p.setBrush(QBrush(self._color))
            p.drawEllipse(*circle_rect)
        finally:
            try:
                p.end()
            except Exception:
                pass

    def refresh(self):
        
        try:
            from mainapp.worker.shibiecesi.driver_init import (
                get_driver_statuses,
                get_driver_status_text_lines,
            )
            st = get_driver_statuses()
            summary = st.get(_afd('IwFJxzc9vg==')) or {}
            ok_count = int(summary.get(_afd('Px97yTk6qZc='), 0) or 0)
            if ok_count >= 3:
                self._color = _x7af8
            elif ok_count >= 1:
                self._color = _xec61
            else:
                self._color = _xe836
            try:
                self._last_status_lines = get_driver_status_text_lines()
            except Exception:
                self._last_status_lines = None



            if self._popup is not None and self._last_status_lines:
                try:
                    text = _afd('Wg==').join(self._last_status_lines)
                    self._popup.set_text(text)
                except Exception:
                    pass
        except Exception:
            self._color = _xe836
            self._last_status_lines = None
        try:
            self.update()
        except Exception:
            pass

    def _show_popup(self):
        if not self._last_status_lines:
            return
        try:
            text = _afd('Wg==').join(self._last_status_lines)
        except Exception:
            return

        gp = self.mapToGlobal(QPoint(self.width(), self.height() // 2))
        if self._popup is None:
            self._popup = _x834e(text, gp)
        else:
            self._popup.move_to(gp)

    def _destroy_popup(self):
        if self._popup is not None:
            try:
                self._popup.destroy()
            except Exception:
                pass
            self._popup = None

    def _on_hide_timer_timeout(self):
        

        if self._hovered:
            return
        try:
            from PySide6.QtGui import QCursor
            local_pos = self.mapFromGlobal(QCursor.pos())
            if self.rect().contains(local_pos):
                return
        except Exception:
            pass
        self._destroy_popup()

    def enterEvent(self, event):
        self._hovered = True

        try:
            self._hide_timer.stop()
        except Exception:
            pass
        try:
            self.update()
        except Exception:
            pass
        self._show_popup()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        try:
            self.update()
        except Exception:
            pass



        try:
            self._hide_timer.start(self.POPUP_HIDE_DELAY_MS)
        except Exception:

            self._destroy_popup()
        super().leaveEvent(event)

    def mouseMoveEvent(self, event):


        if not self._hovered:
            self._hovered = True
            try:
                self._hide_timer.stop()
            except Exception:
                pass
            self._show_popup()
        super().mouseMoveEvent(event)
