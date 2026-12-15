# -*- coding: utf-8 -*-
import base64 as _afb
_afk = b'2\x14\xaa\xabD/\xa9u\xc3\xe8\x87\xe9\x10k\x87Y\xe9t,\xfa\xd7\xab\xda\xf6'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv





















import os as _os


服务器 = {
    # 服务器地址改为 IP 直连(掩码值同前): 实测链路中间设备按 ClientHello 的域名(SNI)
    # 匹配并注入 RST(客户端报 ConnectionResetError/10054), 不带域名即正常握手。
    # 详见 diaoyong/auth_client.py 的 _ensure_connected —— 那里已不再发 SNI。
    # ⚠ 换 VPS/换 IP 时必须同步改这一行的掩码值(生成方式同其它掩码项)。
    _afd('WnvZ3w=='): _afd('ASyEknEBnkDt2rXZ'),
    _afd('QnvY3w=='): 8446,
    _afd('U2Ta9C1L'): _afd('AFnt6QJu/Ec='),

    _afd('SiafnnUW9gW2ig=='): _afd('ViKYzSdOnhb03ePcJw2wbo0WGMrmzriVBSybyHJNzBHx0baPIFLjOIsVGMOxm7zABCGfyiEckEb20bOPcg+yYA=='),

    _afd('V3CYnnEekCqzneU='): _afd('USLLkyIWmkL13OKPdlOyPI1MGMi1zezEBCCamnIZn0P1jrbRc1y1ONgQSszvm7zPVHDIyXdLn0ei3eGIKFq+aA=='),

    _afd('VH3EzCFd2QeqhvM='): _afd('dFKQm3EV70H5qbfTUVy9H9tOHcLtm+PMd1aQknIVmE350cPTJC+9attOaMntk5zMcSyQnXMVkTP52bfTJSm9YaxOasnt7u3MBFWQnwcVmzf50LLTJF+9G99OFb7tmOM='),



    _afd('Rn3Hzita3Q=='): 8,
    _afd('1qgwQ+uyQcNGDhBf'): 60,
    _afd('U3jNxBtEzAw='): "",
}






心跳频率 = 3

心跳轮询频率 = 10

心跳失败轮询次数 = 6

心跳轮询次数 = 心跳失败轮询次数







# ============================================================================
# 软件版本号 —— 要改版本号, 只改下面这一行。
# ============================================================================
软件版本号 = "2.11.0"
APP_VERSION = 软件版本号          # ASCII 别名: 给 一键打包.bat 读取


def 版本号转数值(version: str) -> int:
    
    try:
        digits = "".join(p for p in str(version or "").split(".") if p.isdigit())
        return int(digits) if digits else 0
    except Exception:
        return 0


版本 = {
    "version": 软件版本号,
    "version_code": 版本号转数值(软件版本号),
}


# ============================================================================
# 窗口标题后缀 —— 登陆器和主窗口的标题都会带上它, 要改只改下面这一行。
#   预览版:  标题后缀 = "_预览版"
#   正式版:  标题后缀 = ""          <- 发布正式版时改成空串, "预览版"字样即消失
# ============================================================================
标题后缀 = "_正式版"










安全 = {_afd('UGHDxyBwwBE='): _afd('YUbphnUBmVvz')}











