# -*- coding: utf-8 -*-




































from __future__ import annotations
import base64 as _afb
_afk = b'l\x1f\xed\x19\xa2h>k\xf2\xb8Hp\xabS\xe4\x93q\xa1Pk\x06\x05\xab\xa4'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import os
import sys
import uuid
from typing import Optional, Tuple






FEATURE_PACK = _afd('HH6Ocg==')
FEATURE_YOLO = _afd('FXCBdg==')
FEATURE_RECORD = _afd('HnqOdtAM')

_x25d6 = {
    FEATURE_PACK: {
        _afd('BXs='): _afd('CnqMbf1dD1uWgS4Skg=='),
        _afd('DXyZcM0G'): _afd('ipZ+/C7t'),
        _afd('CHCDfA=='): _afd('ipZ+/C7t28V+XsDg'),
        _afd('DmqeYA=='): _afd('ipZ+/C7t'),
    },
    FEATURE_YOLO: {
        _afd('BXs='): _afd('CnqMbf0JXQ3B2nlCzQ=='),
        _afd('DXyZcM0G'): _afd('hLFA/hnr2MNTXdb7'),
        _afd('CHCDfA=='): _afd('irdM/Dzj1sVfX/PzTv1odfkx'),
        _afd('DmqeYA=='): _afd('hLFA/hnr'),
    },
    FEATURE_RECORD: {
        _afd('BXs='): _afd('CnqMbf1bCVuR3S0Vzw=='),
        _afd('DXyZcM0G'): _afd('iKBw/A/w29ZnXcDG'),
        _afd('CHCDfA=='): _afd('iKBw/A/w29ZnXcDGTv1odfkx'),
        _afd('DmqeYA=='): _afd('iKBw/A/w29ZnXcDG'),
    },
}






_SESSION = {_afd('HHCEd9Yb'): None, _afd('D2qfas0a'): False, _afd('DmqeYA=='): False,
            _afd('Hnqc'): {}, _afd('HnqcRsMLXQSH1jw='): ""}






def feature_id(key: str) -> str:
    
    return str((_x25d6.get(key) or {}).get(_afd('BXs=')) or "")


def _x72d1():
    try:
        from PySide6.QtWidgets import QApplication
        return QApplication.instance()
    except Exception:
        return None


def current_token() -> str:
    a = _x72d1()
    return (getattr(a, _afd('M36LRs4HWQKc5zwfwDaK'), "") or "").strip() if a else ""


def current_account() -> str:
    a = _x72d1()
    return (getattr(a, _afd('M36LRs4HWQKc5z0DziGK8hzE'), "") or "").strip() if a else ""


def _x2a01() -> str:
    try:
        from diaoyong.server_config import 服务器
        return 服务器[_afd('DW+dRssM')]
    except Exception:
        return ""


def _log(text: str) -> None:
    
    if str(os.environ.get(_afd('LVmySe0hcD+t/A0y/hQ=')) or "") != _afd('XQ=='):
        return
    try:
        sys.stderr.write(_afd('N2+CcMwcYQid1jsFxja5s1TSWg==') % text)
        sys.stderr.flush()
    except Exception:
        pass


def _xfef7(key: str, account: str) -> str:
    





    if str(_SESSION[_afd('HnqcRsMLXQSH1jw=')]) != account:
        _SESSION[_afd('Hnqc')] = {}
        _SESSION[_afd('HnqcRsMLXQSH1jw=')] = account
    rid = str((_SESSION[_afd('Hnqc')] or {}).get(key) or "").strip()
    if not rid:
        rid = uuid.uuid4().hex
    _SESSION[_afd('Hnqc')][key] = rid
    return rid


def _x2e2c(key: str) -> None:
    try:
        (_SESSION[_afd('Hnqc')] or {}).pop(key, None)
    except Exception:
        pass






