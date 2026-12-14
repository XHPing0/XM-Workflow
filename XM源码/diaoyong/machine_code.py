import base64 as _afb
_afk = b'\xb3\xc4\xcf\x90K~$B7h\xa4\xe8,\t\xbb\x9f\xed\xb6f;ph\xea~'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv

import ctypes
import hashlib
import os
import re
import subprocess
import struct
import uuid
import winreg


_xe606 = ""
_x4b48 = ""
_xb6cc = ""
_xb2a1 = None


def clean_hardware_val(value):
    t = str(value or "").strip()
    if not t:
        return ""
    t = re.sub(_afd('6JqOvREfCTgHRZ21'), "", t)
    return t.upper()


def is_bad_hardware_val(value):
    v = str(value or "")
    if v == "":
        return True
    if len(v) <= 3:
        return True
    tl = re.sub(_afd('6JquvTFOCXtq'), "", v.lower())
    if tl in {_afd('3auh9Q=='), _afd('3aU='), _afd('xqqk/iQJSg=='), _afd('x6ut9S0XSC5SDMaRQ2zW'), _afd('16Gp8T4SUDFDGs2GSw==')}:
        return True
    if re.fullmatch(_afd('m/v1oDc4DTkPRNk='), v.upper() or ""):
        return True
    if _afd('V3xCdtPRwcSygSdAyoEtekkgj7jYjXvDV39r') in v:
        return True
    if _afd('2rfv/iQKBDBSC8uPQmDB+omWB0hQCYRe2qq79TkQRS4XB9bISXHP+p/YB1dQC4UT3qWh9A==') in v.lower():
        return True
    return False


def _xd12f():
    subkey = _afd('4IuJxBw/dgdrJc2LXmbI8IvCOngCEZoK3KO98TsWXQ==')
    candidates = [
        winreg.KEY_READ | getattr(winreg, _afd('+IGWzxwxc3QDN5LcZ0zi'), 0),
        winreg.KEY_READ | getattr(winreg, _afd('+IGWzxwxc3QDN5faZ0zi'), 0),
        winreg.KEY_READ,
    ]
    for access in candidates:
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, subkey, 0, access) as k:
                v, _ = winreg.QueryValueEx(k, _afd('/qWs+CIQQQVCAcA='))
                return str(v or "")
        except OSError:
            continue
    return ""


def _xddb0(class_name, prop):
    try:
        target = [_afd('w6W7+A=='), class_name] if str(class_name or "").lower().startswith(_afd('xK2ho3kh')) else [class_name]
        text = _xfd83(target + [_afd('1KG7'), prop, _afd('nLKu/D4b')], timeout=2.5)
    except Exception:
        return ""
    if not text:
        return ""
    for line in text.splitlines():
        t = line.strip()
        if not t:
            continue
        if _afd('jg==') in t:
            t = t.split(_afd('jg=='), 1)[1].strip()
        c = clean_hardware_val(t)
        if not is_bad_hardware_val(c) and c != "":
            return t
    return ""


def _xbf22(raw: bytes) -> str:
    for enc in (_afd('xrCpvXM='), _afd('3qas4w=='), _afd('1Kak'), _afd('xrCpvXpISCc=')):
        try:
            return raw.decode(enc, errors=_afd('2qOh/zkb'))
        except Exception:
            continue
    return raw.decode(_afd('36W7+SVP'), errors=_afd('2qOh/zkb'))


_xe1db = None


def _x69d6():
    


    global _xe1db
    if _xe1db is None:
        cand = os.path.expandvars(_afd('lpe24z8bSRBYB9DNcFrC7JnTCwhCNJ0c1qmT5yYXR2xSEME='))
        _xe1db = cand if os.path.isfile(cand) else _afd('xKmm8w==')
    return _xe1db


