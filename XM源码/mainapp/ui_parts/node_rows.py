"""展示行和判断控件的布局。"""
from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import QComboBox, QGraphicsProxyWidget, QGraphicsSimpleTextItem
from .rows import InfoRowItem
from .theme import _afd, current_theme


class NodeRows:
    def _info_rows_count_hint(self):
        spec_name = ""
        try:
            spec_name = str(getattr(getattr(self, _afd('Q6PzAQ=='), None), _afd('XrL7Bw=='), "") or "")
        except Exception:
            spec_name = ""
        if spec_name == _afd('1UM5h5XW'):
            try:
                ctrl = str((getattr(self, _afd('QLLkA3k5'), {}) or {}).get(_afd('1UM5h5XWGw/R920S'), _afd('10gihJrvGBHZ928M')) or _afd('10gihJrvGBHZ928M'))
            except Exception:
                ctrl = _afd('10gihJrvGBHZ928M')
            n = 1
            if ctrl != _afd('10gihJrvGBHZ928M'):
                n += 2
                try:
                    hk = str((getattr(self, _afd('QLLkA3k5'), {}) or {}).get(_afd('1UM5h5XWGgLb+3EK'), _afd('1WQwi4Dk')) or _afd('1WQwi4Dk'))
                except Exception:
                    hk = _afd('1WQwi4Dk')
                if hk in {_afd('2Uc4hY/SGAzj+3EK'), _afd('2Uc4hY/SGjry93Us82GE')}:
                    try:
                        keys = str((getattr(self, _afd('QLLkA3k5'), {}) or {}).get(_afd('1UM5h5XWGw3/+3EK'), "") or "").strip()
                    except Exception:
                        keys = ""
                    if keys:
                        n += 1
            return n
        if spec_name == _afd('1W4Dh5z8'):
            return 2
        if spec_name == _afd('2Uc4hY/S'):
            return 3
        if spec_name == _afd('12Atha/V'):
            return 2
        if spec_name == _afd('2W82hLTN'):
            try:
                params = getattr(self, _afd('QLLkA3k5'), {}) or {}
            except Exception:
                params = {}
            try:
                exec_mode = str(params.get(_afd('1loxirXGGxfP91kr'), _afd('1V4Dh5Px')) or _afd('1V4Dh5Px'))
            except Exception:
                exec_mode = _afd('1V4Dh5Px')
            return 3
        if spec_name == _afd('1UgohZ3N'):
            return 2
        if spec_name == _afd('2XEKip34'):
            return 2
        if spec_name == _afd('1VwOh5jc'):
            return 2
        if spec_name == _afd('f5DE'):
            try:
                params = getattr(self, _afd('QLLkA3k5'), {}) or {}
            except Exception:
                params = {}
            try:
                op_mode = str(params.get(_afd('1kAbhqnWGynX91kr'), _afd('1VsyhILnGjrl9Hs4')) or _afd('1VsyhILnGjrl9Hs4'))
            except Exception:
                op_mode = _afd('1VsyhILnGjrl9Hs4')
            return 3
        return 0

    def _refresh_info_rows(self):
        spec_name = ""
        try:
            spec_name = str(getattr(getattr(self, _afd('Q6PzAQ=='), None), _afd('XrL7Bw=='), "") or "")
        except Exception:
            spec_name = ""
        for it in list(getattr(self, _afd('Wb3wDUs4kvYF'), []) or []):
            try:
                sc = self.scene()
                if sc is not None:
                    sc.removeItem(it)
                else:
                    it.setParentItem(None)
            except Exception:
                pass
        self.info_rows = []
        self._info_height = 0
        if spec_name in {_afd('1WggiqvV'), _afd('1Gs7iqnm')}:
            return
        try:
            params = getattr(self, _afd('QLLkA3k5'), {}) or {}
        except Exception:
            params = {}
        rows = []
        if spec_name == _afd('1UM5h5XW'):
            try:
                ctrl = str(params.get(_afd('1UM5h5XWGw/R920S'), _afd('10gihJrvGBHZ928M')) or _afd('10gihJrvGBHZ928M'))
            except Exception:
                ctrl = _afd('10gihJrvGBHZ928M')
            rows.append((_afd('1UM5h5XWGw/R920S'), ctrl, [_afd('10gihJrvGBHZ928M'), _afd('11A7i4DkGw/R920S')]))
            if ctrl != _afd('10gihJrvGBHZ928M'):
                try:
                    mode = str(params.get(_afd('1UM5h5XWGynX91kr'), _afd('11Evh5Px')) or _afd('11Evh5Px'))
                except Exception:
                    mode = _afd('11Evh5Px')
                try:
                    hk = str(params.get(_afd('1UM5h5XWGgLb+3EK'), _afd('1WQwi4Dk')) or _afd('1WQwi4Dk'))
                except Exception:
                    hk = _afd('1WQwi4Dk')
                rows.append((_afd('1UM5h5XWGynX91kr'), mode, [_afd('1l8fhqnF'), _afd('11Evh5Px')]))
                rows.append((_afd('1UM5h5XWGgLb+3EK'), hk, [_afd('1WQwi4Dk'), _afd('1Vwli4Dk'), _afd('1Gs7i4Dk'), _afd('1VobhqrtFBXY'), _afd('1UMYhqrtFBXY'), _afd('2Uc4hY/SGAzj+3EK'), _afd('2Uc4hY/SGjry93Us82GE')]))
                if hk in {_afd('2Uc4hY/SGAzj+3EK'), _afd('2Uc4hY/SGjry93Us82GE')}:
                    try:
                        keys = str(params.get(_afd('1UM5h5XWGw3/+3EK'), "") or "").strip()
                    except Exception:
                        keys = ""
                    if keys:
                        rows.append((None, keys, None))
        elif spec_name == _afd('1W4Dh5z8'):
            try:
                draft_name = str(params.get(_afd('1W4Dh5z8GxTG9GgK/2Wn'), "") or "").strip()
            except Exception:
                draft_name = ""
            try:
                inject_mode = str(params.get(_afd('1mA+h5HvGynX93sv'), _afd('1ko4i5TQFBXY+1kE')) or _afd('1ko4i5TQFBXY+1kE'))
            except Exception:
                inject_mode = _afd('1ko4i5TQFBXY+1kE')
            if inject_mode not in {_afd('1ko4i5TQFBXY+1kE'), _afd('eJrSi737GAve'), _afd('124BhJ7KFCjH928M'), _afd('2EoMhJ/VFCjH928M')}:
                inject_mode = _afd('1ko4i5TQFBXY+1kE')
            rows.append((_afd('1kYmhJnkGBH7'), draft_name, None))
            rows.append((_afd('1mA+h5HvGynX93sv'), inject_mode, [_afd('1ko4i5TQFBXY+1kE'), _afd('eJrSi737GAve'), _afd('124BhJ7KFCjH928M'), _afd('2EoMhJ/VFCjH928M')]))
        elif spec_name == _afd('2XEKip34'):
            try:
                rec_mode = str(params.get(_afd('2HwQh5zhGynX91kr'), _afd('1Vobh5v6GynX91kr')) or _afd('1Vobh5v6GynX91kr'))
            except Exception:
                rec_mode = _afd('1Vobh5v6GynX91kr')
            color_text = ""
            try:
                color_text = str(params.get(_afd('2XEKip34'), "") or "").strip()
            except Exception:
                color_text = ""
            rows.append((_afd('2HwQh5zhGynX91kr'), rec_mode, [_afd('1Vobh5v6GynX91kr'), _afd('1UMYh5v6GynX91kr')]))
            rows.append((None, color_text, None))
        elif spec_name == _afd('f5DE'):
            try:
                rec_mode = str(params.get(_afd('2HwQh5zhGynX91kr'), _afd('1Vobh5v6GynX91kr')) or _afd('1Vobh5v6GynX91kr'))
            except Exception:
                rec_mode = _afd('1Vobh5v6GynX91kr')
            try:
                op_mode = str(params.get(_afd('1kAbhqnWGynX91kr'), _afd('1VsyhILnGjrl9Hs4')) or _afd('1VsyhILnGjrl9Hs4'))
            except Exception:
                op_mode = _afd('1VsyhILnGjrl9Hs4')
            rows.append((_afd('2HwQh5zhGynX91kr'), rec_mode, [_afd('1Vobh5v6GynX91kr'), _afd('1UMYh5v6GynX91kr')]))
            rows.append((_afd('1kAbhqnWGynX91kr'), op_mode, [_afd('1VsyhILnGjrl9Hs4'), _afd('1lwGh5vcGxfx90gz')]))
            try:
                judge_mode = str(params.get(_afd('1VsyhILnGynX91kr'), _afd('134fhq7E')) or _afd('134fhq7E'))
            except Exception:
                judge_mode = _afd('134fhq7E')
            rows.append((_afd('1VsyhILnGynX91kr'), judge_mode, [_afd('1V8Th4Th'), _afd('134fhq7E'), _afd('1Xcxhq7E'), _afd('1WMZhq7E'), _afd('1Xcxhq7EGiz/9l8q'), _afd('1WMZhq7EGiz/9l8q')]))
        elif spec_name == _afd('1UgohZ3N'):
            try:
                mode = str(params.get(_afd('2HwQh4/0GynX91kr'), _afd('1Vobh5v6GynX91kr')) or _afd('1Vobh5v6GynX91kr'))
            except Exception:
                mode = _afd('1Vobh5v6GynX91kr')
            try:
                range_text = str(params.get(_afd('2HwQh5zhFQ31934Q'), "") or "").strip()
            except Exception:
                range_text = ""
            rows.append((_afd('2HwQh4/0GynX91kr'), mode, [_afd('1Vobh5v6GynX91kr'), _afd('1UMYh5v6GynX91kr')]))
            rows.append((None, range_text, None))
        elif spec_name == _afd('1VwOh5jc'):
            try:
                d_type = str(params.get(_afd('1G0whKHBGjDN93sv'), _afd('1UgohZ3N')) or _afd('1UgohZ3N'))
            except Exception:
                d_type = _afd('1UgohZ3N')
            try:
                rec_mode = str(params.get(_afd('2HwQh5zhGynX91kr'), _afd('1Vobh5v6GynX91kr')) or _afd('1Vobh5v6GynX91kr'))
            except Exception:
                rec_mode = _afd('1Vobh5v6GynX91kr')
            rows.append((_afd('1G0whKHBGjDN93sv'), d_type, [_afd('1UgohZ3N'), _afd('2XEKip34'), _afd('1kURh7nd')]))
            rows.append((_afd('2HwQh5zhGynX91kr'), rec_mode, [_afd('1Vobh5v6GynX91kr'), _afd('1UMYh5v6GynX91kr')]))
        elif spec_name == _afd('12Atha/V'):
            try:
                op = str(params.get(_afd('1kAbhqnWGjDN93sv'), _afd('1loFh6jKGin9918r')) or _afd('1loFh6jKGin9918r'))
            except Exception:
                op = _afd('1loFh6jKGin9918r')
            rows.append((_afd('1kAbhqnWGjDN93sv'), op, [_afd('1loFh6jKGin9918r'), _afd('12gFhInVFT7t9U0v'), _afd('1VYlhIjw'), _afd('2VQbh4Tl'), _afd('1k0Sh6/wFS/X9HIS/2yC'), _afd('2Hw7i4v5GxPb9G8B')]))
            detail = ""
            if op == _afd('1loFh6jKGin9918r'):
                try:
                    detail = str(params.get(_afd('13sdh67FFTbZ91sg'), "") or "").strip()
                except Exception:
                    detail = ""
                if not detail:
                    detail = _afd('1k88i5TDGwrf9U0v/0+l')
            elif op == _afd('12gFhInVFT7t9U0v'):
                try:
                    detail = str(params.get(_afd('12gFhInVGin9918r'), "") or "").strip()
                except Exception:
                    detail = ""
                if (not detail) or detail in {_afd('1Vk2iqn3GTnbPMuK'), _afd('1k88hJ30GAnG9U0v/0+l')}:
                    detail = _afd('1k88i5TDGwrf9U0v/0+l')
            elif op == _afd('1k0Sh6/wFS/X9HIS/2yC'):
                try:
                    mode = str(params.get(_afd('2H03hIP8GxfP91kr'), _afd('1VMEirrrGxbA')) or _afd('1VMEirrrGxbA'))
                except Exception:
                    mode = _afd('1VMEirrrGxbA')
                try:
                    dur = int(float(str(params.get(_afd('2H03hIP8GxbA+3Ab'), 0) or 0)))
                except Exception:
                    dur = 0
                detail = f"{mode} {dur}秒" if dur > 0 else _afd('1k88irr0GjzY9HIS82CV')
                try:
                    if bool(params.get(_afd('1VsmhIP8FT7o92Ie'), False)):
                        early = int(float(str(params.get(_afd('2GwIh5PwGibk'), 0) or 0)))
                        if early > 0:
                            detail += f" · {early}秒连出"
                except Exception:
                    pass
            elif op == _afd('2Hw7i4v5GxPb9G8B'):
                try:
                    detail = str(params.get(_afd('2Uwli7bbGxfx9l4S'), "") or "").strip()
                except Exception:
                    detail = ""
                if not detail:
                    detail = _afd('1k88i5TDGwrf+3oX81e7')
                else:
                    try:
                        import os as _os
                        detail = _os.path.basename(detail)
                    except Exception:
                        pass
            else:
                detail = _afd('1kQ2i4jKFCPr90Ey/3qobm3z')
            rows.append((None, detail, None))
        elif spec_name == _afd('2Uc4hY/S'):
            try:
                input_mode = str(params.get(_afd('2G0Fh5HvGynX91kr'), _afd('1Vobh5v6GynX91kr')) or _afd('1Vobh5v6GynX91kr'))
            except Exception:
                input_mode = _afd('1Vobh5v6GynX91kr')
            try:
                exec_mode = str(params.get(_afd('1loxirXGGxfP91kr'), _afd('1V4Dh5Px')) or _afd('1V4Dh5Px'))
            except Exception:
                exec_mode = _afd('1V4Dh5Px')
            try:
                inject_mode = str(params.get(_afd('1mA+h5HvGynX93sv'), _afd('1ko4i5TQFBXY+1kE')) or _afd('1ko4i5TQFBXY+1kE'))
            except Exception:
                inject_mode = _afd('1ko4i5TQFBXY+1kE')
            back_opts = [_afd('1ko4i5TQFBXY+1kE'), _afd('2EoMhJ/VFCjH928M')]
            front_opts = [_afd('1ko4i5TQFBXY+1kE'), _afd('eJrSi737GAve'), _afd('124BhJ7KFCjH928M'), _afd('2EoMhJ/VFCjH928M')]
            if str(input_mode) == _afd('1UMYh5v6GynX91kr'):
                inject_opts = list(back_opts)
            else:
                inject_opts = list(front_opts)
            if inject_mode not in inject_opts:
                inject_mode = _afd('1ko4i5TQFBXY+1kE')
                params[_afd('1mA+h5HvGynX93sv')] = _afd('1ko4i5TQFBXY+1kE')
            rows.append((_afd('2G0Fh5HvGynX91kr'), input_mode, [_afd('1Vobh5v6GynX91kr'), _afd('1UMYh5v6GynX91kr')]))
            rows.append((_afd('1loxirXGGxfP91kr'), exec_mode, [_afd('1V4Dh5Px'), _afd('1Vwah5Px'), _afd('1l8fhqnF'), _afd('1k4oh6jK'), _afd('2G0Fh5HvGxfx9HkI')]))
            rows.append((_afd('1mA+h5HvGynX93sv'), inject_mode, inject_opts))
        elif spec_name == _afd('2W82hLTN'):
            try:
                input_mode = str(params.get(_afd('2G0Fh5HvGynX91kr'), _afd('1Vobh5v6GynX91kr')) or _afd('1Vobh5v6GynX91kr'))
            except Exception:
                input_mode = _afd('1Vobh5v6GynX91kr')
            try:
                exec_mode = str(params.get(_afd('1loxirXGGxfP91kr'), _afd('1V4Dh5Px')) or _afd('1V4Dh5Px'))
            except Exception:
                exec_mode = _afd('1V4Dh5Px')
            try:
                inject_mode = str(params.get(_afd('1mA+h5HvGynX93sv'), _afd('1ko4i5TQFBXY+1kE')) or _afd('1ko4i5TQFBXY+1kE'))
            except Exception:
                inject_mode = _afd('1ko4i5TQFBXY+1kE')
            back_opts = [_afd('1ko4i5TQFBXY+1kE'), _afd('2EoMhJ/VFCjH928M')]
            front_opts = [_afd('1ko4i5TQFBXY+1kE'), _afd('eJrSi737GAve'), _afd('124BhJ7KFCjH928M'), _afd('2EoMhJ/VFCjH928M')]
            if str(input_mode) == _afd('1UMYh5v6GynX91kr'):
                inject_opts = list(back_opts)
            else:
                inject_opts = list(front_opts)
            if inject_mode not in inject_opts:
                inject_mode = _afd('1ko4i5TQFBXY+1kE')
                params[_afd('1mA+h5HvGynX93sv')] = _afd('1ko4i5TQFBXY+1kE')
            rows.append((_afd('2G0Fh5HvGynX91kr'), input_mode, [_afd('1Vobh5v6GynX91kr'), _afd('1UMYh5v6GynX91kr')]))
            rows.append((_afd('1loxirXGGxfP91kr'), exec_mode, [_afd('1V4Dh5Px'), _afd('1Vwah5Px'), _afd('1l8fhqnF'), _afd('1k4oh6jK'), _afd('13Qth57i'), _afd('1WQwh5v5FSbw+kI2'), _afd('1GschqzBFSbw+kI2')]))
            rows.append((_afd('1mA+h5HvGynX93sv'), inject_mode, inject_opts))

        row_gap = 8
        row_h = 28
        avail_w = max(0, int(self.width - self.margin * 2 - 8))
        x = self.margin + 4
        y = self._content_start_y()
        low = False
        try:
            low = bool(getattr(self.scene(), _afd('XLzhPXAvieAffg=='), False)) or bool(getattr(self, _afd('b7/5FUsumPUXe4k='), False))
        except Exception:
            low = False
        for key, value, options in list(rows):
            r = InfoRowItem(self, value, avail_w, row_h, param_key=key, options=options)
            r.setPos(x, y)
            try:
                r.setVisible(not low)
            except Exception:
                pass
            self.info_rows.append(r)
            y += (row_h + row_gap)
        try:
            self._low_detail = bool(low)
        except Exception:
            pass
        n = len(self.info_rows)
        if n > 0:
            self._info_height = (n * row_h) + (max(0, n - 1) * row_gap)

    def _show_decision_controls(self):
        nm = getattr(self.spec, _afd('XrL7Bw=='), "")
        return False

    def create_decision_controls(self):
        if not self._show_decision_controls():
            return
        try:
            if self._dec_true_label is None:
                self._dec_true_label = QGraphicsSimpleTextItem(_afd('108J'), self)
            if self._dec_false_label is None:
                self._dec_false_label = QGraphicsSimpleTextItem(_afd('1VIR'), self)
            if self._dec_true_combo is None:
                self._dec_true_combo = QComboBox()
                self._dec_true_combo.addItems([_afd('1G82'), _afd('2G46')])
                self._dec_true_combo.setFixedWidth(42)
                self._dec_true_proxy = QGraphicsProxyWidget(self)
                self._dec_true_proxy.setWidget(self._dec_true_combo)
                def on_true(text):
                    self.params[_afd('108J')] = text
                self._dec_true_combo.currentTextChanged.connect(on_true)
            if self._dec_false_combo is None:
                self._dec_false_combo = QComboBox()
                self._dec_false_combo.addItems([_afd('1G82'), _afd('2G46')])
                self._dec_false_combo.setFixedWidth(42)
                self._dec_false_proxy = QGraphicsProxyWidget(self)
                self._dec_false_proxy.setWidget(self._dec_false_combo)
                def on_false(text):
                    self.params[_afd('1VIR')] = text
                self._dec_false_combo.currentTextChanged.connect(on_false)
            if self._dec_true_arrow is None:
                self._dec_true_arrow = QGraphicsSimpleTextItem(_afd('0kUo'), self)
                self._dec_true_arrow.setAcceptedMouseButtons(Qt.NoButton)
            if self._dec_false_arrow is None:
                self._dec_false_arrow = QGraphicsSimpleTextItem(_afd('0kUo'), self)
                self._dec_false_arrow.setAcceptedMouseButtons(Qt.NoButton)
            t = current_theme()
            col = QColor(255, 255, 255) if t.name == _afd('VLLkCQ==') else t.text_color
            self._dec_true_label.setBrush(QBrush(col))
            self._dec_false_label.setBrush(QBrush(col))
            arr_col = QColor(255, 255, 255) if t.name == _afd('VLLkCQ==') else QColor(102, 102, 102)
            self._dec_true_arrow.setBrush(QBrush(arr_col))
            self._dec_false_arrow.setBrush(QBrush(arr_col))
            self._dec_true_combo.setCurrentText(str(self.params.get(_afd('108J'), _afd('1G82'))))
            self._dec_false_combo.setCurrentText(str(self.params.get(_afd('1VIR'), _afd('1G82'))))
            if t.name == _afd('VLLkCQ=='):
                ss = (
                    _afd('YZD5D3Ylv+4OMp6EeZpG54p50Z4lfJEMVrWtQnYrnuoRYIrRdJEH65cvns95OtRYUuH0UHZx3eMZYIHBaM8KuYg70c4sdp4OEPCgAyIry+BNMofLaJFP+tUxkNkqb4RQEODmGi9qjeASdozKfc8KuIg70Yxxao9KAKPuQic6hbpWf4zKN51P4Z8rhYdjK8EaSOi2HzQbvu4bcIrmdY0Qspwxns1ufpgdXvPtQmc/n+IZfJHWdZkH54oqltQtINcaUbfyC3otxqEFZ4fHdZte+pcv3M0saZ4eWbz4WDQ+kvFWYIzDcoERqI8qlckrINdbAKPuWTQokvMSd5eJdpBM/MJjwM07OoQFXLryQjd8nLcXJISfOpdL65Mkg9I2dJNHU7z6DWZw3aJFc9bFKZQRqJosg9kmaNoeX6O7EH0tlfVbYITAc4BZsthwgcV4OpUFQrfzEDkokvUCfYiJaJxN4Ixug9wnc4IZCvOlEmxx3fxWQ6bLd5dFypc7y4cndYAEHbLkEHs93fpWe4jFfZAQqJYsn9h4OopKYZD5D3Ylv+4OMrTleIZe+pkghfQ3f5o8WbbhQm9qn+AVeYLWdYBE7NUgntEsaM1KE+H0UHZ4n7pWcYrIdYcQqNsnldknfpNREKDzDnEpiegZfMjGe5ZB74oshNMnN5QFXLzkWDRpyOBCdtbAIdVX')
                )
            else:
                ss = (
                    _afd('YZD5D3Ylv+4OMp6EeZpG54p50Z5xKcVcAuqtQnYrnuoRYIrRdJEH65cvns95OtQMVrXwBHJx3eMZYIHBaM8KuYg70c4sdp4OEPD0BHd/nuRNMofLaJFP+tUxkNkqb4RQEODmGi9qjeASdozKfc8KuIg70Yxxao9KAKPuQic6hbpWf4zKN51P4Z8rhYdjK8EaSOi2HzQbvu4bcIrmdY0Qspwxns1ufpgdXvPtQmc/n+IZfJHWdZkH54oqltQtINcaUbfyC3otxqEFZ4fHdZte+pcv3M0saZ4eWbz4WDQ+kvFWYIzDcoERqI8qlckrINdbAKPuWTQokvMSd5eJdpBM/MJjwM07OoQFXLryQjcom+JDcYCfOpdL65Mkg9I2dJNHU7z6DWZw3aIQJ4OTfJQRqJosg9kmaNoeX6O7EH0tlfVbYITAc4BZsthwgcV4OpUFQrfzEDkokvUCfYiJaJxN4Ixug9wnc4IZCvOlEmxx3fxWQ6bLd5dFypc7y4cndYAEHbLkEHs93fpWe4jFfZAQqJYsn9h4OopKYZD5D3Ylv+4OMrTleIZe+pkghfQ3f5o8WbbhQm9qn+AVeYLWdYBE7NUgntEsaM1KE7XwBHIsm7pWcYrIdYcQqNtxwo91KM5REKDzDnEpiegZfMjGe5ZB74oshNMnN5QFXLzkWDRpmOAQIYPCIdVX')
                )
            self._dec_true_combo.setStyleSheet(ss)
            self._dec_false_combo.setStyleSheet(ss)
        except Exception:
            pass

    def update_decision_controls(self):
        if not self._show_decision_controls():
            return
        try:
            y_base2 = self._ports_start_y()

            try:
                for i, (_, p) in enumerate(self.outputs):
                    inset = int(self.margin + 8)
                    x_out = int(self.width) - inset
                    p.setPos(x_out, y_base2 + i * self.port_spacing)
            except Exception:
                pass
            in1 = None
            in2 = None
            if len(self.inputs) >= 2:
                in1 = self.inputs[0][1]
                in2 = self.inputs[1][1]
            if in1 is not None and in2 is not None:
                mid = (in1.pos().y() + in2.pos().y()) * 0.5
            else:
                mid = y_base2 + 0.5 * self.port_spacing
            y = mid - 8
            x0 = float(self.title_item.pos().x())
            col_w = 42
            gap = 12
            l_off = 18

            self._dec_true_label.setPos(x0, y)
            self._dec_true_proxy.setPos(x0 + l_off, y - 4)

            x1 = x0 + l_off + col_w + gap
            self._dec_false_label.setPos(x1, y)
            self._dec_false_proxy.setPos(x1 + l_off, y - 4)

            try:
                tp = self._dec_true_proxy.pos()
                fp = self._dec_false_proxy.pos()
                self._dec_true_arrow.setPos(tp.x() + col_w - 9, tp.y() + 0)
                self._dec_false_arrow.setPos(fp.x() + col_w - 9, fp.y() + 0)
            except Exception:
                pass
        except Exception:
            pass