def _x6650(client, token: str) -> dict:
    










    out = {_afd('DW+dRs0D'): False, _afd('BXGLdg=='): {}, _afd('HUCCcg=='): False, _afd('HHCEd9Yb'): None,
           _afd('GWyIa/0cRxuX'): None, _afd('CnCffNQNTA=='): False, _afd('CW2f'): ""}
    try:
        code, msg, data = client.call(_afd('DW+dRssGWAQ='), {_afd('DW+dRssM'): _x2a01()})
        if code == 0 and isinstance(data, dict):
            items = {}
            for it in (data.get(_afd('HHCEd9Y3WA6TzD0CzgyN5xTMIw==')) or []):
                try:
                    fid = str(it.get(_afd('BXs=')) or "").strip()
                    if fid:
                        items[fid] = {_afd('An6AfA=='): str(it.get(_afd('An6AfA==')) or ""),
                                      _afd('HHCEd9Yb'): int(it.get(_afd('HHCEd9Yb')) or 0)}
                except Exception:
                    continue
            out[_afd('BXGLdg==')] = {
                _afd('HHCEd9Y3UwSW3Q=='): str(data.get(_afd('HHCEd9Y3UwSW3Q==')) or ""),
                _afd('DnaBdcsGWTSf1ywV'): str(data.get(_afd('DnaBdcsGWTSf1ywV')) or ""),
                _afd('CXGMe84NWg=='): int(data.get(_afd('HHCEd9Y3WA6TzD0CzgyH/ALVDw5oZMnICXs=')) or 0) == 1,
                _afd('BWuIdNE='): items,
            }
            out[_afd('DW+dRs0D')] = True
        else:
            out[_afd('CW2f')] = str(msg or code)
    except Exception as e:
        out[_afd('CW2f')] = repr(e)
    try:
        code, msg, data = client.call(_afd('HWqIa9s3SgKf3Q=='),
                                      {_afd('DW+dRssM'): _x2a01(), _afd('GHCGfMw='): token})
        if code == 0 and isinstance(data, dict):
            out[_afd('HUCCcg==')] = True
            try:
                out[_afd('HHCEd9Yb')] = int(data.get(_afd('HHCEd9Yb')))
            except (TypeError, ValueError):
                # 永久账号服务端下发的剩余积分就是 ♾️(非数字)→ 原样保留用于显示,
                # 不要变成 None(那样界面会显示"暂时无法查询")
                out[_afd('HHCEd9Yb')] = data.get(_afd('HHCEd9Yb'))
            try:
                out[_afd('GWyIa/0cRxuX')] = int(data.get(_afd('GWyIa/0cRxuX')))
            except (TypeError, ValueError):
                out[_afd('GWyIa/0cRxuX')] = None
            out[_afd('CnCffNQNTA==')] = bool(data.get(_afd('CnCffNQNTA==')))
            if not out[_afd('BXGLdg==')].get(_afd('DnaBdcsGWTSf1ywV')):
                out[_afd('BXGLdg==')][_afd('DnaBdcsGWTSf1ywV')] = str(data.get(_afd('DnaBdcsGWTSf1ywV')) or "")
    except Exception:
        pass
    return out


def _x6a7b(client) -> None:
    try:
        if client is not None:
            client.close()
    except Exception:
        pass


def _busy(on: bool) -> None:
    
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication
        if on:


            if not _SESSION[_afd('D2qfas0a')]:
                QApplication.setOverrideCursor(Qt.WaitCursor)
                _SESSION[_afd('D2qfas0a')] = True
        elif _SESSION[_afd('D2qfas0a')]:
            QApplication.restoreOverrideCursor()
            _SESSION[_afd('D2qfas0a')] = False
    except Exception:
        pass






def confirm_text(action: str, cost: Optional[int], points: Optional[int]) -> str:
    




    if cost is not None and cost > 0:
        line1 = f"该功能会消耗 {cost} 积分"
    else:
        line1 = _afd('hLBI/Cj31uhPXPTqTeVse/E2t8yp4CMig6Nl/Cff2tZhXcD2TtNYd8oEtveL4CEFi7RC8Cfl2dZcXPDKTtRifM0o')
    if points is not None:
        # 服务端下发的 points 直接显示:普通账号是数字,永久账号就是 ♾️
        line1 += f"，您当前剩余 {points} 积分"
    else:
        line1 += _afd('g6Nh/B/72+J/XcHZT+59dNYOteOA4zEmiohb/zXI2NhnXtfVQ/xG')
    line1 += _afd('j59v')
    # 不区分账号类型:服务端下发什么剩余积分就显示什么(永久账号就是 ♾️),
    # 这里不再追加"永久卡账号：余额不变…"之类的说明文案
    return line1 + f"\n\n确认后将扣除积分并开始执行{action}。"


def _confirm(parent, action: str, cost: Optional[int], points: Optional[int]) -> bool:
    
    from PySide6.QtWidgets import QMessageBox
    box = QMessageBox(parent)
    box.setWindowTitle(_afd('iZVy8SHV2N16UMjnTPRLdvkn'))
    box.setIcon(QMessageBox.Question)
    box.setText(confirm_text(action, cost, points))
    yes = box.addButton(_afd('i75D8QzM2OJRUdHUTupSdfgGuMqK'), QMessageBox.AcceptRole)
    box.addButton(_afd('iZB7/xTg'), QMessageBox.RejectRole)
    box.setDefaultButton(yes)
    box.exec()
    return box.clickedButton() is yes


