"""坐标范围校验、窗口采集和单次截图。"""
import os
import sys
from PySide6.QtCore import QRect
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QMessageBox
from mainapp.zujian.lang_table import t as L, v_rev as lv_rev


class ImageCapture:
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

    def _start_screenshot(self):
        try:
            self._start_pick_img_range()
        except Exception:
            pass