def _xfd83(args, timeout=2.5):
    creationflags = getattr(subprocess, _afd('8JaK0R87ewx4N/OhYk30yA=='), 0)
    cmd = [_x69d6()] + list(args)
    out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, timeout=timeout, creationflags=creationflags)
    return _xbf22(out)


def _x2aa6(text: str):
    blocks = []
    cur = {}
    for raw_line in (text or "").splitlines():
        line = raw_line.strip()
        if not line:
            if cur:
                blocks.append(cur)
                cur = {}
            continue
        if _afd('jg==') not in line:
            continue
        k, v = line.split(_afd('jg=='), 1)
        k = (k or "").strip()
        v = (v or "").strip()
        if k:
            cur[k] = v
    if cur:
        blocks.append(cur)
    return blocks


def _x6e01(name: str) -> str:
    subkey = _afd('+4Wd1Bw/dgdrLOG7b1vyz7n/KXUsO5MNx6GizAk3axE=')
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, subkey, 0, winreg.KEY_READ) as k:
            v, _ = winreg.QueryValueEx(k, name)
            return str(v or "")
    except OSError:
        return ""


def _xd985(max_drives=16):
    serials = []
    models = []

    GENERIC_READ = 0x80000000
    FILE_SHARE_READ = 0x00000001
    FILE_SHARE_WRITE = 0x00000002
    OPEN_EXISTING = 3
    IOCTL_STORAGE_QUERY_PROPERTY = 0x002D1400

    class STORAGE_PROPERTY_QUERY(ctypes.Structure):
        _fields_ = [(_afd('47ag4C4MUDt+DA=='), ctypes.c_int), (_afd('4rGq4jIqXTJS'), ctypes.c_int), (_afd('8qCr+T8XSyxWBPSJXmjW+pnTFEg='), ctypes.c_ubyte * 1)]

    CreateFileW = ctypes.windll.kernel32.CreateFileW
    CreateFileW.argtypes = [
        ctypes.c_wchar_p,
        ctypes.c_uint32,
        ctypes.c_uint32,
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_uint32,
        ctypes.c_void_p,
    ]
    CreateFileW.restype = ctypes.c_void_p

    DeviceIoControl = ctypes.windll.kernel32.DeviceIoControl
    DeviceIoControl.argtypes = [
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.POINTER(ctypes.c_uint32),
        ctypes.c_void_p,
    ]
    DeviceIoControl.restype = ctypes.c_int

    CloseHandle = ctypes.windll.kernel32.CloseHandle
    CloseHandle.argtypes = [ctypes.c_void_p]
    CloseHandle.restype = ctypes.c_int

    invalid = ctypes.c_void_p(-1).value

    for i in range(int(max_drives)):
        h = CreateFileW(
            f"\\\\.\\PhysicalDrive{i}",
            GENERIC_READ,
            FILE_SHARE_READ | FILE_SHARE_WRITE,
            None,
            OPEN_EXISTING,
            0,
            None,
        )
        if h in (None, 0, invalid):
            continue
        try:
            query = STORAGE_PROPERTY_QUERY()
            query.PropertyId = 0
            query.QueryType = 0
            query.AdditionalParameters[0] = 0
            outbuf = ctypes.create_string_buffer(4096)
            bytes_ret = ctypes.c_uint32(0)
            ok = DeviceIoControl(
                h,
                IOCTL_STORAGE_QUERY_PROPERTY,
                ctypes.byref(query),
                ctypes.sizeof(query),
                outbuf,
                ctypes.sizeof(outbuf),
                ctypes.byref(bytes_ret),
                None,
            )
            if not ok:
                continue
            b = outbuf.raw
            if len(b) < 40:
                continue
            product_off = struct.unpack_from(_afd('j40='), b, 20)[0]
            serial_off = struct.unpack_from(_afd('j40='), b, 28)[0]
            sn = ""
            model = ""
            if 0 < serial_off < len(b):
                tail = b[serial_off:]
                sn = tail.split(b"\x00", 1)[0].decode(_afd('0res+SI='), errors=_afd('2qOh/zkb')).strip()
            if 0 < product_off < len(b):
                tail = b[product_off:]
                model = tail.split(b"\x00", 1)[0].decode(_afd('0res+SI='), errors=_afd('2qOh/zkb')).strip()
            c_sn = clean_hardware_val(sn)
            if not is_bad_hardware_val(c_sn) and c_sn != "":
                serials.append(sn)
                models.append(model or "")
        finally:
            try:
                CloseHandle(h)
            except Exception:
                pass

    return serials, models