def _warn(parent, text: str) -> None:
    from PySide6.QtWidgets import QMessageBox
    QMessageBox.warning(parent, _afd('iZVy8SHV2N16UMjnTPRLdvkn'), _afd('Zg==') + text)


def _info(parent, text: str) -> None:
    from PySide6.QtWidgets import QMessageBox
    QMessageBox.information(parent, _afd('iZVy8SHV2N16UMjnTPRLdvkn'), _afd('Zg==') + text)






def consume(parent, key: str, action_text: str = "") -> Tuple[bool, dict]:
    return True, {}


def _x3257(parent, key: str, meta: dict, token: str,
                    action_text: str = "") -> Tuple[bool, dict]:
    
    fid = str(meta[_afd('BXs=')])
    action = str(action_text or meta[_afd('DXyZcM0G')])
    account = current_account()
    probe = {_afd('DW+dRs0D'): False, _afd('BXGLdg=='): {}, _afd('HUCCcg=='): False, _afd('HHCEd9Yb'): None,
             _afd('GWyIa/0cRxuX'): None, _afd('CnCffNQNTA=='): False, _afd('CW2f'): ""}
    client = None
    _busy(True)
    try:
        try:
            from diaoyong.api import make_client
            client = make_client()
            probe = _x6650(client, token)
        except Exception as e:
            probe[_afd('CW2f')] = repr(e)
    finally:
        _busy(False)


    if not probe[_afd('DW+dRs0D')]:
        _x6a7b(client)
        _log(_afd('SWzN/z7l2+FTX+PfizKU4y7IPg1pJU4A3fdZvIpNTULSWs7ii7VzM5cSxYynq0MKyPhKtkfguIRONKHoELVJMZco94OniQ==')
             % (key, probe[_afd('CW2f')]))
        _warn(parent, _afd('iohN/xH91tRsXsbVTc9pdvsAtfKu4goKhLFJ/gXH2+N0sqDfHLVHE5c+9Yy7lEwf8Pp9l0vvs4NdLafMI7dcHpUdyoKBiE4A4flkukfguIROMQ=='))
        return False, {}

    info = probe[_afd('BXGLdg==')]
    item = dict((info.get(_afd('BWuIdNE=')) or {}).get(fid) or {})
    cost = int(item.get(_afd('HHCEd9Yb')) or 0) if item else 0
    points = probe[_afd('HHCEd9Yb')] if probe[_afd('HUCCcg==')] else _SESSION[_afd('HHCEd9Yb')]


    if not (info.get(_afd('HHCEd9Y3UwSW3Q==')) and info.get(_afd('CXGMe84NWg==')) and cost > 0):
        _x6a7b(client)
        _log(_afd('SWzN/z7l2+FTX+PfTc9Ods0htfup4yIHiZdr/yr+2PdYUc39TO5Ke94EteGZ7SgZJVsCpSoFUQ+XhW0DizaK8hPNNQ87INiED3CebZ9NTYROMWiSLcHEd8kstuKl4CMig6Nh/jnc2OVXXsHXQ/Jo') % (key, info.get(_afd('HHCEd9Y3UwSW3Q==')),
                                     info.get(_afd('CXGMe84NWg==')), cost))
        return True, {}



    _log(_afd('SWzNf8sMA06BmKDEDbZrJEyEI0vjjS1B7KPQPNFI2tZrUertlnaXswTSNRlZcdLUCSLIag==')
         % (key, fid, account, cost, points, probe[_afd('GWyIa/0cRxuX')]))

    if not _confirm(parent, action, cost, points):
        _x6a7b(client)
        _log(_afd('SWzN/CTb2cZkha/kA7VsJJQuxo2wjYtG6o3N/Rrl2OJVUOn8') % key)
        return False, {}


    data = {}
    code, msg = -1, ""
    for attempt in (0, 1):
        rid = _xfef7(key, account)
        code, msg, data = _x915a(client, token, fid, rid)
        if code == 1042 and attempt == 0:

            _x2e2c(key)
            continue
        break
    _x6a7b(client)

    if code == 0:
        _x2e2c(key)
        data = dict(data or {})
        pts = data.get(_afd('HHCEd9Yb'))
        if pts is not None:
            try:
                _SESSION[_afd('HHCEd9Yb')] = int(pts)
            except (TypeError, ValueError):
                pass
        _log(_afd('SWzN/CTb2cZkha75CLZsFZcpwI6MmovACXuYetYNWlbXy2gAxDqK5wKcdRgmYd7UAHaOeNYNA06BmD0exzqJ+gXENFYjdg==')
             % (key, data.get(_afd('CHqJbMEcWw8=')), data.get(_afd('HHCEd9Yb')),
                data.get(_afd('CGqddcsLXx+X')), data.get(_afd('GXGBcM8BSg6W'))))
        return True, data

    if code == 1018:
        pts = (data or {}).get(_afd('HHCEd9Yb'))
        if pts is not None:
            try:
                _SESSION[_afd('HHCEd9Yb')] = int(pts)
            except (TypeError, ValueError):
                pass
        _log(_afd('SWzN/CTb2cZkha/XBLZsFZUZ3YOwtoPHA3uIJJNYD1PemDgfwj2Q4EyEI0Im5y02TPZ1okTFnI17H6DRJw==') % (key, pts))
        _warn(parent, _afd('i7hC/Cru2tN/UP7DRO9odeYBttiT4yIDhL5h') + meta[_afd('DXyZcM0G')]
              + (f"（当前剩余 {pts} 积分）" if pts is not None else "")
              + _afd('ZvdCrkftu45yBK3gJbpjHpkOxQ=='))
        return False, {}

    if code == 1009:
        _log(_afd('SWzN/CTb2cZkhazMMbtLDpQF4Y2TjYPHA3uIJJNYDlLbmKr2OXMNC8pH/cngjAxMzZM=') % key)
        _warn(parent, _afd('i4ZW/B/92tdoUOftTuRWdtUQtv6OD0ML2/ZqlET+joxrA63NPrZ0HZQn3YOpkA=='))
        return False, {}

    if code in (1040, 1041):

        _x2e2c(key)
        _log(_afd('SWzN/CTb2cZkha7sJrZuMpYK/4O5kU4/8j/IaopNTULSWs7ii7V4P5cN8Y++iE0tz/pln03Uso1mBqDRJw==') % (key, code, msg))
        _info(parent, f"{msg or '扣分功能暂未生效'}\n本次不扣除积分")
        return True, {}


    _log(_afd('SWzN/CTb2cZkha75CLZsFZQF4YOyoIvHA3uIJIcbHgaB33VV2HMGFeOBufO94wYGipZK8QPk0dd6XPftTMZ9dsgjt8aP7D8Kg6Nk')
         % (key, code, msg))
    _warn(parent, f"积分确认失败：{msg or code}\n请检查网络后重试（不会重复扣分）")
    return False, {}


