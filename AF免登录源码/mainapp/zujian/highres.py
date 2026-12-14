





















from __future__ import annotations
import base64 as _afb
_afk = b'\x15\xd8\xe5\xaf_xd\x14<m\xd5K\r\xb5\x12\xdcZ\xe7\xd8\x06\x8dO\x87\xee'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import ctypes
import os
import sys
import threading
import time

__all__ = [_afd('fbGCxy0dF0tPAbAufeph'), _afd('fbGCxy0dF0tdG7QiYdRwsD8=')]

_x433f = sys.platform.startswith(_afd('YrGL'))



def _env_float(name, default, lo, hi):
    """读一个环境变量覆盖项; 任何异常/越界都回落到默认值。"""
    try:
        raw = os.environ.get(name)
        if raw is None or not str(raw).strip():
            return float(default)
        v = float(str(raw).strip())
        if v != v or v < lo or v > hi:
            return float(default)
        return v
    except Exception:
        return float(default)


# 时间片: 单次可等待定时器最多睡这么久, 睡完再算剩余。
_x241a = _env_float("AF_HIGHRES_SLEEP_CHUNK_MS", 16.0, 0.05, 50.0) / 1000.0

# 尾部自旋窗口 (秒)。highres_sleep_s 的最后这一段用 time.sleep(0) 兜底轮询,
# 精度最高但纯烧 CPU —— Windows 上 sleep(0) 一次约 1 tick, 于是"最后 1ms 窗口"
# 实际上整段都在空转: 实测睡 1ms 时 CPU 占该次调用的 78%, 睡 20ms 也要白烧
# 1.17ms CPU。它被按键/鼠标的每一个「延迟 / GCD / 长按 / 平滑移动步进」调用,
# 是大循环里仅次于按键注入的第二大开销。
#
# 原来这里是 0.001 (1ms)。收到 0.0002 之后: 前一段仍然交给可等待高精度定时器
# (1ms 粒度, 按"剩余 - 本窗口"睡, 所以照样能停在 deadline 前), 只有最后
# 0.2ms 才自旋 —— 精度损失上界 0.2ms (对人体感知与游戏帧率都不可见), 自旋
# 的 CPU 降到约 1/5。挂钟时长不变。
_x3f14 = _env_float("AF_HIGHRES_SLEEP_SPIN_MS", 0.2, 0.0, 2.0) / 1000.0

# 这次睡眠打算用哪种自旋窗口 —— **按本次时长自适应**, 而不是一个固定值。
#
# 为什么要自适应: 实测只有"自旋窗口 >= 剩余时间"时才走纯自旋, 精度才是原来的
# 水平 (1ms 目标误差 0.001ms); 只要还剩一点交给可等待定时器, 就有约 0.11ms 的
# 唤醒超调。所以窗口取 2% 时长 (上限 0.5ms, 下限 0.05ms):
#   * 1ms    -> 0.05ms 窗口: CPU 从 0.99ms/次 降到 0.04ms/次 (25 倍), 误差 +0.02ms
#   * 20ms   -> 0.4ms  窗口: CPU 从 0.83ms/次 降到约 0.1ms/次,  误差 +0.005ms
#   * 100ms+ -> 0.5ms  窗口: 与原实现基本无差别, 而每次省下 0.5ms CPU
# 换句话说: 短睡眠省 CPU 最狠, 长睡眠(拖拽/平滑移动/长按)的精度不被牺牲。
_x3f14_DEFAULT = 0.0002
_x3f14_MIN = 0.00005
_x3f14_MAX = 0.0005
_x3f14_FIXED = _env_float("AF_HIGHRES_SLEEP_SPIN_MS", -1.0, -1.0, 2.0)


def _spin_window(seconds: float) -> float:
    """本次睡眠的自旋窗口: 2% 时长, 夹在 [0.05ms, 0.5ms] 之间。"""
    if _x3f14_FIXED >= 0.0:
        return float(_x3f14_FIXED) / 1000.0
    try:
        w = float(seconds) * 0.02
    except Exception:
        return _x3f14_DEFAULT
    if w < _x3f14_MIN:
        return _x3f14_MIN
    if w > _x3f14_MAX:
        return _x3f14_MAX
    return w

_x476a = 0x0002
_x2845 = 0x1F0003
_x3ae9 = 0
_xaa98 = 0xFFFFFFFF

_x309b = threading.local()


def highres_available() -> bool:
    
    return bool(_x2c70())


def _x2c70() -> int:
    
    cached = getattr(_x309b, _afd('faq62zYVAWY='), None)
    if cached is not None:
        return int(cached)
    handle = 0
    if _x433f:
        try:
            k32 = ctypes.windll.kernel32
            h = k32.CreateWaitableTimerExW(
                None, None,
                int(_x476a),
                int(_x2845),
            )
            if h:
                handle = int(h)
        except Exception:
            handle = 0
    _x309b.hr_timer = handle
    return handle


def _x36be(seconds: float) -> bool:
    
    h = _x2c70()
    if not h:
        return False
    try:
        k32 = ctypes.windll.kernel32

        due = ctypes.c_longlong(int(-float(seconds) * 10_000_000))
        if not k32.SetWaitableTimer(ctypes.c_void_p(h), ctypes.byref(due), 0, None, None, 0):
            return False

        # 兜底超时: chunk 可能 <= 1ms (见 _x3f14), 至少等满 1ms 再判超时,
        # 免得把"到点唤醒"误判成失败而退化成 time.sleep。
        timeout_ms = int(float(seconds) * 1000.0) + 500
        if timeout_ms < 1:
            timeout_ms = 1
        r = k32.WaitForSingleObject(ctypes.c_void_p(h), int(timeout_ms))
        return int(r) == _x3ae9
    except Exception:
        return False


def highres_sleep_s(seconds: float, should_stop=None) -> bool:
    














    try:
        seconds = float(seconds)
    except Exception:
        seconds = 0.0
    if seconds <= 0:
        if should_stop is not None:
            try:
                return not bool(should_stop())
            except Exception:
                return True
        return True
    deadline = time.perf_counter() + seconds
    spin = _spin_window(seconds)
    while True:
        if should_stop is not None:
            try:
                if should_stop():
                    return False
            except Exception:
                pass
        remain = deadline - time.perf_counter()
        if remain <= spin:
            break
        chunk = remain - spin
        if chunk > _x241a:
            chunk = _x241a
        if not _x36be(chunk):
            try:
                time.sleep(chunk)
            except Exception:
                pass
    while time.perf_counter() < deadline:
        if should_stop is not None:
            try:
                if should_stop():
                    return False
            except Exception:
                pass
        time.sleep(0)
    return True
