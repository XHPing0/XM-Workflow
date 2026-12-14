# -*- coding: utf-8 -*-
"""回放引擎的 Qt 适配层。

引擎本体 (mainapp/zujian/pathfinder_playback.py) 不碰 Qt、不碰驱动; 这一层负责
把它接到真实的软件里, 只做三件事:

  1. **输入注入** —— 把引擎的"意图"(前/后/左/右/加速 + 鼠标位移) 变成真实按键,
     前台/后台、普通键鼠/HID/罗技/虚拟四套通道都在这里分流;
  2. **后台线程 + 抓帧队列** —— 定位与图标匹配是毫秒级但**不能占着界面线程**;
     抓帧留在界面线程 (与录制页同一路抓帧接口), 引擎在后台线程按自己的节拍跑,
     队列只留最新一帧: 处理不过来时丢的是旧帧, 而不是让引擎追着补;
  3. **⑤ 寻路设定页** —— 全部可调项集中一页, 并带目标点选择与"先看规划结果"。

为什么按钮和键位不放在这一页: 「④ 回放测试」页已经有载入路线、开始/停止、注入
方式与键位; 这一页只管**参数**。两页共用同一份卡片参数 (寻路按键配置 / 寻路设定),
不会出现"这边改了那边没生效"。
"""

from __future__ import annotations

import configparser
import math
import os
import queue as _queue
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

from PySide6.QtCore import QObject, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout,
                               QFrame, QGridLayout, QGroupBox, QHBoxLayout,
                               QInputDialog, QLabel, QLineEdit, QMessageBox,
                               QPushButton, QScrollArea, QSizePolicy, QSpinBox,
                               QVBoxLayout, QWidget)

from mainapp.zujian import pathfinder_core as core
from mainapp.zujian import pathfinder_playback as pb
from mainapp.zujian import pathfinder_yolo as pyolo
from mainapp.zujian.lang_table import t as L


# ══════════════════════════════════════════════════════════════════════════
# 1) 输入注入
# ══════════════════════════════════════════════════════════════════════════

class NativeInputSink(pb.InputSink):
    """把引擎的按键意图注入到游戏 (前台 / 后台 × 四种注入通道)。

    三个工程要点:
      * **按下/抬起必须成对且幂等**: 引擎每一拍给的是"完整状态", 这里只对**变化**
        下发, 否则每秒几十次重复按下会在游戏里被当成连点;
      * **退出时一定要全抬**: 进程被杀、线程异常、用户点停止 —— 任何一条路径都要
        把按过的键抬起来, 不然游戏里就是"角色一直往前跑";
      * **组合键**: 键位填的是 "CTRL+W" 这种就拆开逐个按 (修饰键先下后上)。
    """

    def __init__(self, keymap: Optional[Dict[str, str]] = None,
                 input_mode: str = "前台模式", inject_mode: str = "普通键鼠",
                 hwnd: int = 0, pan_mode: str = "none",
                 log=None, view_origin=None, pointer_button: str = "left"):
        self.keymap = dict(keymap or {})
        self.input_mode = str(input_mode or "前台模式")
        self.inject_mode = str(inject_mode or "普通键鼠")
        self.hwnd = int(hwnd or 0)
        self.pan_mode = str(pan_mode or "none")
        self.log = log or (lambda _m: None)
        # ---- 2D: 指针绝对定位 ----
        # 引擎给的是**游戏客户区**坐标 (与「小地图捕捉器」存的 offset 同一套),
        # 这里加上客户区在屏幕上的原点, 变成注入层要的屏幕绝对坐标。
        # 拿不到原点时按 (0, 0): 那时 2D 会点偏, 但那比"拒绝启动"好 —— 而且
        # 现场一眼就能看出来 (落点整体平移了固定的量)。
        try:
            self.view_origin = (int((view_origin or (0, 0))[0]),
                                int((view_origin or (0, 0))[1]))
        except Exception:
            self.view_origin = (0, 0)
        self.pointer_button = str(pointer_button or "left")
        self._held: Dict[str, bool] = {}
        self._down_keys: List[int] = []      # 真正处于按下状态的 vk (按顺序)
        self._pan_down = False
        self._ptr_down = False               # 2D 的左键状态 (与 pan 分开记)
        self._ptr = None                     # 上一次发出去的客户区指针
        self._last_mouse_t = 0.0
        # 松开转向键的迟滞: 见 apply() 里那段说明 (按帧读键态的游戏读不到同拍按下+抬起)
        self.pan_linger = 0.25
        self._lock = threading.Lock()
        self.errors = 0
        self._warned = set()

    # ------------------------------------------------------------------
    def _kbd(self):
        from mainapp.worker.shibiecesi import keyboard_test as kbd
        return kbd

    def _mse(self):
        from mainapp.worker.shibiecesi import mouse_test as mse
        return mse

    def _vk_list(self, name: str) -> List[int]:
        """键名 -> 虚拟键码列表 ("CTRL+W" -> [0x11, 0x57])。"""
        out: List[int] = []
        try:
            kbd = self._kbd()
        except Exception:
            return out
        for part in str(name or "").replace(" ", "").split("+"):
            if not part:
                continue
            v = self._one_vk(kbd, part)
            if v:
                out.append(v)
        return out

    # 键名 -> 虚拟键码时**大小写与常见写法都要兜住**。
    # 现场踩到的: ④ 页把键位统一存成大写 ("SHIFT"), 而键盘模块那张表里写的是
    # 'Shift' —— 大小写对不上就返回 0, 于是"加速键"从头到尾一次都没被按下去,
    # 而且只在日志里留一句"认不出键名", 用户看到的就是"勾了加速但不会加速跑"。
    _VK_ALIAS = {
        "SHIFT": "Shift", "CTRL": "Ctrl", "CONTROL": "Ctrl", "ALT": "Alt",
        "WIN": "Win", "META": "Win", "SUPER": "Win", "WINDOWS": "Win",
        "LSHIFT": "LShift", "RSHIFT": "RShift",
        "LCTRL": "LCtrl", "RCTRL": "RCtrl",
        "LALT": "LAlt", "RALT": "RAlt",
        "ESC": "Esc", "ESCAPE": "Esc", "ENTER": "Enter", "RETURN": "Enter",
        "SPACE": "Space", "TAB": "Tab", "BACKSPACE": "Backspace",
        "CAPS": "Caps", "CAPSLOCK": "Caps", "DEL": "Del", "DELETE": "Del",
        "INS": "Ins", "INSERT": "Ins", "HOME": "Home", "END": "End",
        "PGUP": "PgUp", "PAGEUP": "PgUp", "PGDN": "PgDn", "PAGEDOWN": "PgDn",
        "UP": "Up", "DOWN": "Down", "LEFT": "Left", "RIGHT": "Right",
    }

    @classmethod
    def _one_vk(cls, kbd, part: str) -> int:
        """一个键名 -> vk。逐个候选写法试, 认出来为止。"""
        p = str(part or "").strip()
        if not p:
            return 0
        cands = [cls._VK_ALIAS.get(p.upper(), ""), p, p.title(), p.capitalize(),
                 p.upper(), p.lower()]
        for c in cands:
            if not c:
                continue
            try:
                v = int(kbd._key_name_to_vk(c) or 0)
            except Exception:
                v = 0
            if v:
                return v
        return 0

    def _send_key(self, vk: int, down: bool) -> bool:
        try:
            kbd = self._kbd()
            if self.input_mode == "后台模式" and self.hwnd > 0:
                return bool(kbd._send_key_background(self.hwnd, vk, down,
                                                     self.inject_mode))
            if hasattr(kbd, "_send_key_foreground_inject"):
                return bool(kbd._send_key_foreground_inject(vk, down,
                                                            self.inject_mode))
            return bool(kbd._send_key_foreground(vk, down))
        except Exception as exc:
            key = "send_key"
            if key not in self._warned:
                self._warned.add(key)
                self.log(L('pf_inject_key_fail') % (exc,))
            self.errors += 1
            return False

    def _send_mouse_rel(self, dx: int, dy: int) -> bool:
        if not dx and not dy:
            return True
        try:
            mse = self._mse()
            if self.input_mode == "后台模式":
                # 后台通道送不了"相对位移": 游戏读的是原始输入, PostMessage 只到
                # 消息队列。这里如实说明并让引擎退回键盘转向, 而不是假装转了。
                key = "bg_mouse"
                if key not in self._warned:
                    self._warned.add(key)
                    self.log(L('pf_inject_bg_mouse'))
                return False
            if hasattr(mse, "_send_mouse_relative_foreground_inject"):
                return bool(mse._send_mouse_relative_foreground_inject(
                    int(dx), int(dy), self.inject_mode))
            return bool(mse._send_mouse_relative_foreground(int(dx), int(dy)))
        except Exception as exc:
            key = "mouse_rel"
            if key not in self._warned:
                self._warned.add(key)
                self.log(L('pf_inject_mouse_fail') % (exc,))
            self.errors += 1
            return False

    # ------------------------------------------------------------------
    # 2D: 绝对指针 + 左键
    # ------------------------------------------------------------------
    def _send_mouse_abs(self, x: int, y: int) -> bool:
        """把指针移到**屏幕**绝对坐标。

        2D 只能用绝对移动: 点击本身就是一个屏幕位置, 相对位移对它没有意义
        (3D 那条相对位移是拿来推镜头的)。后台通道能送绝对坐标的游戏不多 ——
        送不出去时如实写一行日志, 而不是假装点过了: 现场"角色不动"与"点到了
        但游戏不认"是两回事, 日志不区分就没法查。
        """
        try:
            mse = self._mse()
            if self.input_mode == "后台模式" and self.hwnd > 0:
                # 后台的坐标是**客户区**坐标 (PostMessage 的 lParam 就是客户区)
                return bool(mse._send_mouse_movemove_background(
                    self.hwnd, int(x) - self.view_origin[0],
                    int(y) - self.view_origin[1], self.inject_mode))
            if hasattr(mse, "_send_mouse_move_foreground_inject"):
                return bool(mse._send_mouse_move_foreground_inject(
                    int(x), int(y), self.inject_mode))
            return bool(mse._send_mouse_move_foreground(int(x), int(y)))
        except Exception as exc:
            key = "mouse_abs"
            if key not in self._warned:
                self._warned.add(key)
                self.log(L('pf_inject_mouse_fail') % (exc,))
            self.errors += 1
            return False

    def _pointer(self, down: bool) -> None:
        """2D 的左键按下/抬起 (幂等: 只对变化下发)。"""
        if bool(down) == bool(self._ptr_down):
            return
        try:
            mse = self._mse()
            if self.input_mode == "后台模式" and self.hwnd > 0:
                # ⚠ **点击消息也要带客户区坐标**: mouse_test 那条路是
                # lp = (y << 16) | x, 送 0,0 等于"点在客户区左上角" —— 认消息坐标
                # 的游戏会把每一击都当成"去左上角", 角色朝一个固定方向越走越远
                # (与"锚点退化成 (0,0)"是同一个症状)。前台模式走 SendInput, 用的
                # 是当前光标位置, 不受影响。
                _cx = _cy = 0
                try:
                    if self._ptr is not None:
                        _cx = int(self._ptr[0]) - int(self.view_origin[0])
                        _cy = int(self._ptr[1]) - int(self.view_origin[1])
                except Exception:
                    _cx = _cy = 0
                mse._send_mouse_button_background(
                    self.hwnd, self.pointer_button, bool(down), _cx, _cy,
                    self.inject_mode)
            else:
                mse._send_mouse_button_foreground_inject(
                    self.pointer_button, bool(down), self.inject_mode)
            self._ptr_down = bool(down)
        except Exception:
            pass

    def _pan_button(self):
        return {"rmb": "right", "lmb": "left"}.get(self.pan_mode)

    def _pan(self, down: bool) -> None:
        btn = self._pan_button()
        if not btn or down == self._pan_down:
            return
        try:
            mse = self._mse()
            if self.input_mode == "后台模式" and self.hwnd > 0:
                mse._send_mouse_button_background(self.hwnd, btn, down, 0, 0,
                                                  self.inject_mode)
            else:
                mse._send_mouse_button_foreground_inject(btn, down,
                                                         self.inject_mode)
            self._pan_down = bool(down)
        except Exception:
            pass

    # ------------------------------------------------------------------
    def apply(self, keys: Dict[str, bool], mouse: Tuple[int, int] = (0, 0),
              pointer: Optional[Tuple[float, float]] = None,
              lmb: bool = False) -> None:
        """下发这一拍的完整输入状态。

        pointer/lmb 是 **2D** 那条路 (游戏客户区绝对坐标 + 左键); mouse 是
        **3D** 那条路 (相机相对位移)。两者不会同时有内容 —— 引擎按 move_mode
        只会填其中一组 —— 但注入层不去判断, 谁有值就送谁: 判断留给引擎,
        这里只做执行。
        """
        with self._lock:
            keys = dict(keys or {})
            for act, name in self.keymap.items():
                want = bool(keys.get(act))
                if want == bool(self._held.get(act)):
                    continue                  # 幂等: 只对变化下发
                vks = self._vk_list(name)
                if not vks:
                    if want:
                        key = "vk:" + str(name)
                        if key not in self._warned:
                            self._warned.add(key)
                            self.log(L('pf_inject_bad_key') % (name,))
                    self._held[act] = want
                    continue
                if want:
                    for v in vks:
                        self._send_key(v, True)
                        if v not in self._down_keys:
                            self._down_keys.append(v)
                else:
                    for v in reversed(vks):
                        self._send_key(v, False)
                        if v in self._down_keys:
                            self._down_keys.remove(v)
                self._held[act] = want
            # ---- 2D: 绝对指针 + 左键 ----
            if pointer is not None:
                try:
                    px = int(round(self.view_origin[0] + float(pointer[0])))
                    py = int(round(self.view_origin[1] + float(pointer[1])))
                except Exception:
                    px = py = None
                if px is not None:
                    # 与 pan 一样要"只对变化下发": 每秒几十次重复的绝对移动在
                    # 有些游戏里会被当成"鼠标一直在动", 反而把朝向带跑。
                    if self._ptr is None or abs(px - self._ptr[0]) >= 1                             or abs(py - self._ptr[1]) >= 1:
                        self._send_mouse_abs(px, py)
                        self._ptr = (px, py)
            self._pointer(bool(lmb))

            dx, dy = int(mouse[0]), int(mouse[1])
            now = time.monotonic()
            if dx or dy:
                # "按下 -> 动一下 -> 立刻抬起"在有些游戏里读不到: 它们按帧读键态,
                # 同一拍里按下又抬起, 这一帧的键态是"没按", 位移直接被丢掉。
                # 所以改成**整段转向期间都按住**, 松手往后拖一点 (pan_linger)。
                self._pan(True)
                self._last_mouse_t = now
                self._send_mouse_rel(dx, dy)
            elif self._pan_down and \
                    (now - float(self._last_mouse_t or 0.0)) > self.pan_linger:
                self._pan(False)

    def _keymap_vks(self) -> List[int]:
        """键位表里所有动作对应的 vk (去重, 保序)。"""
        out: List[int] = []
        for _act, name in (self.keymap or {}).items():
            for v in self._vk_list(name):
                if v not in out:
                    out.append(int(v))
        return out

    @staticmethod
    def _still_down(vk: int) -> bool:
        """全局键态: 这个键现在是不是还按着 (取不到就当"没按着")。"""
        try:
            import ctypes
            return bool(int(ctypes.windll.user32.GetAsyncKeyState(int(vk))) & 0x8000)
        except Exception:
            return False

    def _drain_driver_channels(self) -> None:
        """把**驱动通道**里按住的键真正放掉 (排空按下计数 + 停掉存活补按)。

        这一步是"回放结束了角色还在往前跑"的正解, 三个事实叠在一起:

          * DD(HID) / 罗技 / 虚拟(Interception) 的按下状态是**驱动级**的, 而且 DD
            键盘是**按次数计数**的 —— 连发 N 次按下必须补 N 次抬起, 只补一次
            就是永久卡键;
          * keyboard_test 有一个**存活心跳**: 账本说"按着"、而全局键态读到"抬起"
            时它会**补按**回来 (它要治的是"账本以为按着、实际早松了");
          * 回放期间前进键是**一直按着**的, 心跳补按几次之后我们收车时只补一条
            抬起, 账本计数仍然 >0 -> 下一拍心跳又把它按回去 -> 人一直往前跑。

        所以驱动通道必须走 release_all_driver_keys 那一套把计数排空。普通键鼠
        (SendInput) 那条路抬起是可靠的, 不去碰别的通道 —— 除非已经确认还有键按着。
        """
        need = str(self.inject_mode or "") not in ("", "普通键鼠")
        if not need:
            try:
                need = any(self._still_down(v) for v in self._keymap_vks())
            except Exception:
                need = False
        if not need:
            return
        try:
            from mainapp.worker.shibiecesi.keyboard_test import release_all_driver_keys
            release_all_driver_keys(True)
        except Exception:
            pass
        try:
            from mainapp.worker.shibiecesi.mouse_test import release_all_driver_buttons
            release_all_driver_buttons(True)
        except Exception:
            pass
        try:
            from mainapp.worker.shibiecesi.interception_driver import release_all_ic
            release_all_ic()
        except Exception:
            pass

    def _verify_released(self) -> None:
        """抬起之后再读一次全局键态; 还按着就再补一条, 并**如实写进日志**。

        "抬不掉"以前是完全静默的 —— 用户看到的现象只有"角色还在往前跑", 而日志里
        一个字都没有。这里至少让它留下一行。
        """
        try:
            vks = self._keymap_vks()
            stuck = [v for v in vks if self._still_down(v)]
            if not stuck:
                return
            for v in stuck:
                self._send_key(int(v), False)
            time.sleep(0.05)
            still = [v for v in vks if self._still_down(v)]
            if still:
                self.log(L('pf_release_stuck')
                         % ("、".join("0x%02X" % int(v) for v in still),))
        except Exception:
            pass

    def release_all(self) -> None:
        """把所有按过的键抬起来 —— 而且必须是**真的抬起来**。

        比"下发一条抬起"多做三件事, 每一件都对应一种"回放结束后人还在跑"的现场:
          1. **键位表里每个键都补一条抬起**, 而不只是账本里记着的那几个 ——
             账本与真实键态一旦脱节 (注入失败一次、通道切换、别处也在按),
             只信账本就正好会漏掉还按着的那个 (而它往往就是前进键);
          2. **驱动通道排空按下计数** (见 _drain_driver_channels);
          3. **抬完再复核一次全局键态**, 抬不掉就补发并写日志。
        """
        with self._lock:
            try:
                for v in self._keymap_vks():
                    self._send_key(int(v), False)
            finally:
                self._down_keys = []
                self._held = {}
                self._pan(False)
                # 2D 的指针按键同样必须松开 —— 漏了它, 游戏里就是"鼠标一直按着
                # 左键", 而进程已经回到脚本的下一步了。
                self._pointer(False)
        self._drain_driver_channels()
        self._verify_released()


