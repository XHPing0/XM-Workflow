# -*- coding: utf-8 -*-
"""3D 游戏自动寻路回放引擎 (纯逻辑: 不含 Qt, 不注入任何真实输入)。

为什么单独一个模块
==================
「寻路走得好不好」在界面上只表现为「这条线看着怪」或者「角色没走到」——
是定位错了、朝向算错了、代价图没生效、还是控制器振荡, 光看画面分不出来。
所以这一层不碰 Qt、不碰驱动, 抓帧与按键都由调用方注入 (FrameSource /
InputSink 两个接口)。于是整套寻路逻辑可以在**没有游戏、没有驱动**的情况下
逐帧跑完并断言 (见 tools/pf_playback_check.py)。

设计依据 (公开文献与工业实践, 逐条对应到实现)
==============================================
* **A* 的可采纳启发式**: 代价图上的最小代价小于 1 时, 几何距离不再是代价
  下界 —— 直接用会把最优解高估, 「优先走道路」就会被搜索自己绕开。启发式
  必须按最小通行代价缩放 (Hart, Nilsson & Raphael 1968; Red Blob Games,
  "Introduction to the A* Algorithm")。见 core._x_astar_grid 里的 h_scale。
* **任意角路径 (any-angle)**: 栅格 A* 的结果天然是贴墙锯齿; 只做简化不做
  视线拉直, 路线仍然贴着墙角拐来拐去。做法是 A* -> string pulling (视线
  可达就抄近路, 且每段都验证整段可走) -> Douglas-Peucker -> 等距重采样
  (Nash et al., "Any-Angle Path Planning", 2007; Daniel et al., Theta*, 2010)。
* **Pure Pursuit 横向控制**: 取路径上前视距离 L1 处的一点, 由几何关系
  delta = atan(2L sin(eta) / L1) 得到转向量。L1 必须随速度与曲率自适应:
  固定 L1 低速响应慢、高速振荡, 且高速过弯会切内角
  (Coulter 1992; UNIST UNICORN Racing, "Advanced Pure Pursuit", 2026)。
  本项目没有"转角"这个连续量, 只有转向键 —— 于是把连续转向量转成
  **PWM 占空比**: 一个调节周期内按住转向键 duty 比例的时间。
* **误差双环**: 纯几何跟踪在低速与急弯下会切角, 需要横向误差 + 航向误差
  的修正项 (Hoffmann et al., "Autonomous Automobile Trajectory Tracking
  for Off-Highway Driving", 2007)。这里的落脚点是航向环的 P/D 项与死区。
* **转向速率的在线辨识**: 游戏不同、装备不同, "按住 D 一秒能转多少度"
  完全未知。把按住的**时间**与实测的**航向变化**做比值, 在线估计 turn rate
  并用它反算占空比 —— 这是自适应控制里的增益自整定, 比手调一个固定值
  在现场可靠得多。
* **小地图定位**: 逐帧识别是位置的唯一来源。常规帧只在上一帧位置附近按
  **运动预测**局部搜索 (既快, 又不会认到远处相似的纹理上); 连续丢失 N 帧
  后回退全局搜索; 用**最大速度门限**识别传送/复活, 而不是把跳变当成真位移
  (MaaEnd MapLocator 的工程实践, 亦是"追踪-重捕获"的通用模式)。
* **卡死恢复**: 看门狗定时器 + 分级脱困 + 把卡死点当作障碍回灌给规划器
  (在代价图上"打洞"), 让它重新规划时不再撞回同一个陷阱
  (机器人看门狗 / RiTA 2025 脱困策略的通行做法)。

坐标与角度的**唯一约定** (整份文件都遵守, 也是现场最容易搞反的地方)
====================================================================
* 坐标系: **地图像素** (x 向右, y 向下)。引擎内部一律用地图像素, 于是界面
  上量到的东西 (目标点、障碍、道路、到达半径) 与引擎里的数字是同一个尺度。
  实时小地图像素只出现在 Localizer 的出入口。
* 航向 heading: **罗盘角** —— 0 = 正北 (屏幕上方), 顺时针为正 (东 = +90°)。
  方向向量 = (sin h, -cos h)。
  与 core.IconHeading 的读数一致 (图标模板是"角色朝正北"时抠的, 它返回的
  theta 就是角色的罗盘朝向)。tools/pf_playback_check.py 用合成图标把这条
  约定钉死 —— 搞反 90° 时角色会稳定地朝错误方向转, 而地图上看起来"路线是对的"。
* 两个角度之间的差一律走 wrap_angle, 绝不做裸减法。
"""

from __future__ import annotations

import math
import os
import time
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

try:
    import numpy as np
except Exception:  # pragma: no cover
    np = None

try:
    import cv2
except Exception:  # pragma: no cover
    cv2 = None

from mainapp.zujian import pathfinder_core as core

# 2D 引导层 (视图变换 / 点击时机 / 八向键)。纯逻辑, 不含 Qt —— 与 core 一样,
# 它可以被离线自检单独 import。
from mainapp.zujian import pathfinder_2d as p2d

# 界面文案。**必须由本模块自己 import**: 2D 每秒一条的 "落点追踪" 日志
# (见 tick 里那一段) 用的就是 L('pf_2d_trace')。这里以前漏了它 —— 那一行抛
# NameError 被外层 except 吞掉, 于是"指针为什么在那儿"最关键的一行日志
# **一直是空的**, 而界面上完全看不出来。
from mainapp.zujian.lang_table import t as L

# 序贯状态估计 + 自我感知 (见 pf_state_estimator.py 的模块 docstring)。
# **导入失败也不能让回放起不来**: 下面所有用到它的地方都判 None。
try:
    from mainapp.zujian import pf_state_estimator as _est_mod
except Exception:  # pragma: no cover
    _est_mod = None

# YOLO 角色图标通道 (用户自己训练的模型 -> 小地图上的角色图标)。
# 同样**允许失败**: 没装 onnxruntime / 没模型时它只是不启用, 回放照走模板那条老路。
try:
    from mainapp.zujian import pathfinder_yolo as pyolo
except Exception:  # pragma: no cover
    pyolo = None

# 金字塔粗搜 (全图重锁那条路的加速; locate_pyramid_global 默认关)。同样允许失败:
# 没这个模块时一切照旧走原来的全图 matchTemplate。
try:
    from mainapp.zujian import pf_pyramid as ppyr
except Exception:  # pragma: no cover
    ppyr = None


def _est_on(st) -> bool:
    """est_enable 的解析 (容忍字符串/数字, 缺键按开)。"""
    try:
        v = (st or {}).get("est_enable", True)
    except Exception:
        return True
    if isinstance(v, str):
        return v.strip().lower() not in ("0", "false", "no", "off", "关", "否")
    return bool(v)