def _x915a(client, token: str, fid: str, rid: str) -> Tuple[int, str, dict]:
    
    def _norm(exc):
        c = getattr(exc, _afd('D3CJfA=='), None)
        if isinstance(c, int):
            return c, str(getattr(exc, _afd('AWyK'), "") or exc), {}
        return -1, str(exc), {}

    if client is not None:
        try:
            code, msg, data = client.consume_point(token, fid, rid)
            return int(code), str(msg or ""), dict(data or {})
        except Exception as e:
            return _norm(e)
    try:
        from diaoyong.api import consume_point
        code, msg, data = consume_point(fid, request_id=rid, token=token)
        return int(code), str(msg or ""), dict(data or {})
    except Exception as e:
        return _norm(e)


def show_result(parent, key: str, data: dict, ok: bool = True) -> None:
    return


def result_text(key: str, data: dict, ok: bool = True) -> str:
    
    meta = _x25d6.get(key) or {}
    data = dict(data or {})
    try:
        deducted = int(data.get(_afd('CHqJbMEcWw8=')) or 0)
    except (TypeError, ValueError):
        deducted = 0
    pts = data.get(_afd('HHCEd9Yb'))
    if ok:
        head = str(meta.get(_afd('CHCDfA==')) or _afd('ioxg/R/028V+XsDg'))
    else:
        head = str(meta.get(_afd('DmqeYA==')) or _afd('ioxg/R/0')) + _afd('ioNH/Azk2ONi')
    if data.get(_afd('CGqddcsLXx+X')):
        body = _afd('ioNB/w7J2cxdXcD2TuRWdu0JtNKN4CIpi75D8QzM0dd+XtTaQtRpdtUstuKl7DIA')
    else:
        # 不区分账号类型:只报"本次消耗"和"剩余"(永久账号的剩余就是 ♾️)
        body = f"本次消耗积分 {deducted}"
    if pts is not None:
        # 服务端下发的 points 直接显示(永久账号=♾️)
        body += f"，剩余积分：{pts}"
    text = head + _afd('Zg==') + body
    if not ok:
        text += _afd('ZvBRkUfioYNxBa/XBLZsFZQW4o2PpkI9yPBRlUbQs49OIqD3AbZuO5gh0I6dm0QY5Q==')
    return text