# ══════════════════════════════════════════════════════════════════════════
# 2) 后台回放线程
# ══════════════════════════════════════════════════════════════════════════

def _done_text(tel: Dict[str, Any]) -> str:
    """收车时把**为什么停**与**停在离目标多远**一起报出来。

    「回放结束：完成」这四个字查不出任何问题: 到底是踩在目标点上收的车, 还是
    再也靠不近、冲过了终点、只差一步, 用户看到的画面完全一样 —— 只有把原因和
    落点写出来, 才知道下一步该动哪个设定 (到达判定 / 定位 / 目标点本身)。
    """
    if not isinstance(tel, dict) or tel.get("state") != pb.STATE_STOPPED:
        return L('pf_done_stopped')
    why = {"touch": L('pf_done_why_touch'),
           "overshoot": L('pf_done_why_overshoot'),
           "step": L('pf_done_why_step'),
           # "贴不上"是我们**试过**的结论 (收尾点按点过、一秒没更近), 不是判定过早
           "stall": L('pf_done_why_stall')}.get(
               str(tel.get("arrive_note") or ""), "")
    try:
        _dg = tel.get("dg")
        dist = L('pf_done_dist') % float(_dg) if _dg is not None else ""
    except Exception:
        dist = ""
    extra = L('pf_done_sep').join([t for t in (why, dist) if t])
    return (L('pf_done_ok_fmt') % extra) if extra else L('pf_done_ok')


class _Bridge(QObject):
    tick = Signal(dict)
    finished = Signal(str)
    logline = Signal(str)


class _PlaybackThread(threading.Thread):
    """引擎主循环 (后台线程)。

    抓帧在界面线程做 (抓帧接口不是线程安全的), 这里只**取最新一帧**:
    队列设成只留一帧, 处理不过来时丢掉的是旧帧 —— 引擎永远拿最新的画面,
    而不是积压几秒前的画面去定位 (那样它会以为角色还在几秒前的位置)。
    """

    def __init__(self, engine, frame_q, bridge: _Bridge, control_hz: float):
        super().__init__(name="pf-playback", daemon=True)
        self.engine = engine
        self.q = frame_q
        self.bridge = bridge
        self.period = 1.0 / max(1.0, float(control_hz))
        self.stop_evt = threading.Event()
        self.done_reason = ""

    def run(self):
        last_emit = 0.0
        next_t = time.monotonic()
        try:
            while not self.stop_evt.is_set():
                frame = None
                try:
                    frame = self.q.get_nowait()
                except _queue.Empty:
                    frame = None
                except Exception:
                    frame = None
                t = time.monotonic()
                tel = self.engine.tick(frame, now=t)
                if t - last_emit >= 0.15:
                    last_emit = t
                    try:
                        self.bridge.tick.emit(tel)
                    except Exception:
                        pass
                if tel.get("state") in (pb.STATE_STOPPED, pb.STATE_FAILED):
                    self.done_reason = (tel.get("message")
                                        or _done_text(tel))
                    break
                next_t += self.period
                delay = next_t - time.monotonic()
                if delay > 0:
                    # 睡到下一拍; 落后太多时把节拍器拉回现在, 不再追补。
                    time.sleep(min(delay, self.period))
                else:
                    next_t = time.monotonic()
        except Exception as exc:
            self.done_reason = L('pf_play_thread_error') % (exc,)
        finally:
            try:
                self.engine.stop()
            except Exception:
                pass
            try:
                self.bridge.finished.emit(self.done_reason or L('pf_play_stopped_plain'))
            except Exception:
                pass