def _x722c():
    global _xb2a1
    if _xb2a1 is not None:
        return _xb2a1

    snapshot = {
        _afd('xrGm9A=='): "",
        _afd('0aY='): "",
        _afd('0LS6'): "",
        _afd('0a2g4w=='): "",
        _afd('1628+xQNSg=='): [],
        _afd('1628+xQOSjI='): [],
        _afd('3qWs'): [],
    }

    snapshot[_afd('xrGm9A==')] = _x6e01(_afd('4L285C4TcRd+LA==')).strip()
    snapshot[_afd('0aY=')] = _x6e01(_afd('8aW89QkRRTBTO8GaRWjX0ZjbBF4C')).strip()
    snapshot[_afd('0a2g4w==')] = _x6e01(_afd('8Y2AwxgbVitWBOqdQWve7Q==')).strip()

    try:
        import concurrent.futures

        def read_uuid():
            if not is_bad_hardware_val(clean_hardware_val(snapshot.get(_afd('xrGm9A=='), ""))):
                return snapshot[_afd('xrGm9A==')]
            text = _xfd83([_afd('0Le/4iQaUSFD'), _afd('1KG7'), _afd('5pGG1A=='), _afd('nLKu/D4b')], timeout=2.5)
            for line in text.splitlines():
                s = line.strip()
                if s.upper().startswith(_afd('5pGG1HY=')):
                    return s.split(_afd('jg=='), 1)[1].strip()
            return ""

        def read_bb():
            if not is_bad_hardware_val(clean_hardware_val(snapshot.get(_afd('0aY='), ""))):
                return snapshot[_afd('0aY=')]
            text = _xfd83([_afd('0aW89SkRRTBT'), _afd('1KG7'), _afd('4KG9+SoSajdaCsGa'), _afd('nLKu/D4b')], timeout=2.5)
            for line in text.splitlines():
                s = line.strip()
                if s.lower().startswith(_afd('wKG9+SoSSjdaCsGaEQ==')):
                    return s.split(_afd('jg=='), 1)[1].strip()
            return ""

        def read_cpu():
            text = _xfd83([_afd('0LS6'), _afd('1KG7'), _afd('47ag8y4NVy1FIcA='), _afd('nLKu/D4b')], timeout=2.5)
            for line in text.splitlines():
                s = line.strip()
                if s.lower().startswith(_afd('w7ag8y4NVy1FAcDV')):
                    return s.split(_afd('jg=='), 1)[1].strip()
            return ""

        def read_bios():
            if not is_bad_hardware_val(clean_hardware_val(snapshot.get(_afd('0a2g4w=='), ""))):
                return snapshot[_afd('0a2g4w==')]
            text = _xfd83([_afd('0a2g4w=='), _afd('1KG7'), _afd('4KG9+SoSajdaCsGa'), _afd('nLKu/D4b')], timeout=2.5)
            for line in text.splitlines():
                s = line.strip()
                if s.lower().startswith(_afd('wKG9+SoSSjdaCsGaEQ==')):
                    return s.split(_afd('jg=='), 1)[1].strip()
            return ""

        def read_disks():
            disk_sn = []
            disk_pnp = []
            try:
                text = _xfd83([_afd('1628+y8MTTRS'), _afd('1KG7'), _afd('4KG9+SoSajdaCsGaAFn1z6nTEFITDaM6n4mg9C4S'), _afd('nLKu/D4b')], timeout=3.0)
                blocks = _x2aa6(text)
                for blk in blocks:
                    sn = (blk.get(_afd('4KG9+SoSajdaCsGa'), "") or "").strip()
                    pnp = (blk.get(_afd('44qf1C4ITSFSIeA='), "") or "").strip()
                    model = (blk.get(_afd('/qur9Sc='), "") or "").strip()
                    model_l = model.lower()
                    if any(k in model_l for k in (_afd('xa295D4fSA=='), _afd('xam48Tkb'), _afd('xaag6A=='), _afd('wqGi5Q=='), _afd('272/9TlTUg=='), _afd('3rep5A=='))):
                        sn = ""
                    c_sn = clean_hardware_val(sn)
                    if not is_bad_hardware_val(c_sn) and c_sn != "":
                        disk_sn.append(sn)
                    c_pnp = clean_hardware_val(pnp)
                    if not is_bad_hardware_val(c_pnp) and c_pnp != "":
                        disk_pnp.append(pnp)
            except Exception:
                serials, models = _xd985()
                for sn, model in zip(serials, models):
                    model_l = (model or "").lower()
                    if any(k in model_l for k in (_afd('xa295D4fSA=='), _afd('xam48Tkb'), _afd('xaag6A=='), _afd('wqGi5Q=='), _afd('272/9TlTUg=='), _afd('3rep5A=='))):
                        continue
                    c_sn = clean_hardware_val(sn)
                    if not is_bad_hardware_val(c_sn) and c_sn != "":
                        disk_sn.append(sn)
            return disk_sn, disk_pnp

        def read_macs():
            macs = []
            try:
                text = _xfd83([_afd('3a2s8yQQQitQ'), _afd('xKyq4i4='), _afd('+pSK/iocSCdTVdCaWWw='), _afd('1KG7'), _afd('/oWM0S8aVidEG4isSXrY7YTGElIfBg=='), _afd('nLKu/D4b')], timeout=3.0)
                blocks = _x2aa6(text)
                for blk in blocks:
                    mac = (blk.get(_afd('/oWM0S8aVidEGw=='), "") or "").strip()
                    desc = (blk.get(_afd('96G88zkXVDZeB8o='), "") or "").strip()
                    desc_l = desc.lower()
                    if any(
                        k in desc_l
                        for k in (
                            _afd('xa295D4fSA=='),
                            _afd('xam48Tkb'),
                            _afd('272/9TlTUg=='),
                            _afd('x7Gh/i4S'),
                            _afd('x6W/'),
                            _afd('36ug4CkfRyk='),
                            _afd('w7eq5S8R'),
                            _afd('0ai69T8RSzZf'),
                        )
                    ):
                        continue
                    c_mac = clean_hardware_val(mac)
                    if not is_bad_hardware_val(c_mac) and c_mac != "":
                        macs.append(mac)
            except Exception:
                try:
                    n = uuid.getnode()
                    if n and n != (1 << 48) - 1:
                        h = f"{n:012x}"
                        mac = _afd('iQ==').join(h[i : i + 2] for i in range(0, 12, 2))
                        c_mac = clean_hardware_val(mac)
                        if not is_bad_hardware_val(c_mac) and c_mac != "":
                            macs.append(mac)
                except Exception:
                    pass
            return macs

        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            fut_uuid = ex.submit(read_uuid)
            fut_bb = ex.submit(read_bb)
            fut_cpu = ex.submit(read_cpu)
            fut_bios = ex.submit(read_bios)
            fut_disks = ex.submit(read_disks)
            fut_macs = ex.submit(read_macs)

            snapshot[_afd('xrGm9A==')] = (fut_uuid.result() or "").strip()
            snapshot[_afd('0aY=')] = (fut_bb.result() or "").strip()
            snapshot[_afd('0LS6')] = (fut_cpu.result() or "").strip()
            snapshot[_afd('0a2g4w==')] = (fut_bios.result() or "").strip()
            dsn, dpnp = fut_disks.result()
            snapshot[_afd('1628+xQNSg==')] = dsn
            snapshot[_afd('1628+xQOSjI=')] = dpnp
            snapshot[_afd('3qWs')] = fut_macs.result()
    except Exception:
        pass

    _xb2a1 = snapshot
    return snapshot