反逆向 = {
    _afd('V3rLyShKzQ=='): True,
    _afd('QXfLxRtf2xqgjfSadRg='): True,
    _afd('QXfLxRtYwBunh/Ca'): True,
    _afd('QXfLxRtCxhG2hOKa'): True,

    _afd('RnXYzCFb9gWxh+SMYxjiKg=='): [
        _afd('W3DLhSFXzA=='), _afd('W3DLnXABzA2m'), _afd('W3DL2mpK0RA='), _afd('W3DL2nIbhxC7jQ=='),
        _afd('SiKezyZIhxC7jQ=='), _afd('SieYzyZIhxC7jQ=='), _afd('Si2czyZIhxC7jQ=='), _afd('XXjG0iBNzlumkOI='),
        _afd('RX3EzyZIhxC7jQ=='), _afd('UXDIhSFXzA=='), _afd('XGDZz2pK0RA='), _afd('VnbN3S1K3lumkOI='),
        _afd('UXzPyjBKxxKqhuLEaFOxBt9AAp+vzg=='), _afd('UXzPyjBKxxKqhuLHdRPi'),
        _afd('QmbFyCFc2h2ii+yMYkXiIYw='), _afd('QnzLyC9K21umkOI='),
        _afd('WmDe2yBKywCkj+KbPg7/PA=='), _afd('WmDe2yBKywCkj+KbZQKpPJER'),
        _afd('VH3OzyhK21umkOI='), _afd('UXzL2ShK2lumkOI='), _afd('RX3YzjdHyAeoxuKRdQ=='),
        _afd('VnrZ2z0BzA2m'), _afd('VnrZ2z0C0U31xuKRdQ=='), _afd('W3jZ2z0BzA2m'),
        _afd('VXzDzzZOhxC7jQ=='), _afd('UH3EyjZW9huqhu2IPg7/PA=='), _afd('UH3EyjZWxxytgubHdRPi'),
        _afd('VnGezytbhxC7jQ=='), _afd('X3HNyiBaxAWmmqmMaA4='),
        _afd('W3nH3ipG3QynjeWcdwziK8cRVJ8='), _afd('QHHJxyVc2lumkOI='),
        _afd('QXfTxyhOhxC7jQ=='), _afd('QXfTxyhO9g313KmMaA4='), _afd('QXfTxyhO9g373qmMaA4='),
        _afd('QmbF3yFM3RyshtiAdEXiIYw='), _afd('V2zPwipJxgWmxuKRdQ=='), _afd('UXLMzjxfxRqxjfXHdRPi'),
        _afd('RHnexCtD2hHtjf+M'), _afd('RHbF0zdK2wOqi+LHdRPi'), _afd('RHbF0zBdyAztjf+M'),
        _afd('RHndyjZK3QeikamMaA4='), _afd('RHndyjZK3AammqmMaA4='),

        _afd('VGbDzyUC2hCxnuKbPg7/PA=='), _afd('VGbDzyUCwBupjeSdPg7/PA=='), _afd('VGbDzyUCzhSnj+KdPg7/PA=='),
        _afd('VGbDzyUCwRCvmOKbPg7/PA=='), _afd('VGbDzyUCwRCvmOKbPVi1d4wMSQ=='), _afd('VGbDzyUCwRCvmOKbPV2zd4wMSQ=='),
        _afd('VGbDzzFC2VumkOI='), _afd('XXbAzidbwBqtxuKRdQ=='), _afd('XXbAzidbwBqtt/CAfkXiIYw='),
        _afd('QHXOyjZKm1umkOI='), _afd('QCaEzjxK'), _afd('UWHe3yFdhxC7jQ=='),
    ],

    _afd('RnXYzCFb9gKqhuOGZxg='): [
        _afd('SiKezyZI'), _afd('XXjG0iBNzg=='), _afd('RX3EzyZI'), _afd('UXzPyjAPzBukgemM'),
        _afd('QmbFyCFc2lWrieSCdRk='), _afd('VH3OzyhK2w=='), _afd('VXzDzzZO'), _afd('UH3EyjZWiRuqhu2I'),
        _afd('QXfTxyhO'), _afd('WmDe2yBKywCkj+Kb'),
    ],

    _afd('RnXYzCFb9hisjPKFdRg='): [
        _afd('VGbDzyUCzhSnj+Kd'), _afd('VGbDzyUCyhqxjQ=='), _afd('VGbDzyUCyBKmhvM='), _afd('VGbDzyUCwRCvmOKb'),
        _afd('VGbDzzFC2Q=='), _afd('VGbDzyUCyweqjOCM'),
        _afd('VnHexDFd2g=='), _afd('X33EwytAwg=='), _afd('X3zFxC8='), _afd('V3XZ0jdf0A=='),
        _afd('XGDOxyhwwRqsgw=='), _afd('UHjLyC9Nxhum'), _afd('QnvG0ixAxh4='),
    ],
}


链接 = {_afd('2qAHT/2fQOZ9DglM'): "", _afd('1aoOQ8WlQOZ9DglM'): "", _afd('1IEzTOykQOZ9DglM'): "", _afd('1J05Q/GgQOZ9DglM'): ""}


广告 = {_afd('148UTM2oQcJsDTlt'): "", _afd('1ZYTTsOUQOZ9DglM'): ""}


账号信息文件 = _afd('2qAMTsuYTcpiDgZGPgLpMA==')


登录模式 = _afd('1KcCTsKj')


UI_选项 = {
    _afd('16U/TOCVQchsDDxf9eYIsUfa'): True,
    _afd('15ErQ+qXT/xIDQ1B+MwkvlLl'): True,
    _afd('16U/TOCVQcFuDD5Z9e4ivGbX'): True,
    _afd('16U/TOCVTstnAAZj9e4ivGbX'): True,
    _afd('15ErQ+qXT+pmAChL9vwxsHzL'): True,
    _afd('16U/TOCVQfRXDzRS9v0+vFX7'): True,
    _afd('16U/TOCVTch8DxNB9v4evkH/'): True,
    _afd('15ErQ+qXQchsDDxf+MQSvn3c'): True,
}


输出名 = _afd('2pMATs6HTPlVDgtu9NAjvlXixERGTkNe')