class PlaybackController(QObject):
    """回放的一次完整生命周期 (界面侧入口)。

    用法::

        ctl = PlaybackController(grab_fn=..., log=...)
        ctl.tick.connect(on_tick)          # 每 ~0.15s 一次遥测 (画地图用)
        ok, msg = ctl.start(rec, settings, sink_spec)
        ctl.stop()
    """

    tick = Signal(dict)
    finished = Signal(str)
    logline = Signal(str)

    def __init__(self, grab_fn=None, parent=None):
        super().__init__(parent)
        self._grab_fn = grab_fn
        self._engine: Optional[pb.PlaybackEngine] = None
        self._sink: Optional[NativeInputSink] = None
        self._thread: Optional[_PlaybackThread] = None
        self._q: Optional[_queue.Queue] = None
        self._bridge = _Bridge()
        self._bridge.tick.connect(self.tick)
        self._bridge.finished.connect(self._on_finished)
        self._bridge.logline.connect(self.logline)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._grab_once)
        self.running = False
        # 线程是否已经报过"结束" —— 手动停止时不要再报一次 (见 stop)
        self._done_reported = False
        self.last_telemetry: Dict[str, Any] = {}

    # ------------------------------------------------------------------
    @property
    def engine(self):
        return self._engine

    def start(self, rec, settings: Dict[str, Any],
              sink_spec: Optional[Dict[str, Any]] = None,
              initial_map_xy=None, frames=None) -> Tuple[bool, str]:
        self.stop(quiet=True)
        spec = dict(sink_spec or {})
        # 2D 的客户区矩形: 引擎侧要宽度做落点钳制, 注入侧要原点做坐标换算。
        vrect = _view_rect_of(spec)
        settings = dict(settings or {})
        _apply_view_size(settings, vrect)
        self._sink = NativeInputSink(
            keymap=spec.get("keymap"), input_mode=spec.get("input_mode", "前台模式"),
            inject_mode=spec.get("inject_mode", "普通键鼠"),
            hwnd=int(spec.get("hwnd", 0) or 0), pan_mode=spec.get("pan_mode", "none"),
            log=lambda m: self.logline.emit(m),
            view_origin=(vrect[0], vrect[1]))
        # **引擎的日志要真的进回放日志面板** —— 现场那一句"走着走着就停了"的
        # 答案全在里面: 每秒一条的 2D 落点追踪、"跟丢太久 -> 先停住不动"那条带
        # 检查清单的说明、重规划 / 脱困 / 起步纠错。以前这里写的是
        # log=lambda m: None (引擎侧那个回调当时也从来没被调用过), 于是整场回放
        # 在界面上只剩几行事件, 出了事只能靠猜。
        self._engine = pb.PlaybackEngine(
            rec, settings, sink=self._sink,
            log=lambda m: self.logline.emit(m))
        # **起步连抓几帧** (见 grab_start_frames): 起点是 A* 的入参, 一帧定错,
        # 整条路线就换一条 —— 而地图上看不出是起点错了。
        # 调用方也可以自己抓好 (界面层就在"把游戏窗口切到最前"之前抓, 见
        # pathfinding_recording._on_play_start): 那时抓到的是与预览同一时刻的画面。
        if frames is None:
            frames = self.grab_start_frames(settings, initial_map_xy)
        else:
            frames = [fr for fr in frames if fr is not None]
        prep = self._engine.prepare(frames[0] if frames else None,
                                    initial_map_xy=initial_map_xy,
                                    frames=frames)
        if not prep.get("ok"):
            try:
                self._sink.release_all()
            except Exception:
                pass
            return False, str(prep.get("message") or L('pf_play_prepare_fail'))
        # 这里以前补发 messages[-6:] (准备阶段那几行), 因为引擎的日志回调是死的。
        # 现在日志是**实时转发**的, 再补一次就成了重复行 —— 直接交给回调。
        self._q = _queue.Queue(maxsize=1)
        self._thread = _PlaybackThread(
            self._engine, self._q, self._bridge,
            float(settings.get("control_hz", 20) or 20))
        self._thread.start()
        self._timer.start(max(20, int(1000.0 / max(
            1.0, float(settings.get("control_hz", 20) or 20)))))
        self.running = True
        self._done_reported = False
        return True, ""

    def grab_start_frames(self, settings: Dict[str, Any],
                          initial_map_xy=None) -> List[Any]:
        """起步用的几帧 —— 与「寻路设定」页的「按当前设定预览规划」同一个做法。

        为什么不是一帧: 引擎的起点是 A* 的入参, 一次误配就换一条路线。现场实测
        过"预览里那条完美的线, 一按开始回放变成完全不同的另一条", 量出来起点
        偏了 115 图素。抓几帧、由引擎取匹配分最高的那一帧, 单帧的偶然性就挡掉了
        (帧数 = 卡片参数「寻路设定」里的 start_frames, 默认 3)。

        抓帧必须留在界面线程 (与录制页同一路抓帧接口), 所以这里会睡几个 60ms。
        这是**开跑前一次性**的开销, 换的是"整场回放走对一条路线"。
        """
        if initial_map_xy is not None or not callable(self._grab_fn):
            return []          # 起点已给定 / 抓不到帧: 交给引擎按老路走
        try:
            n = int(settings.get("start_frames", 3) or 3)
        except Exception:
            n = 3
        n = max(1, min(8, n))
        frames: List[Any] = []
        for i in range(n):
            if i:
                try:
                    time.sleep(0.06)   # 换一帧再试: 画面在动 (与预览页一致)
                except Exception:
                    pass
            try:
                fr = self._grab_fn() if callable(self._grab_fn) else None
            except Exception:
                fr = None
            if fr is not None:
                frames.append(fr)
        return frames

    def _grab_once(self):
        if not self.running or self._q is None or not callable(self._grab_fn):
            return
        try:
            frame = self._grab_fn()
        except Exception:
            frame = None
        if frame is None:
            return
        try:
            self._q.put_nowait(frame)
        except _queue.Full:
            try:
                self._q.get_nowait()
            except Exception:
                pass
            try:
                self._q.put_nowait(frame)
            except Exception:
                pass
        except Exception:
            pass

    def stop(self, quiet: bool = False):
        self._timer.stop()
        th = self._thread
        self._thread = None
        if th is not None:
            th.stop_evt.set()
            try:
                th.join(timeout=2.0)
            except Exception:
                pass
        if self._engine is not None:
            try:
                self._engine.stop()
            except Exception:
                pass
        self.release_keys()
        self.running = False
        # ⚠ **只报一次结束**。线程退出时它自己也会报一次 (bridge.finished ->
        # _on_finished -> finished), 于是回放日志里就出现**同一秒两行一模一样
        # 的「回放结束：已停止」** —— 用户看到的是"结束了两次", 而排查时最需要
        # 的恰恰是"到底结束了几次"。
        # **必须在这里就把标记立起来**: bridge.finished 是**跨线程队列投递**的,
        # 它要等事件循环下一轮才轮到 _on_finished —— 等它来置位就已经晚了。
        if not quiet and not self._done_reported:
            self._done_reported = True
            self.finished.emit(L('pf_play_stopped_plain'))

    def release_keys(self) -> None:
        """把按过的键全部抬起来 (可以重复调; 界面收车后会再补一次)。

        为什么界面侧还要能补: 有的通道 (驱动 / 后台消息) 会把"紧跟最后一下按下"
        的那条抬起吞掉, 而游戏那边看到的就是"键一直按着" —— 现象就是回放结束了
        角色还在往前跑。再补一次几乎不要钱。
        """
        sink = self._sink
        if sink is None:
            return
        try:
            sink.release_all()
        except Exception:
            pass

    def _on_finished(self, reason: str):
        self._timer.stop()
        self.running = False
        self.release_keys()
        if self._done_reported:
            return                      # 已经报过结束了 (手动停止那条路)
        self._done_reported = True
        self.finished.emit(reason)


# ══════════════════════════════════════════════════════════════════════════
# 3) 实时叠加: 把引擎的规划结果画在大地图上
# ══════════════════════════════════════════════════════════════════════════

class PlaybackOverlay:
    """把一次遥测画到 QGraphicsScene 上 (引擎不碰 Qt, 画面全在这里)。

    画四样东西, 每一样都对应一个"现场看不见就查不出问题"的点:
      * **路线** —— 规划结果必须实时可见, 否则"它到底打算怎么走"只能靠猜;
      * **角色位置 + 朝向箭头** —— 位置点没有方向, 而转向问题(转反了/转不动)
        只有把朝向画出来才看得见;
      * **前视点** —— 控制器真正在追的那个点。路线对但前视点乱跑, 表现就是
        画龙; 画出来一眼就能分辨是"路线不对"还是"跟踪不对";
      * **轨迹 (走过的部分)** —— 走没走过、在哪绕了圈, 一眼可见。
    """

    def __init__(self, view):
        self.view = view
        self.route_id = -1
        self._route_item = None
        self._dot = None
        self._arrow = None
        self._look = None
        self._trail = None
        self._trail_pts: List[Tuple[float, float]] = []
        self._halo_items: List[Any] = []
        self._map_pix = None
        self._origin = (0.0, 0.0)

    def reset(self):
        self.route_id = -1
        self._route_item = None
        self._dot = None
        self._arrow = None
        self._look = None
        self._trail = None
        self._trail_pts = []
        try:
            sc = self.view.scene()
            if sc is not None:
                sc.clear()
        except Exception:
            pass
        self._halo_items = []

    def set_map(self, gray, origin=(0.0, 0.0)):
        """铺底图 (只铺一次; 之后每次只更新叠加层)。"""
        self._origin = (float(origin[0]), float(origin[1]))
        try:
            sc = self.view.scene()
            if sc is None or gray is None:
                return
            bgr = core.cv2.cvtColor(gray, core.cv2.COLOR_GRAY2BGR) \
                if core.cv2 is not None else None
            img = core.bgr_to_qimage(bgr) if bgr is not None else None
            if img is None or img.isNull():
                return
            if self._map_pix is None:
                self._map_pix = sc.addPixmap(QPixmap.fromImage(img))
                self._map_pix.setPos(self._origin[0], self._origin[1])
                self._map_pix.setZValue(0)
                rect = QRectF(self._origin[0], self._origin[1],
                              gray.shape[1], gray.shape[0])
                self.view.fitInView(rect.adjusted(-8, -8, 8, 8),
                                    Qt.KeepAspectRatio)
            else:
                self._map_pix.setPixmap(QPixmap.fromImage(img))
        except Exception:
            pass

    def update(self, tel: Dict[str, Any]):
        if not tel:
            return
        try:
            sc = self.view.scene()
            if sc is None:
                return
            route = tel.get("route") or []
            if tel.get("route_id") != self.route_id and len(route) >= 2:
                self.route_id = tel.get("route_id")
                if self._route_item is not None:
                    sc.removeItem(self._route_item)
                path = QPainterPath()
                path.moveTo(route[0][0], route[0][1])
                for p in route[1:]:
                    path.lineTo(p[0], p[1])
                it = self.view.scene().addPath(path) if False else None
                from PySide6.QtWidgets import QGraphicsPathItem
                it = QGraphicsPathItem()
                pen = QPen(QColor(255, 135, 40), 3)
                pen.setCosmetic(True)
                it.setPen(pen)
                it.setPath(path)
                it.setZValue(1)
                sc.addItem(it)
                self._route_item = it
                self._trail_pts = []

            pos = tel.get("pos")
            if pos:
                self._trail_pts.append((float(pos[0]), float(pos[1])))
                if len(self._trail_pts) > 4000:
                    self._trail_pts = self._trail_pts[-4000:]
                if self._trail is None:
                    from PySide6.QtWidgets import QGraphicsPathItem
                    self._trail = QGraphicsPathItem()
                    tp = QPen(QColor(0, 220, 120, 170), 2)
                    tp.setCosmetic(True)
                    self._trail.setPen(tp)
                    self._trail.setZValue(2)
                    sc.addItem(self._trail)
                path = QPainterPath()
                path.moveTo(self._trail_pts[0][0], self._trail_pts[0][1])
                for p in self._trail_pts[1:]:
                    path.lineTo(p[0], p[1])
                self._trail.setPath(path)

                from PySide6.QtWidgets import QGraphicsEllipseItem
                if self._dot is None:
                    self._dot = QGraphicsEllipseItem(-6, -6, 12, 12)
                    self._dot.setPen(QPen(QColor(255, 255, 255), 2))
                    self._dot.setBrush(QColor(0, 220, 90))
                    self._dot.setZValue(4)
                    sc.addItem(self._dot)
                self._dot.setPos(float(pos[0]), float(pos[1]))

                # 朝向箭头: 位置画成点之后"转没转、转对没转对"是看不见的 ——
                # 现场那些"角色一直朝墙走"的问题全靠这一根线看出来。
                hd = tel.get("heading")
                from PySide6.QtWidgets import QGraphicsLineItem
                if hd is not None:
                    dx, dy = pb.dir_of(float(hd))
                    L1 = 26.0
                    if self._arrow is None:
                        self._arrow = QGraphicsLineItem()
                        ap = QPen(QColor(255, 235, 60), 2)
                        ap.setCosmetic(True)
                        self._arrow.setPen(ap)
                        self._arrow.setZValue(6)
                        sc.addItem(self._arrow)
                    self._arrow.setLine(float(pos[0]), float(pos[1]),
                                        float(pos[0]) + dx * L1,
                                        float(pos[1]) + dy * L1)
                    self._arrow.setVisible(True)

            look = tel.get("lookahead")
            from PySide6.QtWidgets import QGraphicsEllipseItem
            if look:
                if self._look is None:
                    self._look = QGraphicsEllipseItem(-5, -5, 10, 10)
                    lp = QPen(QColor(90, 200, 255), 2)
                    lp.setCosmetic(True)
                    self._look.setPen(lp)
                    self._look.setBrush(QColor(90, 200, 255, 90))
                    self._look.setZValue(5)
                    sc.addItem(self._look)
                self._look.setPos(float(look[0]), float(look[1]))
        except Exception:
            pass


# ══════════════════════════════════════════════════════════════════════════
# 4) ⑤ 寻路设定页
# ══════════════════════════════════════════════════════════════════════════

# 数值项的上下限**一律放开** (`_FREE_LO`/`_FREE_HI`): 每一项的范围原本是按"这个值
# 合理"裁出来的, 但现场总有理不在其中的情况 —— 用户要的是**能填进去**, 而不是
# 被界面挡在外面 (例如把到达半径填负数去看它到底怎么走)。合理的默认值仍然在
# pb.DEFAULTS 里, 失控的值由引擎侧的 max()/clamp() 兜住, 不在界面上拦。
# 元组含义不变: (下限, 上限, 步进, 小数位) —— 只放开 1、2 两项。
_FREE_LO = -1000000.0
_FREE_HI = 1000000.0

# ══ 哪些分组只在某一种移动方式下出现 ═════════════════════════════════════
# 现场原话: "选了 2D 之后, 2D 的设置才出来"。这不只是好看 —— 3D 与 2D 用的
# 是**两套完全不同的参数**: 3D 读转向环那一套 (turn_* / pan_mode / mouse_*),
# 2D 读落点环那一套 (steer_2d / aim2d_frac / click_* / keys8_*)。
# 两套同时摆在眼前时, 用户会去调一个**这一场根本不读**的数, 然后问"为什么
# 改了没用" —— 这正是上面那段"2D 参数被整组删掉"的由来。按模式显示, 两边就
# 各自只看见自己那半页。
#
# 值就是 DEFAULTS 里 move_mode 的取值 ("2d" / "3d"); 不在表里的分组两种模式
# 都显示 (规划 / 定位 / 加速 / 脱困 / 到达判定 这几层 3D 与 2D 是同一套)。
#
# 顺带记一条**现场定下来的前提** (值不值得摆参数全看它): **2D 必须先摆导航盘**
# —— 盘一次给出角色在屏幕哪儿 (盘心)、鼠标最远能到哪 (外环)、角色身体多大
# (内圈/角色圈)。所以 2D 这一组里只放"用户真要调、而且盘给不了"的那两项:
# 引导方式, 以及**相对内圈的鼠标距离** (盘给的是上限, 这个数是在上限以内定位置)。
_GROUP_MODE: Dict[str, str] = {
    "pf_sg_2d_steer": "2d",
    "pf_sg_2d_click": "2d",
    # 转向环那一整套在 2D 下**一个都不读** (2D 的朝向自动跟随移动方向, 没有
    # 镜头要对准), 所以它反过来只在 3D 下出现。
    "pf_sg_turn": "3d",
}

