"""Set XM icons and version metadata on a temporary engine copy."""
import ctypes as ct
from ctypes import wintypes
import hashlib
import shutil
import struct

ORIGINAL = "0f9b1f7e1aab2c1cea9e4e4668d7dc1da482a9cb5c155e1bd6e7270194ea89af"


BRANDED = "775fdaf01c300256b9c32f729cf03b3a3ef73d5a8da85c8284564e5816de16e8"


def version_info():
    """Windows VS_VERSION_INFO with a neutral Unicode string table."""
    def wide(text):
        return (text + "\0").encode("utf-16le")

    def aligned(data):
        return data + bytes(-len(data) % 4)

    def block(name, value=b"", children=(), text=True):
        content = aligned(bytes(6) + wide(name)) + value
        for child in children:
            content = aligned(content) + child
        units = len(value) // 2 if text else len(value)
        return struct.pack("<HHH", len(content), units, int(text)) + content[6:]

    strings = {
        "CompanyName": "XM", "ProductName": "XM工作流编辑器",
        "FileDescription": "XM工作流编辑器", "InternalName": "XM引擎",
        "OriginalFilename": "XM引擎.exe", "FileVersion": "1.0.0.0",
        "ProductVersion": "1.0.0",
    }
    table = block("000004b0", children=[block(k, wide(v)) for k, v in strings.items()])
    translation = block("Translation", struct.pack("<HH", 0, 1200), text=False)
    fixed = struct.pack("<13I", 0xFEEF04BD, 0x10000, 0x10000, 0, 0x10000, 0,
                        0x3F, 0, 4, 1, 0, 0, 0)
    return block("VS_VERSION_INFO", fixed, [
        block("StringFileInfo", children=[table]),
        block("VarFileInfo", children=[translation]),
    ], text=False)


def prepare_engine(source, target, icon):
    data = icon.read_bytes()
    reserved, kind, count = struct.unpack_from("<HHH", data)
    if (reserved, kind) != (0, 1) or count < 6:
        raise ValueError("Expected a multi-resolution XM icon")
    shutil.copyfile(source, target)
    with target.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest == BRANDED:
        return
    if digest != ORIGINAL:
        raise ValueError("Unexpected XM engine version")
    api = ct.WinDLL("kernel32", use_last_error=True)
    api.BeginUpdateResourceW.argtypes = [wintypes.LPCWSTR, wintypes.BOOL]
    api.BeginUpdateResourceW.restype = wintypes.HANDLE
    api.UpdateResourceW.argtypes = [wintypes.HANDLE, ct.c_void_p, ct.c_void_p,
                                    wintypes.WORD, ct.c_void_p, wintypes.DWORD]
    api.EndUpdateResourceW.argtypes = [wintypes.HANDLE, wintypes.BOOL]
    handle = api.BeginUpdateResourceW(str(target), False)
    if not handle:
        raise ct.WinError(ct.get_last_error())

    def put(resource_type, resource_id, payload):
        if not api.UpdateResourceW(handle, resource_type, resource_id, 0, payload, len(payload)):
            raise ct.WinError(ct.get_last_error())

    # The original engine has one neutral group (ID 1) with icons 1 through 6.
    group = bytearray(data[:6])
    try:
        for index in range(count):
            entry = 6 + 16 * index
            size, offset = struct.unpack_from("<II", data, entry + 8)
            if not size or offset + size > len(data):
                raise ValueError("Invalid icon image")
            put(3, index + 1, data[offset:offset + size])
            group.extend(data[entry:entry + 12])
            group.extend(struct.pack("<H", index + 1))
        put(14, 1, bytes(group))
        put(16, 1, version_info())
    except BaseException:
        api.EndUpdateResourceW(handle, True)
        raise
    if not api.EndUpdateResourceW(handle, False):
        raise ct.WinError(ct.get_last_error())