# ══════════════════════════════════════════════════════════════════════════
# 默认参数 —— 「寻路设定」页面对应的全部可调项
#
# 每一项都能在卡片参数 node.params["寻路设定"] 里被覆盖; 这里给的是现场默认。
#
# **这份默认值 = 用户 2026-09-21 调好的那套「我的预设」** (存于
# <文档>\AF自动化工作流\寻路预设\我的预设.ini)。新卡片、新机器一上来就是
# 这一套, 不必先手动载入一次预设 —— 以前"默认值"与"用户实际在用的值"是两套,
# 换台机器就退回一套从没在现场用过的参数。以后改默认值 = 改这份预设,
# 两者必须同步 (见 tools/pf_settings_free_check.py)。
# 不在这个表里的量 (PWM 周期、代价图 falloff、图标搜索角度…) 都是**工程常数**,
# 有默认值也能被同名键覆盖, 只是不必摆到界面上增加噪音。
# ══════════════════════════════════════════════════════════════════════════
DEFAULTS: Dict[str, Any] = {
    # ══════════════════════════════════════════════════════════════════════
    # 移动方式: 3D 还是 2D —— **整份设定的总开关**
    #
    # 3D: 移动方向 = **镜头朝向**。闭环是"转向环": 先把镜头转对, 再按住前进键。
    #     下面「转向控制」那一段全部属于它。
    # 2D: 移动方向 = **指针落点 (或点击点) 相对角色的方向**。角色朝向自动跟随
    #     移动方向 —— "镜头没对准"这件事在 2D 里不存在, 所以**没有转向环**,
    #     turn_* / pan_mode / mouse_* 那一整套都不参与。闭环换成"落点环":
    #     把指针放到**正确的世界位置**上, 角色自己会朝那儿走。
    #
    # 为什么做成一个开关而不是另做一张卡: 规划 / 定位 / 到达判定 / 脱困 / 加速
    # 这五层 3D 与 2D **完全一样** (同一张地图、同一条 A*、同一套卡死判据),
    # 只有"怎么把前视点变成输入"这一层不同。拆成两张卡等于把那五层各抄一遍,
    # 而且以后每修一个 bug 都要修两处。
    # ══════════════════════════════════════════════════════════════════════
    "move_mode": "3d",              # 3d = 转向 + 前进键 | 2d = 指哪走哪

    # ---------------- 2D: 引导方式 ----------------
    # click  点击游戏画面 (click-to-move)。暗黑类 ARPG / 传奇类 MMO / 页游 ——
    #        游戏自带寻路, 我们只负责"把下一个路点送过去"。**2D 的默认**。
    # hold   按住左键不放, 指针跟着前视点走 (MOBA / 按住持续移动)。
    # cursor 只移动指针, 从不点击 (角色朝光标方向走)。
    # keys8  键盘八向 —— **不需要任何比例标定**, 复用 3D 那条按键注入通道。
    "steer_2d": "click",

    # ---------------- 2D: 视图变换 (地图 <-> 游戏客户区) ----------------
    # 「地图 -> 屏幕」这一步在 2D 里只有一个线性变换, 没有透视:
    #     client = anchor_c + s * M0 * (map - anchor_m)
    # 所以只要 M0 (投影形状) 与 s (比例) 两件事。
    #
    # view_proj  M0 的形状:
    #   rot —— 等比缩放 + 旋转。北朝上的俯视 / 斜视视角都是它。北朝上的游戏
    #          view_rot_deg 填 0 即可。
    #   iso —— **2:1 等距** (经典斜 45° 瓦片): 屏幕 = ((mx-my)*TW/2, (mx+my)*TH/2)。
    #          它**不是**"等比缩放 + 旋转", 是一个剪切; 拿 rot 去套等距图, 角色
    #          会朝屏幕上偏 30° 的方向走, 而地图上看起来"方向差不多"。
    "view_proj": "rot",
    "view_rot_deg": 0.0,            # 地图的北在屏幕上指向哪个罗盘角
    "view_tile_w": 80.0,            # iso: 瓦片宽 (Diablo 2 一类是 80)
    "view_tile_h": 40.0,            # iso: 瓦片高 (Diablo 2 一类是 40)
    "view_model": "follow",         # follow = 镜头硬跟随角色 | fixed = 固定视角
    # 角色出现在客户区的哪儿 —— 填的是**相对客户区中心的偏移** (像素)。
    # 现场量"角色在画面偏下一点"时填的就是那个差值, 不必去算客户区尺寸。
    "view_anchor_x": 0.0,
    "view_anchor_y": 0.0,
    # 客户区像素 / 地图像素。**0 = 没填** -> 用在线辨识 (推荐)。
    # 只有"辨识学不出来"(角色走不到位) 时才需要手填一个。
    "screen_per_map": 0.0,
    "screen_per_map_auto": True,    # 用"点了一次、角色走到哪"反推比例
    "screen_per_map_gain": 0.35,    # 辨识的 EMA 系数
    "screen_per_map_min": 0.05,
    # 上限从 20 放到 60: **自备大地图 (游戏里按 M 截的那张) 常常比小地图缩略几
    # 十倍** —— 现场实测一击走 8.5 地图像素、而指针放在 190 客户区像素上, 比例
    # ≈ 22, 正好被 20 这个上限卡掉, 于是"学到了也不让它用"。60 仍然是个合理的
    # 天花板 (再大就该怀疑样本本身了)。
    "screen_per_map_max": 60.0,
    "view_calib_min_px": 12.0,      # 位移小于它 (地图像素) 的样本不用
    "view_calib_max_px": 4000.0,    # 位移大于它 = 早就不是这一击了
    "view_calib_still_s": 0.35,     # "停住"要持续这么久才算送到位
    "view_calib_agree_deg": 25.0,   # 走的方向与点击方向差这么多就不采信
    "view_calib_need": 2,           # 要几个**互相一致**的样本才改比例
    "view_calib_band": 1.6,         # "一致" = 这一撮里最大/最小不超过它
    "view_calib_reach": 0.60,       # 实际位移达到"该走多远"的这个比例才算走到了
    "view_calib_hold_s": 3.0,       # 标定期让一击走完的最长时间 (秒)
    # **标定期整场最多挂多久** (秒)。比例一直学不出来 (自备大地图上很常见) 时,
    # 上面那个"让一击走完"会每一击都生效 -> 角色整场拿着作废的落点直走, 现场就是
    # "导航标转了、鼠标不跟着转"。到点无条件回到正常跟踪 (比例留在先验值)。
    "view_calib_phase_s": 8.0,
    # 2D 的"停住"判据: 在这么长的**时间窗**里位移小于 click_still_px (地图像素)
    # 才算站住了。窗口判据对定位的亚像素抖动免疫 —— 原来按"一拍位移 < 0.2"算,
    # 抖一下就永远判不出"停住", 而标定期正是靠它提前退出 (否则每一击都被让路
    # 吞满 view_calib_hold_s 秒, 角色拿着作废的落点一路直走)。
    "click_still_win_s": 0.60,
    "click_still_px": 1.5,
    # 2D「一击」的地图长度上限 (地图像素; 0 = 不限制 = 老行为)。
    # 盘只决定方向与上限, 一击到底跨多远由它封顶 —— 比例估偏时这是"切弯"的闸门。
    "click_leg_max_px": 0.0,
    # 2D「一击」最多允许切掉多大的弯 (度)。点击移动是**直线**走向落点的, 而落点
    # 长度由盘半径 ÷ 比例给出 —— 可以到几百地图像素; 路线一弯, 这一击就把弯切掉
    # (绿线贴内侧、越走越偏)。0 = 不限制 (回到老行为)。
    "click_leg_turn_deg": 25.0,
    # 2D 脱困用"图标朝向"的前提: 距离上一次真正抓到图标不超过这么多秒。
    # 2D 里朝向是可选的、还可能停在几秒前的读数上 —— 陈旧朝向会把脱困甩向与
    # 路线无关的方向 (切线才是这一拍现算的、可信的那个)。
    "escape_heading_fresh_s": 0.30,
    "view_calib_probe_px": 60.0,    # 标定期的落点至少放这么远 (地图像素)
    # 标定期那个"远点"与正常前视点的方位差超过它就**不用远点** (度)。路线在这中间
    # 拐弯时, 远点在拐角另一侧 —— 拿它当落点等于让角色朝拐角外侧一直走 (现场就是
    # "不按路线调方向, 一直往前走、完全偏离路线")。
    "view_calib_probe_deg": 25.0,
    "view_safe_inset_px": 40.0,     # 客户区四周不能点的一圈 (HUD/血条/技能栏)
    # ── 2D 导航盘 (「导航器」控件) 的两个半径, 单位都是**客户区像素** ────────
    # 它们和 view_anchor_x/y 是同一套坐标 (都是"用户在游戏画面上画的圈"), 与
    # 地图像素 / 小地图像素没有关系 —— **不许进 LIVE_PX_KEYS**, 见那里。
    #
    # 外环: **指针走的那条轨道**。画了盘就按"摇杆"来: 指针贴在外环内侧
    #       (0.95 x 半径), 方向朝着下一步要去的地方 —— 这就是用户画那个圈时说
    #       的: "在外圈顺时针/逆时针转着调方向, 在外圈点击画面"。
    #       **一个例外**: 终点已经在圈里时, 那一击点在**终点上** (顺着方向点到
    #       圈上会把角色送过终点, 它会一路冲过去才被收车)。这个例外只在比例
    #       (screen_per_map) 可信时生效 —— 比例还是猜的时"终点在屏幕上多远"也是
    #       猜的, 拿它当半径上限只会把指针从外环拉回圈里。
    #       0 = 没画盘 -> 退回老的推算值 (安全区 x view_aim_span)。
    # 内环: **指针的下限** —— 指针不许落进内环里面 (那正是"鼠标在角色身上/脚边
    #       点"的现场)。贴外环时它天然满足 (内环最多是外环的 0.90); 收尾那一段
    #       指针会收向终点, 那时它可以进到内环里 —— "该不该停"归收尾与到达判定
    #       管, 不归用户画的圈管。0 = 不设下限。
    # 内环的**圆心**就是角色在屏幕上的位置, 由 view_anchor_x/y 表达 (相对
    # 客户区中心的偏移) —— 与「小地图捕捉器」同一套坐标, 都是客户区坐标。
    "nav_outer_px": 0.0,
    # 内环半径 (= ① 页导航盘里那个"角色圈")。
    #
    # 这个含义踩过两次: 早先当"死区"(落进去就不指方向)时, 一个 158 的内环把每
    # 一拍的落点都吞掉, 指针一动不动; 后来干脆删掉, 结果比例算出来的落点又缩进
    # 了内环里, 用户看到的是"鼠标只在中心黄圈里动、永远不上外圈"。**下限**才是
    # 对的 —— 而且指针本来就该在外环上走, 内环只是那条不许越过的底线。
    "nav_inner_px": 0.0,
    "view_w": 0,                    # 客户区尺寸 (0 = 未知, 那时不做落点钳制)
    "view_h": 0,
    # ══ 「鼠标离角色圈的远近」= **0~1 的比例**, 不是像素 ═════════════════════
    # **2D 必须先摆盘**: 「2D 导航盘」(① 页) 是 2D 寻路的必备件 —— 它一次给出
    # 三件事: 角色在屏幕上的位置 (盘心)、鼠标最远能到哪 (外环)、角色身体多大
    # (内圈 = 角色圈)。两者之间那个环带就是指针该活动的范围。
    #
    # 用户明确要求的形式 (原话): "我希望不是具体的数值, 而是比例! 越小就越靠近
    # 角色圈(导航器内圈), 越大就越靠近导航器外圈, 总之鼠标一定是在内圈和外圈之间":
    #     frac = 0 -> 贴着角色圈(内圈);  frac = 1 -> 贴着外环;  中间线性
    # 好处有两层: 同一个数在大盘小盘上是**同一个含义**(离角色身体多远),
    # 而且**无论填多少, 指针永远落在这两圈之间** —— 不会跑到画面外, 也不会缩到
    # 角色身上 (那正是历史上"鼠标贴脚边点、角色几乎不动"的老毛病)。
    #
    # 默认 **1.0 = 贴外环**, 与历来的行为**逐字节一致** (老卡片里根本没有这个键)。
    #
    # ⚠ 这里**曾经是 aim2d_radius_px** (按客户区像素"从内圈往外偏多少")。那是个坑,
    # 现场已经踩到: 填小一点指针就贴到角色圈附近, 每次点击只走几个图素 ->
    # 比例永远学不出来 -> 角色几乎不动 —— 用户的原话是"增加了这些选项就无法
    # 正常寻路了"。**引擎不再读那个键**: 老卡片里还留着它的话, 行为自动回到
    # "贴外环"(= 正常), 下次保存卡片时它会被 params_from_settings 丢掉。
    #
    # 它同样是**比例/客户区语义**, 不掺地图比例 —— 不要进 LIVE_PX_KEYS。
    "aim2d_frac": 1.0,
    # 落点离角色的**最大长度**占"锚点到安全区边界"的比例。1.0 = 一路点到边。
    # 调小 = 每次都点近一点 (更保守, 但点得更勤)。上面那个距离填了就以它为准。
    "view_aim_span": 1.0,

    # ---------------- 角色图标: YOLO 通道 (可选) ----------------
    # 小地图上的角色图标除了模板匹配, 还可以让**用户自己训练的 YOLO 模型**来找:
    # 在「YOLO工场」里对着小地图框出角色图标、训一个类, 这里填模型名 + 类名。
    #
    # 为什么值得有: 模板匹配的前提是"图标每次都长得一样"。图标只有十几像素时
    # 相关会退化成比亮度; 图标换皮(节日主题/阵营色/等级框)时模板一过期就认到
    # "轮廓像"的别的东西, 分数还很高 —— 两种情况的现场表现都是"位置偶尔跳走"。
    # YOLO 学的是外观特征, 这两件事它都不怕。
    #
    # **默认全空 = 这条通道不启用**, 行为与以前一模一样 (老卡片不受影响)。
    # 填了模型以后: YOLO 先给位置, 朝向能算就算 (模板颜色质心 / 模板局部匹配),
    # 算不出来就只更新位置 —— 与"按颜色找图标"那条兜底是同一个语义。
    "yolo_icon_model": "",           # 模型名 (YOLO工场里训好的) 或 onnx 路径
    "yolo_icon_class": "",           # 只认这个类; 空 = 全部类
    "yolo_icon_conf": 0.35,          # 置信度 (0~1; 填 35 也认)

    # ---------------- 2D: 点击时机 ----------------
    "click_hold_s": 0.06,           # 一次点击按住多久再松 (有些游戏要按满才认)
    "click_min_gap_s": 0.20,        # 两次点击的最小间隔 (防"点太勤"打断游戏寻路)
    # ══ 「定时点击」: 每隔这么久**无条件**重发一次点击 ════════════════════════
    # 现场原话: "我设置成 0 了还是没用, 还是会等到角色到达上一次点击的位置后才
    # 会进行下一次点击。我希望这个就是**单纯的鼠标点击一次后多久再点击的间隔**!"
    # 他说的是对的: click_min_gap_s 只是"最小间隔"(一道刹车), 它自己不会发起点击;
    # 真正发起点击的是四条按需判据 (到达落点 / 路线转向 / 停住无进展 / 起步)。
    # 这一项就是他要的那件事: 填了就按这个节拍点, 不等角色走到、也不管路线,
    # 每次点的都是**当前前视点**(方向仍然由路线决定)。
    #   0 = 关 (默认, 老卡片行为一个字节不变) —— 只有这条按需重发那一套。
    # 它不受 click_min_gap_s 约束 (那个是"按需重发"这一路的最小间隔);
    # 收尾段 (brake) 除外: 那时角色正在贴终点, 再点会把它推过目标。
    "click_every_s": 0.0,
    "click_reach_px": 10.0,         # 到落点这么近 = 这一击用完了 -> 送下一个
    "click_repoint_deg": 22.0,      # 从角色看过去, 目标方向偏这么多 -> 旧落点作废
    # ⚠ 「停住重发时间 / 停住判定的速度」(click_stale_s / click_stall_speed) 已按
    # 用户要求**连同功能一起删除** (原话: "我希望的是完全没有这两行相关的功能")。
    # 老卡片里可能还存着这两个键 —— 没有任何地方再读它们, 留着不影响行为。
    # "角色被顶住再也不动"由脱困接手 (stuck_time_s 到点 -> 后退/转向/侧移)。
    # **收车时必须主动把角色踩停**: 点击移动里"我们松手"不等于"它停下" ——
    # 角色会一直走到最后一次点击的落点为止。做法是点一下它自己站着的位置
    # (= 画面锚点), 游戏就把目标点改到脚下。关掉它的现场表现是"日志说已到达、
    # 角色却继续往前走出屏幕"。
    "click_stop_on_finish": True,
    "keys8_dead_deg": 12.0,         # 八向换档的迟滞 (防边界上逐拍抖)
    "keys8_offset_deg": 0.0,        # 按键方向相对地图北的偏移 (少见, 一般 0)
    "escape_2d_px": 40.0,           # 2D 脱困的落点距离 (地图像素)

    # ---------------- 键位 (与「④ 回放测试」页共用同一份 card 参数) ----------------
    "key_fwd": "W",
    "key_back": "S",
    "key_left": "A",
    "key_right": "D",
    "key_sprint": "SHIFT",
    "auto_sprint": False,

    # ---------------- 转向控制 ----------------
    "turn_mode": "mouse",           # keys = 键盘转向 | mouse = 鼠标转向 (默认)
    "turn_dead_zone_deg": 3.0,      # 死区: 误差比它小就不动转向键 (防抖动)
    "turn_rate_deg_s": 180.0,       # 转向速率先验, 在线辨识会把它带准
    "turn_invert": False,           # 左右键装反的游戏
    "mouse_deg_per_px": 0.30,       # 鼠标转向: 1 像素位移等于多少度 (在线校准)
    "mouse_gain": 0.55,             # 鼠标转向每拍只推"还差角度"的这一比例
    "mouse_max_deg": 90.0,          # 鼠标转向单拍最多推多少度 (防镜头被拧过头)
    "pan_mode": "none",             # 鼠标转向时要按住的键: none | rmb | lmb | mmb
    "turn_pwm_period_s": 0.20,      # 转向 PWM 调节周期
    "turn_min_duty": 0.10,
    "turn_max_duty": 1.00,
    "fwd_pwm_period_s": 0.25,       # 前进键 PWM 周期 (fwd_duty < 1 时才用)
    "mouse_step_px": 60,            # 鼠标转向单次位移上限 (分步下发)
    "turn_kp": 1.00,                # 航向环 P 增益 (乘在占空比上)
    "turn_kd": 0.18,                # 航向环 D 增益 (抑制超调摆动)
    "turn_gain_min": 0.25,          # 在线辨识的速率下限保护 (相对先验)
    "turn_gain_max": 3.00,          # 上限保护
    # ---------------- 没有图标朝向时的兜底 (3D) ----------------
    # 图标模板太小 / 只有颜色或 YOLO(位置-only) 通道 / 这一场没抠图标时, 图标通道
    # 给不出朝向。**没有朝向 = 转向环一格都不发 = 一路直走**, 而位置、进度、路线
    # 全都正常 —— 现场就是"3D 开始回放之后怎么都不转向"。
    # 兜底做法: 按前进键时"往哪走"就是"朝哪看", 拿移动方向当镜头朝向 (见
    # PlaybackEngine._motion_heading)。0 可以整条关掉 (回到"没朝向就直走")。
    "motion_heading": True,
    "motion_heading_min_speed": 25.0,   # 低于它不采信 (站着不动时方向是噪声)
    # 这条读数是**推出来的、天生滞后**(移动方向要等镜头转过去才跟上), 所以每拍
    # 只推"还差角度"的这一小部分 —— 用图标朝向那一档的增益必然过冲 (画龙)。
    "motion_heading_gain": 0.35,

    # ---------------- 前进与到达 ----------------
    "auto_forward": True,
    "fwd_duty": 1.00,               # 前进键占空比 (有游戏需要点按)
    # 到达判定。**半径不是"停在这里"**, 而是"进圈就开始认真收尾" (实时像素):
    # 进圈先收油门, 然后一点一点轻点前进键靠拢, 只有在**再也靠不近**
    # (或已经踩在目标点上) 时才收车。语义为什么这么定: 键控接口一拍就走
    # speed/控制频率 个像素, 拿半径直接当"到了"必然是"人还在往前走、判定已经
    # 说到达" —— 现场看到的就是"进度 96% 剩余 5px、角色停在目标前面一截"。
    "arrive_radius_px": 3.0,        # 开始收尾的半径 (实时像素)
    "arrive_touch_px": 1.0,         # 真"踩在目标点上"的容差 (实时像素)
    # 收尾段的另外三道门限也**必须是实时像素**: 它们决定"从多远开始收油/算贴到
    # 终点附近/算最后一小段弧长"。写成地图像素时, 自备大地图 (1 图素 = 好几个
    # 实时像素) 上这几个数会整体放大好几倍 —— 现场表现就是"角色停在目标前面
    # 一大截, 而界面还显示'剩余 5px'"。
    "arrive_brake_px": 4.0,         # 收油半径 (实时像素)
    "arrive_near_px": 12.0,         # "贴着终点"的距离门限 (实时像素)
    "arrive_last_px": 40.0,         # 弧长轴上"最后一小段" (实时像素)
    "arrive_settle_s": 1.0,         # 一秒钟再也靠不近 = 贴不上, 收车
    # **走到跟前才停** (默认开): 不在目标前几像素就松手站住, 也不靠"轻点靠拢"
    # 一下一下挤过去, 而是按"还差多远"把油门压下来, 一路**走进**「贴上」容差里
    # 才收车 —— 用户要的就是这个观感: 停止前人是走过去停在那个位置上的。
    "arrive_walk_in": True,
    "walk_in_min_duty": 0.20,       # 走进去时的最小占空比 (再小游戏可能收不到)
    # "人是不是已经站住了"的门限 (实时像素/秒)。**必须很小**: 它的作用是让
    # "有惯性"的游戏先自己滑完 (滑的过程中速度远大于它, 一律松手), 滑停之后
    # 才由"走过去"接手。写大了就变成"还在滑的时候就给油", 人会被推过目标。
    "walk_in_speed_max": 8.0,
    # **终点前的"轻点靠拢"默认关掉**。
    # 它解决的是"松手就站住"的游戏收油后停在目标前几个像素走不完的问题, 做法
    # 是每 0.3 秒轻点一下前进键把最后几像素挤过去。代价是**看起来像在一寸一寸
    # 挪**——用户明确不要这个观感: 走到跟前就该收车, 而不是挤上去。
    # 关掉之后: 照常收油停车 -> 落在到达半径内就判到达; 真的贴不上 (一秒没能
    # 更近) 也照常收车, 不会卡在那儿。
    "arrive_creep": False,
    "creep_pulse_s": 0.05,          # 收尾点按: 一次按住多久 (一个控制周期)
    "creep_pause_s": 0.30,          # 收尾点按: 两次之间至少隔多久
    "creep_max_tries": 4,           # 收尾点按: 连续几次没换来更近就放弃
    "creep_align_deg": 25.0,        # 收尾点按: 朝向偏差大于它就不点 (点了是往侧面走)
    "arrive_hold_s": 0.30,          # 到达后还要静止这么久才算真到
    "slow_radius_px": 26.0,         # 接近终点时的减速半径 (0 = 不减速)
    "l1_min_px": 10.0,              # 前视距离下限
    "l1_max_px": 100.0,             # 前视距离上限
    "l1_speed_gain": 0.55,          # 前视距离随速度增长
    "l1_curve_gain": 1.60,          # 前视距离随曲率收缩
    "backtrack_tol_px": 14.0,       # 允许的"沿路线回退"容差 (防自交处来回跳)

    # ---------------- 加速 ----------------
    # 加速键在游戏里有**两套完全不同的机制**, 必须分开处理: 拿"按住"的逻辑去
    # 点一个"单击切换"的游戏, 加速会开开关关乱跳; 反过来则是一直点、一直不加速。
    #   hold   = 按住才加速 (含"冲刺一段、体力耗尽速度回落"的游戏, 靠速度判时效)
    #   toggle = 点一下开、再点一下关 (键松开之后人还在加速)
    "sprint_mode": "toggle",
    "sprint_tap_s": 0.08,           # toggle: 一次"点击"按住多久
    "sprint_enable": False,
    "sprint_hold_s": 1.20,          # 单次加速最长持续时间
    "sprint_gap_s": 0.80,           # 两次加速之间的间隔
    "sprint_min_burst_s": 0.35,     # 至少按这么久才允许判定"时效已过"
    "sprint_speed_check": True,     # 按实测速度判断加速时效
    "sprint_expire_ratio": 1.10,    # 速度掉回基准的多少倍以内 = 时效已过
    "sprint_expire_hold_s": 0.45,   # 连续多久低于该比值才判定过期
    "sprint_max_err_deg": 35.0,     # 航向误差大于它时不加速 (别一头撞墙)
    "sprint_min_speed": 1.0,        # 基准速度低于它就不加速 (压根没动)

    # ---------------- 加速的"速度闭环" (无 UI, 见 SprintGovernor._feed_speed) ----
    # 两套加速方式都有同一个失效窗口: **我们以为在加速, 游戏那边早就没了**。
    #   hold   —— 体力/冷却耗尽后键还按着, 白按;
    #   toggle —— 点了一下开, 之后游戏自己关掉 (体力耗尽 / 被打断 / 那一下被误读
    #             成第二次点击), 而 self.on 还记着"开着", 于是**再也不会去点第二
    #             下** —— 现场就是"加速一会儿就停了, 之后再也不加速"。
    # 判据用用户给的那条, 又便宜又稳: 刚起步那一阵一定是快的, 之后突然掉下来
    # 就是加速没了。所以参考速度取"跑得最快的那一档", 当前速度持续低于它的一个
    # 比例就判定加速失效, 然后自动重开。
    "sprint_speed_loop": True,      # 关掉 = 回到老行为 (只按按键时序与峰值回落判)
    "sprint_drop_ratio": 0.75,      # 低于参考速度的这个比例 = 加速掉了
    "sprint_drop_hold_s": 0.55,     # 连续慢这么久才认 (过弯/上坡会短暂变慢)
    "sprint_arm_s": 0.9,            # 起步(或重开)后至少走这么久才开始判 —— 速度还在爬
    "sprint_ref_decay_s": 8.0,      # 参考速度这么久没被刷新就跟着往下走
    "sprint_retap_gap_s": 1.5,      # 两次"重开加速"之间至少隔这么久
    "sprint_retap_giveup": 3,       # 连续几次都没把速度换回来 -> 先别再把游戏开开关关
    "sprint_retap_pause_s": 15.0,   # 放弃之后隔这么久再试

    # ---------------- 脱困 ----------------
    "stuck_enable": True,
    "stuck_time_s": 6.0,            # 超过它没有有效位移 = 卡死 (用户在现场定的值)
    "stuck_radius_px": 1.0,         # "没有有效位移"的判据半径
    "stuck_orbit_px": 45.0,         # 原地绕圈: 走的弧长够长但净位移很小
    "stuck_turn_deg": 65.0,         # 航向长时间压不下去也算卡住
    "stuck_turn_time_s": 2.5,
    "backup_s": 1.00,               # L1: 后退
    "escape_s": 1.20,               # L2: 原地转向 / 侧向脱离的时长上限
    "pivot_deg": 95.0,              # L2: 原地转向的目标角度 (到了就收手)
    "max_recoveries": 6,            # L4: 超过就判定失败
    "halo_radius_px": 42.0,         # L3: 重规划时在卡死点周围打洞的半径
    "halo_ttl_s": 25.0,
    "recover_settle_px": 12.0,      # 脱离成功后走开多远才算这一轮翻篇

    # ---------------- 规划 ----------------
    "clearance_px": 4,              # 角色半径: 障碍再胀开这么多, 路线不贴墙
    "grid_max": 640,                # A* 栅格边长上限 (性能与精度的折中)
    "allow_diag": True,
    "use_road": True,               # 优先走道路
    "road_cost": 0.10,              # 路上代价倍率 (谷底在路中线)
    "off_cost": 3.00,               # 路外代价倍率 (差值越大越"必须"走道路)
    "edge_cost": 1.00,              # 路内靠边代价 (越大越贴中线)
    "out_step_px": 6.0,             # 路线等距重采样步长
    "simplify_eps_px": 2.0,
    "via_points": False,            # 依次经过所有目标点 (最后一个仍是终点)
    "deviate_replan_px": 34.0,      # 偏离路线超过它就重规划
    "deviate_replan_s": 0.60,
    "replan_cooldown_s": 1.20,      # 两次重规划之间的最小间隔
    # 什么时候重新规划。**默认只规划一次** —— 用户明确要的是"开跑时算一条,
    # 之后照它走完"。规划一次的策略还有一个隐性好处: 路线不会在跑的过程中变化,
    # 于是"角色为什么这么走"始终有一个确定的答案; 而一旦允许动态重规划,
    # 定位只要抖一下, 路线就变一次, 现场看到的就是"它一直在乱改主意"。
    #   once     —— 开跑前规划一次, 之后不再改 (卡住时只做脱困动作)
    #   recovery —— 卡死脱困时允许绕开卡死点重新规划 (推荐给容易卡的地图)
    #   deviation —— 被挤离路线也重规划 (定位很准、地图很大时才有意义)
    "replan_mode": "once",

    # ---------------- 定位 ----------------
    "control_hz": 30,               # 控制环频率
    "locate_hz": 15,                # 定位频率 (低于控制频率: 控制靠里程计外推)
    "locate_min_score": 0.35,
    # 小地图是不是半透明的 (底层 3D 画面会透出来)。它决定局部匹配**多开一条**
    # 通道:
    #   半透明 -> 除老的低通外, 再加"带通 + 挖掉中心图标"那条 (见 MINI_BP_*),
    #             两条逐帧按分挑;
    #   不透明 -> 只有低通那条, 与老实现逐字节一致 (不透明时带通实测略差:
    #             0.924 -> 0.911)。
    # auto = 用 .pfz 里记的录制期勾选 (① 页那个 checkbox), 老文件没记过就按 True
    # —— 与录制页默认一致, 代价不对称: 把实心当半透明只是多花一次匹配, 反过来
    # 则在"回放时的底层画面和录制时对不上"那种场景里直接掉到门限以下。
    "mini_transparent": "auto",
    # 冷启动放宽档 (见 Localizer._accept_weak): 分数没过 locate_min_score,
    # 但连续 locate_relax_need 拍都指向同一处时收下它。0 = 关掉这一档。
    # 为什么需要: 半透明小地图上"对的位置"分数天然偏低, 一直卡在门限下面会让
    # 程序永远停在"没定位到" (现场"回放整个瘫痪")。多帧一致是它的安全绳 ——
    # 两拍独立地认到同一个错地方的概率远小于一拍。
    "locate_relax_frac": 0.50,
    "locate_relax_need": 5,
    "locate_relax_agree_px": 18.0,
    # ── 金字塔粗搜 (见 mainapp/zujian/pf_pyramid.py) ─────────────────────────
    # 干什么: "跟丢之后重新全图找" 这条路现在是一次原分辨率的全图 matchTemplate。
    # 换成"金字塔粗搜给 5 个候选 -> 逐个用同一套打分"之后, 实测 (1400x1400 合成图)
    # 30ms -> 10ms, 而短名单把真位置框进来的比例是 24/24 (见 tools/pf_pyramid_check.py)。
    # **默认关**: 与 est_enable 同一个理由 —— 这是重锁这条路上的行为改变, 要让用户
    # 自己对照一次 (pf_playback_check / 定位自检.bat) 再决定。
    #   locate_pyramid_global = 1 打开;  locate_pyramid_level 选层数 (3 是实测最好)
    # ── 全局重锁的"多帧确认" (现场症状: 丢掉一帧后位置突然跳到毫不相干的地方) ──
    # 怎么回事: 连续丢失 locate_lost_frames 帧后回退**全图搜索**, 而全图搜索的
    # 接受门是 locate_global_min_score (0.34) —— 一帧误配很容易拿到 0.36, 于是
    # 位置瞬间甩到地图另一头; 而"传送门限"只挡"一次跳太远", 挡不住两处相似位置
    # 轮流赢、位置一点点漂走。
    # 怎么办: 远处的新位置**必须连续这么多帧都指向同一处**才采信 (默认 2)。
    # 一帧的假峰活不下来, 真传送/复活也只需要多等一帧 —— 期间位置停在原处
    # (盲走), 而不是乱跳。设为 1 = 关掉这道确认 (回到旧行为)。
    "locate_global_confirm": 2,
    # 两帧算"同一处"的容差 (地图像素)
    "locate_global_agree_px": 40.0,
    "locate_pyramid_global": 0,
    "locate_pyramid_level": 3,
    # 盲搜对照的最小间隔 (秒): 同一把尺子不必在同一秒里被反复对照, 见 _match_global。
    "locate_blind_gap_s": 3.0,       # 局部搜索可接受的最低相关分
    "locate_global_min_score": 0.34,
    "locate_lost_frames": 3,        # 连续丢失多少帧后回退全局搜索
    "locate_search_scale": 0.55,    # 局部搜索半径 = 该系数 × min(帧宽, 帧高) 的地图当量
    "locate_max_speed_px_s": 900.0, # 超过它判为传送 (不做运动预测)

    # ── 序贯状态估计 + 自我感知 (见 mainapp/zujian/pf_state_estimator.py) ────
    # 干什么: 不再"分数过门就直接拿它当位置", 而是拿**上一拍的估计**做预测,
    # 再让观测过两道门 (物理上可不可能 / 统计上可不可信), 最后按不确定性加权
    # 融合; 融合结果的位置方差反过来决定下一拍开多大的搜索窗。
    # **默认关**。理由说清楚, 不是保守:
    # 合成场景 (光照漂移 / 单帧误配 / 连续误配 / 遮挡) 里它明显更好, 但在
    # tools/pf_playback_check.py 的「大框」那一条上会退化 —— 捕捉框画得比小地图
    # 大一圈时, 旧链路最大误差 0.07px, 开估计器是 15.06px (那一档本来就在靠
    # 裁剪候选 + 全局搜索硬撑, 再叠一层先验会互相打架)。
    # 所以: 默认一切照旧, 要用自己打开, 现场对比一次再决定。
    #   1) 把 est_enable 设成 1  ->  预测 + 物理门/统计门 + 加权融合 (精度)
    #   2) 再把 est_roi 设成 1   ->  搜索窗也按位置方差收紧 (大约省一半匹配像素)
    "est_enable": False,
    # 下面三个是**物理量, 能从录制轨迹里量出来, 别手调**:
    #   est_v_max   <- 录制里角色速度的最大值 (超过它就是误配或传送)
    #   est_sigma_a <- 速度一阶差分的标准差 (角色"能有多急")
    #   est_sigma_z <- 站着不动时连续 N 帧匹配结果的散布 (匹配本身有多糊)
    # 留 0/缺键 = 用模块默认。摆在这里是为了把"该量什么"写进设置表。
    "est_v_max": 800.0,
    "est_sigma_a": 900.0,
    "est_sigma_z": 2.5,
    # **搜索窗也交给估计器** (按位置方差自适应)。这是"省算力 + 少撞假峰"的
    # 来源, 但它会改变"窗内哪个峰赢" —— 捕捉框画大 (模板带进外圈 3D 画面) 时,
    # 原来的大窗口能找到正确峰, 收紧之后贴边的一个假峰反而赢了 (合成回归里
    # 「大框」那两条断言就是这么挂的)。所以它单独一个开关, **默认关**:
    #   关 = 只做预测 + 门控 + 融合, 匹配行为与旧版一字不差 (最保守)
    #   开 = 再省掉大约一半匹配像素, 但要自己确认现场不是"大框"
    "est_roi": False,
    # 局部搜索窗半径的上限 (地图像素)。盲走时窗口会长大, 但不能长到把整张地图
    # 框进来 —— 再大就该走全局多尺度搜索了。
    "est_rad_max": 150.0,
    # 障碍门: 匹配落到 mf.block=1 的地方就不收。**默认关** —— block 掩膜把
    # "黑带(未生成面积)"也算进去了, 角色贴着地图边缘走时可能被误挡。真机上
    # 确认过掩膜语义再打开。
    "est_blocked_gate": False,
    "map_rotates": False,           # 小地图随角色旋转 (地图是北朝上)
    "adopt_scale": False,           # 全局匹配给出不同比例时是否采纳
    "icon_min_score": 0.35,
    # ── 角色图标定位的引擎 (见 core.IconNCC / core.make_icon_matcher) ────────
    #   ncc    —— 掩膜内零均值归一化相关, 与「图片识别」卡片**同一把尺子**。
    #             粗扫与精修是同一个度量, 位置直接取分数图的峰, 因此不会出现
    #             "粗扫挑错 -> 精修救不回来"。现场形态「图标压在地图标示上、但
    #             图标在上」对它是免疫的 (掩膜外的背景不参与归一化)。
    #   legacy —— 旧通道 (Icon360 逐张比 / IconHeading 抽稀+梯度精修)。
    "icon_engine": "ncc",
    # 新尺子的「像不像」门限。**与 icon_min_score 不是一个量纲**: 旧尺子是梯度
    # 方向余弦 (真图标 0.43 上下), 新尺子是掩膜内相关 (真图标 0.9 上下)。
    # 所以它不从 icon_min_score 继承。默认值不是拍的, 是量出来的
    # (py -3 tools/pf_icon_vs_imagerec_check.py --scores):
    #     干净帧真位置 0.99 | 压掉 30% 0.83 | 画面里**根本没有图标**时全场最高 0.54
    # 0.55 就落在这两者之间。再往下调, 没有图标的画面会开始被「编」出一个来;
    # 再往上调, 图标被压掉小一半的那些帧就全丢了。
    "icon_ncc_min_score": core.ICON_NCC_MIN_SCORE,
    "icon_ncc_angle_step": 5.0,    # 粗扫角度步长 (度)
    "icon_ncc_fine_step": 1.0,     # 冠军角度附近的精修步长 (度)
    "icon_ncc_search_px": 2,       # 只有 angle() 那条"图标恒在框心"的路用它
    # 命中处的颜色与模板的颜色距离上限 (BGR 欧氏)。真机实测: 真角色箭头 69,
    # 黄旗子 142, 红色标记 136 —— 95 是个把"轮廓像但根本不是它"挡在外面的位置。
    # 0 = 关掉这道门 (只靠分数)。
    "icon_color_tol": 95.0,
    "icon_search_cands": 12,        # 全画面搜索时最多精修几个候选
    # ── 图标通道的两道**先验** (现场故障: 图标压在路标/文字上 -> 一点点滑走) ──
    # ① 偏移迟滞: 认到的位置偏离"上一拍偏移 + 它自己的速度"超过这么多**实时像素**、
    #    而分数又没比最近接受的水平高出一个余量时, 不信这次命中 —— 继续沿用上一拍
    #    的偏移 (位置不跳, 朝向照常更新)。故障是**渐变**的, 跳变门抓不到它。
    #    0 = 关掉这一档。
    "icon_offset_hold_px": 6.0,
    "icon_offset_hold_margin": 0.05,
    # ── ④ **小模板的唯一性门** (模板掩膜 < TPL_MIN_PX 时才有意义) ─────────────
    # 掩膜只有几十个像素的模板在整帧里往往"到处都能拿 0.95 分": 实测同一张小地图
    # 上, 真箭头 0.62, 而别处三处都是 0.96~0.97 —— 最高分根本不是它。这正是现场
    # "通道报的位置(红叉)和真位置(黄叉)差一百多像素"的来历。
    # 所以小模板必须**只此一处**才采信: 冠军与"离它足够远的第二名"的分差小于这个
    # 余量 = 分不出真假 = 这一帧说没抓到 (位置退回上一拍偏移/框心)。
    # 调大 = 更保守 (更容易说没抓到); 0 = 关掉这道门 (退回"取最高分")。
    "icon_small_margin": 0.08,
    # ② 跨角度一致性 (360° 图标库): 冠军位置至少要能被**几张角度**同时认出来。
    #    真图标在相邻十来张角度上都在同一位置拿高分 (外观随角度连续变化); 而"和
    #    路标边缘对齐"的假峰只在个别角度成立。免标定。0 = 关掉。
    "icon_angle_support": 2,
    # ── ③ 遮挡鲁棒重打分 (见 core.Icon360._robust_at) ──────────────────────
    # 图标被 NPC 图标 / 商人图标 / 地名文字压住时, "无掩膜整块相关"的最高分是
    # **压上来的那块结构**, 而被压住的真图标连决赛名额都拿不到 -> 这一拍没抓到
    # -> 位置沿用上一拍偏移 (icon_hold) -> 控制器拿着陈旧位置继续走, 现场就是
    # "压住就丢、丢了就跑偏"。这一路把决赛名额与排序换成"梯度方向 + 截断残差"
    # 的鲁棒分, 并把每张角度的前几名都收进候选池。关掉 = 逐字节回到老行为。
    "icon360_robust": True,
    "icon360_robust_topk": 24,
    "icon360_robust_pool": 640,     # 候选池上限 (每个位置重打分几十微秒)
    "icon360_robust_alpha": 0.70,   # 报分 = α·鲁棒 + (1-α)·掩膜轮廓
    "icon360_robust_min_frac": 0.75,
    # 冠军的**粗扫分**门槛 = icon_min_score × 它。鲁棒分只决定"在哪儿",
    # "像不像"仍然由粗扫分守着 —— 调小它, 没有图标的画面会被"编"出一个来
    # (实测 0.6 那一档就是每帧误报)。
    "icon360_robust_ncc_frac": 0.75,
    "icon360_robust_spots": 24,     # 位置去重后最多几个进决赛
    "icon360_robust_angles": 2,     # 每个位置最多几张角度
    "icon360_robust_w_cos": 0.70,   # 梯度方向 vs 截断残差 的权重
    # 图标通道的预处理高通 σ (0 = 原图)。**实测别动它**: 图标是一小块低频软边
    # 亮斑, 减低频等于减它自己 —— 同一份真实抓帧上, 原始灰度下掩膜内相关
    # 0.751, σ=1.2 高通后只剩 0.467 (而 min_score 0.35 就是拿这个数判"像不像")。
    # 地图匹配那一半(TRACK_HIGHPASS_SIGMA=8)要压底层 3D 画面的低频, 那是另一件事。
    "icon360_hp_sigma": 0.0,
    # ── 朝向先验 (只修"被压住时朝向翻") ─────────────────────────────────────
    # 位置锁住了不等于朝向对: 遮挡改写的是形状, 而形状是解朝向的唯一依据。
    # 分数 = 本拍证据 + w·cos(角度 − 上一拍朝向), **只在**下面两条之一成立时启用:
    #   vis < icon360_vis_lo            (冠军位置本身被挡住)
    #   冠军与亚军的角度分差 < icon360_angle_margin (证据分不出胜负)
    # 干净帧两条都不成立 -> 读数与改动前逐字节一致。
    "icon360_angle_prior_w": 0.10,
    "icon360_vis_lo": 0.45,
    "icon360_angle_margin": 0.05,
    "preview_icon_tries": 4,        # ④ 页预览: 最多抓几帧来找角色图标
    # 回放起步: 连抓几帧定起点 (与「寻路设定」页的「按当前设定预览规划」同一套判据)。
    # 为什么不是一帧: A* 是从起点算的 —— 单帧被一次误配带走 (分数还不低) 时,
    # 整条路线会换一条, 而地图上完全看不出是起点错了。现场实测: 起点偏 115 图素,
    # 表现就是"预览里那条完美的线, 一按开始回放变成完全不同的另一条"。
    # 帧由调用方抓 (PlaybackController.start 连抓 start_frames 帧), 引擎不碰屏幕。
    # 每帧都做一次独立的全图搜索 (约 0.2~0.3s/帧), 换来的是第一帧
    # 认错了也不会把后面几帧带偏。再多也只是"多一次投票", 收益递减。
    "start_frames": 2,              # 起步连抓几帧 (取匹配分最高的那一帧)
    # 先验比例搜出来的分数高于它 -> 不再额外做一次 11 档盲搜做对照。
    # 这一项直接决定"开跑前要等多久": 每一帧的全局搜索都按它决定要不要多花
    # 约 1.5 秒。调高 = 更快、但标定歪掉时发现得晚; 调低 = 更稳、更慢。
    "locate_prior_trust_score": 0.80,
    "start_spread_warn_px": 12.0,   # 各帧定出的位置相差超过它就提示"起点可能不准"
    "start_agree_px": 10.0,         # 位置相差在此以内才算"看的是同一个地方"(图标偏移投票)
    # 起步核对: 起步那几帧定出来的位置, 由**开跑后的实时定位**再确认一次。
    # 为什么必须有这一道: 起步帧与实时帧只要不是同一路画面 (切窗口 / 画面被挡 /
    # 抓帧回退), 起点就会差出上百像素, 而 A* 是从起点算的 —— 整条路线换一条, 地图上
    # 却看不出是谁错了。实测与起步相差超过 start_verify_px 时按实测重新规划一次。
    "start_verify_px": 45.0,
    "start_verify_s": 3.0,          # 只在这段时间内核对 (之后要么已确认, 要么已纠错)
    "icon_track_deg": 60.0,         # 带先验时图标角度的搜索范围
    "icon_smooth": 0.22,            # 朝向平滑系数 (0 = 不平滑; 越大越滞后)
    # 图标连续丢失超过它 -> **开始盲走** (见 PlaybackEngine._coast_step)。
    # 老策略是"丢太久一律松手停住"; 它要防的是**拿几秒前的位置继续瞎走**, 而
    # 起点已经认准、路线也规划好时, 掉一两秒就停车是另一回事 —— 现场代价实打实
    # (重新起步要重新加速、停下就掉队/被怪贴上), 而经验上"再走 1~2 秒基本就
    # 又能抓到了"。所以现在分两档: 先沿记住的路线盲走 (上限 locate_coast_s),
    # 走完还没恢复才松手。
    "icon_lost_stop_s": 1.0,
    # 位置 (整图匹配) 丢失超过它 -> 同样先盲走。0 = 不因位置丢失而停车/盲走
    # (回到老行为: 拿最后一拍的位置继续走)。
    "locate_lost_stop_s": 1.0,
    # 盲走的**上限秒数** (从第一次触发算起, 图标与位置共用同一个额度):
    # 到点还没等到任何一路定位回来, 就老老实实松手停住。0 = 关掉盲走
    # (丢太久立刻停, 与老版本逐字节一致)。
    "locate_coast_s": 2.0,
    "goal_mode": "last",            # last | index | xy
    "goal_index": -1,
    "goal_xy": None,

    # ---------------- 安全 ----------------
    "require_localize": True,       # 没定位到就不按键 (宁可不走, 也不能瞎走)
    "max_runtime_s": 0.0,           # 0 = 不限时
}