# 数值框右边挂的单位 —— 只给"光看数字看不出量纲"的项。
# 悬停提示里当然也写了, 但提示要悬停才看得见, 而"0.20 是秒还是毫秒"是**看着
# 就要能判断**的事 (用户第一眼就问了"这些数是什么")。
_UNIT_SUFFIX: Dict[str, str] = {
    # 「鼠标离角色圈的远近」是**比例**, 没有单位 (0~1, 1 = 贴外环)
    # (click_min_gap_s 已从界面删除, 这里不再需要它的单位)
    "click_every_s": " s",
    "click_hold_s": " s",
}

# (分组文案, 提示文案, [(键, 类型, 文案键, 提示键, 范围/选项)])
# 类型: bool / int / float / choice
_SPEC: List[Tuple[str, str, list]] = [
    # ── 移动方式: 整份设定的总开关, 摆在最前面 ─────────────────────────────
    # 它决定的是"这个游戏怎么走", 而不是某个数值 —— 用户打开这一页第一件要
    # 回答的就是它, 所以不能埋在十几个参数中间。
    ("pf_sg_move_mode", "pf_sg_move_mode_tip", [
        ("move_mode", "choice", "pf_s_move_mode", "pf_s_move_mode_tip",
         [("3d", "pf_move_mode_3d"), ("2d", "pf_move_mode_2d")]),
    ]),
    # ── 2D: 怎么引导 + 鼠标在哪儿活动 (只在 2D 下出现, 见 _GROUP_MODE) ───────
    # 这一组曾经被**整组删掉**过, 理由记在这里, 免得以后再走一遍:
    #   * 它们和「2D 导航盘」是同一件事的两个说法 —— 盘画在游戏画面上, 这里填
    #     数字。两组同时在 3D 用户眼前摆着, 用户调了半天才发现**一个都不参与**,
    #     于是问"是不是有什么项和导航盘冲突了?"。
    #   * 现在 **分组按移动方式显示** (_GROUP_MODE): 选 3D 就整组不出现, 选 2D
    #     才出来。同一件事只在一个地方说, 也就不存在"看起来冲突"。
    #
    # 卡片里已经存着的值**不会丢**: 回放前那份「寻路设定」是**合并**出来的
    # (见 pathfinding_recording), 面板只管它有的键, 其余原样保留。
    ("pf_sg_2d_steer", "pf_sg_2d_steer_tip", [
        ("steer_2d", "choice", "pf_s_steer2d", "pf_s_steer2d_tip",
         [("click", "pf_steer2d_click"), ("hold", "pf_steer2d_hold"),
          ("cursor", "pf_steer2d_cursor"), ("keys8", "pf_steer2d_keys8")]),
        # **鼠标离角色圈的远近** —— **0~1 的比例**, 不是像素 (用户明确要求)。
        # 0 = 贴着角色圈(内圈), 1 = 贴着外环, 中间线性 —— 指针**永远在这两圈之间**
        # (见 pb.track_radius_px, 算法只有那一份, 界面/引擎/诊断脚本共用)。
        # 默认 1.0 = 贴外环 = 历来行为。
        ("aim2d_frac", "float", "pf_s_aim2d_r", "pf_s_aim2d_r_tip",
         (_FREE_LO, _FREE_HI, 0.05, 2)),
    ]),
    # ── 2D: 点击 (= 用户说的"点击鼠标的频率") ───────────────────────────────
    # 只对"点击游戏画面"这一档有意义 —— 按住 / 指针 / 键盘八向都不点鼠标。
    ("pf_sg_2d_click", "pf_sg_2d_click_tip", [
        # ⚠ **「最小点击间隔」(click_min_gap_s) 已经从界面上删掉** ——
        # 用户的原话: "这个鼠标最小点击频率好像没有必要, 帮我删掉"。
        # 它确实没必要摆在界面上: 它是"按需重发"那一路的刹车 (防点太勤), 自己
        # 从不发起点击, 所以调它看不出任何变化 (现场就是这么被绕进去的)。
        # 它仍在 DEFAULTS 里 (默认 0.20), 引擎照旧用它当刹车 —— 老卡片一个
        # 字节都不变, 也不用为了删一行去动执行侧。
        #
        # ⚠ **用户要的"单纯的点击间隔"就是这一项**: 填了就按这个节拍无条件点,
        # 不等角色走到落点。
        ("click_every_s", "float", "pf_s_click_every", "pf_s_click_every_tip",
         (_FREE_LO, _FREE_HI, 0.05, 2)),
        ("click_hold_s", "float", "pf_s_click_hold", "pf_s_click_hold_tip",
         (_FREE_LO, _FREE_HI, 0.01, 2)),
        # ⚠ 「停住重发时间 (click_stale_s)」与「停住判定的速度 (click_stall_speed)」
        # 这两行**已连同功能一起删除**。用户原话: "我希望的是完全没有这两行相关的
        # 功能" —— 于是判据 (ClickPlanner 的 "停住无进展")、参数、界面、四种语言的
        # 文案全部清掉。老卡片里可能还存着这两个键, 但没有任何地方再读它们。
        # "角色被顶住再也不动"这条现场问题改由**脱困**接手 (stuck 那一套)。
        ("click_stop_on_finish", "bool", "pf_s_stop2d", "pf_s_stop2d_tip",
         None),
    ]),
    # ══ 这几项**故意不摆上来** (用户看过一版嫌乱, 要求"重新修改") ═══════════
    #   view_aim_span      落点长度上限 —— 它是"没有盘"那条老路的兜底; 盘是必须
    #                      摆的, 有盘时它一个字节都不读 → 摆上来只会让人以为
    #                      "是不是和盘冲突了"。
    #   escape_2d_px       2D 脱困落点距离 —— 脱困自己的事, 出厂值够用。
    #   keys8_dead/offset  键盘八向的两项 —— 只有"键盘八向"那一档才读。
    #   click_min_gap_s   "最小间隔"那道刹车 —— 它只在"按需重发"那一路里起
    #                      作用, 自己从不发起点击; 摆上来只会让人以为它是频率
    #                      (用户正是这么被绕的), 已从界面删除, 引擎照旧用。
    #   click_reach / click_repoint
    #                      另外两条重发判据 —— 出厂值在现场够用。
    #                      (**曾经**还有 click_stale_s / click_stall_speed 两行摆在
    #                       界面上, 已按用户要求连同功能删除 —— 见 2D 点击那一组
    #                       里的说明。它们连"按档显隐"的规则一起删掉了: 那种
    #                       "界面长什么样取决于一个看不见的数值"的规则, 会让同一份
    #                       代码在不同卡片上长得不一样, 现场就会被当成"编译版和
    #                       源码版不一致"。)
    # **它们全都还在卡片参数与引擎默认值里** (面板只管自己有的键, 落盘是合并
    # 的): 老卡片照样按原来的值跑, 想调的人改 ini / 参数即可, 以后要摆回界面
    # 也是加回 _SPEC 一行的事。
    ("pf_sg_turn", "pf_sg_turn_tip", [
        ("turn_mode", "choice", "pf_s_turn_mode", "pf_s_turn_mode_tip",
         [("keys", "pf_turn_mode_keys"), ("mouse", "pf_turn_mode_mouse")]),
        ("turn_dead_zone_deg", "float", "pf_s_turn_dz", "pf_s_turn_dz_tip",
         (_FREE_LO, _FREE_HI, 1.0, 1)),
        ("turn_rate_deg_s", "float", "pf_s_turn_rate", "pf_s_turn_rate_tip",
         (_FREE_LO, _FREE_HI, 10.0, 0)),
        ("pan_mode", "choice", "pf_s_pan", "pf_s_pan_tip",
         [("none", "pf_pan_none"), ("rmb", "pf_pan_rmb"), ("lmb", "pf_pan_lmb"),
          ("mmb", "pf_pan_mmb")]),
        ("mouse_deg_per_px", "float", "pf_s_mouse_sens", "pf_s_mouse_sens_tip",
         (_FREE_LO, _FREE_HI, 0.01, 2)),
        ("mouse_max_deg", "float", "pf_s_mouse_max", "pf_s_mouse_max_tip",
         (_FREE_LO, _FREE_HI, 1.0, 0)),
        ("turn_invert", "bool", "pf_s_turn_invert", "pf_s_turn_invert_tip", None),
    ]),
    ("pf_sg_move", "pf_sg_move_tip", [
        # 最小 0 = "一直走到贴不上为止"。不许填 0 的话, 用户想再靠近一点就没有
        # 任何手段了 —— 现场正是卡在这里 (标的目标点明明在前面, 却总是差一截)。
        ("arrive_radius_px", "float", "pf_s_arrive", "pf_s_arrive_tip",
         (_FREE_LO, _FREE_HI, 1.0, 1)),

        # **"两个图标中心重叠"到底算多近** —— 这就是那条门限 (实时像素)。
        # 默认 2.0 是按"键控接口一拍走 speed/控制频率 个像素"定的安全值, 但它比
        # "中心重叠"松得多 (0.70 的比例下 2.0 实时像素 = 2.9 图素, 在现场就是
        # 好几步)。用户要的是精确到坐标, 所以把它摆出来让他自己收:
        # 收紧之后贴不上也不会卡死 —— 收尾还有"越过了"和"再也靠不近"两条出路。
        ("arrive_touch_px", "float", "pf_s_touch", "pf_s_touch_tip",
         (_FREE_LO, _FREE_HI, 0.1, 1)),

        ("fwd_duty", "float", "pf_s_fwd_duty", "pf_s_fwd_duty_tip",
         (_FREE_LO, _FREE_HI, 0.05, 2)),
        ("l1_min_px", "float", "pf_s_l1_min", "pf_s_l1_min_tip",
         (_FREE_LO, _FREE_HI, 1.0, 0)),
        ("l1_max_px", "float", "pf_s_l1_max", "pf_s_l1_max_tip",
         (_FREE_LO, _FREE_HI, 5.0, 0)),
    ]),
    ("pf_sg_sprint", "pf_sg_sprint_tip", [
        # **方式必须先选**: "按住"和"单击切换"是两套完全不同的机制, 下面那几个
        # 秒数只在"按住"下有意义 (见引擎里的 SprintGovernor._step_toggle)。
        ("sprint_mode", "choice", "pf_s_sprint_mode", "pf_s_sprint_mode_tip",
         [("hold", "pf_sprint_mode_hold"),
          ("toggle", "pf_sprint_mode_toggle")]),
        ("sprint_enable", "bool", "pf_s_sprint_on", "pf_s_sprint_on_tip", None),
        ("sprint_tap_s", "float", "pf_s_sprint_tap", "pf_s_sprint_tap_tip",
         (_FREE_LO, _FREE_HI, 0.02, 2)),
        ("sprint_hold_s", "float", "pf_s_sprint_hold", "pf_s_sprint_hold_tip",
         (_FREE_LO, _FREE_HI, 0.1, 1)),
        ("sprint_gap_s", "float", "pf_s_sprint_gap", "pf_s_sprint_gap_tip",
         (_FREE_LO, _FREE_HI, 0.1, 1)),
        ("sprint_expire_ratio", "float", "pf_s_sprint_exp",
         "pf_s_sprint_exp_tip", (_FREE_LO, _FREE_HI, 0.02, 2)),
        ("sprint_max_err_deg", "float", "pf_s_sprint_err",
         "pf_s_sprint_err_tip", (_FREE_LO, _FREE_HI, 5.0, 0)),
    ]),
    ("pf_sg_stuck", "pf_sg_stuck_tip", [
        ("stuck_enable", "bool", "pf_s_stuck_on", "pf_s_stuck_on_tip", None),
        ("stuck_time_s", "float", "pf_s_stuck_time", "pf_s_stuck_time_tip",
         (_FREE_LO, _FREE_HI, 0.5, 1)),
        ("stuck_radius_px", "float", "pf_s_stuck_r", "pf_s_stuck_r_tip",
         (_FREE_LO, _FREE_HI, 1.0, 1)),
        ("backup_s", "float", "pf_s_backup", "pf_s_backup_tip",
         (_FREE_LO, _FREE_HI, 0.1, 1)),
        ("max_recoveries", "int", "pf_s_max_rec", "pf_s_max_rec_tip",
         (_FREE_LO, _FREE_HI, 1, 0)),
    ]),
    ("pf_sg_plan", "pf_sg_plan_tip", [
        ("clearance_px", "int", "pf_s_clearance", "pf_s_clearance_tip",
         (_FREE_LO, _FREE_HI, 1, 0)),
        ("use_road", "bool", "pf_s_use_road", "pf_s_use_road_tip", None),
        ("road_cost", "float", "pf_s_road_cost", "pf_s_road_cost_tip",
         (_FREE_LO, _FREE_HI, 0.05, 2)),
        ("off_cost", "float", "pf_s_off_cost", "pf_s_off_cost_tip",
         (_FREE_LO, _FREE_HI, 0.1, 1)),
        ("via_points", "bool", "pf_s_via", "pf_s_via_tip", None),
        ("replan_mode", "choice", "pf_s_replan", "pf_s_replan_tip",
         [("once", "pf_replan_once"), ("recovery", "pf_replan_recovery"),
          ("deviation", "pf_replan_deviation")]),
        ("deviate_replan_px", "float", "pf_s_dev", "pf_s_dev_tip",
         (_FREE_LO, _FREE_HI, 2.0, 0)),
    ]),
    ("pf_sg_locate", "pf_sg_locate_tip", [
        ("control_hz", "int", "pf_s_ctrl_hz", "pf_s_ctrl_hz_tip", (_FREE_LO, _FREE_HI, 1, 0)),
        ("locate_hz", "int", "pf_s_loc_hz", "pf_s_loc_hz_tip", (_FREE_LO, _FREE_HI, 1, 0)),
        ("locate_min_score", "float", "pf_s_loc_score", "pf_s_loc_score_tip",
         (_FREE_LO, _FREE_HI, 0.01, 2)),
        ("locate_lost_frames", "int", "pf_s_loc_lost", "pf_s_loc_lost_tip",
         (_FREE_LO, _FREE_HI, 1, 0)),
        # 半透明小地图是一条**单独的匹配通道** (带通 + 挖掉中心图标), 不是
        # 一个可以随便糊上去的滤波: 不透明时用它反而略差 (实测 0.924->0.911)。
        # auto = 跟着 .pfz 里记的录制期勾选走。
        ("mini_transparent", "choice", "pf_s_mini_trans", "pf_s_mini_trans_tip",
         [("auto", "pf_mini_trans_auto"), ("on", "pf_mini_trans_on"),
          ("off", "pf_mini_trans_off")]),
        # 冷启动放宽档: 分数没过门但连续几拍指向同一处时收下。
        ("locate_relax_frac", "float", "pf_s_relax", "pf_s_relax_tip",
         (_FREE_LO, _FREE_HI, 0.05, 2)),
        ("locate_relax_need", "int", "pf_s_relax_need", "pf_s_relax_need_tip",
         (_FREE_LO, _FREE_HI, 1, 0)),
        ("locate_relax_agree_px", "float", "pf_s_relax_px", "pf_s_relax_px_tip",
         (_FREE_LO, _FREE_HI, 1.0, 0)),
        # 丢失期间的盲走 (见引擎 _coast_step): 丢多久开始走 / 最多走多久。
        # 起点已经认准、路线也规划好时, 掉一两秒就停车代价太大, 而经验上
        # "再走 1~2 秒基本就又能抓到了"。
        ("icon_lost_stop_s", "float", "pf_s_icon_lost", "pf_s_icon_lost_tip",
         (_FREE_LO, _FREE_HI, 0.1, 1)),
        ("locate_lost_stop_s", "float", "pf_s_loc_lost_s",
         "pf_s_loc_lost_s_tip", (_FREE_LO, _FREE_HI, 0.1, 1)),
        ("locate_coast_s", "float", "pf_s_coast", "pf_s_coast_tip",
         (_FREE_LO, _FREE_HI, 0.1, 1)),
        ("map_rotates", "bool", "pf_s_map_rot", "pf_s_map_rot_tip", None),
        ("adopt_scale", "bool", "pf_s_adopt", "pf_s_adopt_tip", None),
    ]),
]