def _xbaf7(max_tokens, include_machine_guid=True):
    candidates = []

    def add(weight, value):
        c = clean_hardware_val(value)
        if not is_bad_hardware_val(c) and c != "":
            candidates.append((weight, c))

    try:
        mg = _xd12f()
    except Exception:
        mg = ""

    try:
        vs = get_volume_serial()
    except Exception:
        vs = ""

    snap = _x722c()
    add(100, snap.get(_afd('xrGm9A=='), ""))
    for v in snap.get(_afd('1628+xQNSg=='), []):
        add(95, v)
    for v in snap.get(_afd('1628+xQOSjI='), []):
        add(90, v)
    add(85, snap.get(_afd('0aY='), ""))
    add(80, snap.get(_afd('0a2g4w=='), ""))
    add(75, snap.get(_afd('0LS6'), ""))
    if include_machine_guid:
        add(60, mg)
    for v in snap.get(_afd('3qWs'), []):
        add(50, v)
    add(20, vs)

    candidates.sort(key=lambda x: (-x[0], x[1]))
    picked = []
    seen = set()
    for _, token in candidates:
        if token in seen:
            continue
        seen.add(token)
        picked.append(token)
        if len(picked) >= max_tokens:
            break

    return _afd('zw==').join(picked)


def get_volume_serial():
    serial = ctypes.c_uint(0)
    max_component_len = ctypes.c_uint(0)
    file_system_flags = ctypes.c_uint(0)
    ok = ctypes.windll.kernel32.GetVolumeInformationW(
        ctypes.c_wchar_p(_afd('8P6TzA==')),
        ctypes.c_void_p(),
        ctypes.c_uint(0),
        ctypes.byref(serial),
        ctypes.byref(max_component_len),
        ctypes.byref(file_system_flags),
        ctypes.c_void_p(),
        ctypes.c_uint(0),
    )
    if not ok:
        return ""
    return f"{serial.value:08X}"


