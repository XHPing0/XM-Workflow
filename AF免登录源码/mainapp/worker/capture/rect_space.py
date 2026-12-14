# -*- coding: utf-8 -*-
"""「识别范围 / 图片范围」的坐标系归一 (客户区相对坐标 <-> 屏幕绝对坐标)。

为什么单独一个模块
==================
这两个输入框里存的都只是一句 "x,y,w,h", 但**同一串数字在不同设置下含义不同**:

  * 卡片没绑定窗口        -> 当**屏幕绝对坐标**用 (直接 BitBlt 屏幕);
  * 绑定窗口 + 前台模式   -> 当**客户区相对坐标**用 (代码会再加 client_left/top);
  * 绑定窗口 + 后台模式   -> 也是客户区相对坐标 (直接喂 capture_client_region)。

而框选器 (fangdaqi 的截图选择器) 只有在**当时能拿到绑定窗口**时才会把屏幕坐标减成
客户区坐标; 拿不到就原样存屏幕坐标。于是"先框选、后绑定窗口"的卡片里躺着一串屏幕
坐标, 运行时却被再加一次客户区原点 —— 抓图整体偏了一个窗口原点, 用户看到的就是
"模板明明在那儿却永远报未找到匹配图片", 而且没有任何提示。

本模块只做一件事: 把 (x, y, w, h) 归一成**屏幕坐标矩形**; 归一不了的时候明确说清
原因 (并给出可读的中文提示), **绝不静默抓一块窗口外的画面**。

判定顺序 (space 为空 = 旧数据, 没记坐标系):
  1. space == 客户区 : 必须在客户区内, 否则报错; 命中则加 (client_left, client_top)。
  2. space == 屏幕   : 必须落在客户区所在的屏幕区域里, 否则报错; 命中则原样用。
  3. space 为空      : 先按客户区解释 (与旧行为一致); 解释不通再看原值是不是正好落在
                       客户区里 —— 是则说明这串数字是**屏幕坐标**, 按屏幕坐标用并给出
                       警告 (旧 .af 的"少减/多减一次偏移"就是这一条)。两边都不成立 -> 报错。
"""
from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

SPACE_CLIENT = '客户区'
SPACE_SCREEN = '屏幕'

# 参数里记录坐标系的键 (框选/整窗/手输时写入; 旧文件没有)
PARAM_REC_SPACE = '识别范围坐标系'
PARAM_IMG_SPACE = '图片范围坐标系'


def norm_space(text: Any) -> str:
    """把记录下来的坐标系文本归一到 SPACE_CLIENT / SPACE_SCREEN / ''。"""
    s = str(text or '').strip()
    if not s:
        return ''
    if s in (SPACE_CLIENT, 'client', '客户区坐标', '窗口客户区'):
        return SPACE_CLIENT
    if s in (SPACE_SCREEN, 'screen', '屏幕坐标', '桌面坐标'):
        return SPACE_SCREEN
    return ''


def _inside(x: int, y: int, w: int, h: int, x0: int, y0: int, cw: int, ch: int) -> bool:
    try:
        return (int(x) >= int(x0) and int(y) >= int(y0)
                and int(x) + int(w) <= int(x0) + int(cw)
                and int(y) + int(h) <= int(y0) + int(ch))
    except Exception:
        return False