class PathfinderSettingsPanel(QWidget):
    """「⑤ 寻路设定」页。

    左边是参数 (按主题分组), 右边是**这张地图的目标点**与规划预览 —— 因为参数
    单独看没有意义: 用户真正要判断的是"按这套参数, 它会不会绕开墙、会不会走路"。
    预览用的就是引擎本体的规划器, 不是另写一份画图逻辑 (那样两边迟早不一致)。
    """

    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._params: Dict[str, Any] = {}
        self._widgets: Dict[str, Any] = {}
        self._pfz_path = ""
        self._frame_provider = None
        # 当前脚本(卡片)目录 —— 预设 ini 放在它的**同级目录**里 (见 _preset_dir)。
        self._card_dir = ""
        self._build_ui()

    # ------------------------------------------------------------------
    def showEvent(self, ev):
        """每次显示这一页都**重新同步一次"该显示哪些组"**。

        为什么放在这里 (而不是只在建界面/改下拉时同步): 界面是可见性的**唯一**
        真相, 而"这一页什么时候被显示"由调用方决定 (卡片窗口切页、预设 ini 载入、
        卡片参数回写都可能在面板不可见的时候发生)。少同步一次的后果就是用户看到
        "卡片明明是 2D, 2D 的项却没出来 / 选 2D 却多出 3D 那一组" —— 而这在
        源码版/编译版之间**没有任何代码差异**, 只取决于哪条路径先跑到。放在这里
        之后, 无论前面漏了哪一次, 只要这一页被看见, 它就是对的。
        """
        try:
            super().showEvent(ev)
        except Exception:
            pass
        try:
            self._sync_mode_ui()
        except Exception:
            pass

    def set_frame_provider(self, fn):
        self._frame_provider = fn

    def _build_ui(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)

        left = QVBoxLayout()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        form = QVBoxLayout(inner)
        form.setSpacing(8)
        # {分组键: (分组框, 它属于哪种移动方式)} —— 建完就同步一次可见性。
        # 用键而不是只存框: 自检要按组名断言"这一组现在该不该出现"
        # (见 tools/pf_settings_free_check.py 的 [6])。
        self._mode_boxes: Dict[str, Tuple[Any, str]] = {}
        # ⚠ 这里**曾经**有一张"只在某个取值下才有意义的行"的表 (标签 + 控件),
        # 用来在「定时点击间隔 > 0」时把「停住重发时间 / 停住判定的速度」两行藏起来
        # (或后来改成置灰)。**整套机制已删**: 那两行连同功能一起按用户要求删掉了,
        # 而且"界面长什么样取决于一个看不见的数值"这种规则本身就是现场那次
        # "编译版和源码版不一致"的根源 —— 再要类似的规则时请先想清楚这一点。
        for gkey, gtip, items in _SPEC:
            box = QGroupBox(L(gkey))
            box.setToolTip(L(gtip))
            grid = QGridLayout(box)
            grid.setHorizontalSpacing(10)
            grid.setVerticalSpacing(4)
            row = 0
            for (key, kind, lkey, tkey, opt) in items:
                w = self._make_editor(key, kind, opt)
                lbl = QLabel(L(lkey))
                lbl.setToolTip(L(tkey))
                w.setToolTip(L(tkey))
                grid.addWidget(lbl, row, 0)
                grid.addWidget(w, row, 1)
                row += 1
            grid.setColumnStretch(1, 1)
            form.addWidget(box)
            # 记下"这一组归谁": 移动方式一改就整组显/隐 (见 _sync_mode_ui)。
            self._mode_boxes[gkey] = (box, _GROUP_MODE.get(gkey, ""))
            if gkey == "pf_sg_2d_click":
                # 2D 的前提条件写在两组下面**看得见的地方** —— 用户的原话是
                # "导航盘是必须放置的"; 藏在提示里等于没说 (而现场那个病正是
                # "没摆盘 → 指针贴在角色脚边点 → 角色几乎不动")。
                # 它跟着这两组一起显/隐, 所以直接挂进 _mode_boxes。
                _note = QLabel(L("pf_s_2d_disc_hint"))
                _note.setObjectName("Hint")
                _note.setWordWrap(True)
                form.addWidget(_note)
                self._mode_boxes["pf_2d_disc_hint"] = (_note, "2d")
        # ══ 角色图标的第二来源: YOLO ═════════════════════════════════════════
        # 它不能塞进 _SPEC: 模型名/类名都是**运行时枚举**出来的 (用户训了几个
        # 模型就有几项), 而 _SPEC 的每一项在界面构建时就固定了。
        self._build_yolo_row(form)
        form.addStretch(1)
        scroll.setWidget(inner)
        left.addWidget(scroll, 1)

        brow = QHBoxLayout()
        self.btn_defaults = QPushButton(L("pf_s_restore"))
        self.btn_defaults.setToolTip(L("pf_s_restore_tip"))
        self.btn_defaults.clicked.connect(self._on_defaults)
        self.btn_save_preset = QPushButton(L("pf_s_preset_save"))
        self.btn_save_preset.setToolTip(L("pf_s_preset_save_tip"))
        self.btn_save_preset.clicked.connect(self._on_save_preset)
        self.btn_load_preset = QPushButton(L("pf_s_preset_load"))
        self.btn_load_preset.setToolTip(L("pf_s_preset_load_tip"))
        self.btn_load_preset.clicked.connect(self._on_load_preset)
        brow.addWidget(self.btn_defaults)
        brow.addWidget(self.btn_save_preset)
        brow.addWidget(self.btn_load_preset)
        brow.addStretch(1)
        left.addLayout(brow)
        # 不是 2D 时给一句话说明"2D 的项去哪了" —— 否则用户只会以为软件没有
        # 那几个设置 (分组被隐藏而没有任何提示, 是这类需求最常见的投诉)。
        self.lbl_2d_hint = QLabel(L("pf_s_2d_hint"))
        self.lbl_2d_hint.setObjectName("Hint")
        self.lbl_2d_hint.setWordWrap(True)
        left.addWidget(self.lbl_2d_hint)
        self.lbl_note = QLabel(L("pf_s_note"))
        self.lbl_note.setObjectName("Hint")
        self.lbl_note.setWordWrap(True)
        left.addWidget(self.lbl_note)
        root.addLayout(left, 3)

        right = QVBoxLayout()
        gb_goal = QGroupBox(L("pf_s_goal_group"))
        gl = QVBoxLayout(gb_goal)
        self.lbl_goal = QLabel(L("pf_s_goal_none"))
        self.lbl_goal.setObjectName("Hint")
        self.lbl_goal.setWordWrap(True)
        gl.addWidget(self.lbl_goal)
        self.combo_goal = QComboBox()
        self.combo_goal.currentIndexChanged.connect(self._on_goal_changed)
        gl.addWidget(self.combo_goal)
        grow = QHBoxLayout()
        self.btn_preview = QPushButton(L("pf_s_preview"))
        self.btn_preview.clicked.connect(self._on_preview)
        grow.addWidget(self.btn_preview)
        grow.addStretch(1)
        gl.addLayout(grow)
        right.addWidget(gb_goal)

        # 「定位精度自检」整块**已删除** (用户明确要求: "我感觉没有任何意义, 删掉")。
        # 它做的事是"在当前地图上随机取若干已知位置裁合成帧, 喂给同一份定位器量
        # 误差", 结论只覆盖"匹配器 + 地图"这一段 —— 现场真正要用的判据是
        # ③ 页的「获取角色当前位置」+ 回放日志里那几行 (位置来源/图标偏移/分数),
        # 多一个按钮反而多一处要维护、要对齐翻译的东西。核心实现 pf_selfcheck.py
        # 连同打包清单/语言表里的引用一起清掉了 (要复活得从 git 历史里取)。
        gb_map = QGroupBox(L("pf_s_preview_group"))
        ml = QVBoxLayout(gb_map)
        from PySide6.QtWidgets import QGraphicsScene, QGraphicsView
        self.view = QGraphicsView()
        self.view.setScene(QGraphicsScene(self))
        self.view.setMinimumSize(380, 320)
        ml.addWidget(self.view)
        self.lbl_preview = QLabel(L("pf_s_preview_hint"))
        self.lbl_preview.setObjectName("Hint")
        self.lbl_preview.setWordWrap(True)
        ml.addWidget(self.lbl_preview)
        right.addWidget(gb_map, 1)
        root.addLayout(right, 2)
        # 建完立刻按默认的「移动方式」定一次显隐 (默认 3D -> 2D 那两组不出现)。
        self._sync_mode_ui()

    def _make_editor(self, key, kind, opt):
        st = pb.DEFAULTS.get(key)
        if kind == "bool":
            w = QCheckBox()
            w.setChecked(bool(st))
            w.toggled.connect(self._on_any)
        elif kind == "choice":
            w = QComboBox()
            for val, lk in (opt or []):
                w.addItem(L(lk), val)
            try:
                idx = max(0, [v for v, _ in (opt or [])].index(st))
            except Exception:
                idx = 0
            w.setCurrentIndex(idx)
            w.currentIndexChanged.connect(self._on_any)
        elif kind == "int":
            w = QSpinBox()
            lo, hi, step, _d = opt
            w.setRange(int(lo), int(hi))
            w.setSingleStep(int(step))
            w.setValue(int(st if st is not None else lo))
            w.valueChanged.connect(self._on_any)
        else:
            w = QDoubleSpinBox()
            lo, hi, step, dec = opt
            w.setRange(float(lo), float(hi))
            w.setSingleStep(float(step))
            w.setDecimals(int(dec))
            w.setSuffix(_UNIT_SUFFIX.get(key, ""))
            w.setValue(float(st if st is not None else lo))
            w.valueChanged.connect(self._on_any)
        self._widgets[key] = (w, kind)
        return w

    # ------------------------------------------------------------------
    def _mode_now(self) -> str:
        """当前「移动方式」 = "2d" / "3d" (拿不到控件时按 3D —— 与引擎默认一致)。"""
        try:
            w = self._widgets.get("move_mode", (None, None))[0]
            v = str(w.currentData() or "3d")
        except Exception:
            v = "3d"
        return "2d" if v.strip().lower() == "2d" else "3d"

    def _sync_mode_ui(self):
        """按「移动方式」显示 / 隐藏整组参数 (见 _GROUP_MODE)。

        **必须每次都由当前值现算**, 不能只在用户点下拉那一下做: 同一份设定还会
        从卡片参数、预设 ini、「恢复默认」三条路写进控件 (_set_values), 那些路径
        不经过下拉框的信号。少同步一次的后果就是"卡片明明是 2D, 面板里 2D 的项
        却没出来" —— 而用户看到的就是"我的参数没了"。
        """
        now = self._mode_now()
        for box, mode in (getattr(self, "_mode_boxes", None) or {}).values():
            try:
                box.setVisible(not mode or mode == now)
            except Exception:
                pass
        try:
            self.lbl_2d_hint.setVisible(now != "2d")
        except Exception:
            pass

    def _on_any(self, *_a):
        # 选了鼠标转向却没有"按住哪个键"时, 自动兜一个右键 —— 大多数 3D 网游
        # 不按住鼠标键是不转视角的, 那时鼠标位移全被丢掉, 角色就一路斜着走。
        self._sync_mode_ui()
        try:
            w_mode, k_mode = self._widgets.get("turn_mode", (None, None))
            w_pan, k_pan = self._widgets.get("pan_mode", (None, None))
            # 只在**用户刚把转向方式切成鼠标**的那一下兜底 —— 用户明确把
            # 「转向按键」选成"无"时不再动它 (有些游戏本来就不需要按键)。
            _from_mode = (self.sender() is w_mode) if w_mode is not None else False
            if (_from_mode and k_mode == "choice" and k_pan == "choice"
                    and w_mode.currentData() == "mouse"
                    and w_pan.currentData() == "none"):
                for i in range(w_pan.count()):
                    if w_pan.itemData(i) == "rmb":
                        w_pan.blockSignals(True)
                        w_pan.setCurrentIndex(i)
                        w_pan.blockSignals(False)
                        break
        except Exception:
            pass
        self.changed.emit()

    # ------------------------------------------------------------------
    def apply_settings(self, cfg: Dict[str, Any]) -> None:
        """把一份设定写回界面控件 —— settings() 的反操作。

        **为什么必须公开它**: ① 页的「2D 导航盘」拖完之后写的是**卡片参数**,
        而回放开始前是**用面板的值覆盖卡片**的 (见 pathfinding_recording 里
        params["寻路设定"] = self.pf_panel.settings() 那一段)。于是"写了卡片、
        面板不知道"的后果是: 盘在界面上摆得好好的、数字也对, 回放时那几个数
        又被面板里的旧值盖回去 —— 现场就是"鼠标根本不按导航盘走"。
        """
        self._set_values(cfg)

    def settings(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        for key, (w, kind) in self._widgets.items():
            try:
                if kind == "bool":
                    out[key] = bool(w.isChecked())
                elif kind == "choice":
                    out[key] = w.currentData()
                elif kind == "int":
                    out[key] = int(w.value())
                else:
                    out[key] = float(w.value())
            except Exception:
                continue
        # YOLO 那三项不在 _widgets 里 (见 _build_yolo_row), 单独带上 —— 少了这段,
        # 用户在面板里选了模型, 回放时引擎读到的还是卡片里的旧值 (表现为"选了没用")。
        try:
            out[pyolo.KEY_MODEL] = self._yolo_model()
            out[pyolo.KEY_CLASS] = self._yolo_class()
            out[pyolo.KEY_CONF] = self._yolo_conf()
        except Exception:
            pass
        return out

    def _set_values(self, cfg: Dict[str, Any]):
        cfg = dict(cfg or {})
        for key, (w, kind) in self._widgets.items():
            if key not in cfg:
                continue
            try:
                w.blockSignals(True)
                if kind == "bool":
                    w.setChecked(bool(cfg[key]))
                elif kind == "choice":
                    for i in range(w.count()):
                        if w.itemData(i) == cfg[key]:
                            w.setCurrentIndex(i)
                            break
                elif kind == "int":
                    w.setValue(int(cfg[key]))
                else:
                    w.setValue(float(cfg[key]))
            except Exception:
                pass
            finally:
                try:
                    w.blockSignals(False)
                except Exception:
                    pass
        # 值写完之后**再同步一次分组可见性**: 上面这一批写控件是 blockSignals
        # 过的, 不会触发 _on_any —— 不同步的话, 从卡片/预设/默认值读进来的
        # 2D 设定会摆在一个隐藏的分组里 (看起来就是"参数没读到")。
        self._sync_mode_ui()
        # YOLO 那三项同样要能写回来 (预设 ini / 卡片参数 / 默认值都走这里)。
        try:
            if pyolo.KEY_MODEL in cfg:
                self.edit_yolo_model.blockSignals(True)
                self.edit_yolo_model.setText(str(cfg.get(pyolo.KEY_MODEL) or ""))
                self.edit_yolo_model.blockSignals(False)
            if pyolo.KEY_CONF in cfg:
                self.spin_yolo_conf.blockSignals(True)
                self.spin_yolo_conf.setValue(pyolo.conf_of(cfg))
                self.spin_yolo_conf.blockSignals(False)
            if pyolo.KEY_CLASS in cfg or pyolo.KEY_MODEL in cfg:
                self._reload_yolo_classes()
            self._refresh_yolo_note()
        except Exception:
            pass

    # ══════════════════════════════════════════════════════════════════════
    # 角色图标: YOLO 通道 (可选)
    # ══════════════════════════════════════════════════════════════════════
    # 模型名与类名都存成**字符串**, 而字符串有可能是"用户自己训的名字"——
    # 那种字面量一旦写进源码, 界面多语言自检就会把它当成漏译的界面文案。
    # 所以这里一律用中文数据键 + 空字符串默认值, 不出现任何中文界面字面量。
    def _build_yolo_row(self, form):
        box = QGroupBox(L("pf_sg_yolo"))
        box.setToolTip(L("pf_sg_yolo_tip"))
        grid = QGridLayout(box)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(4)

        row = QHBoxLayout()
        row.setSpacing(6)
        self.edit_yolo_model = QLineEdit()
        self.edit_yolo_model.setPlaceholderText(L("pf_s_yolo_none"))
        self.edit_yolo_model.setToolTip(L("pf_s_yolo_model_tip"))
        self.edit_yolo_model.editingFinished.connect(self._on_yolo_edited)
        self.btn_yolo_refresh = QPushButton(L("yl_use_refresh"))
        self.btn_yolo_refresh.clicked.connect(self._refresh_yolo_models)
        row.addWidget(self.edit_yolo_model, 1)
        row.addWidget(self.btn_yolo_refresh)
        grid.addWidget(QLabel(L("pf_s_yolo_model")), 0, 0)
        grid.addWidget(self._wrap_row(row), 0, 1)

        cls_row = QHBoxLayout()
        cls_row.setSpacing(6)
        self.combo_yolo_class = QComboBox()
        self.combo_yolo_class.setToolTip(L("pf_s_yolo_class_tip"))
        self.combo_yolo_class.currentIndexChanged.connect(self._on_yolo_edited)
        self.btn_yolo_class = QPushButton(L("pf_s_yolo_pick"))
        self.btn_yolo_class.clicked.connect(self._pick_yolo_class)
        cls_row.addWidget(self.combo_yolo_class, 1)
        cls_row.addWidget(self.btn_yolo_class)
        grid.addWidget(QLabel(L("pf_s_yolo_class")), 1, 0)
        grid.addWidget(self._wrap_row(cls_row), 1, 1)

        conf_row = QHBoxLayout()
        conf_row.setSpacing(6)
        self.spin_yolo_conf = QDoubleSpinBox()
        # 范围放开 (与 _SPEC 里那些数值项同一条纪律): 只有默认值来自 DEFAULTS。
        self.spin_yolo_conf.setRange(float(_FREE_LO), float(_FREE_HI))
        self.spin_yolo_conf.setDecimals(2)
        self.spin_yolo_conf.setSingleStep(0.05)
        self.spin_yolo_conf.setValue(float(pb.DEFAULTS.get("yolo_icon_conf", 0.35)))
        self.spin_yolo_conf.setToolTip(L("pf_s_yolo_conf_tip"))
        self.spin_yolo_conf.valueChanged.connect(self._on_yolo_edited)
        conf_row.addWidget(self.spin_yolo_conf, 1)
        grid.addWidget(QLabel(L("pf_s_yolo_conf")), 2, 0)
        grid.addWidget(self._wrap_row(conf_row), 2, 1)

        self.lbl_yolo = QLabel("")
        self.lbl_yolo.setObjectName("Hint")
        self.lbl_yolo.setWordWrap(True)
        grid.addWidget(self.lbl_yolo, 3, 0, 1, 2)
        grid.setColumnStretch(1, 1)
        form.addWidget(box)
        self._yolo_box = box
        try:
            self._refresh_yolo_models()
        except Exception:
            pass

    @staticmethod
    def _wrap_row(layout) -> QWidget:
        w = QWidget()
        w.setLayout(layout)
        layout.setContentsMargins(0, 0, 0, 0)
        return w

    def _yolo_model(self) -> str:
        try:
            return str(self.edit_yolo_model.text() or "").strip()
        except Exception:
            return ""

    def _yolo_class(self) -> str:
        try:
            return str(self.combo_yolo_class.currentData() or "").strip()
        except Exception:
            return ""

    def _yolo_conf(self) -> float:
        try:
            return float(self.spin_yolo_conf.value())
        except Exception:
            return float(pb.DEFAULTS.get("yolo_icon_conf", 0.35))

    def _refresh_yolo_models(self):
        """从「YOLO工场」已登记的模型里列一份候选给用户点 (输入框仍然可以手填)。"""
        try:
            from mainapp.zujian import yolo_dataset as yd
            try:
                yd.autoregister_trained_models()
            except Exception:
                pass
            models = yd.list_models(include_scanned=True)
        except Exception:
            models = []
        names = []
        for m in (models or []):
            try:
                nm = str(m.get("name") or "").strip()
            except Exception:
                nm = ""
            if nm and nm not in names:
                names.append(nm)
        if not names:
            self.lbl_yolo.setText(L("pf_s_yolo_none"))
            return
        self.lbl_yolo.setText(L("pf_s_yolo_ready") % (len(names),))
        cur = self._yolo_model()
        if not cur:
            try:
                self.edit_yolo_model.setText(names[0])
            except Exception:
                pass
        self._reload_yolo_classes()

    def _reload_yolo_classes(self):
        """换了模型 -> 类名下拉重建 (第一项永远是「全部类」)。"""
        want = self._yolo_class()
        try:
            classes = pyolo.model_classes(self._yolo_model())
        except Exception:
            classes = []
        combo = self.combo_yolo_class
        combo.blockSignals(True)
        try:
            combo.clear()
            combo.addItem(L("pf_s_yolo_any"), "")
            for c in classes:
                combo.addItem(str(c), str(c))
            if want:
                for i in range(combo.count()):
                    if str(combo.itemData(i) or "") == want:
                        combo.setCurrentIndex(i)
                        break
        finally:
            try:
                combo.blockSignals(False)
            except Exception:
                pass

    def _pick_yolo_class(self):
        """类多的时候下拉太长: 弹一个列表让用户直接选。"""
        try:
            classes = pyolo.model_classes(self._yolo_model())
        except Exception:
            classes = []
        if not classes:
            QMessageBox.information(self, L("pf_tip"), L("pf_s_yolo_no_class"))
            return
        items = [L("pf_s_yolo_any")] + [str(c) for c in classes]
        cur = self._yolo_class()
        idx = 0
        if cur:
            for i, c in enumerate(classes):
                if str(c) == cur:
                    idx = i + 1
                    break
        got, ok = QInputDialog.getItem(self, L("pf_s_yolo_class"),
                                       L("pf_s_yolo_class_tip"), items, idx,
                                       False)
        if not ok or not got:
            return
        want = "" if got == L("pf_s_yolo_any") else str(got)
        for i in range(self.combo_yolo_class.count()):
            if str(self.combo_yolo_class.itemData(i) or "") == want:
                self.combo_yolo_class.setCurrentIndex(i)
                break
        self._on_yolo_edited()

    def _on_yolo_edited(self, *_a):
        if getattr(self, "_loading", False):
            return
        self._reload_yolo_classes()
        self._refresh_yolo_note()
        self.changed.emit()

    def _refresh_yolo_note(self):
        """如实说这条通道现在是什么状态 —— 填了名字却没这个模型是最常见的一脚。"""
        lbl = getattr(self, "lbl_yolo", None)
        if lbl is None:
            return
        model = self._yolo_model()
        if not model:
            lbl.setText(L("pf_s_yolo_off"))
            return
        try:
            from mainapp.zujian import yolo_dataset as yd
            onnx = yd.resolve_model_reference(model)
        except Exception:
            onnx = None
        if not onnx:
            lbl.setText(L("pf_s_yolo_missing") % (model,))
            return
        n = 0
        try:
            n = len(pyolo.model_classes(model))
        except Exception:
            n = 0
        lbl.setText(L("pf_s_yolo_on") % (model, n, self._yolo_conf() * 100.0))

    def load_from_params(self, params: Dict[str, Any]):
        self._params = dict(params or {})
        cfg = self._params.get("寻路设定")
        if isinstance(cfg, dict):
            self._set_values(cfg)
        self.changed.emit()

    def write_to_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """面板值写回卡片参数字典 —— **合并**, 不许整份替换。

        面板只管它有的键; 卡片里还有 ① 页「2D 导航盘」写进去的 nav_outer_px /
        nav_inner_px / view_anchor_x/y。整份替换会把它们抹掉, 引擎于是退回"没有
        盘"的老路 (指针贴在角色脚边/内圈里点击)。与 pathfinding_recording 的
        _store_pf_settings 是同一条纪律。
        """
        out = dict(params or {})
        out["寻路设定"] = pb.merge_settings(out.get("寻路设定"), self.settings())
        return out

    def _on_defaults(self):
        self._set_values(dict(pb.DEFAULTS))
        self.changed.emit()

    # ---- 预设: 存/取一个 ini -------------------------------------------
    # 原来这里写死了两套「经典 / 稳妥」预设。删掉的理由: 两套值是当初在**一台
    # 机器一个游戏**上调出来的, 换个人换张图就是错的, 而名字听起来像"官方推荐",
    # 用户会先去点它 —— 不如让他把**自己调好的那一套**存下来反复用。
    def set_card_dir(self, path: str):
        """告诉本页当前脚本(卡片)目录 —— 预设 ini 放在它的**同级目录**。"""
        self._card_dir = str(path or "")

    def _preset_dir(self) -> str:
        """预设 ini 目录 = <文档>\AF自动化工作流\寻路预设 (用户指定)。

        老实现放在"脚本文件夹的同级目录": 脚本目录会被改名/移动/清理, 预设就跟着
        找不到了; 换一个工作流目录也读不到自己存过的预设。文档目录是用户自己的
        地方 —— 跨脚本、重装软件、换工作流目录都还在, 也方便自己备份。
        """
        d = preset_dir_default()
        try:
            os.makedirs(d, exist_ok=True)      # 第一次用就建好, 免得"目录不存在"
        except Exception:
            pass
        return d

    @staticmethod
    def _to_ini(v: Any) -> str:
        if isinstance(v, bool):
            return "1" if v else "0"
        return str(v)

    @staticmethod
    def _from_ini(kind: str, raw: Any) -> Any:
        """ini 里一切都是字符串, 按控件类型翻译回来。

        布尔不能直接 bool("0") —— 那永远是 True, 于是"存了关、读回来是开"。
        """
        s = str(raw).strip()
        if kind == "bool":
            return s.lower() in ("1", "true", "yes", "on")
        if kind == "int":
            return int(float(s))
        if kind == "float":
            return float(s)
        return s

    def _read_preset(self, path: str) -> Dict[str, Any]:
        cp = configparser.ConfigParser()
        cp.optionxform = str          # 参数名原样保留 (大小写敏感)
        cp.read(path, encoding="utf-8")
        cfg: Dict[str, Any] = {}
        for sec in cp.sections():
            for k, v in cp.items(sec):
                got = self._widgets.get(k)
                if got is None:
                    continue          # 旧预设里多出来的键: 忽略, 不报错
                try:
                    cfg[k] = self._from_ini(got[1], v)
                except Exception:
                    continue
        return cfg

    def _preset_files(self) -> List[str]:
        d = self._preset_dir()
        try:
            return sorted(f for f in os.listdir(d) if f.lower().endswith(".ini"))
        except Exception:
            return []

    def _on_save_preset(self):
        d = self._preset_dir()
        if not d or not os.path.isdir(d):
            QMessageBox.information(self, L("pf_s_preset_save"),
                                    L("pf_s_preset_nodir"))
            return
        name, ok = QInputDialog.getText(self, L("pf_s_preset_save"),
                                        L("pf_s_preset_name"),
                                        text=L("pf_s_preset_default"))
        if not ok:
            return
        name = str(name or "").strip() or L("pf_s_preset_default")
        for ch in '\\/:*?"<>|':          # 文件名里不许有的字符
            name = name.replace(ch, "_")
        path = os.path.join(d, name + ".ini")
        cp = configparser.ConfigParser()
        cp.optionxform = str
        cp["寻路设定"] = {k: self._to_ini(v) for k, v in self.settings().items()}
        try:
            with open(path, "w", encoding="utf-8") as f:
                cp.write(f)
        except Exception as exc:
            QMessageBox.warning(self, L("pf_s_preset_save"),
                                L("pf_s_preset_fail") % (exc,))
            return
        self.lbl_note.setText(L("pf_s_preset_saved") % path)

    def _on_load_preset(self):
        d = self._preset_dir()
        if not d or not os.path.isdir(d):
            QMessageBox.information(self, L("pf_s_preset_load"),
                                    L("pf_s_preset_nodir"))
            return
        files = self._preset_files()
        if not files:
            QMessageBox.information(self, L("pf_s_preset_load"),
                                    L("pf_s_preset_empty") % d)
            return
        name, ok = QInputDialog.getItem(self, L("pf_s_preset_load"),
                                        L("pf_s_preset_pick"), files, 0, False)
        if not ok or not name:
            return
        cfg = self._read_preset(os.path.join(d, str(name)))
        if not cfg:
            QMessageBox.warning(self, L("pf_s_preset_load"),
                                L("pf_s_preset_bad") % str(name))
            return
        self._set_values(cfg)
        self.changed.emit()
        self.lbl_note.setText(L("pf_s_preset_loaded") % (str(name), len(cfg)))

    # ------------------------------------------------------------------
    def set_pfz(self, pfz_path: str, marks: Optional[List[dict]] = None):
        """载入目标点列表 (来自 .pfz 的 marks; 没有就自己去读)。"""
        self._pfz_path = str(pfz_path or "")
        if marks is None:
            marks = []
            if self._pfz_path and os.path.isfile(self._pfz_path):
                rd = core.RecData.load(self._pfz_path)
                if rd is not None:
                    marks = [m for m in (rd.marks or []) if isinstance(m, dict)]
        self._marks = [m for m in marks if isinstance(m, dict)]
        self.combo_goal.blockSignals(True)
        self.combo_goal.clear()
        if self._marks:
            for i, m in enumerate(self._marks):
                txt = L("pf_s_goal_item") % (i + 1, float(m.get("x", 0.0)),
                                             float(m.get("y", 0.0)),
                                             L("pf_s_goal_last")
                                             if i == len(self._marks) - 1 else "")
                self.combo_goal.addItem(txt, i)
            self.combo_goal.setCurrentIndex(len(self._marks) - 1)
            self.lbl_goal.setText(L("pf_s_goal_ready") % len(self._marks))
        else:
            self.lbl_goal.setText(L("pf_s_goal_none"))
        self.combo_goal.blockSignals(False)

    def _on_goal_changed(self, _idx: int):
        self.changed.emit()

    def goal_index(self) -> int:
        try:
            d = self.combo_goal.currentData()
            return int(d) if d is not None else -1
        except Exception:
            return -1

    def _on_preview(self):
        """用引擎本体的规划器算一条路线并画出来。

        预览走的是**和回放完全同一个** MapFrame / RoutePlanner —— 另写一份画图
        逻辑的话, 迟早会出现"预览能走、跑起来撞墙"。
        """
        if not self._pfz_path or not os.path.isfile(self._pfz_path):
            self.lbl_preview.setText(L("pf_s_preview_nopfz"))
            return
        rd = core.RecData.load(self._pfz_path)
        if rd is None:
            self.lbl_preview.setText(L("pf_s_preview_nopfz"))
            return
        st = pb.settings_from_params({"寻路设定": self.settings()})
        mf = pb.MapFrame(rd)
        if not mf.ok:
            self.lbl_preview.setText(L("pf_s_preview_nomap"))
            return
        planner = pb.RoutePlanner(mf, st)
        marks = [m for m in (rd.marks or []) if isinstance(m, dict)]
        pts = [(float(m.get("x", 0.0)), float(m.get("y", 0.0))) for m in marks]
        if not pts:
            self.lbl_preview.setText(L("pf_s_goal_none"))
            return
        gi = self.goal_index()
        if not (0 <= gi < len(pts)):
            gi = len(pts) - 1
        stops = pts[:gi + 1] if st.get("via_points") else [pts[gi]]
        # 起点: 有实时帧就定位, 否则退回第一个目标点 (纯预览也要能用)。
        # **必须用角色图标的位置, 不是帧中心**: 捕捉框是用户手画的, 游戏的小地图
        # 也常把角色摆在偏一侧 (走到地图边缘时地图不再滚动, 图标就更靠边)。拿帧心
        # 当起点, 预览画出来的整条路线都会平移一个固定矢量, 而地图上看不出来。
        start = None
        src = "center"
        off = (0.0, 0.0)
        # **一帧找不到图标就退回框心, 是这一页最容易骗人的地方**: 框心与角色之间
        # 差着"图标偏移"(几十像素很常见), 预览画出来的路线和角色完全对不上, 用户
        # 照着它跑就是乱走。所以这里连着试几帧, 而且**同一个 IconChannel 一直用**:
        # 第一帧建立读数, 后面几帧就走"带先验的局部跟踪", 又准又不容易丢。
        _tries = max(1, int(pb._i(st, "preview_icon_tries", 4)))
        _scale_warn = ""
        try:
            if callable(self._frame_provider):
                frames = []
                icon_png = None
                _dir360 = ""
                _quads = []
                for _k in range(_tries):
                    info = self._frame_provider()
                    fr = (info or {}).get("frame") if isinstance(info, dict) else info
                    if isinstance(info, dict) and info.get("icon_png"):
                        icon_png = info.get("icon_png")
                    if isinstance(info, dict) and info.get("icon_quads"):
                        # 四个朝向各抠一张时, 这一步也要按**实测形状**找图标,
                        # 否则面板给出的坐标与回放用的不是同一套模板。
                        _quads = list(info.get("icon_quads") or [])
                    if isinstance(info, dict) and info.get("icon360_dir"):
                        _dir360 = str(info.get("icon360_dir"))
                    if fr is not None:
                        frames.append(fr)
                    time.sleep(0.06)              # 换一帧再试 (画面在动)
                # 360° 图标库: 有它, 下面那段多帧定位就会逐张比 360 个朝向
                if _dir360:
                    st["icon360_dir"] = _dir360
                # **多帧一起判**: 地图位置取匹配分最高的那一帧, 图标偏移取几帧的
                # 中位数 —— 单帧的误配/误认会被挡掉 (见 locate_player_multi)。
                res = pb.locate_player_multi(mf, frames, st, icon_png,
                                             quads=_quads) or {}
                if res.get("map"):
                    start = tuple(res["map"])
                    src = str(res.get("src") or "")
                    off = tuple(res.get("off") or (0.0, 0.0))
                    # 匹配量出来的比例与 ③ 页存下来的标定不一致 -> 必须说出来:
                    # 位置按匹配走是准的, 但收尾半径这类"实时像素"设定仍按标定
                    # 换算, 差得多时该去重新对齐。
                    try:
                        _ms = float(res.get("scale") or 0.0)
                        _cs = float(mf.scale or 0.0)
                        if _ms > 0.03 and _cs > 0.03 \
                                and abs(math.log(_ms / _cs)) > 0.08:
                            _scale_warn = L("pf_s_preview_scale_warn") % (_ms, _cs)
                    except Exception:
                        pass
        except Exception:
            start = None
        if start is None:
            # **找不到角色图标就不画路线**: 以前这里退回"第一个目标点/捕捉框
            # 中心"接着规划, 于是画出一条看着挺正常的路线 —— 但它跟角色实际站
            # 的地方没关系, 用户照着它跑就是乱走。宁可什么都不画, 说清为什么。
            self.lbl_preview.setText(L("pf_s_preview_noicon"))
            return
        elif src == "icon":
            note = (L("pf_s_preview_fixed_icon")
                    % (start[0], start[1], off[0], off[1]))
        else:
            note = (L("pf_s_preview_fixed")
                    % (start[0], start[1])) + L("pf_s_preview_nofix_icon")
        note += _scale_warn
        route = planner.plan_via(start, stops)
        self._draw_preview(rd, mf, route, start, [pts[gi]])
        if route:
            self.lbl_preview.setText(
                (L("pf_s_preview_ok") % (len(route),
                                         pb.polyline_length(route)))
                + " " + note
                + (L("pf_s_preview_onroad") % (100.0 * _on_road(mf, route))
                   if mf.road is not None else ""))
        else:
            # 失败时**说清是谁被堵住了** (与回放引擎同一套判定): 只写"检查障碍区
            # 是否把路堵死", 用户不知道该擦哪儿 —— 他画的障碍可能把自己脚下围住,
            # 也可能只围住了目标点。
            _hint = ""
            try:
                _why = pb.diagnose_route_fail(mf, start, stops[-1])
                _sr = pb.reachable_ratio(mf, start)
                _gr = pb.reachable_ratio(mf, stops[-1])
                if _why == "start":
                    _hint = L('pf_prev_block_start')
                elif _why == "goal":
                    _hint = L('pf_prev_block_goal')
                elif _why == "disconnected" and _sr >= 0.0 and _gr >= 0.0:
                    _hint = L('pf_prev_disconnected') % (_sr * 100.0, _gr * 100.0)
            except Exception:
                _hint = ""
            self.lbl_preview.setText(L("pf_s_preview_fail") + " " + note + _hint)

    def _draw_preview(self, rd, mf, route, start, goals):
        from PySide6.QtWidgets import (QGraphicsEllipseItem, QGraphicsPathItem,
                                       QGraphicsScene)
        sc = self.view.scene()
        if sc is None:
            sc = QGraphicsScene(self)
            self.view.setScene(sc)
        sc.clear()
        try:
            bgr = mf.map_bgr
            img = core.bgr_to_qimage(bgr) if bgr is not None else None
            if img is not None and not img.isNull():
                pix = sc.addPixmap(QPixmap.fromImage(img))
                pix.setPos(0.0, 0.0)
                pix.setZValue(0)
        except Exception:
            pass
        if route:
            path = QPainterPath()
            path.moveTo(route[0][0], route[0][1])
            for p in route[1:]:
                path.lineTo(p[0], p[1])
            it = QGraphicsPathItem()
            pen = QPen(QColor(255, 135, 40), 3)
            pen.setCosmetic(True)
            it.setPen(pen)
            it.setPath(path)
            it.setZValue(2)
            sc.addItem(it)
        for (pt, col) in ((start, QColor(60, 210, 90)),):
            if pt is None:
                continue
            dot = QGraphicsEllipseItem(float(pt[0]) - 6, float(pt[1]) - 6, 12, 12)
            p = QPen(QColor(255, 255, 255), 2)
            p.setCosmetic(True)
            dot.setPen(p)
            dot.setBrush(col)
            dot.setZValue(3)
            sc.addItem(dot)
        for pt in (goals or []):
            dot = QGraphicsEllipseItem(float(pt[0]) - 7, float(pt[1]) - 7, 14, 14)
            p = QPen(QColor(255, 255, 255), 2)
            p.setCosmetic(True)
            dot.setPen(p)
            dot.setBrush(QColor(230, 60, 60))
            dot.setZValue(3)
            sc.addItem(dot)
        rect = QRectF(0, 0, mf.map_w, mf.map_h)
        self.view.fitInView(rect.adjusted(-8, -8, 8, 8), Qt.KeepAspectRatio)


def _on_road(mf, route) -> float:
    try:
        if mf.road is None or not route:
            return 0.0
        n = sum(1 for (x, y) in route
                if mf.road[int(round(y)), int(round(x))] > 127)
        return n / float(len(route))
    except Exception:
        return 0.0

def preset_dir_default() -> str:
    """寻路预设 ini 的目录: <文档>\AF自动化工作流\寻路预设。

    预设是"这台机器 + 这个游戏"的参数, 不是某一个脚本的附件 —— 它要跨脚本复用、
    重装软件还在、用户自己找得到也备份得到。文档目录可能被重定向到 OneDrive 或
    别的盘, 所以走系统 API 取**真实**位置 (SHGetFolderPathW / CSIDL_PERSONAL),
    取不到才退回 ~\Documents。老版本把它放在"脚本文件夹的同级目录"里。
    """
    base = ""
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(260)
        if int(ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf)) == 0:
            base = str(buf.value or "")
    except Exception:
        base = ""
    if not base:
        base = os.path.join(os.path.expanduser("~"), "Documents")
    return os.path.join(base, "AF自动化工作流", "寻路预设")