def make_settings(src: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """默认值 + 覆盖项。**只认识已知键**的覆盖, 其余原样留在字典里 (供扩展)。"""
    st = dict(DEFAULTS)
    if isinstance(src, dict):
        for k, v in src.items():
            if v is None:
                continue
            st[k] = v
    return st


# 「实时像素」语义的设定项: 它们的物理含义是**游戏内小地图上的像素**, 与地图
# 本身的分辨率无关。自备大地图 (游戏里按 M 截的那张) 通常比角落的小地图更缩略,
# 1 个图素等于好几个实时像素 —— 拿这些数直接和地图像素比就会整体偏大好几倍,
# 现场表现为"明明还差一段就判到达了""明明没贴墙却算贴着走"。
# 所以进引擎之前统一换算到地图像素; scale == 1 (录制拼接出来的老地图) 时是恒等变换。
LIVE_PX_KEYS = (
    "arrive_radius_px", "arrive_touch_px", "arrive_brake_px", "arrive_near_px",
    "arrive_last_px", "slow_radius_px", "l1_min_px", "l1_max_px",
    "backtrack_tol_px", "deviate_replan_px", "stuck_radius_px",
    "stuck_orbit_px", "recover_settle_px", "halo_radius_px", "clearance_px",
    # 2D 里"实时小地图上量出来的"那两个距离 —— 自备大地图非 1:1 时,
    # 不换算就会整体偏大好几倍 (现场就是"点得太远, 角色冲到墙里")。
    "click_reach_px", "escape_2d_px",
    "view_calib_min_px", "view_calib_max_px",
)
# ══ **导航盘的两个半径不在这里, 而且绝不许加回来** ═════════════════════════
# nav_outer_px / nav_inner_px 的单位是**游戏客户区像素**: 用户是在游戏画面上
# **画出一个圈** (NavDiscOverlay.derived_params: 半径 = 外接框边长/2), 与
# view_anchor_x/y 同一套坐标 —— 那两个偏移量本来就没进这张表, 半径凭什么进。
#
# 进过这张表的代价 (现场 = 用户报的"回放时鼠标只会移到内圈"): 进引擎前它们被
# 除以地图比例 (实时像素 -> 地图像素), 而 _pointer_client 拿它们当客户区像素
# 用 —— 于是自备大地图 (1 图素 = N 个实时像素) 上整个盘**缩小 N 倍**, 指针从
# 外环掉进角色的位置圈里。比例越大掉得越深 (N=3.6 时 376 的外环只剩 104,
# 指针半径 42~89, 而用户画的内环是 131)。离线复现见 tools/pf_navdisc_check.py
# 的 [6]。
LIVE_SPEED_KEYS = ("locate_max_speed_px_s", "sprint_min_speed")


def convert_live_px(st: Dict[str, Any], scale: float) -> Dict[str, Any]:
    """把「实时像素 / 秒」语义的设定换算成地图像素 / 秒。"""
    s = float(scale or 1.0)
    if not (s > 1e-6) or abs(s - 1.0) < 1e-9:
        return dict(st)
    out = dict(st)
    for k in LIVE_PX_KEYS:
        if k not in out:
            continue
        try:
            v = float(out[k]) / s
            out[k] = int(round(v)) if k == "clearance_px" else v
        except Exception:
            pass
    for k in LIVE_SPEED_KEYS:
        if k not in out:
            continue
        try:
            out[k] = float(out[k]) / s
        except Exception:
            pass
    return out


def track_radius_px(st: Dict[str, Any]) -> Tuple[float, str]:
    """「指针该贴在哪条轨道上」—— **唯一出处** (引擎与 tools/pf_live_probe 共用)。

    单位一律**客户区像素**, 只在 2D 下参与。规则 (用户现场定下的):

      1. **盘是必须摆的**: 外环 = 鼠标最远能到哪, 内圈 = 角色圈(角色身体多大)——
         两者之间那个环带, 就是指针该活动的范围。
      2. **aim2d_frac 是这个环带上的比例** (0~1), 用户的原话是
         "越小就越靠近角色圈(导航器内圈), 越大就越靠近导航器外圈":
             半径 = 内圈 + frac × (外环 - 内圈)
         于是**无论填多少, 指针都落在这两圈之间** —— 不会跑到画面外, 也不会缩到
         角色身上 (后者正是"点一下只走几步、角色几乎不动"的老毛病)。
      3. 再留 5% 内缩, 免得正压在圈线上 (有些游戏把圈线本身当成"圈外")。
      4. 默认 **1.0 = 贴外环**, 与历来的行为逐字节一致 (老卡片里没有这个键)。
      5. 连盘都没有 (nav_outer_px=0): 返回 0 —— 调用方退回老的"安全区 ×
         view_aim_span"那条路 (**老卡片一个字节都不变**)。

    返回 (半径, 来源文案)。半径 0 = 没有轨道, 调用方走老路。
    """
    _outer = max(0.0, _f(st, "nav_outer_px", 0.0))
    if _outer <= 0.0:
        return 0.0, "自动 (没有盘)"
    # 内圈最多只到外环的 0.90 (NavDiscOverlay._clamp_ratio); 老卡片里可能是 0。
    _inner = min(max(0.0, _f(st, "nav_inner_px", 0.0)), _outer * 0.90)
    _frac = clamp(_f(st, "aim2d_frac", 1.0), 0.0, 1.0)
    _r = _inner + _frac * (_outer - _inner)
    _r = min(_r, _outer * 0.95)         # 不许压在圈线上
    _r = max(_r, _inner)                # 一律不许进到角色圈里面
    return _r, ("贴外环" if _frac >= 0.999
                else ("贴角色圈" if _frac <= 0.001
                      else "角色圈 %.0f → 外环 %.0f 的 %.0f%%"
                           % (_inner, _outer, _frac * 100.0)))


def _f(st: Dict[str, Any], key: str, default: float = 0.0) -> float:
    try:
        return float(st.get(key, default))
    except Exception:
        return float(default)


def _i(st: Dict[str, Any], key: str, default: int = 0) -> int:
    try:
        return int(st.get(key, default))
    except Exception:
        return int(default)


def _b(st: Dict[str, Any], key: str, default: bool = False) -> bool:
    try:
        return bool(st.get(key, default))
    except Exception:
        return bool(default)


# ══════════════════════════════════════════════════════════════════════════
# 「按颜色找图标」: 模板太小 / 只想要一个位置时的那把尺子
# ══════════════════════════════════════════════════════════════════════════
# 抽成模块级函数的原因: 它现在有**三个**调用点 —— 模板退化时的兜底 (见
# IconChannel._find_by_color)、YOLO 给位置以后"顺便解个朝向", 以后还可能有别的。
# 抄第二份的代价是"两处的判据迟早不一致", 而这类判据的分歧在现场只表现为
# "有时候能找到、有时候找不到", 极难归因。
def color_centroid(bgr, mask, mean, tol: float):
    """在 bgr 里找"平均色 == mean"的色斑 -> (cx, cy, area, score) 或 None。

    参数就是"模板长什么样": mask 是掩膜 (True 处算像素), mean 是掩膜内的平均
    BGR, tol 是逐像素颜色距离的门限。判据与 _find_by_color 完全一致:
    面积要像那个图标 (0.25~4 倍模板像素数), 外接框也要像, 同分时靠近帧心的优先。
    """
    if bgr is None or mask is None or mean is None:
        return None
    try:
        need = float(np.asarray(mask).sum())
        if need < 8.0:
            return None
        diff = bgr.astype(np.float32) - np.asarray(mean, dtype=np.float32).reshape(1, 1, 3)
        dist = np.sqrt((diff * diff).sum(axis=2))
        mm = (dist <= float(tol)).astype(np.uint8)
        if int(mm.sum()) < max(4.0, 0.25 * need):
            return None
        mm = cv2.morphologyEx(mm, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
        n, _lab, stats, cent = cv2.connectedComponentsWithStats(mm, 8)
        fh, fw = int(bgr.shape[0]), int(bgr.shape[1])
        _side = math.sqrt(max(1.0, need))
        best = None
        for i in range(1, n):
            area = float(stats[i, cv2.CC_STAT_AREA])
            w = float(stats[i, cv2.CC_STAT_WIDTH])
            h = float(stats[i, cv2.CC_STAT_HEIGHT])
            # 面积/尺寸都得**像那个图标**: 太大的色块 (整片地形) 不是图标,
            # 太小的 (一两个噪点) 也不是。
            if area < max(4.0, 0.25 * need) or area > 4.0 * need:
                continue
            if max(w, h) > 3.0 * _side or min(w, h) < 0.25 * _side:
                continue
            cx, cy = float(cent[i][0]), float(cent[i][1])
            # 面积越接近模板越可信; 同分时靠近帧心的优先 (多数小地图以角色为中心,
            # 但这只是"同分时"的倾向, 不是硬规则)。
            _area_ok = 1.0 / (1.0 + abs(area - need) / max(1.0, need))
            _d = math.hypot(cx - fw / 2.0, cy - fh / 2.0)
            _sc = _area_ok - 0.35 * (_d / max(1.0, math.hypot(fw, fh)))
            if best is None or _sc > best[0]:
                best = (_sc, cx, cy, area)
        return best
    except Exception:
        return None


# ══════════════════════════════════════════════════════════════════════════
# 角度 / 几何小工具 (全项目唯一的约定见模块头)
# ══════════════════════════════════════════════════════════════════════════

def bearing_of(dx: float, dy: float) -> float:
    """地图像素位移 -> 罗盘角 (0=北, 顺时针为正)。"""
    return math.atan2(float(dx), -float(dy))


def dir_of(heading: float) -> Tuple[float, float]:
    """罗盘角 -> 单位方向向量 (地图像素坐标)。"""
    return (math.sin(float(heading)), -math.cos(float(heading)))


def ang_diff(a: float, b: float) -> float:
    """wrap(a - b), 落在 (-pi, pi]。"""
    return core.wrap_angle(float(a) - float(b))


def clamp(v: float, lo: float, hi: float) -> float:
    try:
        if hi < lo:
            lo, hi = hi, lo
        return float(lo) if v < lo else (float(hi) if v > hi else float(v))
    except Exception:
        return float(lo)


def polyline_length(pts: Sequence[Sequence[float]]) -> float:
    try:
        return float(sum(math.hypot(pts[i][0] - pts[i - 1][0],
                                    pts[i][1] - pts[i - 1][1])
                         for i in range(1, len(pts))))
    except Exception:
        return 0.0


def project_on_polyline(pts: Sequence[Sequence[float]], x: float, y: float):
    """把点投到折线上。

    返回 (s, foot_x, foot_y, seg, seg_t):
      s      —— 从折线起点量起的弧长坐标 (后面全部用它做一维进度轴)
      seg    —— 落在第几段
      seg_t  —— 段内参数 [0, 1]
    一维弧长坐标是路径跟踪的标准做法: 前视、进度、到达判定都只是一个数,
    不用在二维里去猜"我现在在路径的哪一部分"。
    """
    best = None
    acc = 0.0
    n = len(pts)
    for i in range(1, n):
        ax, ay = float(pts[i - 1][0]), float(pts[i - 1][1])
        bx, by = float(pts[i][0]), float(pts[i][1])
        ex, ey = bx - ax, by - ay
        l2 = ex * ex + ey * ey
        seg = math.sqrt(l2)
        if l2 < 1e-12:
            t = 0.0
            fx, fy = ax, ay
        else:
            t = clamp(((x - ax) * ex + (y - ay) * ey) / l2, 0.0, 1.0)
            fx, fy = ax + ex * t, ay + ey * t
        d = (x - fx) ** 2 + (y - fy) ** 2
        if best is None or d < best[0]:
            best = (d, acc + seg * t, fx, fy, i - 1, t)
        acc += seg
    if best is None:
        if n == 1:
            return (0.0, float(pts[0][0]), float(pts[0][1]), 0, 0.0)
        return None
    return (best[1], best[2], best[3], best[4], best[5])


def point_at_arclen(pts: Sequence[Sequence[float]], s: float):
    """折线上弧长 s 处的点 (越界夹到两端)。"""
    if not pts:
        return None
    if len(pts) == 1:
        return (float(pts[0][0]), float(pts[0][1]))
    s = max(0.0, float(s))
    acc = 0.0
    for i in range(1, len(pts)):
        ax, ay = float(pts[i - 1][0]), float(pts[i - 1][1])
        bx, by = float(pts[i][0]), float(pts[i][1])
        seg = math.hypot(bx - ax, by - ay)
        if seg <= 1e-9:
            continue
        if acc + seg >= s:
            t = (s - acc) / seg
            return (ax + (bx - ax) * t, ay + (by - ay) * t)
        acc += seg
    return (float(pts[-1][0]), float(pts[-1][1]))


def tangent_at_arclen(pts: Sequence[Sequence[float]], s: float,
                      span: float = 6.0) -> float:
    """弧长 s 处的切线罗盘角 (用 s 与 s+span 两点算, 比单段更稳)。"""
    a = point_at_arclen(pts, float(s))
    b = point_at_arclen(pts, float(s) + max(1.0, float(span)))
    if a is None or b is None:
        return 0.0
    if abs(b[0] - a[0]) < 1e-9 and abs(b[1] - a[1]) < 1e-9:
        return tangent_at_arclen(pts, float(s), span * 2.0) if span < 64 else 0.0
    return bearing_of(b[0] - a[0], b[1] - a[1])


# ══════════════════════════════════════════════════════════════════════════
# 地图: 一次性的准备 (底图 / 掩膜 / 标定 / 坐标换算)
# ══════════════════════════════════════════════════════════════════════════

# "这里没有地图数据"的判据: 拼接出来的大地图只是一块画布, 走过的地方才有画面,
# 没走到的地方**保持画布初始值 = 纯黑 (三个通道全 0)**; 而地图里真正的暗处是深灰,
# 不是全 0 —— 两侧靠这一点分开。留成工程常数 (不进界面): 真需要改的时候改这里。