def normalize_to_screen(x: int, y: int, w: int, h: int, *,
                        client_xywh: Optional[Tuple[int, int, int, int]] = None,
                        space: Any = '') -> Dict[str, Any]:
    """把识别范围/图片范围归一成屏幕坐标矩形。

    client_xywh: 绑定窗口客户区在屏幕上的 (left, top, width, height); 没绑定就传 None。
    space:       写入这串坐标时用的坐标系 (PARAM_*_SPACE 的值); 旧数据传 ''。

    返回 dict:
      ok             归一成功?
      rect           (screen_x, screen_y, w, h) —— ok 时有效
      space          实际采用的坐标系
      client_relative 是否按客户区相对坐标解释的 (调用方回传给上层时用得上)
      legacy_screen  True = 旧数据, 靠"原值落在客户区里"推断出是屏幕坐标
      warning        可读警告 (没警告就是 '')
      reason         失败原因码 ('out_of_client' / 'out_of_window_screen' / 'no_client_rect')
      message        可读中文提示 (ok 为 False 时给用户看)
    """
    try:
        xi, yi, wi, hi = int(x), int(y), int(w), int(h)
    except Exception:
        return {'ok': False, 'rect': None, 'space': '', 'client_relative': False,
                'legacy_screen': False, 'warning': '', 'reason': 'bad_rect',
                'message': '识别范围格式不对 (应为 x,y,w,h)'}
    sp = norm_space(space)
    if client_xywh is None:
        return {'ok': True, 'rect': (xi, yi, wi, hi), 'space': SPACE_SCREEN,
                'client_relative': False, 'legacy_screen': False, 'warning': '',
                'reason': '', 'message': ''}
    try:
        cx, cy, cw, ch = (int(client_xywh[0]), int(client_xywh[1]),
                          int(client_xywh[2]), int(client_xywh[3]))
    except Exception:
        return {'ok': True, 'rect': (xi, yi, wi, hi), 'space': SPACE_SCREEN,
                'client_relative': False, 'legacy_screen': False, 'warning': '',
                'reason': '', 'message': ''}
    if cw <= 0 or ch <= 0:
        return {'ok': True, 'rect': (xi, yi, wi, hi), 'space': SPACE_SCREEN,
                'client_relative': False, 'legacy_screen': False, 'warning': '',
                'reason': '', 'message': ''}

    in_client = _inside(xi, yi, wi, hi, 0, 0, cw, ch)
    in_client_on_screen = _inside(xi, yi, wi, hi, cx, cy, cw, ch)

    if sp == SPACE_CLIENT:
        if in_client:
            return {'ok': True, 'rect': (cx + xi, cy + yi, wi, hi), 'space': SPACE_CLIENT,
                    'client_relative': True, 'legacy_screen': False, 'warning': '',
                    'reason': '', 'message': ''}
        return {'ok': False, 'rect': None, 'space': SPACE_CLIENT, 'client_relative': True,
                'legacy_screen': False, 'warning': '', 'reason': 'out_of_client',
                'message': ('识别范围 %d,%d,%d,%d 超出绑定窗口客户区 (%dx%d)：范围右下角到 (%d,%d)，'
                            '客户区只有 %dx%d。请重新框选，或取消「绑定目标窗口」后按屏幕坐标填写。'
                            % (xi, yi, wi, hi, cw, ch, xi + wi, yi + hi, cw, ch))}

    if sp == SPACE_SCREEN:
        if in_client_on_screen:
            return {'ok': True, 'rect': (xi, yi, wi, hi), 'space': SPACE_SCREEN,
                    'client_relative': False, 'legacy_screen': False, 'warning': '',
                    'reason': '', 'message': ''}
        return {'ok': False, 'rect': None, 'space': SPACE_SCREEN, 'client_relative': False,
                'legacy_screen': False, 'warning': '', 'reason': 'out_of_window_screen',
                'message': ('识别范围按屏幕坐标 %d,%d,%d,%d 落在绑定窗口客户区 '
                            '(%d,%d)-(%d,%d) 之外，抓到的会是窗口外的画面。'
                            % (xi, yi, wi, hi, cx, cy, cx + cw, cy + ch))}

    # 旧数据: 没记坐标系 —— 先按客户区解释 (与旧行为一致), 解释不通再看原值是不是
    # 正好整块落在客户区里 (那就说明它是屏幕坐标)。
    if in_client:
        note = ''
        if in_client_on_screen and (cx or cy):
            note = ('注意：识别范围 %d,%d,%d,%d 也可以整块落在绑定窗口客户区里 —— '
                    '本次按**客户区相对坐标**解释为屏幕 (%d,%d)。若这串坐标是绑定窗口之前'
                    '框选的屏幕坐标，请重新框选一次（新版会记住坐标系）。'
                    % (xi, yi, wi, hi, cx + xi, cy + yi))
        return {'ok': True, 'rect': (cx + xi, cy + yi, wi, hi), 'space': SPACE_CLIENT,
                'client_relative': True, 'legacy_screen': False, 'warning': note,
                'reason': '', 'message': ''}
    if in_client_on_screen:
        return {'ok': True, 'rect': (xi, yi, wi, hi), 'space': SPACE_SCREEN,
                'client_relative': False, 'legacy_screen': True,
                'warning': ('识别范围 %d,%d,%d,%d 按客户区相对坐标解释会超出客户区 (%dx%d)，'
                            '但按屏幕坐标正好落在客户区里 —— 已按**屏幕坐标**使用。'
                            % (xi, yi, wi, hi, cw, ch)),
                'reason': '', 'message': ''}
    return {'ok': False, 'rect': None, 'space': '', 'client_relative': False,
            'legacy_screen': False, 'warning': '', 'reason': 'out_of_client',
            'message': ('识别范围 %d,%d,%d,%d 既不在绑定窗口客户区 (%dx%d) 之内，'
                        '也不落在客户区所在的屏幕区域 (%d,%d)-(%d,%d) 里，无法确定坐标系。'
                        '请重新框选识别范围。'
                        % (xi, yi, wi, hi, cw, ch, cx, cy, cx + cw, cy + ch))}


__all__ = ['SPACE_CLIENT', 'SPACE_SCREEN', 'PARAM_REC_SPACE', 'PARAM_IMG_SPACE',
           'norm_space', 'normalize_to_screen']