# ══════════════════════════════════════════════════════════════════════════
# 5) 阻塞式回放 —— 脚本执行引擎那一侧走的入口
# ══════════════════════════════════════════════════════════════════════════
# 界面侧那条路由 PlaybackController + QTimer 驱动 (抓帧必须留在界面线程);
# **脚本执行引擎是在工作线程里同步跑一张卡片的** —— 它没有 Qt 事件循环,
# 所以这里把同一套东西收成一个阻塞循环: 抓帧 -> tick -> 睡到下一拍。
# 引擎本体、注入通道 (NativeInputSink)、参数来源与界面侧**完全同源**,
# 不存在'编辑器里能走、脚本里走不通'的第二套回放。

def keymap_of(settings: Dict[str, Any]) -> Dict[str, str]:
    """引擎设定 -> 输入注入的五个动作 (与 ④ 页那栏键位是同一份值)。"""
    st = settings or {}
    return {"fwd": str(st.get("key_fwd") or "W"),
            "back": str(st.get("key_back") or "S"),
            "left": str(st.get("key_left") or "A"),
            "right": str(st.get("key_right") or "D"),
            "sprint": str(st.get("key_sprint") or "SHIFT")}


def client_view_rect(hwnd: int) -> Tuple[int, int, int, int]:
    """目标窗口客户区的 (屏幕原点 x, 屏幕原点 y, 宽, 高); 取不到返回全 0。

    2D 引导要它做两件事, 两件都不是"锦上添花":

      * **原点** —— 引擎表达的是**游戏客户区坐标** (与小地图捕捉器存的那个
        offset 同一套), 而注入层要的是屏幕绝对坐标。差一个原点是整体平移,
        现场表现是"点的地方整体偏了一块", 而地图上完全看不出来;
      * **尺寸** —— 落点钳制要知道"能点到哪" (上/左/右的 HUD、血条、下沿的
        技能栏都不能点)。没有尺寸就不钳制: 仍然能走, 只是落点可能压到血条上。
    """
    try:
        from mainapp.quseqi.fangdaqi import _get_client_rect_screen
        cr = _get_client_rect_screen(int(hwnd or 0))
        if cr is None or cr.isEmpty():
            return (0, 0, 0, 0)
        return (int(cr.x()), int(cr.y()), int(cr.width()), int(cr.height()))
    except Exception:
        return (0, 0, 0, 0)