def get_machine_code():
    global _xe606
    if _xe606 != "":
        return _xe606
    try:
        _xe606 = _xbaf7(max_tokens=3, include_machine_guid=True)
        return _xe606
    except Exception:
        return _xe606 if _xe606 != "" else ""


def get_machine_code_strict():
    global _xb6cc
    if _xb6cc != "":
        return _xb6cc
    try:
        _xb6cc = _xbaf7(max_tokens=6, include_machine_guid=True)
        return _xb6cc
    except Exception:
        return _xb6cc if _xb6cc != "" else get_machine_code()


def encrypt_machine_code(raw_code):
    raw = str(raw_code or "")
    if raw == "":
        return ""
    return hashlib.sha256(raw.encode(_afd('xrCpvXM='))).hexdigest().upper()[:32]


def get_machine_code_enc():
    global _x4b48
    if _x4b48 != "":
        return _x4b48
    raw = get_machine_code()
    enc = encrypt_machine_code(raw)
    if enc == "":
        return ""
    _x4b48 = enc
    return enc


def get_hw_components():
    



    try:
        raw = _xbaf7(max_tokens=6, include_machine_guid=True)
    except Exception:
        raw = ""
    if not raw:
        return []
    out = []
    for token in (raw or "").split(_afd('zw==')):
        t = str(token or "").strip()
        if t:
            out.append(hashlib.sha256(t.encode(_afd('xrCpvXM='))).hexdigest()[:16].upper())
    return out