def _view_rect_of(spec: Dict[str, Any]) -> Tuple[int, int, int, int]:
    """sink_spec 里的客户区矩形; 没带就现取一次 (按 hwnd)。"""
    try:
        vr = spec.get("view_rect")
        if isinstance(vr, (list, tuple)) and len(vr) == 4 and int(vr[2]) > 0:
            return (int(vr[0]), int(vr[1]), int(vr[2]), int(vr[3]))
    except Exception:
        pass
    return client_view_rect(int(spec.get("hwnd", 0) or 0))


def _apply_view_size(settings: Dict[str, Any], vrect) -> None:
    """把客户区尺寸写进引擎设定 (2D 的落点钳制要它)。

    **只在拿得到的时候写**: 拿不到就保留原来的值 (可能是用户手填的), 不拿 0
    去覆盖 —— 0 在引擎里的含义是"未知, 不做钳制", 而用户手填的那个数是他量
    出来的, 覆盖掉等于把他量的东西悄悄扔了。
    """
    try:
        w, h = int(vrect[2]), int(vrect[3])
    except Exception:
        return
    if w > 0 and h > 0:
        settings["view_w"] = w
        settings["view_h"] = h


def grab_start_frames(grab_fn, n: int, gap_s: float = 0.06) -> List[Any]:
    """连抓 n 帧给起步定位投票 (与界面侧的 PlaybackController 同一个理由)。

    一帧定生死太脆: A* 的起点被一次误配带走时, 整条路线会换成另一条, 而地图
    上完全看不出来 —— 多抓几帧由引擎挑匹配分最高的那一帧, 单帧的偶然性就挡掉了。
    """
    frames: List[Any] = []
    try:
        n = max(1, min(8, int(n or 1)))
    except Exception:
        n = 1
    for i in range(n):
        if i and gap_s > 0:
            try:
                time.sleep(float(gap_s))
            except Exception:
                pass
        try:
            fr = grab_fn() if callable(grab_fn) else None
        except Exception:
            fr = None
        if fr is not None:
            frames.append(fr)
    return frames


def run_playback_blocking(rec, settings: Optional[Dict[str, Any]] = None,
                          sink_spec: Optional[Dict[str, Any]] = None,
                          grab_fn=None, *, log=None, token=None,
                          max_seconds: float = 0.0, initial_map_xy=None,
                          frames=None, on_tick=None) -> Dict[str, Any]:
    """在当前线程里跑完一次回放 (阻塞, 可被取消令牌打断)。

    返回 dict::

        {'ok': bool, 'state': str, 'message': str, 'telemetry': dict,
         'elapsed': float, 'frames': int, 'messages': [str, ...]}

    * ok 为 False 只表示'没跑起来' (准备阶段就失败), 中途停下来 (到达 /
      失败 / 取消 / 到时限) 都算跑过一场, 具体原因在 message 里;
    * **任何一条退出路径都会把按过的键全部抬起** (见 finally) —— 漏一个键,
      游戏里就是'角色一直往前跑', 而进程可能已经回到脚本的下一步了。
    """
    st = pb.make_settings(settings)
    spec = dict(sink_spec or {})
    vrect = _view_rect_of(spec)
    _apply_view_size(st, vrect)
    say = log if callable(log) else (lambda _m: None)
    msgs: List[str] = []

    def _say(text: str) -> None:
        m = str(text or "")
        if not m:
            return
        msgs.append(m)
        if len(msgs) > 400:
            del msgs[:200]
        try:
            say(m)
        except Exception:
            pass

    sink = NativeInputSink(keymap=spec.get("keymap") or keymap_of(st),
                           input_mode=str(spec.get("input_mode") or "前台模式"),
                           inject_mode=str(spec.get("inject_mode") or "普通键鼠"),
                           hwnd=int(spec.get("hwnd", 0) or 0),
                           pan_mode=str(spec.get("pan_mode") or "none"),
                           log=_say, view_origin=(vrect[0], vrect[1]))
    engine = pb.PlaybackEngine(rec, st, sink=sink, log=_say)

    out: Dict[str, Any] = {"ok": False, "state": pb.STATE_IDLE, "message": "",
                           "telemetry": {}, "elapsed": 0.0, "frames": 0,
                           "messages": msgs}
    # 这里原来还有一个 _drain(): 定时把 engine.messages 里**新增的**几句补进日志。
    # 那是引擎日志回调还没被调用时的替代品; 现在引擎每打一句就直接进 _say,
    # 再 drain 一次就是**同一句话出现两遍** —— 排查时最怕这种。
    t0 = time.monotonic()
    nframes = 0
    try:
        if frames is None and callable(grab_fn):
            frames = grab_start_frames(
                grab_fn, pb._i(st, "start_frames", 2))
        frames = [fr for fr in (frames or []) if fr is not None]
        prep = engine.prepare(frames[0] if frames else None,
                              initial_map_xy=initial_map_xy, frames=frames)
        if not prep.get("ok"):
            out["state"] = str(getattr(engine, "state", "") or "")
            out["message"] = str(prep.get("message") or L('pf_play_prepare_fail'))
            return out

        hz = float(st.get("control_hz", 20) or 20)
        period = 1.0 / max(1.0, min(120.0, hz))
        next_t = time.monotonic()
        while True:
            if token is not None:
                # 取消 -> finally 收尾 (抬键 + 停引擎) 之后异常照常往上抛,
                # 由脚本引擎把这次执行标成 'Cancelled'。
                token.throw_if_cancelled()
            frame = None
            if callable(grab_fn):
                try:
                    frame = grab_fn()
                except Exception:
                    frame = None
                nframes += 1
            tel = engine.tick(frame, now=time.monotonic()) or {}
            out["telemetry"] = tel
            out["state"] = str(tel.get("state") or "")
            if callable(on_tick):
                try:
                    on_tick(tel)
                except Exception:
                    pass
            if out["state"] in (pb.STATE_STOPPED, pb.STATE_FAILED):
                out["message"] = str(tel.get("message") or _done_text(tel))
                break
            if max_seconds and (time.monotonic() - t0) >= float(max_seconds):
                out["message"] = L('pf_play_timeout')
                break
            next_t += period
            delay = next_t - time.monotonic()
            if delay > 0:
                time.sleep(min(delay, period))
            else:
                next_t = time.monotonic()
        out["ok"] = True
    except BaseException:
        out["message"] = out["message"] or L('pf_play_stopped_plain')
        raise
    finally:
        out["elapsed"] = max(0.0, time.monotonic() - t0)
        out["frames"] = nframes
        try:
            engine.stop()
        except Exception:
            pass
        try:
            sink.release_all()
        except Exception:
            pass
    return out

