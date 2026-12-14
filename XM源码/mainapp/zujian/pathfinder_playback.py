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
NODATA_BLACK_MAX = 8


class MapFrame:
    """把一个 .pfz 解成寻路真正要用的东西。

    标定的语义 (来自 core.align_from_hit, 与「③ 地图编辑」页的手动对齐一致):
        实时像素 = rot2(地图x * scale, 地图y * scale, theta) + (ox, oy)
    录制拼接出来的老地图与小地图天然 1:1, 它没有 align_cfg, 用 map_origin 顶上:
        scale = 1, ox/oy = map_origin, theta = 0
    这样两种路线来源在引擎里走的是同一条换算 —— 引擎不需要知道 .pfz 是录出来的
    还是导入的。
    """

    def __init__(self, rec, log: Optional[Callable[[str], None]] = None):
        self.rec = rec
        self.log = log or (lambda _m: None)
        self.map_bgr = None
        self.map_gray = None
        self.map_w = 0
        self.map_h = 0
        self.block = None          # uint8 0/255: 障碍
        self.road = None           # uint8 0/255: 道路
        self.nodata = None         # uint8 0/255: 没生成地图的地方 (拼接画布的黑边)
        # 这局小地图是不是半透明的 (① 页勾选框)。None = 老 .pfz 没记过。
        self.transparent = None
        self._decode_map()
        self._decode_align()
        self._decode_transparency()
        self._decode_layers()
        self._decode_nodata()

    # ------------------------------------------------------------------
    def _decode_map(self):
        try:
            if getattr(self.rec, "map_png", None):
                buf = np.frombuffer(self.rec.map_png, dtype=np.uint8)
                img = cv2.imdecode(buf, cv2.IMREAD_COLOR)
                if img is not None and img.size:
                    self.map_bgr = img
        except Exception as exc:
            self.log("地图解码失败: %r" % (exc,))
        if self.map_bgr is None:
            return
        try:
            self.map_h, self.map_w = int(self.map_bgr.shape[0]), int(self.map_bgr.shape[1])
        except Exception:
            self.map_w = self.map_h = 0
        try:
            self.map_gray = cv2.cvtColor(self.map_bgr, cv2.COLOR_BGR2GRAY)
        except Exception:
            self.map_gray = None
        # 声明的尺寸与实际解码结果不符时以实际为准 (老文件里偶有 0)。
        try:
            if int(getattr(self.rec, "map_w", 0) or 0) != self.map_w:
                self.rec.map_w = self.map_w
            if int(getattr(self.rec, "map_h", 0) or 0) != self.map_h:
                self.rec.map_h = self.map_h
        except Exception:
            pass

    def _decode_transparency(self):
        """"小地图是半透明的"这个勾选随捕捉器配置一起存在 .pfz 里, 取出来。

        为什么回放要关心它: 半透明时实时帧里混着底层 3D 画面, 局部匹配必须走
        带通那条通道 (见 Localizer.MINI_BP_*), 否则分数会掉到门限以下。让用户
        在回放页再勾一次是能work的 —— 但没人会记得勾, 而代价是"回放整个瘫痪"。
        老 .pfz 没有这个键 -> None, 调用方按默认处理。
        """
        self.transparent = None
        try:
            cfg = dict(getattr(self.rec, "capture", None) or {})
            v = cfg.get("mini_transparent")
            if v is not None:
                self.transparent = bool(v)
        except Exception:
            self.transparent = None

    def _decode_align(self):
        cfg = dict(getattr(self.rec, "align_cfg", None) or {})
        try:
            s = float(cfg.get("scale") or 0.0)
        except Exception:
            s = 0.0
        if not (s > 0.03):
            org = list(getattr(self.rec, "map_origin", None) or [0.0, 0.0])
            try:
                cfg = {"scale": 1.0, "ox": float(org[0]), "oy": float(org[1]),
                       "theta": 0.0, "score": 1.0, "source": "map_origin"}
            except Exception:
                cfg = {"scale": 1.0, "ox": 0.0, "oy": 0.0, "theta": 0.0,
                       "score": 1.0, "source": "default"}
        else:
            cfg.setdefault("ox", 0.0)
            cfg.setdefault("oy", 0.0)
            cfg.setdefault("theta", 0.0)
            cfg.setdefault("score", 0.0)
            cfg["source"] = cfg.get("source") or "align_cfg"
        self.align = cfg
        self.scale = max(1e-3, float(cfg.get("scale", 1.0) or 1.0))
        self.theta = float(cfg.get("theta", 0.0) or 0.0)
        # **frame_rot**: "把实时小地图转到地图朝向"所需的旋转角 (cv2 约定)。
        #
        # 为什么要单独一个键, 而不是复用上面的 theta: theta 是**地图坐标 -> 实时
        # 坐标**的变换 (它要参与"图标偏移换回地图像素"那一步)。而这里这个是
        # **匹配前先把画面转正** —— 转正之后, 帧就已经是地图朝向了, 下游那一步
        # 不该再转一次。两件事混用一个键, 就会转两次 (而且只在非零时才错, 更难查)。
        #
        # 它从哪来: 拼接地图**自己带着一个角度误差**。录制时一边走一边转视角,
        # 拼接器的角度搜索窗在直行期会收窄, 真旋转被窗内"不转"的假峰吃掉,
        # 地图从此带着固定角度偏差延伸 (见 tools/pf_corner_sim.py 的「扩展角度
        # 偏差」)。实测坏例: 实时帧与地图差 4° 时, 0° 只能匹配到 0.12 分,
        # 转到 4° 是 0.41 分 —— 差着 3 倍, 而匹配器过去**从来不搜角度**
        # (locate_map_multiscale 里 theta 写死 0), 于是地图再对也永远匹配不上。
        self.frame_rot = float(cfg.get("frame_rot", 0.0) or 0.0)
        self.ox = float(cfg.get("ox", 0.0) or 0.0)
        self.oy = float(cfg.get("oy", 0.0) or 0.0)

    def _decode_layers(self):
        for attr, name in (("block", "block_png"), ("road", "road_png")):
            raw = getattr(self.rec, name, None)
            if not raw:
                continue
            try:
                buf = np.frombuffer(raw, dtype=np.uint8)
                img = cv2.imdecode(buf, cv2.IMREAD_GRAYSCALE)
                if img is None:
                    continue
                if (img.shape[0], img.shape[1]) != (self.map_h, self.map_w):
                    img = cv2.resize(img, (self.map_w, self.map_h),
                                     interpolation=cv2.INTER_NEAREST)
                setattr(self, attr, (img > 127).astype(np.uint8) * 255)
            except Exception as exc:
                self.log("%s 解码失败: %r" % (name, exc))
    def _decode_nodata(self):
        """把**没生成地图的地方**(拼接画布上的黑边)当成障碍。

        拼接出来的大地图只是一块画布: 走过的地方才有画面, 没走到的地方是纯黑。
        规划器原来只认用户手画的障碍, 于是路线会**直接从这片黑里穿过去** ——
        现场就是"线从黑色区域划过去, 角色走到那儿根本没有路"。用户的要求:
        "和规避障碍物一样, 规避这部分"。

        判据用**纯黑**(见 NODATA_BLACK_MAX): 画布初始值就是 0, 而地图里真正的
        暗处是深灰而不是全 0, 两者能分开。

        合进 self.block 而不是另开一份掩膜, 是为了**让所有下游一起生效**:
        A* 的可通行掩膜、膨胀余量、可达面积统计、以及"起点/目标被围住"的诊断,
        用的都是这一个 block —— 分开存迟早会出现"规划绕开了、诊断没绕开"。
        """
        if self.map_bgr is None or np is None:
            return
        try:
            _nd = (self.map_bgr.max(axis=2) <= int(NODATA_BLACK_MAX))
            if not bool(_nd.any()):
                return
            self.nodata = (_nd.astype(np.uint8) * 255)
            if self.block is None:
                self.block = self.nodata.copy()
            else:
                self.block = np.maximum(self.block, self.nodata)
        except Exception as exc:
            self.log("未生成区域识别失败: %r" % (exc,))

    def nodata_ratio(self) -> float:
        """没生成地图的面积占比 (给界面如实说明用; 没有就是 0)。"""
        try:
            if self.nodata is None:
                return 0.0
            return float((self.nodata > 0).sum()) / float(self.nodata.size)
        except Exception:
            return 0.0

    # ------------------------------------------------------------------
    @property
    def ok(self) -> bool:
        return self.map_gray is not None and self.map_w > 8 and self.map_h > 8

    def map_to_live(self, mx: float, my: float):
        try:
            rx, ry = core.rot2(float(mx) * self.scale, float(my) * self.scale,
                               self.theta)
            return (rx + self.ox, ry + self.oy)
        except Exception:
            return None

    def live_to_map(self, lx: float, ly: float):
        try:
            rx, ry = core.rot2(float(lx) - self.ox, float(ly) - self.oy,
                               -self.theta)
            return (rx / self.scale, ry / self.scale)
        except Exception:
            return None

    def live_delta_to_map(self, dx: float, dy: float):
        """实时像素的**位移**换成地图像素位移 (只转不平移, 含 1/scale)。"""
        try:
            rx, ry = core.rot2(float(dx), float(dy), -self.theta)
            return (rx / self.scale, ry / self.scale)
        except Exception:
            return (0.0, 0.0)

    def describe(self) -> str:
        return ("地图 %dx%d, 标定 %s: 1 图素 = %.3f 实时像素, 偏移 (%.1f, %.1f)"
                % (self.map_w, self.map_h, self.align.get("source", "?"),
                   self.scale, self.ox, self.oy))


# ══════════════════════════════════════════════════════════════════════════
# 里程计: 从定位序列里提取速度 / 角速度 (供前视距离、加速时效、脱困判据使用)
# ══════════════════════════════════════════════════════════════════════════

class Odometry:
    """速度与角速度的在线估计。

    两个估计都用**指数滑动平均 + 野值门**: 定位偶尔会跳一下 (匹配到了相似纹理),
    一次跳变足以让"卡住 3 秒"的判据整体失效 —— 平均值对孤立野值免疫, 单帧值不免疫。
    """

    def __init__(self, alpha: float = 0.35):
        self.alpha = clamp(alpha, 0.02, 1.0)
        self.speed = 0.0            # 地图 px/s
        self.heading_rate = 0.0     # rad/s (罗盘角变化率)
        # **速度矢量** (地图 px/s)。与 speed (标量) 分开存: 3D 在没有图标朝向
        # 通道时要拿"移动方向"当镜头朝向 (见 PlaybackEngine._motion_heading),
        # 而标量给不出方向。两者用同一个 EMA 系数、同一批样本, 所以不会互相打架。
        self.vx = 0.0
        self.vy = 0.0
        self._t = None
        self._x = None
        self._y = None
        self._h = None
        self.fixes = 0

    def bearing(self):
        """移动方向 (罗盘角, rad); 动得太慢时返回 None。

        朝向通道缺失时它就是镜头朝向 —— 3D 里按着前进键, 人**就是**朝镜头方向
        走的, 所以"往哪走"里带着"朝哪看"。
        """
        if math.hypot(self.vx, self.vy) < 1e-6:
            return None
        return bearing_of(self.vx, self.vy)

    def reset(self):
        self.__init__(self.alpha)

    def update(self, t: float, x: float, y: float,
               heading: Optional[float]) -> None:
        if self._t is None:
            self._t, self._x, self._y, self._h = t, x, y, heading
            return
        dt = float(t) - float(self._t)
        if dt <= 1e-3:
            return
        if dt > 2.0:
            # 间隔太长 (卡帧/暂停), 这一段的平均速度没有意义。
            self._t, self._x, self._y, self._h = t, x, y, heading
            return
        d = math.hypot(x - self._x, y - self._y)
        v = d / dt
        if self.speed <= 1e-6:
            self.speed = v
        else:
            self.speed += (v - self.speed) * self.alpha
        # 速度矢量: **野值门与速度同源** —— 一次误配能报出几千 px/s, 拿它当
        # "移动方向"会把朝向指到地图另一头 (而朝向错了控制器会照着转一整圈)。
        # 所以单帧速度超过物理上限时整段丢掉, 让 EMA 保持上一个可信值。
        if v <= float(ODO_MAX_SPEED_PX_S):
            nvx, nvy = (x - self._x) / dt, (y - self._y) / dt
            if self.vx == 0.0 and self.vy == 0.0:
                self.vx, self.vy = nvx, nvy
            else:
                self.vx += (nvx - self.vx) * self.alpha
                self.vy += (nvy - self.vy) * self.alpha
        if heading is not None and self._h is not None:
            dh = ang_diff(heading, self._h)
            r = dh / dt
            self.heading_rate += (r - self.heading_rate) * self.alpha
        self._t, self._x, self._y, self._h = t, x, y, heading
        self.fixes += 1


# ══════════════════════════════════════════════════════════════════════════
# 定位: 实时小地图 -> 地图像素坐标
# ══════════════════════════════════════════════════════════════════════════

# 半透明小地图的第二条匹配通道: 带通的两个 σ (地图像素)。
# 为什么是**带通**而不是高通: 高通 (core._blur_for_match, σ=2) 把最高频那一段
# 也留着 —— 那里几乎只有噪声与压缩块; 低通 (现役 G(1.2)) 又把底层 3D 画面的
# 大块明暗原样放进来。带通只留中间一段, 那才是两张图真正共有的东西。
#
# **谁更好取决于回放时的底层画面和录制时像不像** —— 同一张底图、同一批位姿,
# 只换回放时的底层画面, 真位置匹配分 (tools/pf_translucent_check.py [3]):
#     透出 25%  与录制同源(只是位姿不同): 低通 0.842 / 带通 0.839
#               另一套场景(鬼影对不上):   低通 0.756 / 带通 0.837
#     透出 45%  与录制同源:               低通 0.696 / 带通 0.616
#               另一套场景:               低通 0.496 / 带通 0.618  <- 低通已在门限边
# 同源时低通能把那层低频背景**一起对上**, 所以它不吃亏; 换成另一套场景, 那条
# 通道就成了纯噪声, 带通(挖掉中心图标)把分数拉回门限之上。
# 所以这里不做"一律换通道", 而是两条都留着**逐帧按分挑** (见 _locate_best_crop):
# 稳定态只跑记住的那条, 另一条只在它不过关时才试。
# 对照 (tools/_probe_translucent_match.py): 不透明小地图 低通 0.924 / 带通 0.911
# —— 不透明时**不该**开这条通道, 所以它跟着「小地图是半透明的」走。
MINI_BP_LO = 1.5
MINI_BP_HI = 6.0

# 盲走时给"记忆里的速度"设的上限 (地图 px/s)。里程计的速度是 EMA, 掉线期间
# 保持最后一个值 —— 正常几百, 但一次误配就能把它顶到几千, 拿它去外推会一步
# 跨过整条路线。宁可走慢一点。
COAST_MAX_SPEED_PX_S = 600.0

# 里程计速度矢量的野值门 (地图 px/s)。比 locate_max_speed_px_s (900) 宽一点:
# 它要挡的是"匹配到地图另一处"那种几千 px/s 的假位移, 而不是跑得快的游戏。
ODO_MAX_SPEED_PX_S = 1500.0


class Localizer:
    """把一帧实时小地图对到大地图上 (位置匹配)。

    三种模式, 优先级从高到低:
      track  —— 上一帧位置 + 运动预测的局部窗口搜索。绝大多数帧走这条。
      global —— 连续丢失 locate_lost_frames 帧后, 放弃追踪做全图多尺度搜索
                (core.locate_map_multiscale: 高低通双通道 + 唯一性余量 + 亚像素)。
      teleport —— 与上一帧的位移超过 locate_max_speed_px_s 允许的范围: 判定为
                传送/复活/读图, **不接受这一帧的预测结果**, 下一帧直接全局搜。
    """

    def __init__(self, mf: MapFrame, st: Dict[str, Any],
                 log: Optional[Callable[[str], None]] = None):
        self.mf = mf
        self.st = st
        self.log = log or (lambda _m: None)
        self.map_gray = mf.map_gray
        self.map_bgr = mf.map_bgr
        self.map_bp = None
        try:
            self.map_bp = cv2.GaussianBlur(self.map_gray, (0, 0), 1.2)
        except Exception:
            self.map_bp = self.map_gray
        self.last_map = None        # (x, y) 地图像素
        self.last_live = None
        self.pred_map = None
        self.lost = 0
        self.vel = (0.0, 0.0)       # 地图 px/s, EMA
        self.mode = "idle"          # idle | track | global | teleport | lost
        self.score = 0.0
        self.cand_score = 0.0       # 这一帧最好的候选分 (含被否掉的, 报错用)
        self.margin = 0.0
        self.fix_t = 0.0
        self.global_count = 0
        # 当前认定的"模板该裁多少"(捕捉框比小地图大时不为 0)。记住它, 稳定之后
        # 每帧只试这一个候选, 不必每次都把全部候选跑一遍。
        self.crop_frac = 0.0
        self._good_score = 0.0      # 最近被接受的定位的分数水平
        self.crop_probes = 0        # 试过多少次候选 (排查用)
        # ── 半透明小地图那条通道 (见 MINI_BP_* 的实测) ────────────────────
        # 底图那份带通是**懒建**的: 自备图动辄两三千像素, 整图两次高斯在
        # 构造时就花掉几十毫秒, 而这几十毫秒本来是要用来起步的。
        # 一切按纯旋转走 (老卡片行为不变)。
        # 待确认的"远处新位置" (见 locate_global_confirm): (x, y, score, 帧序号)
        self._pending_fix = None
        self._fix_seq = 0
        self.global_held = 0        # 因为"还没连续确认"而暂时不采信的次数 (排查用)
        self.mini_transparent = self._resolve_transparency(mf, st)
        self.map_bpf = None
        # 金字塔粗搜用的地图金字塔 (**懒建**, 与 map_bpf 同一个理由: 自备图动辄
        # 两三千像素, 构造时整图 pyrDown 几次要几十毫秒, 而那几十毫秒正是起步
        # 要用的)。locate_pyramid_global=0 时它永远是 None, 一点开销都没有。
        self._map_pyr = None
        self._pyr_logged = False
        self.pyr_global_used = 0    # 金字塔那条近路真正用上的次数 (排查用)
        # 记住上次赢的那条通道: 稳定之后每帧只跑它一条 (另一条只在它不过关时
        # 才试) —— 与 crop_frac 同一套"记住上次那一刀"的思路。
        self.match_kind = "bp" if self.mini_transparent else "lp"
        self.kind_probes = 0
        self._icon_masks = {}
        # ④ 多帧确认放宽档用的"最近被否掉的候选" (x, y, score)
        self._rejects = []
        self.relax_used = 0
        # ── 逐帧定位日志 (只用来看问题; 上限 400 条, 不参与任何判定) ────────
        # 为什么要它: 调定位器时"这一拍到底看到了什么"全在脑子里猜 —— 分数、
        # 第二峰的分数、有几个差不多的峰、最终收没收下、走的哪条路 (track/global/
        # teleport)。没有这几个数, 每次改动都只能靠"开游戏跑一圈看像不像"来判断,
        # 而那既慢又不可复现。tools/pf_locate_replay.py 就是把它摊开来看的地方。
        #
        # **上限 400 条**: 回放一局几万拍, 不封顶就是内存泄漏; 400 条够看最近
        # 一轮"为什么丢了/为什么跳了"。
        self.log_rows: List[Dict[str, Any]] = []
        self.log_max = 400
        self.log_dropped = 0        # 因为封顶丢掉了多少条 (如实报出来)
        # 日志时间戳用的零点 (与 log() 的那条时间轴无关, 只为了让人看得懂)
        self._t0 = 0.0

        self._relax_logged = False
        # ── 序贯状态估计 + 自我感知 (est_enable=0 时这里是 None, 一切照旧) ────
        # 旋图那条通道**先不接**: 它自己有一套"转到哪个角度才最对得上"的搜索,
        # 而且窗口必须放大 (转动之后预测位置本身就不可信)。两件事叠在一起, 真机
        # 上出了问题分不清是谁的 —— 见 pf_state_estimator 的已知边界。
        self._trk = None
        self._est_out = None
        self.gated_count = 0
        self._est_logged = False
        self._est_note = False
        if _est_mod is not None and _est_on(st) and not bool((st or {}).get("map_rotates")):
            try:
                self._trk = _est_mod.PerceivedTracker(
                    _est_mod.SequentialEstimator.from_settings(st),
                    _est_mod.SelfPerceptionMonitor())
            except Exception as _e:
                self._trk = None
                self.log("序贯状态估计初始化失败, 用旧行为: %s" % _e)

    def _log_row(self, t: float = 0.0, **kw) -> None:
        """记一条逐帧定位日志。**绝不抛异常、绝不影响判定** —— 它纯粹是观测。

        t 用**调用方给的那条时间轴** (与引擎一致), 不用 time.monotonic():
        离线回放台里时钟是仿真时间, 混进真实时钟会让日志里的先后顺序乱掉。
        """
        try:
            row = dict(kw)
            row["t"] = round(float(t), 3)
            self.log_rows.append(row)
            if len(self.log_rows) > int(self.log_max):
                del self.log_rows[:len(self.log_rows) - int(self.log_max)]
                self.log_dropped += 1
        except Exception:
            pass

    def take_log(self) -> List[Dict[str, Any]]:
        """取走并清空日志 (回放台与遥测都从这里拿, 不重复消费)。"""
        try:
            rows = list(self.log_rows)
            self.log_rows = []
            return rows
        except Exception:
            return []

    def _est_blocked(self, x, y) -> bool:
        """序贯估计的障碍门: 这个地图像素是不是"走不过去/没生成"的地方。

        **默认关** (est_blocked_gate)。理由: mf.block 把"黑带(未生成面积)"也
        算成 1, 而角色贴着地图边缘时是可能踩进去的 —— 那会把正确的定位一起挡
        掉。真机上确认过这张掩膜的语义再打开。
        """
        try:
            v = (self.st or {}).get("est_blocked_gate", False)
        except Exception:
            return False
        if isinstance(v, str):
            if v.strip().lower() in ("0", "false", "no", "off", "关", "否"):
                return False
        elif not v:
            return False
        blk = getattr(self.mf, "block", None)
        if blk is None:
            return False
        try:
            ix, iy = int(x), int(y)
            if ix < 0 or iy < 0 or iy >= blk.shape[0] or ix >= blk.shape[1]:
                return True
            return bool(blk[iy, ix])
        except Exception:
            return False

    def _est_snap(self):
        """这一拍的估计器摘要 (放进 update 的返回值, 供界面/日志看)。

        真机对照看这几个数就够:
          conf  置信度(校准过的): 0.8 大约对应"80% 的帧预测是对的"
          sigma 位置标准差 (地图像素) —— 这就是"我现在有多不确定"
          roi   这一拍实际开的搜索窗半径 —— 直接反映匹配开销
          state track/degraded/coast/lost —— 盲走与重捕获看它
          gated 累计有多少拍"分数过了门、但被物理/统计门挡下"
        """
        o = self._est_out
        if o is None:
            return None
        try:
            return {"state": str(o["state"]), "conf": round(float(o["conf"]), 3),
                    "sigma": round(float(o["pos_sigma"]), 2),
                    "roi": round(float(o["roi_radius"]), 1),
                    "d2": o["d2"], "valid": bool(o["valid"]),
                    "gated": int(self.gated_count)}
        except Exception:
            return None

    # ------------------------------------------------------------------
    @staticmethod
    def _resolve_transparency(mf, st) -> bool:
        """这一局到底按不按"半透明小地图"处理。

        auto (默认): 用 .pfz 里记的录制期勾选 (① 页那个 checkbox, 随捕捉器
                     配置一起存进 capture); 老文件没记过 -> True。
                     默认 True 的理由与录制页那条一样, 代价不对称:
                     把实心当半透明只少一点点清晰度 (0.924 -> 0.911),
                     把半透明当实心则直接掉到门限以下 (0.734 -> 0.396)。
        on / off  : 用户显式指定, 压过 .pfz 里的记录 (换了游戏/改了画质时用)。
        """
        try:
            mode = str((st or {}).get("mini_transparent") or "auto").strip().lower()
        except Exception:
            mode = "auto"
        if mode in ("on", "1", "true", "yes", "是", "开"):
            return True
        if mode in ("off", "0", "false", "no", "否", "关"):
            return False
        v = getattr(mf, "transparent", None)
        return True if v is None else bool(v)

    def _map_for(self, kind: str):
        """某条通道用的底图。带通那份第一次用到时才建。"""
        if kind != "bp":
            return self.map_bp
        if self.map_bpf is None:
            try:
                self.map_bpf = core._bandpass(self.map_gray, MINI_BP_LO,
                                              MINI_BP_HI)
            except Exception:
                self.map_bpf = None
            if self.map_bpf is None:
                self.map_bpf = self.map_bp
        return self.map_bpf

    def _kinds(self):
        """这一帧该试哪几条通道 (记住的那条排在最前, 稳定态只跑一条)。"""
        if not self.mini_transparent or self.map_gray is None:
            return ("lp",)
        first = self.match_kind if self.match_kind in ("lp", "bp") else "bp"
        return (first, "lp" if first == "bp" else "bp")

    def _icon_mask(self, shape):
        """模板中心那枚角色图标的挖洞掩膜 (按尺寸缓存)。"""
        try:
            key = (int(shape[0]), int(shape[1]))
        except Exception:
            return None
        m = self._icon_masks.get(key)
        if m is None:
            try:
                m = core.icon_hole_mask(key)
            except Exception:
                m = None
            self._icon_masks[key] = m
        return m

    # ------------------------------------------------------------------
    def force_global(self):
        """用户/引擎要求下一帧重新全图锁定 (传送、手动复位、反复丢失)。"""
        self.lost = max(self.lost, _i(self.st, "locate_lost_frames", 3))
        self.mode = "lost"
        if self._trk is not None:
            try:
                # 让下一拍按"重新接管"处理: 否则估计器还端着旧航迹, 会把全图搜索
                # 找回来的正确位置当成"跳太远"again 挡掉。
                self._trk.est.mark_lost()
            except Exception:
                pass

    def seed(self, map_xy: Tuple[float, float], heading: Optional[float] = None):
        """给定一个已知起点 (手动指定起点 / 离线自检)。"""
        self.last_map = (float(map_xy[0]), float(map_xy[1]))
        self.pred_map = self.last_map
        self.lost = 0
        self.vel = (0.0, 0.0)
        if self._trk is not None:
            try:
                self._trk.est.initialise(float(map_xy[0]), float(map_xy[1]))
                self._trk.mon.reset()
                self._est_out = None
                self.gated_count = 0
            except Exception:
                self._trk = None
        lv = self.mf.map_to_live(*self.last_map)
        self.last_live = lv

    # ------------------------------------------------------------------
    def update(self, frame_bgr, dt: float, heading: Optional[float] = None):
        """喂一帧。返回 dict(map=(x, y), live=(x, y), score, mode, scale,
        heading_est) 或 None。

        heading 只在 map_rotates 打开时被用到, 且只当作**角度搜索的中心先验**
        (不是结论) —— 小地图随角色旋转时, 朝向必须由"转到哪个角度才对得上地图"
        反解出来, 见 _match_rotating。
        """
        if frame_bgr is None or self.map_gray is None or cv2 is None:
            return None
        try:
            gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY) \
                if frame_bgr.ndim == 3 else frame_bgr
        except Exception:
            return None
        if gray is None or gray.size < 256:
            return None
        # **先把画面转到地图朝向再匹配** (见 MapFrame.frame_rot)。
        # frame_rot 为 0 时这一段整个跳过 —— 老 .pfz 的行为逐字节不变。
        try:
            _fr = float(getattr(self.mf, "frame_rot", 0.0) or 0.0)
        except Exception:
            _fr = 0.0
        # 把画面转到地图朝向再匹配 (纯旋转)。frame_rot 为 0 时整个跳过 ——
        # 老 .pfz 的行为逐字节不变。
        if abs(_fr) > 1e-6 and cv2 is not None:
            try:
                gray = core.rotate_frame(gray, _fr)
            except Exception:
                pass

        # ── 序贯状态估计: 先预测, 再决定这一拍开多大的窗 ──────────────────
        # **顺序要紧**: 窗口中心是"估计器预测的位置"而不是"上一拍的位置", 窗口
        # 半径是"位置协方差算出来的"而不是一个固定系数 —— 这两条就是它同时买到
        # 精度和速度的地方 (见 pf_state_estimator 的模块 docstring)。
        _rad = None
        if self._trk is not None:
            try:
                _rad = float(self._trk.begin(dt))
                if not _f(self.st, "est_roi", 0.0) > 0.0:
                    _rad = None          # 预测/门控/融合照做, 窗口仍按老规矩
                self.pred_map = (float(self._trk.est.x[0]),
                                 float(self._trk.est.x[1]))
                if not self._est_logged:
                    self._est_logged = True
                    self.log("序贯状态估计已启用 (est_enable=1): 搜索窗按位置方差"
                             "自适应, 观测过物理门+统计门后按不确定性加权融合。"
                             "要对照旧行为请把 est_enable 设为 0。")
            except Exception as _e:
                self._trk = None
                _rad = None
                self.log("序贯状态估计运行中出错, 已退回旧行为: %s" % _e)

        head_est = None
        if _b(self.st, "map_rotates"):
            hit, head_est = self._match_rotating(gray, dt, heading)
        else:
            hit = None
            if self.last_map is not None and \
                    self.lost < _i(self.st, "locate_lost_frames", 3):
                hit = self._locate_best_crop(gray, dt, radius=_rad)
                if hit is not None:
                    hit["mode"] = "track"
            if hit is None:
                hit = self._global_best_crop(gray)
                if hit is not None:
                    hit["mode"] = "global"
                    self.global_count += 1
        # 分数门 (与朝向通道同一套思路): 明显低于最近被接受的水平 = 这一拍没认准。
        # 少了它, 一次 0.58 的全局误配就会把一个 0.80 的稳定跟踪顶掉 —— 现场就是
        # "位置突然跳到地图另一头, 然后一路重规划"。
        # 记下这一帧最好的候选分 (即使被否掉): 报错时要把"认到了多少分"说出来,
        # 否则用户只看到"没定位到", 不知道该动捕捉框还是该动「最小匹配分」。
        weak = False
        if hit is not None:
            self.cand_score = float(hit.get("score", 0.0))
        if hit is not None and not self._accept_score(hit):
            # ④ 多帧确认的放宽档: 只在"这一拍和前几拍被否掉的候选落在同一处"
            # 时才敢收 (半透明小地图的分数天然偏低, 一直卡在「分数不够」上会让
            # 整个回放停在起点)。见 _accept_weak。
            if self._accept_weak(hit):
                weak = True
                self.relax_used += 1
            else:
                self._note_reject(hit)
                hit = None
        if hit is None:
            self.lost += 1
            self.mode = "lost"
            self.score = 0.0
            self._log_row(time.monotonic() - float(self.fix_t or 0.0),
                          ok=False, mode="lost", score=0.0,
                          margin=0.0, cand=round(float(self.cand_score), 4),
                          lost_before=int(self.lost))
            if self._trk is not None:
                # 没有观测**也要喂进去**: 估计器靠它记"连丢了几拍"、膨胀 P、
                # 让下一拍的搜索窗自己长大 (比下面那行 0.5**lost 的外推讲道理)。
                try:
                    self._trk.finish(None, self._est_blocked)
                    self.pred_map = (float(self._trk.est.x[0]),
                                     float(self._trk.est.x[1]))
                    self._est_out = None
                    return None
                except Exception:
                    self._trk = None
            # 追踪丢失时用运动预测外推, 但**只用于显示与短时控制**, 且很快衰减。
            if self.pred_map is not None:
                k = 0.5 ** min(4, self.lost)
                self.pred_map = (self.pred_map[0] + self.vel[0] * dt * k,
                                 self.pred_map[1] + self.vel[1] * dt * k)
            return None

        mx, my = float(hit["x"]), float(hit["y"])
        lost_kept = int(self.lost)
        # ── 全局重锁的**多帧确认** ──────────────────────────────────────────
        # 现场症状: "位置本来是对的, 突然一帧找不到就跳到毫不相干的位置"。
        # 成因: 全图搜索的接受门很低 (locate_global_min_score 0.34), 一帧误配就能
        # 拿到 0.36; 而两道老防线都挡不住它 ——
        #   * 分数门是"低于最近被接受的水平才否", 刚丢帧时那个水平还在, 能挡一部分,
        #     但全图搜索报的是"最好的那一处", 假峰常常也不低;
        #   * 传送门限只挡"一次跳太远", 挡不住两处相似位置轮流赢、位置一点点漂。
        # 这里加一道**时间**上的门: 远处的新位置要连续 locate_global_confirm 帧都
        # 指向同一处才采信。一帧的假峰活不下来; 真传送/复活只多等一帧, 期间位置
        # 停在原处盲走 —— 那比乱跳好得多。
        try:
            _conf_need = max(1, _i(self.st, "locate_global_confirm", 2))
        except Exception:
            _conf_need = 2
        if _conf_need > 1 and self.last_map is not None and dt > 1e-3:
            _far = math.hypot(mx - self.last_map[0], my - self.last_map[1])
            # **"一步能走多远"用物理量算, 不用地图尺寸的比例**。
            # 踩过的坑: 早先用 locate_search_scale × 地图尺寸 × 0.25, 在 1400 图素
            # 的大地图上等于放行 192 图素/帧 —— 现场那个 158 图素的跳变正好从缝里
            # 过去 (上一帧 B(50,60) -> 下一帧 C(108,206))。地图越大这个缝越宽, 完全
            # 说不通。改成: 最大速度 × 时间 + 视场半径的余量。
            try:
                _vmax = float(_f(self.st, "locate_max_speed_px_s", 900.0))
            except Exception:
                _vmax = 900.0
            _fov = 0.0
            try:
                _fov = 0.5 * float(math.hypot(self.mf.map_w, self.mf.map_h))
            except Exception:
                _fov = 0.0
            _near_allow = _vmax * float(dt) * 1.5 + 12.0 + 0.10 * _fov
            if _far > _near_allow:
                _tol = max(4.0, _f(self.st, "locate_global_agree_px", 40.0))
                _sc_now = float(hit.get("score", 0.0))
                _pend = self._pending_fix
                # **累计连续帧数**, 不是"上一帧也是远处候选就算数"。
                # 踩过的坑: 早先只比较"上一帧", 于是无论 locate_global_confirm 设
                # 多大, 实际永远只要 2 帧就采信 —— 那个设置形同虚设 (被
                # tools/pf_relock_check.py 的 need=3 那一条抓出来)。
                _cnt = 0
                if _pend is not None:
                    _px, _py, _psc, _pc = (float(_pend[0]), float(_pend[1]),
                                           float(_pend[2]), int(_pend[3]))
                    if (math.hypot(mx - _px, my - _py) <= _tol
                            and _sc_now >= _psc - 0.08):
                        _cnt = _pc
                _cnt += 1
                if _cnt >= _conf_need:
                    # 连续这么多帧都指向同一处 -> 采信
                    self._pending_fix = None
                else:
                    # 还不够 -> 只记下 (帧数一起记), 这一拍不采信
                    self._pending_fix = (mx, my, _sc_now, _cnt, self._fix_seq)
                    self.global_held += 1
                    self.lost += 1
                    self.mode = "lost"
                    self.score = 0.0
                    self._log_row(time.monotonic() - float(self.fix_t or 0.0),
                                  ok=False, mode="held", score=_sc_now,
                                  margin=0.0, cand=round(float(_sc_now), 4),
                                  lost_before=int(self.lost))
                    if not getattr(self, "_held_logged", False):
                        self._held_logged = True
                        self.log("全图搜索指向一处**离得很远**的位置 (%.0f 图素), "
                                 "正在确认 (%d/%d 帧) —— 确认前位置停在原处, "
                                 "不会乱跳。" % (_far, _cnt, _conf_need))
                    if self._trk is not None:
                        try:
                            self._trk.finish(None, self._est_blocked)
                            self.pred_map = (float(self._trk.est.x[0]),
                                             float(self._trk.est.x[1]))
                            self._est_out = None
                        except Exception:
                            self._trk = None
                    return None
        self._fix_seq += 1
        self._pending_fix = None      # 位置被采信 -> 待确认状态清掉
        # 传送门限: 位移超过"最大速度 × 时间"若干倍, 这一帧不接受 (下一帧全局重锁)。
        if self.last_map is not None and dt > 1e-3:
            jump = math.hypot(mx - self.last_map[0], my - self.last_map[1])
            allow = _f(self.st, "locate_max_speed_px_s", 900.0) * dt * 3.0 + 8.0
            if jump > allow:
                if self._trk is not None:
                    try:
                        # global=True: 先验作废, 在这个观测上重新起一条航迹
                        # (保留 35% 速度)。传送/复活/读图走的正是这条路。
                        self._trk.finish({"x": mx, "y": my,
                                          "score": float(hit.get("score", 0.0)),
                                          "margin": float(hit.get("margin", 0.0)),
                                          "global": True}, self._est_blocked)
                        self.pred_map = (float(self._trk.est.x[0]),
                                         float(self._trk.est.x[1]))
                        self._est_out = None
                    except Exception:
                        self._trk = None
                self.mode = "teleport"
                self.last_map = (mx, my)
                self.last_live = self.mf.map_to_live(mx, my)
                self.vel = (0.0, 0.0)
                self.lost = 0
                self._rejects = []
                self.score = float(hit.get("score", 0.0))
                self.fix_t = time.monotonic()
                return {"map": (mx, my), "live": self.last_live,
                        "score": self.score, "mode": "teleport", "weak": weak,
                        "margin": float(hit.get("margin", 0.0)),
                        "scale": float(hit.get("scale", self.mf.scale)),
                        "center_off": tuple(hit.get("center_off") or (0.0, 0.0)),
                        "heading_est": head_est, "teleport": True,
                        "est": self._est_snap()}

        # ── 观测过门 + 融合 ────────────────────────────────────────────────
        # 老的分数门已经在上面把过关了 (它编码的是"这张图正常能拿多少分"这类
        # 现场知识, 不能丢); 这里再加两道**几何/统计**的门, 以及"两边都不可靠时
        # 按不确定性加权"。被挡下来的那一拍绝不拿来当位置 —— 这正是
        # 「获取角色当前位置」返回一个假坐标的那条路。
        if self._trk is not None:
            _o = None
            try:
                _o = self._trk.finish({
                    "x": mx, "y": my,
                    "score": float(hit.get("score", 0.0)),
                    "margin": float(hit.get("margin", 0.0)),
                    "global": bool(hit.get("mode") == "global"),
                }, self._est_blocked)
            except Exception as _e:
                self._trk = None
                self.log("序贯状态估计运行中出错, 已退回旧行为: %s" % _e)
            if _o is not None:
                if not _o["fresh"]:
                    # **被门挡下 != 跟丢**。跟丢是"我不知道自己在哪", 该退全局搜索;
                    # 被门挡下是"我端着先验、只是不信这一拍" —— 拿它去涨 lost, 会
                    # 把本地跟踪一脚踢进全局搜索, 而全局搜索在"捕捉框画大了"那种
                    # 现场本来就不可靠 (合成回归里「大框」两条断言就是这么挂的:
                    # 本地明明还有先验, 却被推到全局, 捞回一个错位置)。
                    # 所以这里**不动 lost**: 本地继续打, 由估计器自己决定什么时候
                    # 真的算丢 (state=lost -> need_global) 才升级。
                    self.gated_count += 1
                    if _o["need_global"]:
                        self.lost += 1
                    self.mode = "lost" if _o["need_global"] else self.mode
                    self.score = float(hit.get("score", 0.0))
                    self.pred_map = (float(_o["x"]), float(_o["y"]))
                    self._est_out = None
                    if not self._est_note:
                        self._est_note = True
                        self.log("⚠ 有定位候选被序贯估计的门挡下 (%s, 偏离预测 "
                                 "%.0fpx): 这一拍是误配时属于正常; 若持续出现且"
                                 "位置确实对不上, 请把 est_enable 设为 0 对照一次。"
                                 % (_o["reason"],
                                    float(_o["event"].get("d_phys") or 0.0)))
                    return None
                mx, my = float(_o["x"]), float(_o["y"])
                self._est_out = _o

        if self.last_map is not None and dt > 1e-3:
            vx = (mx - self.last_map[0]) / dt
            vy = (my - self.last_map[1]) / dt
            a = 0.4
            self.vel = (self.vel[0] + (vx - self.vel[0]) * a,
                        self.vel[1] + (vy - self.vel[1]) * a)
        self.last_map = (mx, my)
        self.last_live = self.mf.map_to_live(mx, my)
        self.pred_map = (mx + self.vel[0] * dt, my + self.vel[1] * dt)
        self.lost = 0
        # 日志里要记"这一拍之前连丢了几拍" —— 所以趁 lost 还没被清零先留一份副本。
        lost_before = int(lost_kept)
        self._rejects = []
        self.mode = str(hit.get("mode") or "track")
        self.score = float(hit.get("score", 0.0))
        self.margin = float(hit.get("margin", 0.0))
        self.fix_t = time.monotonic()
        _uniq = {}
        try:
            for _k in ("uniq_n", "uniq_n_far", "uniq_n80", "cand_n", "ambiguous"):
                if _k in hit:
                    _uniq[_k] = hit[_k]
        except Exception:
            _uniq = {}
        # ⚠ update() 的签名是 (frame_bgr, dt, heading) —— **没有 t**。日志的时间轴
        # 用"距上次成功定位的秒数" (fix_t): 它至少单调, 且不依赖真实时钟 ——
        # 离线回放台里混进真实时钟会让日志的先后顺序乱掉。
        self._log_row(time.monotonic() - float(self.fix_t or 0.0),
                      ok=True, mode=self.mode, x=round(mx, 2), y=round(my, 2),
                      score=round(self.score, 4),
                      margin=round(self.margin, 4),
                      cand=round(float(self.cand_score), 4),
                      weak=bool(weak), lost_before=int(lost_before),
                      pyr=int(getattr(self, "pyr_global_used", 0)), **_uniq)
        sc0 = self.score
        self._good_score = (sc0 if self._good_score <= 1e-6
                            else self._good_score + (sc0 - self._good_score) * 0.20)
        # 全局匹配给出明显不同的比例 -> 标定本身可能不准, 如实报出来。
        scale = float(hit.get("scale", self.mf.scale) or self.mf.scale)
        # **量出来的比例和存下来的标定差得多 -> 必须说出来** (只说一次, 免得刷屏):
        # 位置本身按匹配走 (准的), 但"实时像素 -> 地图像素"的设定 (收尾半径、
        # 贴墙余量这些) 仍按标定换算 —— 差得越多, 那些数就越离谱。现场表现是
        # "起点/落点和真实位置对不上", 而地图上看不出是谁错了。
        try:
            _diff = abs(math.log(max(1e-6, scale) / max(1e-6, float(self.mf.scale))))
            if scale > 0.03 and _diff > 0.08:
                if not getattr(self, "_scale_warned", False):
                    self._scale_warned = True
                    self.log("⚠ 匹配量出的比例 %.3f 与地图标定 %.3f 不一致: "
                             "位置按匹配走 (准), 但收尾半径等设定仍按标定换算 —— "
                             "请到「③ 地图编辑」重新对齐 (或用「自动对齐」)"
                             % (scale, float(self.mf.scale)))
            else:
                self._scale_warned = False
        except Exception:
            pass
        if _b(self.st, "adopt_scale") and scale > 0.03:
            try:
                if abs(math.log(scale / self.mf.scale)) > 0.08:
                    self.mf.align["scale"] = scale
                    self.mf.scale = scale
                    self.log("按匹配结果修正比例 -> %.3f" % scale)
            except Exception:
                pass
        return {"map": (mx, my), "live": self.last_live, "score": self.score,
                "mode": self.mode, "weak": weak,
                "margin": self.margin, "scale": scale,
                # center_off 必须一路带出去: "角色在帧内哪儿"要用它把"模板中心"
                # 换算成"帧中心", 中途丢了角色位置就整体偏掉裁剪掉的那半圈。
                "center_off": tuple(hit.get("center_off") or (0.0, 0.0)),
                "heading_est": head_est, "teleport": False,
                "est": self._est_snap()}

    # ------------------------------------------------------------------
    @staticmethod
    def trim_dead_border(gray, max_frac: float = 0.30):
        """裁掉四周"没有内容"的边, 返回 (裁剪图, x0, y0)。

        捕捉框是用户手画的: 比小地图大一圈、压到 HUD 背景、或者地图走到边界出现
        一片虚空, 都是常态。这些像素与地图上任何位置都对不上 —— 留在模板里不只是
        把分数压低, 还会把相关峰**整体拽偏** (多出来的那一条会去找地图上另一处
        相似的结构), 现场表现就是"角色明明看得见, 定位却甩出去几十像素"。

        判据要两个一起用, 缺一个都会误判:
          * **比整张帧平得多** (标准差远小于全帧) —— 只有"平"这一条不够: 一堵
            素色墙也很平, 但那是有内容的;
          * **灰度与全帧中位数明显不同** —— 虚空的底色/黑边天然与地图内容分得开,
            而有内容的素色区域通常就在整体色调附近。
        再加上两侧上限 30%、剩至少 24px, 最坏情况也只是模板小一圈 (位置仍然由
        center_off 补偿, 不会偏)。
        """
        try:
            h, w = gray.shape[:2]
            if h < 32 or w < 32:
                return gray, 0, 0
            gstd = float(gray.std())
            gmed = float(np.median(gray))
            thr = max(2.5, 0.30 * gstd)

            def dead(line):
                return (float(line.std()) <= thr
                        and abs(float(line.mean()) - gmed) >= 10.0)

            mx = int(w * max_frac)
            my = int(h * max_frac)
            x0, y0, x1, y1 = 0, 0, w, h
            while x0 < mx and dead(gray[:, x0]):
                x0 += 1
            while (w - x1) < mx and dead(gray[:, x1 - 1]):
                x1 -= 1
            while y0 < my and dead(gray[y0, :]):
                y0 += 1
            while (h - y1) < my and dead(gray[y1 - 1, :]):
                y1 -= 1
            if (x1 - x0) < 24 or (y1 - y0) < 24:
                return gray, 0, 0
            if x0 == 0 and y0 == 0 and x1 == w and y1 == h:
                return gray, 0, 0
            return gray[y0:y1, x0:x1], x0, y0
        except Exception:
            return gray, 0, 0

    # 「模板该取多大」的候选: 每边裁掉的比例。
    # 现场最要命的一种输入是**捕捉框比小地图大一圈** —— 多出来的那一圈是实时 3D
    # 画面 (草地在动、水在流), 它和地图上任何位置都对不上, 于是局部跟踪必然过不了
    # 阈值, 每帧都退化成全局搜索: 位置在图上乱跳、分数只有 0.5 上下, 而且每次都慢
    # 一个数量级。实测 (真机《剑灵》): 精确框住小地图 -> 0.808 纹丝不动; 四周各多
    # 25px -> 掉到 0.58 且每帧全图重搜。把那一圈裁掉, 分数立刻回到 0.8。
    # 候选从"不裁"排到"只留中心"; 分数接近时**优先选裁得少的** —— 裁得越多模板
    # 越小, 越容易碰巧得高分。
    CROP_STEPS = (0.0, 0.06, 0.10, 0.14, 0.19, 0.25, 0.32)

    def _template(self, gray, scale_mul: float = 1.0, frac: float = 0.0,
                  kind: str = "lp"):
        """实时帧 -> 地图尺度的模板 (frac = 每边再裁掉的比例, kind = 匹配通道)。

        返回 (模板, (tw, th), (cox, coy)):
          * 自备图的 1 个图素对应 scale 个实时像素, 所以模板必须**除以 scale**
            才能与地图同尺度。早期只往"放大自备图"一个方向找, 于是最常见的
            "地图比小地图更缩略"永远匹配不上 —— 不报错, 只给一个 0.0x 的分数。
          * (cox, coy) 是模板中心相对**帧中心**的偏移 (实时像素)。裁剪之后两者
            不再重合, 而"角色在帧内哪儿"要靠这个差值算 —— 漏掉它, 角色位置就
            整体偏掉裁剪掉的那半圈, 从地图上完全看不出来。
        """
        crop, dx, dy = self.trim_dead_border(gray)
        if crop is None:
            crop, dx, dy = gray, 0, 0
        # 再按候选比例对称裁一圈 (捕捉框画大了时, 这一刀就是"能不能定位到"的分水岭)。
        sx = int(round(crop.shape[1] * max(0.0, float(frac))))
        sy = int(round(crop.shape[0] * max(0.0, float(frac))))
        if sx > 0 or sy > 0:
            sub = crop[sy:crop.shape[0] - sy, sx:crop.shape[1] - sx]
            if sub is None or sub.shape[0] < 24 or sub.shape[1] < 24:
                return None, None, (0.0, 0.0)
            crop = sub
        fh, fw = crop.shape[:2]
        # scale_mul: 旋转粗扫在降采样一半的帧上做, 它的"1 图素"只有半个实时像素,
        # 模板尺度必须跟着改, 否则模板与地图不同尺度 —— 表现是"所有角度都低分"。
        s = max(1e-6, float(self.mf.scale) * max(0.05, float(scale_mul)))
        tw = int(round(fw / s))
        th = int(round(fh / s))
        if tw < 12 or th < 12:
            return None, None, (0.0, 0.0)
        try:
            interp = cv2.INTER_AREA if s > 1.0 else cv2.INTER_CUBIC
            tpl = cv2.resize(crop, (tw, th), interpolation=interp)
            if kind == "bp":
                # 半透明通道: **两侧同一条带通、同一套 σ**。只有滤波器完全一样,
                # 分数才是"两幅图共有的结构", 而不是"谁比谁更糊"。
                # σ 是**地图像素** (模板已经缩到地图尺度了) —— 老实现那个
                # 1.2/s 是"实时像素"尺度的模糊, s≠1 时两侧根本不在一个尺度上。
                _bp = core._bandpass(tpl, MINI_BP_LO, MINI_BP_HI)
                tpl = np.ascontiguousarray(
                    (_bp if _bp is not None else tpl).astype(np.float32))
            else:
                tpl = cv2.GaussianBlur(tpl, (0, 0), max(0.8, 1.2 / max(1.0, s)))
            cox = (dx + sx + fw / 2.0) - gray.shape[1] / 2.0
            coy = (dy + sy + fh / 2.0) - gray.shape[0] / 2.0
            return tpl, (tw, th), (float(cox), float(coy))
        except Exception:
            return None, None, (0.0, 0.0)

    def _match_local(self, gray, dt: float, radius_scale: float = 1.0,
                     scale_mul: float = 1.0, frac: float = 0.0,
                     min_score: float = None, kind: str = None,
                     radius_override: float = None):
        """在**预测位置附近**的窗口里做一次模板匹配。

        gray 是"已经处理成北朝上、且与地图同尺度待匹配"的那张图; 旋转小地图那
        条路径会先把画面转到候选角度再调进来。窗口半径带 radius_scale: 画面刚转
        过的时候预测位置本身就不准, 窗口必须放大 (否则真位置落在窗外, 于是
        "转到哪个角度都对不上")。
        """
        kind = str(kind or self.match_kind or "lp")
        self.kind_probes += 1
        tpl, (tw, th), (cox, coy) = self._template(gray, scale_mul, frac, kind)
        if tpl is None:
            return None
        cx, cy = self.pred_map if self.pred_map else self.last_map
        if radius_override is not None:
            # 序贯状态估计给的是**绝对半径** (= k × 位置标准差)。自信时它比下面
            # 那个"0.55 × 模板边长"小得多 —— matchTemplate 的开销正比于窗口面积,
            # 窗口小一半就是少一半像素; 而且窗口越小越不容易把"另一块长得像的
            # 地方"框进来。不确定时协方差自己长大, 窗口跟着放大。
            # 老的那个 radius_scale 被 max(1.0, ...) 焊死在"只能放大"上, 所以
            # 走它永远省不下来 —— 这就是为什么要单独一个参数。
            rad = max(8.0, float(radius_override))
        else:
            rad = max(24.0, _f(self.st, "locate_search_scale", 0.55)
                      * float(min(tw, th))) * max(1.0, float(radius_scale))
        x0 = int(max(0, math.floor(cx - tw / 2.0 - rad)))
        y0 = int(max(0, math.floor(cy - th / 2.0 - rad)))
        x1 = int(min(self.mf.map_w, math.ceil(cx + tw / 2.0 + rad)))
        y1 = int(min(self.mf.map_h, math.ceil(cy + th / 2.0 + rad)))
        if x1 - x0 < tw + 2 or y1 - y0 < th + 2:
            return None
        win = self._map_for(kind)[y0:y1, x0:x1]
        if kind == "bp":
            # 带通那条通道两侧都是 float32 —— 混着 uint8 交给 matchTemplate 会
            # 直接抛异常 (而异常会被下面的 except 吞掉, 表现为"这条通道永远没分")。
            win = np.ascontiguousarray(win.astype(np.float32))
            tpl = np.ascontiguousarray(tpl.astype(np.float32))
        # 半透明通道: 把帧中央的角色图标挖掉再比 (底图上没有它)。
        mask = self._icon_mask((th, tw)) if kind == "bp" else None
        scores = None
        if mask is not None:
            scores = core.match_ncc_masked(win, tpl, mask)
        if scores is None:
            try:
                scores = cv2.matchTemplate(win, tpl, cv2.TM_CCOEFF_NORMED)
            except Exception:
                return None
        if scores is None or not scores.size:
            return None
        scores = np.nan_to_num(scores, nan=-1.0, posinf=-1.0, neginf=-1.0)
        _mn, mx, _mnl, mxl = cv2.minMaxLoc(scores)
        _ms = (_f(self.st, "locate_min_score", 0.45) if min_score is None
               else float(min_score))
        if float(mx) < _ms:
            return None
        # 唯一性: 把冠军峰周围挖掉看亚军。两个峰一样高 = 图上有一模一样的两处,
        # 这时候任何答案都是猜的。
        bx, by = int(mxl[0]), int(mxl[1])
        sep = max(8, int(0.12 * min(scores.shape[0], scores.shape[1])))
        tmp = scores.copy()
        tmp[max(0, by - sep):by + sep + 1, max(0, bx - sep):bx + sep + 1] = -1.0
        second = float(tmp.max()) if tmp.size else -1.0
        sx, sy = core._subpixel_peak(scores, bx, by) if hasattr(core, "_subpixel_peak") \
            else (float(bx), float(by))
        return {"x": float(x0) + float(sx) + tw / 2.0,
                "y": float(y0) + float(sy) + th / 2.0,
                "score": float(mx), "margin": float(mx) - second,
                "scale": float(self.mf.scale), "center_off": (cox, coy),
                "frac": float(frac), "kind": kind}

    def _score_at_map(self, gray, map_xy, dt: float = 0.0, frac: float = 0.0,
                      kind: str = None, radius: float = 6.0):
        """给一个**候选位置**打分 —— 用的就是跟踪那条路的同一套打分代码。

        为什么要单独一个方法 (而不是复用 _match_local 的默认行为):
        _match_local 的窗口是**围着预测位置**开的。要"给外部给的候选打分",
        就得把预测临时挪到那个候选上、并且把窗口收到最小 (否则打出来的分
        其实是"窗口里最好的那一处", 而不是"这个候选本处是多少分")。

        **状态保护**: pred_map 用完必须还原 —— 它同时被跟踪、遥测、显示三处
        读, 被这里改坏会表现成"莫名其妙跳到别处", 而那种 bug 极难查。
        """
        if gray is None or map_xy is None or cv2 is None:
            return None
        _saved = self.pred_map
        try:
            # **入参就是地图像素** —— 不要在这里再做 live->map 的换算。
            # 早先这一版收的是"实时坐标", 于是要把金字塔的结果乘 scale 再除回来,
            # 一次往返就把坐标送出了地图范围 (实测 449 > 401), 候选全被下面的
            # 边界检查丢掉, 而外面只看到"短名单是空的"。
            # 现在只有一条规矩: 进这个函数的坐标 = 与 _match_local 返回的同一套。
            mx, my = float(map_xy[0]), float(map_xy[1])
            if not (math.isfinite(mx) and math.isfinite(my)):
                return None
            if not (0.0 <= mx <= float(self.mf.map_w)
                    and 0.0 <= my <= float(self.mf.map_h)):
                return None
            self.pred_map = (float(mx), float(my))
            # ⚠ **min_score 必须放开**: _match_local 默认会在内部按
            # locate_min_score (0.45) 提前否掉"分数不够"的候选并返回 None。
            # 而这里的任务是"给这个候选打分", 接不接受是调用方的事 ——
            # 用接受门来打分, 结果是"分数低的候选直接消失", 短名单永远是空的
            # (实测: 明明金字塔给出的候选离真值只有 24px, 却一个都拿不到分)。
            return self._match_local(gray, dt, frac=frac, kind=kind,
                                     min_score=-1.0,
                                     radius_override=max(2.0, float(radius)))
        except Exception:
            return None
        finally:
            self.pred_map = _saved

    def _pyramid_shortlist(self, gray, frac: float = 0.0, kind: str = None,
                           topk: int = 5):
        """金字塔粗搜给出的候选短名单, 逐个用 _score_at 打分。

        **开关**: locate_pyramid_global (默认 0/关)。理由与 est_enable 同一套 ——
        这是"重锁"这条路上的行为改变, 必须让用户能自己对照一次再决定。

        返回 [{**hit, "shortlist_rank": i}] 或 [] (任何一步出问题都返回 [], 
        调用方据此回退到原来那条全图搜索的路径)。
        """
        if not self._pyramid_on() or gray is None or ppyr is None:
            return []
        try:
            _sc = float(self.mf.scale or 1.0)
            if _sc <= 0.03:
                _sc = 1.0
            # 比例先验: 用户标定过一次 (或上次匹配成功过) 就只有它附近说得通。
            # 不给阶梯就是"盲搜", 那是「自动对齐」那一步的事, 不该在每帧的重锁里做。
            _scales = [_sc / 1.18, _sc, _sc * 1.18]
            # **金字塔给的是地图像素坐标** (见 shortlist_map_xy 的说明: 那一版
            # 乘了 scale 当实时坐标用, 结果候选全跑到地图外被静默丢掉)。
            cands = ppyr.shortlist_map_xy(
                self.map_gray, gray, scales=_scales,
                level=int(_f(self.st, "locate_pyramid_level", 3)),
                topk=max(1, int(topk)),
                blob=getattr(self, "_map_pyr", None))
            if not cands:
                self.log("金字塔粗搜这一次没给出候选 (按回退处理)")
                return []
            out = []
            # shortlist_map_xy 给的是 (map_x, map_y, **粗搜分数**) 三元组 ——
            # 少解一个值就会 ValueError, 而它会被下面的 except 吞成"空短名单"。
            for i, cand in enumerate(cands[:3]):
                try:
                    mx, my = float(cand[0]), float(cand[1])
                except Exception:
                    continue
                h = self._score_at_map(gray, (mx, my), frac=frac, kind=kind)
                if h is None:
                    continue
                h["shortlist_rank"] = int(i)
                h["mode"] = "global"
                # 记下"金字塔当时给这个候选多少分" —— 与精评分一起看, 才知道
                # 粗搜的分数能不能当置信度用。
                try:
                    h["coarse"] = float(cand[2])
                except Exception:
                    pass
                out.append(h)
            out.sort(key=lambda d: -float(d.get("score", 0.0)))
            if not out:
                self.log("金字塔粗搜给出的 %d 个候选一个都没打上分 (按回退处理)"
                         % len(cands))
            return out
        except Exception as _pe:
            # 这里**必须把原因说出来**: 静默 return [] 会让"开关开着但一次都没用上"
            # 变成一桩无头案 (前面调坐标那几次就是这么被吞掉的)。
            self.log("金字塔粗搜取候选时出错, 按回退处理: %r" % (_pe,))
            return []

    def _pyramid_on(self) -> bool:
        """locate_pyramid_global 的解析 (容忍 0/1/字符串, 缺键按关)。"""
        try:
            v = (self.st or {}).get("locate_pyramid_global", 0)
        except Exception:
            return False
        if isinstance(v, str):
            return v.strip().lower() in ("1", "true", "yes", "on", "是", "开")
        try:
            return float(v) > 0.0
        except Exception:
            return False

    # ------------------------------------------------------------------
    def _accept_score(self, hit) -> bool:
        """这一拍的分数够不够格当"我知道自己在哪儿"。

        **没建立起"正常水平"时不能一律收下**: 全局搜索的接受门是
        locate_global_min_score (0.34) —— 那是"跟丢一阵之后重新捞回来"用的低门,
        拿它当"知道自己在哪儿"就会把一次 0.36 的**误配**当成当前位置:
          * ③ 页「获取角色当前位置」会给一个假坐标 (现场: 获取到的位置和真实位置
            完全不在一个地方);
          * 回放会把整条路线建在这个假起点上 (现场: 一路乱走)。
        所以冷启动 (以及"一直没认准"的时候) 一律用**严格门限** locate_min_score
        (0.45, 就是④页那个「最小匹配分」) 兜底; 用户认不准自己的地图时, 该动的是
        那个设定或先做一次地图匹配, 而不是让程序猜。
        """
        try:
            sc = float(hit.get("score", 0.0))
        except Exception:
            return False
        if self._good_score <= 0.55:
            return sc >= _f(self.st, "locate_min_score", 0.45)
        return sc >= 0.72 * self._good_score

    def _note_reject(self, hit) -> None:
        """记下这一拍被门限否掉的候选 —— 下一拍要拿它做"多帧确认"。"""
        try:
            self._rejects.append((float(hit.get("x", 0.0)),
                                  float(hit.get("y", 0.0)),
                                  float(hit.get("score", 0.0))))
            if len(self._rejects) > 6:
                del self._rejects[:-6]
        except Exception:
            pass

    def _accept_weak(self, hit) -> bool:
        """分数没过门, 但**连续几拍都指向同一处** -> 收下 (④ 的放宽档)。

        为什么需要它: 半透明小地图上"对的位置"分数天然偏低 (实测底层透出 45%
        时, 现役预处理在真位置只有 0.40, 已经在 locate_min_score=0.45 这道门
        下面)。冷启动时 _good_score 还没建立, 于是一帧都收不下, 程序永远停在
        "没定位到" —— 现场就是"回放整个瘫痪"。

        为什么不能直接把门调低: 低分误配正是引擎最怕的东西 (一次 0.58 的误配
        会把 0.80 的稳定跟踪顶掉, 起点一错整条路线就换一条)。所以这里要的是
        **多帧一致性**: 最近被否掉的候选里必须有 locate_relax_need 个落在同一处
        (locate_relax_agree_px 以内)、且分数不比这一拍低。两拍/三拍各自独立地
        认到同一个错地方的概率, 比一拍小得多。

        已经建立起"正常水平"(_good_score > 0.55) 时**不启用**: 那时低分就是真错,
        该做的是重新全图搜索, 而不是把门限往下挪。
        locate_relax_frac = 0 可以整条关掉。
        """
        try:
            frac = _f(self.st, "locate_relax_frac", 0.80)
            if frac <= 0.0:
                return False
            if self._good_score > 0.55:
                return False
            sc = float(hit.get("score", 0.0))
            if sc < _f(self.st, "locate_min_score", 0.45) * float(frac):
                return False
            tol = max(2.0, _f(self.st, "locate_relax_agree_px", 18.0))
            need = max(1, _i(self.st, "locate_relax_need", 2))
            x, y = float(hit.get("x", 0.0)), float(hit.get("y", 0.0))
            agree = 0
            for (px, py, ps) in self._rejects[-4:]:
                if math.hypot(x - px, y - py) <= tol and sc >= float(ps) - 0.05:
                    agree += 1
            if agree < need:
                return False
            if not self._relax_logged:
                self._relax_logged = True
                self.log("⚠ 匹配分一直上不去 (%.2f, 门限 %.2f): 连续 %d 拍指向同一处, "
                         "按「小地图半透明」这条通道收下了。若位置不对, 请到"
                         "「① 构建捕捉器」确认那个勾选, 或调高「定位最低分数」。"
                         % (sc, _f(self.st, "locate_min_score", 0.45), agree + 1))
            return True
        except Exception:
            return False

    def _locate_best_crop(self, gray, dt: float, radius: float = None):
        """在若干"模板该裁多少"的候选里挑一个最好的 (局部跟踪)。

        radius 非 None 时用它当**绝对**搜索半径 (序贯状态估计给的), 否则用老的
        locate_search_scale × 模板边长。

        顺序是"先试上次认下来的那一刀", 只有它不过关时才重新扫一遍全部候选 ——
        捕捉框一旦确定就不会变, 稳定之后每帧只多花一次匹配的钱。
        """
        steps = [self.crop_frac] + [s for s in self.CROP_STEPS
                                    if abs(s - self.crop_frac) > 1e-6]
        # 两条通道 (不透明时只有 lp 一条): 先试上次赢的那条。稳定态因此仍然
        # **只花一次匹配** —— 另一条只在它不过关时才试, 与"记住那一刀"同理。
        kinds = self._kinds()
        floor = _f(self.st, "locate_min_score", 0.45)
        # 记住的那一刀只要**依然很好**就直接用, 不扫其它候选 (稳定态只花一次匹配)。
        # 前提是**已经建立起"正常水平"**(_good_score): 还没建立时一律老老实实
        # 把所有候选扫一遍 —— 否则第一拍会拿"整帧(含外圈 3D 画面)"那个 0.5 出头
        # 的结果直接收工, 位置偏出几十像素, 而且这一刀会被记住, 后面一直偏。
        first = self._match_local(gray, dt, frac=self.crop_frac, kind=kinds[0],
                                  radius_override=radius)
        if first is not None and self._good_score > 0.55:
            sc0 = float(first.get("score", 0.0))
            if sc0 >= max(floor * 1.10, 0.90 * self._good_score):
                self.crop_probes += 1
                return first
        cands = []
        for frac in steps:
            for kind in kinds:
                if abs(frac - self.crop_frac) < 1e-6 and kind == kinds[0]:
                    continue            # 上面已经算过这一格, 不重复花这份钱
                self.crop_probes += 1
                h = self._match_local(gray, dt, frac=frac, kind=kind,
                                      radius_override=radius)
                if h is None:
                    continue
                sc = float(h.get("score", 0.0))
                if sc >= floor:
                    cands.append((sc, float(frac), h))
        # 第一格也要参与比较: 它只是"没到稳定态的收工线", 不等于它最好。
        if first is not None and float(first.get("score", 0.0)) >= floor:
            cands.append((float(first.get("score", 0.0)),
                          float(self.crop_frac), first))
        if not cands:
            return None
        # 在"分数接近最高"的那一批里挑**裁得最少**的: 分数并列时模板越大越可信
        # (裁得越多越容易碰巧得高分), 但外圈还留着 3D 画面时分数会明显偏低 ——
        # 所以只要差得不多就宁可多裁, 差得多才选大模板。
        # 同一刀上再优先**上次赢的那条通道**: 两条通道分数接近时来回换, 位置会在
        # 两条通道各自的峰之间跳 (相差几个像素) —— 那不是精度, 是抖动。
        top = max(c[0] for c in cands)
        near = [c for c in cands if c[0] >= top - 0.02]
        near.sort(key=lambda c: (c[1],
                                 0 if c[2].get("kind") == self.match_kind else 1))
        self.crop_frac = near[0][1]
        self.match_kind = str(near[0][2].get("kind") or self.match_kind)
        return near[0][2]

    def _global_best_crop(self, gray):
        """全图多尺度搜索; 同样先试记住的那一刀, 不行再逐个候选试。

        全图搜索本身是"帧 × 比例阶梯"的开销, 再乘以候选数会很贵, 所以这里
        **一命中就收手**, 而且第一刀就是上次认下来的那个 —— 正常情况下只跑一次。
        """
        steps = [self.crop_frac] + [s for s in self.CROP_STEPS
                                    if abs(s - self.crop_frac) > 1e-6]
        # ── 金字塔那条近路 (locate_pyramid_global=1 才走) ────────────────────
        # 先让金字塔给出"大概在哪几处", 再用**同一套打分**逐个量, 谁高用谁。
        # 它比"逐档全图 matchTemplate"省一个数量级, 而且顺带把"有几个地方一样像"
        # 这个信息带出来了 (候选不止一个)。
        # **任何异常/空表都直接回退**到下面的老路径 —— 这条近路不值得让整条链
        # 因为一个新模块挂掉。
        if self._pyramid_on() and ppyr is not None:
            try:
                if self._map_pyr is None:
                    self._map_pyr = ppyr.build_map_pyramid(self.map_gray, 5)
                    if not self._pyr_logged:
                        self._pyr_logged = True
                        self.log("金字塔粗搜已启用 (locate_pyramid_global=1): "
                                 "重锁先粗搜 %d 层再逐候选精评。"
                                 % max(0, len(self._map_pyr or []) - 1))
                _kind = self._kinds()[0]
                short = self._pyramid_shortlist(gray, frac=self.crop_frac,
                                                kind=_kind, topk=5)
                if short:
                    top = max(float(h.get("score", 0.0)) for h in short)
                    near = [h for h in short
                            if float(h.get("score", 0.0)) >= top - 0.02]
                    # 与 _locate_best_crop 同一条规矩: 分数接近时优先
                    # **"上次赢的那条通道" + 裁得最少的那一刀**, 避免在两条通道
                    # 各自的峰之间来回跳 (那不是精度, 是抖动)。
                    near.sort(key=lambda h: (
                        0 if str(h.get("kind")) == self.match_kind else 1,
                        float(h.get("frac", 0.0))))
                    best = dict(near[0])
                    self.crop_frac = float(best.get("frac", self.crop_frac))
                    self.match_kind = str(best.get("kind") or self.match_kind)
                    self.crop_probes += len(short)
                    # 计数器: "开了开关其实一直在回退"从外面看不出来, 而这两种
                    # 情况的结论完全相反 (前者是金字塔在工作, 后者是它一直失败)。
                    self.pyr_global_used += 1
                    return best
            except Exception as _e:
                self.log("金字塔粗搜这一步出错, 已回退到原来的全图搜索: %s" % _e)
        for frac in steps:
            self.crop_probes += 1
            h = self._match_global(gray, frac)
            if h is None:
                continue
            self.crop_frac = float(frac)
            return h
        return None

    def _match_global(self, gray, frac: float = 0.0):
        if self.map_bgr is None or not hasattr(core, "locate_map_multiscale"):
            return None
        oh, ow = gray.shape[:2]
        crop, dx, dy = self.trim_dead_border(gray)
        if crop is None:
            crop, dx, dy = gray, 0, 0
        sx = int(round(crop.shape[1] * max(0.0, float(frac))))
        sy = int(round(crop.shape[0] * max(0.0, float(frac))))
        if sx > 0 or sy > 0:
            sub = crop[sy:crop.shape[0] - sy, sx:crop.shape[1] - sx]
            if sub is None or sub.shape[0] < 24 or sub.shape[1] < 24:
                return None
            crop = sub
        try:
            bgr = cv2.cvtColor(crop, cv2.COLOR_GRAY2BGR) \
                if crop.ndim == 2 else crop
            # **比例先验只在这个先验真的量过时才给。**
            # 自备大地图没做过「地图匹配（手动对齐）」时, MapFrame.scale 只是兜底
            # 的 1.0 —— 拿它当先验, 全局搜索就只在 1.0±18% 里找, 而 M 图与实时
            # 小地图的比例常常是 2~3 倍, 于是**永远匹配不上**: 现场就是"匹配分只有
            # 0.36、获取到的位置和真实位置完全不在一个地方"。
            # 录制拼接出来的图是天然 1:1 (source=map_origin, scale 就是真的 1.0),
            # 那份先验可以照用 —— 它也是常态下的快路径。
            _prior = 0.0
            try:
                _src = str((self.mf.align or {}).get("source") or "")
                _stitched = str(getattr(self.mf.rec, "src_kind", "") or "") == "stitched"
                if _src == "align_cfg" or _stitched:
                    _prior = float(self.mf.scale)
            except Exception:
                _prior = 0.0
            hit = None
            if _prior > 0.03:
                # **先按"已知的那一档"单独搜一次, 而且要求唯一性余量够**
                # (③ 页的「获取小地图」量标定时就是这么做、也是这么验的)。
                # 为什么不能直接交给多档搜索: 它把各档候选**混在一起按分数排名**,
                # 而小模板在热闹的图上分数天然虚高 —— 真档排在第二也永远不会被
                # 看一眼 (现场: 位置对不上, 匹配分却有 0.78)。
                hit = core.locate_map_multiscale(
                    self.map_bgr, bgr,
                    scales=[_prior],
                    min_score=_f(self.st, "locate_global_min_score", 0.34),
                    min_margin=0.10,
                    scale_prior=0.0,
                    prior_xy=getattr(self, "prior_xy", None))

            if hit is None:
                hit = core.locate_map_multiscale(
                    self.map_bgr, bgr,
                    scales=None,
                    min_score=_f(self.st, "locate_global_min_score", 0.34),
                    min_margin=0.06,
                    scale_prior=_prior,
                    prior_xy=getattr(self, "prior_xy", None))
            # **先验可信时不再盲搜一遍**。
            #
            # 这一步原本无条件跑: 只要标定过, 每次全局搜索 = "按先验搜一次 +
            # 盲搜 11 档一次"。而起步要**连抓好几帧、每帧都做一次全局搜索**
            # (见 _locate_start), 于是开跑前光这一项就是 3 x 1.7s ≈ 5 秒 ——
            # 现场就是"预览和回放都要等 5~8 秒才开始规划"。
            #
            # 对照那一遍是为了防"标定过时/标错": 那时先验会把真解挡在窗外, 却
            # 给出一个分数不低的错位置 (实测 0.75, 而盲搜认对是 0.91)。所以判据
            # 用**先验自己搜出来的分数**: 分数高 = 这把尺子是对的, 不必再花那
            # 一遍; 分数不高 = 有可能标歪了, 才跑盲搜做对照。
            _trust = _f(self.st, "locate_prior_trust_score", 0.80)
            # **盲搜对照按时间节流, 不是每帧都跑 —— 这是"点了开始回放要等几秒"
            # 的主因。**
            #
            # 这一步的语义是"先验搜出来的分不高 -> 有可能标定歪了 -> 盲搜 11 档
            # 做一次对照"。可是**标定对不对是"尺子"的属性, 不是"这一帧"的属性**:
            # 起步偏偏要连抓 2~3 帧、每帧都走一次全局搜索 (见 _locate_start),
            # 于是同一把尺子在同一秒里被对照了 2~3 次, 每次都是一遍 11 档盲搜
            # (~1.5 秒), 白白多等 2~3 秒。
            #
            # 隔几秒再对照一次是安全的: 真标歪了, 之后每一拍都会重新对照并纠正,
            # 只是不再在同一瞬间重复花那 1.5 秒。
            # (`hit is None` 的兜底不受节流限制 —— 那时除了盲搜没有别的出路。)
            _gap = _f(self.st, "locate_blind_gap_s", 3.0)
            _now = time.time()
            _blind_ok = ((_now - float(getattr(self, "_blind_t", 0.0) or 0.0))
                         >= _gap)
            _need_blind = bool(_prior > 0.03 and (hit is None
                              or float(hit.get("score") or 0.0) < _trust))
            if _need_blind and hit is not None and not _blind_ok:
                _need_blind = False
            if _need_blind:
                self._blind_t = _now
                # 用了先验又不太确定, 就**再盲搜一次做对照**。
                _blind = core.locate_map_multiscale(
                    self.map_bgr, bgr,
                    scales=None,
                    min_score=_f(self.st, "locate_global_min_score", 0.34),
                    min_margin=0.06,
                    scale_prior=0.0,
                    prior_xy=getattr(self, "prior_xy", None),
                    # 对照那一遍只是"看看别的比例有没有更好的", 没必要把
                    # 整图 FFT 再跑一轮: 已经量到的那个分数就是它的参照。
                    edge_ref=float(hit.get("score") or 0.0) if hit else 0.0)
                if _blind is not None and (
                        hit is None
                        or float(_blind.get("score") or 0.0)
                        > float(hit.get("score") or 0.0) + 0.02):
                    hit = _blind
        except Exception as exc:
            self.log("全局定位失败: %r" % (exc,))
            return None
        if hit is not None:
            ch, cw = crop.shape[:2]
            # 全局搜索把"裁剪块的中心"当成了这一帧的位姿, 所以它的中心相对
            # **原帧中心**的偏移必须一起带出去 (裁剪不对称时这个值不为 0,
            # 漏掉它角色位置就整体偏掉裁掉的那半圈)。
            hit["center_off"] = (float(dx) + sx + cw / 2.0 - ow / 2.0,
                                 float(dy) + sy + ch / 2.0 - oh / 2.0)
            hit["frac"] = float(frac)
        return hit

    # ------------------------------------------------------------------
    # 小地图随角色旋转的那一类 (map_rotates)
    # ------------------------------------------------------------------
    def _match_rotating(self, gray, dt: float, heading_prior: Optional[float]):
        """旋转小地图: 位置与朝向**一起**解出来。

        这类小地图上"上 = 角色朝向", 于是角色图标恒指向上方 —— 图标的**转角**
        不含任何朝向信息, 朝向只能从"把画面转到哪个角度才和北朝上的地图对得上"
        反解出来。这正是录制期 PlayerTracker 估计 world_theta 的同一件事, 只不过
        那里是逐帧连续跟踪, 这里是离散候选。

        代价控制 (这是本模块里唯一一处"多假设"搜索, 必须封顶):
          * 粗扫在**降采样一半**的图上做;
          * 有先验时只扫 ±40° (4° 一档, 21 个候选); 没有先验才全周扫 (10° 一档);
          * 冠军角度附近再用 1° 档精修一次。
        """
        tracking = (self.last_map is not None
                    and self.lost < _i(self.st, "locate_lost_frames", 3))
        if not tracking:
            # 丢失状态先解决"在哪": 用一个粗角度做**一次**全局搜索拿到大致位置,
            # 再在它附近做角度扫描。全角度 × 全图搜索是平方级的开销, 现场会把
            # 一次定位拖成几十秒 —— 那是不能接受的。
            seed_a = (-math.degrees(float(heading_prior))
                      if heading_prior is not None else 0.0)
            seed = self._match_global(self._rotate(gray, seed_a))
            if seed is None:
                return None, None
            self.pred_map = (float(seed["x"]), float(seed["y"]))
            self.last_map = self.pred_map
            tracking = True

        if heading_prior is not None:
            # 要找的是"把画面转回北朝上所需的 cv 旋转角" r, 而角色朝向
            # heading = -r (小地图正是按 r = +heading 被转成"上 = 朝向"的)。
            prior_a = -math.degrees(float(heading_prior))
            angs = [prior_a + d for d in range(-40, 41, 4)]
        else:
            angs = [float(a) for a in range(0, 360, 10)]
        small = gray
        try:
            small = cv2.resize(gray, None, fx=0.5, fy=0.5,
                               interpolation=cv2.INTER_AREA)
        except Exception:
            small = gray

        # 粗扫只用分数挑角度 (位置与角度同时要, 但这里只需要角度)。
        best = None
        for a in angs:
            rot = self._rotate(small, float(a))
            hit = self._match_local(rot, dt, radius_scale=1.6, scale_mul=0.5)
            if hit is None:
                continue
            sc = float(hit.get("score", 0.0))
            if best is None or sc > best[0]:
                best = (sc, float(a))
        if best is None:
            return None, None
        a0 = best[1]

        # 全分辨率: 先按冠军角度拿一次结果 (这是最终要用的那一个), 再在它附近
        # 用 1° 档精修角度。粗扫那张图是半尺度的, 它的位置/偏移都不能直接用。
        hit0 = self._match_local(self._rotate(gray, a0), dt, radius_scale=1.6)
        if hit0 is None:
            return None, None
        hit0["mode"] = "track"
        for d in range(-4, 5):
            if d == 0:
                continue
            a = a0 + d
            h2 = self._match_local(self._rotate(gray, a), dt, radius_scale=1.6)
            if h2 is None:
                continue
            if float(h2.get("score", 0.0)) > float(hit0.get("score", 0.0)):
                hit0 = h2
                hit0["mode"] = "track"
                a0 = float(a)
        return hit0, core.wrap_angle(-math.radians(a0))

    @staticmethod
    def _rotate(gray, cv_deg: float):
        """按 cv2 的旋转角转一张图 (正角 = 逆时针), 并把插值出来的边界裁掉 ——
        补出来的边缘与地图的相关是纯噪声, 留着会把分数整体压低。"""
        try:
            h, w = gray.shape[:2]
            M = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), float(cv_deg), 1.0)
            rot = cv2.warpAffine(gray, M, (w, h), flags=cv2.INTER_LINEAR,
                                 borderMode=cv2.BORDER_REPLICATE)
            mx = int(w * 0.08)
            my = int(h * 0.08)
            return rot[my:h - my, mx:w - mx]
        except Exception:
            return gray


# ══════════════════════════════════════════════════════════════════════════
# 角色图标: 实时抓取 + 朝向解算
# ══════════════════════════════════════════════════════════════════════════

class IconChannel:
    """实时小地图里的角色图标: 位置 + 朝向。

    朝向为什么能算出来: 录制时是让角色**朝正北**再抠的模板, 于是"把模板转到
    与当前帧最贴合的那个角度"就是角色相对正北的转角, 也就是罗盘朝向。
    core.IconHeading 用梯度域相关 + 掩膜打分做这件事 (图标上叠着血条/队友标记时
    掩膜必须参与, 只用灰度相关会被那一块带偏)。

    工程上的三件事:
      * **先验搜索**: 有上一帧的角度时只在 ±icon_track_deg 内找, 又快又不会跳到
        镜像解 (箭头类图标正反两个方向都能对上, 全周搜索会偶尔翻 180°);
      * **局部失败就放开全画面**: 传送/读图之后先验必然是错的, 只信局部会一直
        找不着, 位置卡在旧地方;
      * **角度平滑必须在单位圆上做**: 179° 与 -179° 的算术平均是 0° (正好反向),
        单位向量平均才是 180°。
    """

    def __init__(self, icon_png: Optional[bytes], st: Dict[str, Any],
                 log: Optional[Callable[[str], None]] = None,
                 bank_dir: Optional[str] = None,
                 quads: Optional[Sequence[Any]] = None):
        """quads: [(朝向角度°, PNG 字节), ...] —— **四个朝向各抠一张**的真实形状。

        有它, 匹配器就按"实测形状 + 残余旋转"生成 360° 模板 (见 core.IconNCC 的
        anchors), 而不是拿正北那一张硬转 —— 用户的现场就是这么坏的: 那款 2D 游戏
        里箭头朝不同方向会被拉伸变形 (实测同一枚箭头 15x7 vs 9x9), 刚体旋转出来
        的模板对不上, 于是"每次都找不到角色图标"。
        """
        self.st = st
        # 统一成一个 (角度, PNG) 列表: 调用方可能给 dict {角度: 字节} 或 list。
        try:
            if isinstance(quads, dict):
                self.quads = sorted(((float(k) % 360.0, v)
                                     for k, v in quads.items() if v),
                                    key=lambda kv: kv[0])
            else:
                self.quads = [(float(q[0]) % 360.0, q[1])
                              for q in (quads or []) if q and q[1]]
        except Exception:
            self.quads = []
        self.log = log or (lambda _m: None)
        self.ic = None
        self.ok = False
        # **360° 图标库目录**: 有它就用库里那 360 张逐张比 (角度不抽稀、不现场
        # 插值), 没有才退回原来的 IconHeading。目录也可以从设置里带进来, 于是
        # 录制/编辑器/回放三条路只要都拿到同一份 st, 就不必各自记一个路径。
        try:
            _bd = bank_dir or (st or {}).get("icon360_dir")
        except Exception:
            _bd = bank_dir
        self.bank_dir = str(_bd or "")
        self.bank = False
        self.xy = None              # 帧内图标中心 (实时像素)
        # **这一拍为什么没抓到** (给人看的一句话)。界面上的"没找到角色图标"
        # 有好几种原因 (模板太小 / 分数不够 / 颜色差太多 / 重捕获被否), 而它们
        # 长得一模一样 —— 不写出来就只能靠猜。见 update 里各处置位。
        self.why = ""
        # **上一拍实测到的图标位置** (丢失时**不清零**): 小地图里角色图标相对帧心
        # 的偏移变化很慢 (只有走到地图边缘、地图不再滚动时才变), 所以"重捕获到的
        # 位置离它很远"几乎一定是认错了 —— 拿它当门限 (见 update)。
        self._last_good_xy = None
        # 偏移的**速度** (每拍变化多少实时像素): 地图走到边缘、小地图不再滚动时,
        # 图标真的会在画面里移动 —— 那是合法的。只有"与这个预测不符的跳变"才是
        # 认错了东西 (见 update 里的偏移迟滞)。
        self._off_vel = None
        self.hold_used = 0          # 被迟滞挡下、沿用上一拍偏移的次数
        # 模板很小 (掩膜像素 < TPL_MIN_PX) 时置位: 模板已按 tpl_upscale 放大过,
        # 匹配照常跑, 但"为什么可能有偏差"要能一眼看出来 (界面/日志用)。
        self.degenerate = False
        self.tpl_px = 0.0
        self.tpl_w = 0
        self.tpl_h = 0
        self.small_tpl = False
        self.tpl_upscale = 1
        self.reacquire_rejects = 0  # 重捕获被"偏移对不上"否掉的次数 (排查用)
        self.heading = None         # 罗盘角 (rad)
        self.rate = 0.0             # 罗盘角速度 (rad/s)
        self.score = 0.0
        self.last_t = None
        self._vx = 0.0
        self._vy = 0.0
        self._miss = 0
        self.last_hit_t = None     # 最近一次抓到图标的时刻 (算"丢了多久"用)
        self._good_score = 0.0     # 最近"被接受"的那些读数的分数水平
        self.rejects = 0           # 被门限否掉的次数 (现场排查朝向抖动看这个)
        # 模板的**颜色** (掩膜内的平均 BGR) 与掩膜。梯度相关天生对颜色免疫 ——
        # 一个白色箭头和一个黄色小旗子只要轮廓像, 分数就一样高。真机实测:
        # 白箭头处梯度分 0.433, 黄旗子 0.293 —— 但粗扫挑错时旗子照样会被认下来。
        # 加上颜色这一道, 两者立刻分开 (与模板的颜色距离: 真箭头 69, 旗子 142)。
        self._tpl_bgr = None
        self._tpl_mask = None
        self._tpl_mean = None
        self.color_rejects = 0
        self.color_soft_used = 0    # 颜色门全否 -> 退用最高分候选的次数
        self.ambig_rejects = 0      # 小模板 + "好几处一样像" -> 说没抓到的次数
        self.last_best_score = 0.0   # 最近一次全画面搜索里最好的分数
        self.last_color_dist = -1.0  # 最近一次颜色检查的距离 (排查用)
        # 逐像素颜色差的中位数 (遮挡档用的那一把尺子)。均值差是被压住的那块像素
        # 拽着走的, 看它只能得出"颜色不像"; 中位数才回答"是不是只有一小块不像"。
        self.last_color_med = -1.0
        # ══ YOLO 通道 (可选): 「寻路设定」里填了模型才有 ══════════════════════
        # 它给的是**位置** (一个框), 朝向要靠模板那两条老路去解 (颜色质心 /
        # 图标框附近的局部匹配)。所以:
        #   * 只有 YOLO、没有模板/图标库 -> 位置对、朝向没有 -> 与"按颜色找图标"
        #     一模一样, 3D 下会退化 (2D 不看朝向, 完全没问题);
        #   * 有模板又有 YOLO -> 位置用 YOLO (它不怕换皮/小图标), 朝向往模板上靠。
        self.tpl_ok = False           # 模板通道可用 (与 YOLO 通道彼此独立)
        self.yolo = None
        self.yolo_model = ""
        self.yolo_uses = 0            # 位置由 YOLO 给出的次数 (遥测/排查)
        self.yolo_last_score = 0.0
        self.yolo_note = ""
        self.yolo_heading_src = ""
        try:
            _ym = pyolo.model_of(st) if pyolo is not None else ""
        except Exception:
            _ym = ""
        if _ym:
            if pyolo is None:
                self.yolo_note = "YOLO 模块不可用 (pathfinder_yolo 导入失败)"
                self.log("YOLO 图标通道未启用: " + self.yolo_note)
            else:
                self.yolo_model = _ym
                self.yolo = pyolo.make_icon_finder(
                    _ym, conf=pyolo.conf_of(st), class_name=pyolo.class_of(st),
                    log=self.log)
                if self.yolo is None:
                    self.yolo_note = "模型不可用: %s" % _ym
        if not icon_png and not self.bank_dir and self.yolo is None:
            return
        # ══ 模板有多大 —— 决定要不要**放大**再匹配 (必须在造匹配器之前算出来:
        # 放大是构造参数, 造完就定了) ═════════════════════════════════════════
        # 判据是**模板自己的掩膜像素数**, 不是"它占捕捉框多少": 后者是代理量,
        # 捕捉框画大一圈占比就掉一半, 而匹配难度一点没变。现场那张 10x11 的 2D
        # 图标 (掩膜 46 像素) 就是被那条代理判据整条否掉的 —— 界面上永远"没找到
        # 角色图标", 而用户看着屏幕上那个清清楚楚的箭头。
        self.tpl_px = 0.0
        self.tpl_w = 0
        self.tpl_h = 0
        self.small_tpl = False
        self.tpl_upscale = 1
        try:
            _dec0 = core.decode_icon_template(icon_png) if icon_png else None
            if _dec0 is not None and _dec0[1] is not None:
                _msk0 = np.asarray(_dec0[1])
                self.tpl_px = float(np.count_nonzero(_msk0 > 127))
                self.tpl_h, self.tpl_w = int(_msk0.shape[0]), int(_msk0.shape[1])
            elif _dec0 is not None and _dec0[0] is not None:
                _t0 = np.asarray(_dec0[0])
                self.tpl_px = float(_t0.size)
                self.tpl_h, self.tpl_w = int(_t0.shape[0]), int(_t0.shape[1])
        except Exception:
            self.tpl_px = 0.0
        if 0.0 < self.tpl_px < float(self.TPL_MIN_PX):
            self.small_tpl = True
            # ⚠ **不要把模板放大来"补救"** (试过, 是错的): 放大之后模板的**空间
            # 尺度**也变了 —— 30x33 的模板再也对不上屏幕上那个 10x11 的箭头, 分数
            # 反而更低。小模板真正的问题是**数值**: 窗口方差项在 float32 下会因
            # 灾难性相消变成负数/被低估, 于是平坦处的分数被抬到 1.0 以上 (实测
            # 1.135)。那一条在 core.IconNCC._prep 里修 (整帧先去均值), 这里只
            # 需要**如实报出来**给人看 (界面/日志/遥测)。
            self.tpl_upscale = 1
        try:
            self.ic = core.make_icon_matcher(
                icon_png, self.bank_dir,
                min_score=_f(st, "icon_min_score", 0.30),
                settings=st, verbose_log=self.log,
                # 四朝向真实形状 (≥2 张才走这条路; 1 张 = 与单模板完全等价)
                quads=(self.quads if len(getattr(self, "quads", []) or []) >= 2
                       else None))
            # **YOLO 也算"通道就绪"**: 没有模板但有模型时, 位置照样是实测的
            # (以前这里只看模板, 于是"只用 YOLO"这条配置会被当成"没有图标通道"),
            # 于是整场回放退回"框心 = 角色"的开环假设 —— 白填了模型。
            self.ok = bool((self.ic is not None and getattr(self.ic, "ok", False))
                           or self.yolo is not None)
            self.tpl_ok = bool(self.ic is not None
                               and getattr(self.ic, "ok", False))
            if not self.tpl_ok:
                self.ic = None
            self.bank = bool(getattr(self.ic, "is_icon360", False))
            # 新通道 (与图片识别同一把尺子) 自己带一句说明; 旧的 360 库那一路
            # 仍然照原样报。少了这个分支, 日志会把"掩膜内相关"说成"360 库"。
            _lab = str(getattr(self.ic, "engine_label", "") or "")
            if _lab:
                self.log("图标通道: " + _lab)
            elif self.bank:
                self.log("图标通道: 360° 图标库 %s (逐张比 %d 个朝向)"
                         % (self.bank_dir, int(getattr(self.ic, "count", 0))))
        except Exception as exc:
            self.log("图标模板构建失败: %r" % (exc,))
        dec = None
        try:
            dec = core.decode_icon_template(icon_png) if icon_png else None
        except Exception:
            dec = None
        try:
            img = None
            if icon_png:
                buf = np.frombuffer(bytes(icon_png), dtype=np.uint8)
                img = cv2.imdecode(buf, cv2.IMREAD_UNCHANGED)
            if img is not None:
                if img.ndim == 3 and img.shape[2] == 4:
                    self._tpl_bgr = img[:, :, :3].astype(np.float32)
                    self._tpl_mask = (img[:, :, 3] >= 128)
                elif img.ndim == 3:
                    self._tpl_bgr = img.astype(np.float32)
                    self._tpl_mask = (dec[1] > 127) \
                        if (dec is not None and dec[1] is not None) \
                        else np.ones(img.shape[:2], bool)
                # **有彩色就用彩色**: 模板是灰度存出来的老卡片 (见 icon_png 的历史)
                # 时这里拿不到颜色, 于是颜色门只能比亮度、"按颜色找图标"也无从下手。
                try:
                    _col = (core.decode_icon_template_color(icon_png)
                            if icon_png else None)
                    if _col is not None:
                        _cb, _cm = _col
                        if (_cb is not None and _cb.shape[:2] == self._tpl_bgr.shape[:2]
                                and float(np.asarray(_cb, np.float32).std()) > 1.0):
                            self._tpl_bgr = _cb.astype(np.float32)
                            self._tpl_color = True
                            if _cm is not None and _cm.shape[:2] == _cb.shape[:2]:
                                self._tpl_mask = (_cm >= 128)
                except Exception:
                    pass
                if self._tpl_mask is not None and int(self._tpl_mask.sum()) >= 8:
                    self._tpl_mean = self._tpl_bgr[self._tpl_mask].mean(axis=0)
                else:
                    self._tpl_mask = None
            elif self.bank_dir:
                # 只有图标库、没有模板 PNG 时, 颜色门也得有依据 —— 取库里的
                # **彩色参照图** (core.icon360_angle0, v2 起是 color.bmp) 与
                # mask.bmp。少了这一步, "只用库"这条路会连颜色门一起失去,
                # 而颜色门正是把"轮廓像但不是它"的东西挡在外面的那一道。
                pair = core.icon360_angle0(self.bank_dir)
                if pair is not None:
                    _b0, _a0 = pair
                    self._tpl_bgr = _b0.astype(np.float32)
                    self._tpl_mask = (_a0 >= 128)
                    if int(self._tpl_mask.sum()) >= 8:
                        self._tpl_mean = self._tpl_bgr[self._tpl_mask].mean(axis=0)
                    else:
                        self._tpl_bgr = None
                        self._tpl_mask = None
        except Exception:
            self._tpl_bgr = None
            self._tpl_mask = None

    # ------------------------------------------------------------------
    def _color_ok(self, frame_bgr, xy, soft: bool = False) -> bool:
        """命中处的颜色与模板像不像。0 = 关掉这道门 (全靠分数)。

        soft=True 是**跟踪**那一路的宽容档 (2 倍容差): 位置本来就在上一拍的图标
        处、分数也不低, 这时因为小地图换了片地形/图标上压着任务标记就把读数扔掉,
        代价是位置退回框心 —— 整条路线平移几十像素, 现场就是"角色乱走"。
        **全画面搜索仍然走严格档**: 那道门是用来在多个候选里*挑*的, 跟踪这一路
        只有一个候选, 没什么可挑。

        **遮挡档** (只在 soft, 即跟踪这一路开): 掩膜内均值是"整块一起判"的统计量
        —— 图标被 NPC 图标/地名文字压住时, 被改写的那一块像素会把均值拽走, 于是
        "最需要放行"的那一帧反而最容易被它否掉 (否掉的代价是丢帧 -> 沿用上一拍
        偏移 -> 位置一直在漂)。所以这里再看一眼**逐像素颜色差的中位数**: 中位数
        只要求"过半的像素颜色还是它", 少数被压住的像素改不动它。全画面搜索不开这
        一档 —— 那里是拿颜色在多个候选里挑, 放太松会把假目标放进来。
        """
        tol = _f(self.st, "icon_color_tol", 95.0)
        if tol <= 0.0 or self._tpl_mean is None or self._tpl_mask is None:
            return True
        if soft:
            tol *= 2.0
        if frame_bgr is None or xy is None:
            return True
        try:
            h, w = self._tpl_mask.shape[:2]
            fx = int(round(float(xy[0]) - w / 2.0))
            fy = int(round(float(xy[1]) - h / 2.0))
            x0 = max(0, min(frame_bgr.shape[1] - w, fx))
            y0 = max(0, min(frame_bgr.shape[0] - h, fy))
            if x0 < 0 or y0 < 0:
                return True
            patch = frame_bgr[y0:y0 + h, x0:x0 + w].astype(np.float32)
            if patch.shape[:2] != (h, w):
                return True
            m = patch[self._tpl_mask].mean(axis=0)
            _d = float(np.linalg.norm(m - self._tpl_mean))
            self.last_color_dist = _d      # 报错时要说清"颜色差了多少"
            if _d <= tol:
                return True
            if not soft:
                return False
            # 遮挡档: 逐像素差的中位数。倍数取 0.6 —— 均值是"整块一起动", 中位数
            # 是"过半像素仍然像", 同一个容差在两者上的含义不同 (实测: 图标整体
            # 压暗到 0.62 时均值差 ≈164、逐像素中位数差 ≈100, 都在这一档里)。
            try:
                _dp = patch[self._tpl_mask] - self._tpl_mean[None, :]
                _dm = float(np.median(np.linalg.norm(_dp, axis=1)))
            except Exception:
                _dm = _d
            self.last_color_dist = _d
            self.last_color_med = _dm
            return _dm <= tol * 0.6
        except Exception:
            return True

    def _full_search(self, frame_bgr):
        """全画面搜索: **多候选 + 颜色门** (core 的单候选粗扫不够用)。

        为什么不能直接用 IconHeading.locate():
        它的**粗扫**是"整帧、无掩膜"的归一化相关, 而**精修**是"掩膜 + 梯度"
        的相关 —— 两个不是同一个度量。粗扫挑走的那个峰, 精修只能在它 ±5° 里找,
        于是"粗扫挑错"等于"整帧搜错", 而且返回的分数看着还不低。
        真机实测 (《剑灵》):
            真白箭头 0.433 (全场最高) / 药王院红标 0.362 / 恶魔洞问号 0.327 /
            黄旗子 0.293   —— 而 locate() 返回的是**另一处 0.306**。
        这里的做法: 自己按角度做粗扫, 收集若干个**互相隔开**的峰, 逐个交给
        locate() 精修 (小窗口 + 全角度), 再用颜色门筛一遍, 取最好的那个。
        """
        if self.ic is None:
            return None
        try:
            gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY) \
                if frame_bgr.ndim == 3 else frame_bgr
            g = gray.astype(np.float32)
            gp = g - cv2.GaussianBlur(g, (0, 0), max(0.8, 1.2 * float(self.ic.scale)))
            th, tw = self.ic.templ.shape[:2]
            if gray.shape[0] < th + 4 or gray.shape[1] < tw + 4:
                return None
            peaks = []
            if self.bank:
                # 360° 图标库: 360 张已经在 locate_top 里**逐张比过**了 (没有抽稀),
                # 这里只要它给出若干个**互相隔开**的峰, 后面照样逐个过颜色门 ——
                # 与上面那条路走的是同一段"多候选 + 颜色门"的收尾逻辑。
                _want = max(1, int(_f(self.st, "icon_search_cands", 12)))
                # **先只搜画面中心那一小块**。
                # 小地图是跟着角色滚的, 角色图标绝大多数时候就在帧心附近; 而
                # "整帧 x 360 张"一次要几百毫秒 —— 起步那几秒的等待里, 它占大头。
                # 中心这块搜不到像样的东西 (走到地图边缘、地图不再滚动时图标会
                # 偏出去) 再放开整帧, 所以只是把**常见情形**做快, 不改变结果。
                _fh, _fw = frame_bgr.shape[:2]
                _cr = max(10, int(_f(self.st, "icon360_center_try_frac", 0.15)
                                  * float(min(_fh, _fw))))
                _picks = self.ic.locate_top(
                    frame_bgr, want=_want,
                    prior_xy=(_fw / 2.0, _fh / 2.0), radius_px=_cr)
                # 门槛必须**高**: 中心这一块先跑, 只要分数够就直接采信。门槛太低
                # 就会让一个"帧心附近 0.6 分的假图标"顶掉"角落里 0.95 分的真图标"
                # —— 位置/朝向一起错, 表现就是回放时角色**画龙**、或者干脆原地打转。
                # 0.72 是"轮廓确实像"的水平; 达不到就老实放开整帧 (多花 0.4 秒)。
                if not _picks or float(_picks[0][3]) < _f(
                        self.st, "icon360_center_min_score", 0.72):
                    _picks = self.ic.locate_top(frame_bgr, want=_want)
                _seen = []
                for (_fx, _fy, _deg, _sc) in _picks:
                    if any(math.hypot(_fx - _o[0], _fy - _o[1]) < tw * 0.5
                           for _o in _seen):
                        continue
                    _seen.append((_fx, _fy))
                    peaks.append((float(_sc),
                                  int(round(_fx - tw / 2.0)),
                                  int(round(_fy - th / 2.0))))
            else:
                for deg in range(0, 360, max(2, int(self.ic.coarse))):
                    t, _m = self.ic._rotated(float(deg))
                    sc = cv2.matchTemplate(gp, t, cv2.TM_CCOEFF_NORMED)
                    sc = np.nan_to_num(sc, nan=-1.0, posinf=-1.0, neginf=-1.0)
                    tmp = sc.copy()
                    for _k in range(2):             # 每个角度取前两个峰
                        _mn, mx, _mnl, mxl = cv2.minMaxLoc(tmp)
                        if mx < 0.10:
                            break
                        peaks.append((float(mx), int(mxl[0]), int(mxl[1])))
                        y0 = max(0, mxl[1] - th // 2)
                        y1 = min(tmp.shape[0], mxl[1] + th // 2 + 1)
                        x0 = max(0, mxl[0] - tw // 2)
                        x1 = min(tmp.shape[1], mxl[0] + tw // 2 + 1)
                        tmp[y0:y1, x0:x1] = -1.0
            if not peaks:
                return None
            peaks.sort(key=lambda p: -p[0])
            hits = []
            seen = []
            tried = 0
            for (_sc, px, py) in peaks:
                if tried >= int(_f(self.st, "icon_search_cands", 12)):
                    break
                cx = float(px) + tw / 2.0
                cy = float(py) + th / 2.0
                # 已经试过的位置附近就跳过 (相邻角度的同一个峰)
                if any(math.hypot(cx - o[0], cy - o[1]) < tw * 0.5
                       for o in seen):
                    continue
                tried += 1
                seen.append((cx, cy))
                h = self.ic.locate(frame_bgr, prior_xy=(cx, cy),
                                   radius_px=int(max(12, min(tw, th) * 0.8)))
                if h is None:
                    continue
                _cok = self._color_ok(frame_bgr, (h[0], h[1]))
                if not _cok:
                    self.color_rejects += 1
                hits.append((float(h[3]), bool(_cok), h))
            if not hits:
                return None
            # 分数最高的那个, 作为"没找到图标"时的诊断依据
            self.last_best_score = max(t[0] for t in hits)
            # ══ **模板很小的时候: 必须"只此一处"才认** ═══════════════════════
            # 掩膜只有几十个像素的模板 (10x11 -> 46 像素) 在整帧里往往**到处都**
            # 能拿 0.95 分: 实测一张真实小地图上 Top3 是 0.974/0.968/0.968, 而
            # 真正的箭头那里只有 0.62 —— 也就是说"最高分"根本不是它。这正是现场
            # 那张红叉(通道说在这儿)与黄叉(真位置)差着上百像素的来历。
            #
            # 判据: 冠军与"离它足够远的第二名"之间的分差。差得少 = 这一帧有好几处
            # 一样说得通 = **宁可说没抓到** (位置会退回上一拍偏移/框心 —— 小地图
            # 以角色为中心时框心就是对的), 也不给一个自信的错位置。
            try:
                _best = max(hits, key=lambda t: t[0])
                _sep = 1.5 * float(max(tw, th))
                _rival = -1.0
                for _t in hits:
                    if _t is _best:
                        continue
                    if math.hypot(float(_t[2][0]) - float(_best[2][0]),
                                  float(_t[2][1]) - float(_best[2][1])) >= _sep:
                        _rival = max(_rival, float(_t[0]))
                _need = _f(self.st, "icon_small_margin", 0.08)
                if (bool(getattr(self, "small_tpl", False)) and _rival >= 0.0
                        and (float(_best[0]) - _rival) < _need):
                    self.ambig_rejects += 1
                    self.why = ("图标模板很小 (%dx%d, 掩膜 %.0f 像素): 这一帧有好几处"
                                "一样像 (%.2f 与 %.2f 分), 分不出哪个是真的 —— "
                                "**先说没抓到**, 位置退回上一拍偏移/框心。要根治请"
                                "在 ③ 页重新抠一张**带颜色**的图标 (颜色是这种小图标"
                                "最强的线索), 或者把捕捉框收成紧贴小地图"
                                % (self.tpl_w, self.tpl_h,
                                   float(getattr(self, "tpl_px", 0.0) or 0.0),
                                   float(_best[0]), _rival))
                    return None
            except Exception:
                pass
            _ok = [t for t in hits if t[1]]
            if _ok:
                return max(_ok, key=lambda t: t[0])[2]
            # **一个候选都没过颜色门**: 只有在**冷启动** (既没有上一拍的图标位置,
            # 也没有上一拍的朝向) 时才退用分数最高的那个。理由: 颜色门是"在多个
            # 候选里挑"的判据 (真箭头 0.43 / 黄旗子 0.29), 一个都没过门更可能是
            # 这张小地图的底色/明暗让平均色偏了; 而冷启动时没有任何先验可依,
            # "整帧认输"就等于 ③ 页/预览直接说"没找到图标"(现场就是这么报的)。
            # **跟踪/重捕获这一路不许这么干**: 那里有上一拍的位置可对照, 认错一个
            # 假目标的代价是位置跳到几十上百像素外 (实测 56px, 一路乱走)。
            if self._last_good_xy is not None or self.heading is not None:
                return None
            self.color_soft_used += 1
            return max(hits, key=lambda t: t[0])[2]
        except Exception as exc:
            self.log("图标全画面搜索异常: %r" % (exc,))
            return None

    # ------------------------------------------------------------------
    def lost_seconds(self, t: float) -> float:
        """距上一次抓到图标的秒数; **从来没抓到过**返回 -1 (那是"没有图标通道",
        不是"刚丢", 两者要分开处理: 前者只能开环走, 后者必须停下来)。"""
        if self.last_hit_t is None:
            return -1.0
        return max(0.0, float(t) - float(self.last_hit_t))

    # ------------------------------------------------------------------
    def forget_prior(self):
        """忘掉上一拍的读数 -> 下一帧**冷启动** (全画面重搜 + 宽容档颜色门)。

        起步阶段专用: 那几帧里只要有一帧认到一个假图标, 后面每一帧都会"带着错
        先验去找", 而颜色门的宽容档只对冷启动开放 —— 结果是后面几帧全部白给。
        把先验清掉, 每一帧都有机会从零认出真图标 (代价是下一帧走一次全画面搜索,
        起步阶段一次性, 可以接受)。
        """
        self.xy = None
        self.heading = None
        self._last_good_xy = None
        self._off_vel = None
        self._miss = 0

    def _gate(self, th: float, sc: float, dt: float):
        """这一帧的朝向读数可不可信。返回 (ok, 原因)。

        带先验的局部搜索**偶尔会给一个完全错误的角度**: 图标只有二十几个像素,
        窗口里的路面边缘/网格线在某个角度上与它更"像", 粗搜就把那个角度挑走了,
        而精修只在它附近 ±5° 里找, 于是错得很稳定 —— 分数 0.5 左右, 看着不像
        失败, 但比正确解低一大截。这种读数如果被采信, 控制器会按一个假朝向去转,
        而且越转越偏 (现场就是"角色莫名其妙地原地打转")。

        两道门, 缺一不可:
          * **分数门**: 明显低于最近被接受的那些读数 (相对判据, 而不是固定阈值 ——
            不同游戏、不同图标、不同地图清晰度下, 正常分数差得很远);
          * **物理门**: 一个采样间隔里转过的角度不可能超过"最大角速度 × 间隔"。
            这一条同时挡住了 ±180° 之类的镜像解。
        """
        if self.heading is None:
            return True, ""
        d = abs(ang_diff(float(th), self.heading))
        allow = math.radians(45.0) + math.radians(720.0) * max(0.0, float(dt))
        if d > allow:
            return False, "角度跳变 %.0f°" % math.degrees(d)
        # **分数门这一档由匹配器自己定** —— 它最清楚自己那把尺子的量程。
        # 旧通道 (梯度方向余弦) 干净帧 0.43 上下, 遮挡帧 0.35, 相对门 0.70 合理;
        # 新通道 (掩膜内相关) 干净帧就顶到 0.99, 而"图标被压掉一半"是 0.6 ——
        # 同样一个 0.70 相对门会把一半遮挡帧全否掉 (实测跟踪召回 31% vs 50%),
        # 而新通道**根本不存在**这道门要防的那个故障 (粗扫与精修是同一个度量,
        # 没有"粗扫挑错、精修救不回来"这回事; 分数不够已经由 min_score 挡住)。
        # 所以新通道把这一档报成 0 = 关掉, 旧通道仍是 0.70。
        _frac = _f(self.st, "icon_gate_score_frac", 0.70)
        try:
            _own = getattr(self.ic, "gate_score_frac", None)
        except Exception:
            _own = None
        if _own is not None:
            _frac = float(_own)
        if (_frac > 0.0 and self._good_score > 0.55
                and float(sc) < _frac * self._good_score):
            return False, "分数偏低 %.2f (正常 %.2f)" % (float(sc), self._good_score)
        return True, ""

    def _score_near(self, frame_bgr, x: float, y: float):
        """在 (x, y) 附近用当前朝向先验打一次分 —— "老位置在**这一帧**里有多像"。

        这是偏移迟滞的基准分: 拿它比, 而不是拿"最近接受过的那次分数"(那是过去
        的帧)。人真走了的话老位置已经没有图标, 这里会返回很低的分, 于是新位置
        稳稳赢下来 —— 迟滞不会把人锁死在旧位置。
        """
        try:
            if self.ic is None or frame_bgr is None:
                return None
            h = self.ic.locate(frame_bgr, prior_xy=(float(x), float(y)),
                               prior=self.heading,
                               search_deg=_f(self.st, "icon_track_deg", 60.0),
                               radius_px=4)
            return float(h[3]) if h is not None else 0.0
        except Exception:
            return None

    def _hold_if_unproven(self, hit, frame_bgr=None):
        """偏离"上一拍偏移 + 它自己的速度"太远、又拿不出分数优势 -> 不信这次命中。

        现场故障的形状: 角色图标压在 NPC 图标 / 地名文字上时, 匹配会认到**别的
        东西** —— 跟踪时是顺着它一帧挪几像素地滑走 (渐变, "跳变门"抓不到),
        丢帧之后的全画面重捕获则是直接跳到它上面, 位置一下偏掉几十上百像素。
        判据是物理常识: 图标相对帧心的偏移**变化很慢** (只有走到地图边缘、地图
        不再滚动时才变), 而且那时它是**连续**的 —— 所以偏离预测超过
        icon_offset_hold_px 又拿不出分数优势的, 不是它。整次命中作废, 由重捕获
        或丢失处理接手。icon_offset_hold_px = 0 可以整条关掉。
        """
        if hit is None or self._last_good_xy is None:
            return hit
        try:
            _hold = _f(self.st, "icon_offset_hold_px", 6.0)
            if _hold <= 0.0:
                return hit
            _px, _py = float(self._last_good_xy[0]), float(self._last_good_xy[1])
            if self._off_vel is not None:
                _px += float(self._off_vel[0])
                _py += float(self._off_vel[1])
            if math.hypot(float(hit[0]) - _px,
                          float(hit[1]) - _py) <= _hold:
                return hit
            _margin = _f(self.st, "icon_offset_hold_margin", 0.05)
            _prev_sc = float(getattr(self, "_good_score", 0.0) or 0.0)
            if frame_bgr is not None:
                _s = self._score_near(frame_bgr, _px, _py)
                if _s is not None:
                    _prev_sc = float(_s)
            if float(hit[3]) < _prev_sc + _margin:
                self.hold_used += 1
                return None  # A rejected position cannot supply a trustworthy heading either.
        except Exception:
            pass
        return hit

    # 模板至少得占捕捉框这么大一块 —— **这条只用于写日志/给界面看了**。
    # 它曾经是一道硬门 (占比小于它就 return None, 一帧都不匹配), 而"占框比例"
    # 只是个代理量: 捕捉框画大一圈, 同一个图标占比就掉一半, 匹配难度一点没变。
    # 现场那张 10x11 的 2D 图标 (捕捉框 146x141 -> 0.5%) 就是这么被整条否掉的。
    TPL_MIN_FRAC = 0.015
    # **真正的判据是"模板自己有多少像素"**: 掩膜只有几十个像素时, 带掩膜的
    # 归一化相关确实不稳 (实测: 认到旁边的空地, 0.97 分)。处置不是认输, 而是
    # **把模板放大若干倍再匹配** (见 __init__ 里的 tpl_upscale) —— 46 像素放大
    # 3 倍就是 414 个像素, 相关立刻有了意义, 而且这一步几乎不花钱。
    TPL_MIN_PX = 220.0

    def _find_by_color(self, frame_bgr):
        """**按颜色**找图标 —— 模板太小 (相关已经退化) 时的那条兜底。

        为什么需要它: 不少游戏 (Albion 就是) 小地图上的箭头**本来就只有 12x12**,
        而 12x12 的掩膜相关会退化成比亮度 —— 实测在真实小地图上认到黑树林 (0.77),
        真箭头反而没赢。于是引擎只能整帧认输、退回框心, 界面上永远显示"没找到
        角色图标", 而用户盯着屏幕看: 那个箭头清清楚楚就在那儿。

        而"清楚"这件事**用颜色最好使**: 整张小地图里通常只有它是那种饱和的橙黄色
        (实测: 一帧 142x136 里只有 41 个像素符合, 质心离真值 1.7 像素)。
        所以这里用模板自己的平均色 (颜色门本来就算好了这一项) 去圈色斑, 取质心。
        只在"模板太小"这一档用: 尺寸正常时相关更准 (它还能给朝向)。
        """
        try:
            m = self._tpl_mask
            mean = self._tpl_mean
            if m is None or mean is None or frame_bgr is None:
                return None
            need = float(m.sum())
            if need < 8.0:
                return None
            tol = max(14.0, _f(self.st, "icon_color_tol", 95.0) * 0.6)
            best = color_centroid(frame_bgr, m, mean, tol)
            if best is None:
                return None
            self.color_soft_used += 1
            # 把通道自己的状态一起更新: 下一帧的跟踪/偏移迟滞都要用 (返回一个
            # 位置却不记下来, 下一帧就当成"从没认到"从头找 —— 又回到歧义里)。
            try:
                self.xy = (float(best[1]), float(best[2]))
                self._last_good_xy = self.xy
                self.score = 0.60
            except Exception:
                pass
            if not getattr(self, "_color_logged", False):
                self._color_logged = True
                self.log("图标模板太小 -> **按颜色找图标** (色斑 %.0f 像素, 模板掩膜 "
                         "%.0f 像素): 这种尺寸的相关不可靠, 颜色可靠得多"
                         % (best[3], need))
            return {"xy": (best[1], best[2]), "heading": None,
                    "score": 0.60, "by_color": True}
        except Exception:
            return None

    # ------------------------------------------------------------------
    # YOLO 通道: 位置由模型给, 朝向尽量由模板/颜色解
    # ------------------------------------------------------------------
    def _yolo_hit(self, frame_bgr):
        """跑一次 YOLO -> (x, y, heading, score, 框宽, 框高); 没有就 None。

        位置用**框心**。框比真图标大一圈 (模型框的是整个图标 + 一点背景), 但
        框心与图标中心是同一个点 —— 引擎要的正是"图标在哪", 所以够用。

        朝向不在这里定: 有跟踪先验时先拿模板解一次 (那是最准的), 解不出来再
        退到颜色质心; 两条都不行就 heading=None (位置照用)。
        """
        if self.yolo is None or frame_bgr is None:
            return None
        prior = None
        try:
            if self._last_good_xy is not None:
                px, py = float(self._last_good_xy[0]), float(self._last_good_xy[1])
                if self._off_vel is not None:
                    px += float(self._off_vel[0])
                    py += float(self._off_vel[1])
                prior = (px, py)
            elif self.xy is not None:
                prior = (float(self.xy[0]), float(self.xy[1]))
        except Exception:
            prior = None
        try:
            got = self.yolo.find(frame_bgr, prior_xy=prior)
        except Exception as exc:
            self.yolo_note = "推理异常: %r" % (exc,)
            return None
        if got is None:
            return None
        x, y, sc, bw, bh = got
        if prior is None:
            # 第一帧 / 重捕获: 上一拍没有位置, 就在**整帧**里找一次 (YOLO 本来
            # 就是全帧检测器, 这一步是它的主场)。
            try:
                got_full = self.yolo.find(frame_bgr, prior_xy=None)
            except Exception:
                got_full = None
            if got_full is not None and float(got_full[2]) >= float(sc):
                x, y, sc, bw, bh = got_full
        th, src = self._yolo_heading(frame_bgr, x, y, bw, bh)
        self.yolo_last_score = float(sc)
        self.yolo_heading_src = src
        return (float(x), float(y), th, float(sc), float(bw), float(bh))

    def _heading_near(self, frame_bgr, x: float, y: float,
                      bw: float = 0.0, bh: float = 0.0):
        """在**已知位置附近**解一个朝向 -> (heading 或 None, 来源说明)。

        位置由调用方给: YOLO 的框心, 或者「模板太小」那条路按颜色找到的色斑。
        本函数只回答"它朝哪儿", 两条来源从可信到兜底:

          1) **模板局部匹配** —— 朝向的唯一严格来源。只看目标外扩一圈那一小块
             (全画面搜一次上百毫秒, 而位置已经把答案圈出来了); 分数量纲与通道
             自己的 min_score 是同一把尺子, 所以门限直接用它。
          2) **颜色质心方向** —— "图标朝正北抠的模板"这件事让色斑质心**变成了
             朝向**: 掩膜内的像素在图标上的分布是固定的 (箭头尖 = 正北), 于是
             "色斑质心相对图标中心的方向"就是角色相对正北的转角。十几像素的
             图标上, 颜色比梯度稳。

        **为什么必须有这条口子**: 位置可以由颜色/YOLO 给, 但 3D 的转向环**只能**
        靠朝向 —— 没有朝向就退回"开环直走" (现场: "开始回放就一路朝前, 不转向")。
        所以只要位置有了, 朝向就要尽力解出来, 而不是留个 None 交差。
        """
        try:
            if float(bw) > 0.0 and float(bh) > 0.0:
                _bw, _bh = float(bw), float(bh)
            else:
                # 没给框 (按颜色找到的位置): 用模板自己的尺寸当框 —— 小图标的
                # 局部窗口本来就该按它来开, 给 0 会把窗口开成 12x12, 模板都放不下。
                _m = self._tpl_mask
                _bw, _bh = ((float(_m.shape[1]), float(_m.shape[0]))
                            if _m is not None else (0.0, 0.0))
        except Exception:
            _bw = _bh = 0.0
        # ---- 1) 模板局部匹配: **朝向的唯一严格来源** ----
        try:
            if self.ic is not None and self._tpl_bgr is not None:
                _pad = max(6, int(max(_bw, _bh) * 0.6))
                _x0 = max(0, int(float(x) - _bw / 2.0 - _pad))
                _y0 = max(0, int(float(y) - _bh / 2.0 - _pad))
                _x1 = min(int(frame_bgr.shape[1]),
                          int(float(x) + _bw / 2.0 + _pad))
                _y1 = min(int(frame_bgr.shape[0]),
                          int(float(y) + _bh / 2.0 + _pad))
                if _x1 - _x0 >= 6 and _y1 - _y0 >= 6:
                    patch = np.ascontiguousarray(frame_bgr[_y0:_y1, _x0:_x1])
                    _rad = max(3, int(max(_bw, _bh) * 1.2))
                    hit = self.ic.locate(
                        patch,
                        prior_xy=(float(x) - _x0, float(y) - _y0),
                        prior=self.heading,
                        search_deg=_f(self.st, "icon_track_deg", 60.0),
                        radius_px=_rad)
                    _min_sc = _f(self.st, "icon_min_score", 0.30)
                    if hit is not None and float(hit[3]) >= _min_sc:
                        return (core.wrap_angle(float(hit[2])), "模板")
        except Exception:
            pass
        # ---- 2) 颜色质心方向: 没有模板解时的兜底朝向 ----
        # "图标朝正北抠的模板"这件事让颜色质心**变成了朝向**: 模板掩膜内的像素在
        # 图标上的分布是固定的 (箭头尖 = 正北), 于是"掩膜内像素相对图标中心的质心
        # 方向"就是角色相对正北的转角。与 IconHeading 用梯度算的是同一个量, 只是
        # 这里用色斑算 (十几像素的图标上, 颜色比梯度稳)。
        try:
            m, mean = self._tpl_mask, self._tpl_mean
            if m is not None and mean is not None:
                _pad = max(4, int(max(_bw, _bh) * 0.35))
                _x0 = max(0, int(float(x) - _bw / 2.0 - _pad))
                _y0 = max(0, int(float(y) - _bh / 2.0 - _pad))
                _x1 = min(int(frame_bgr.shape[1]),
                          int(float(x) + _bw / 2.0 + _pad))
                _y1 = min(int(frame_bgr.shape[0]),
                          int(float(y) + _bh / 2.0 + _pad))
                if _x1 - _x0 >= 6 and _y1 - _y0 >= 6:
                    patch = np.ascontiguousarray(frame_bgr[_y0:_y1, _x0:_x1])
                    tol = max(14.0, _f(self.st, "icon_color_tol", 95.0))
                    got = color_centroid(patch, m, mean, tol)
                    if got is not None:
                        _cx = float(got[1]) + _x0
                        _cy = float(got[2]) + _y0
                        _dx = _cx - float(x)
                        _dy = _cy - float(y)
                        if math.hypot(_dx, _dy) >= 1.0:
                            return (core.wrap_angle(bearing_of(_dx, _dy)), "颜色")
        except Exception:
            pass
        return (None, "")

    def _yolo_heading(self, frame_bgr, x, y, bw, bh):
        """在 YOLO 给的框附近解一个朝向 -> (heading 或 None, 来源说明)。"""
        return self._heading_near(frame_bgr, x, y, bw, bh)

    def update(self, frame_bgr, t: float):
        """返回 dict(xy, heading, score) 或 None (这一帧没抓到)。"""
        if not self.ok or frame_bgr is None:
            return None
        # ══ **模板很小: 降级 + 自动放大, 不再一票否决** ═══════════════════
        # 带掩膜的归一化相关在**模板只覆盖几十个像素**时确实不稳: 现场实测过
        # 模板 11x10 的通道认到旁边的空地(分数 0.97), 角色位置被推偏 20~26 图素。
        # 当时的处置是"这一帧说没抓到" —— 位置退回捕捉框中心, 并在日志里说明。
        #
        # 但那条处置**把整条通道掐死了**: 这一类图标(2D 俯视游戏的箭头本来就只有
        # 10x11)永远进不了相关那一步, 界面上于是永远写着"没找到角色图标", 而用户
        # 盯着屏幕看, 那个箭头清清楚楚就在那儿。同理, 判据用"占捕捉框的比例"也
        # 不对: 捕捉框画大一圈, 占比掉一半, 匹配难度一点没变。
        #
        # 现在的处置: 构造时就按**模板自己的像素数**决定要不要放大
        # (TPL_MIN_PX / __init__ 里的 icon360_upscale), 匹配照常跑, 门限/颜色门/
        # 偏移迟滞一个不少; 真的匹配不上时再走"按颜色"-> YOLO -> 退回框心。
        # 这一段只负责**把话说清楚**, 不再 return。
        _th = _tw = 0
        try:
            _m, _b = self._tpl_mask, self._tpl_bgr
            if _m is not None:
                _th, _tw = int(_m.shape[0]), int(_m.shape[1])
            elif _b is not None:
                _th, _tw = int(_b.shape[0]), int(_b.shape[1])
            if bool(getattr(self, "small_tpl", False)) and _th > 0 and _tw > 0:
                _fh, _fw = frame_bgr.shape[:2]
                _frac = (_th * _tw) / float(max(1, _fh * _fw))
                self.degenerate = True
                self.why = ("图标模板很小 (%dx%d, 只占捕捉框的 %.1f%%, 掩膜 %.0f "
                            "像素) —— 这个尺寸做相关时**好几个地方都能拿一样高的"
                            "分**, 所以只有「只此一处」时才采信; 分不出来就说没抓到 "
                            "(位置退回上一拍偏移/框心 —— 小地图以角色为中心时框心"
                            "就是对的)。要根治请在 ③ 页重新抠一张**带颜色**的图标: "
                            "颜色是这种小图标最强的线索"
                            % (_tw, _th, 100.0 * _frac,
                               float(getattr(self, "tpl_px", 0.0) or 0.0)))
                if not getattr(self, "_deg_logged", False):
                    self._deg_logged = True
                    self.log(
                        "图标模板很小 (%dx%d, 在 %dx%d 的捕捉框里只占 %.1f%%, 掩膜 "
                        "%.0f 像素): 这个尺寸的相关**分不出真假** (实测同一张小地图上"
                        "真箭头 0.62, 而别处三处都是 0.96~0.97)。所以: 仍然照常"
                        "匹配 (不再「一票否决」), 但加了一道**唯一性门** —— 冠军与"
                        "远处的第二名分差不够就判「这一帧没抓到」, 位置退回上一拍"
                        "偏移/框心, 而不是自信地给一个错位置。要根治请重抠一张"
                        "**带颜色**的图标 (颜色是这个尺寸上唯一的强线索), 或把捕捉框"
                        "收成紧贴小地图 (让图标占比变大)。"
                        % (_tw, _th, _fw, _fh, 100.0 * _frac,
                           float(getattr(self, "tpl_px", 0.0) or 0.0)))
        except Exception:
            pass
        dt = 0.1 if self.last_t is None else max(1e-3, float(t) - self.last_t)
        hit = None
        _from_full = False
        # ══ YOLO 先给位置 (填了模型才有) ═════════════════════════════════════
        # 它替代的是"位置从哪来"这一件事, 后面的门限/颜色门/偏移迟滞照旧参与
        # —— 那些防的是"位置跳走", 与位置是谁给的无关。朝向用模板解的, 分数量纲
        # 与模板通道一致, 所以 _gate 的分数门对它也成立。
        _from_yolo = False
        _hit_y = self._yolo_hit(frame_bgr)
        if _hit_y is not None:
            self.yolo_uses += 1
            _from_yolo = True
            # 朝向是 None 时**必须传 None**: 下游把 None 读成"这一拍没有朝向",
            # 而 0.0 会被读成"角色正朝北" —— 那会让 3D 的转向环朝一个假方向转。
            hit = (float(_hit_y[0]), float(_hit_y[1]),
                   _hit_y[2] if _hit_y[2] is not None else None,
                   float(_hit_y[3]))
            # 角度门只在**模板解出了朝向**时才判: 没有朝向 (位置-only) 时
            # 0.0 是占位符, 拿它去过门只会把好位置扔了。
            if _hit_y[2] is not None and not self._gate(hit[2], hit[3], dt)[0]:
                # 朝向跳变太大 (镜像解一类): 这一拍**连位置一起不要**, 退回下面
                # 模板跟踪那一路复算一次 —— 两条通道同源同帧, 谁的结果都行,
                # 关键是别让一个坏角度把位置也带偏。
                hit = None
        if hit is None and self.heading is not None and self.xy is not None:
            try:
                _kw = {}
                if self.bank:
                    # 360° 图标库这条路: 上一拍的图标位置就是个很强的线索, 只把
                    # **空间**窗口收在它附近 —— **角度仍然 360 张全比** (收角度才是
                    # 这一套要消灭的东西)。全画面 × 360 要一百多毫秒, 而控制节拍
                    # 只有 50ms, 不收空间窗口就没法实时。
                    _kw["radius_px"] = max(
                        2, int(_i(self.st, "icon360_track_radius", 16)))
                hit = self.ic.locate(
                    frame_bgr, prior_xy=self.xy, prior=self.heading,
                    search_deg=_f(self.st, "icon_track_deg", 60.0), **_kw)
            except Exception:
                hit = None
            if hit is not None and not self._gate(hit[2], hit[3], dt)[0]:
                hit = None          # 先验解不可信 -> 下面走全画面重捕获
        # **颜色门不审 YOLO 的位置**: 那道门的前提是"模板就是它本人"(颜色是同一只
        # 图标的颜色), 而 YOLO 是学出来的检测器 —— 图标换皮以后模板颜色早就不对了,
        # 拿旧颜色去否掉一个正确的位置, 正是这条通道要解决的问题本身。朝向仍然照审。
        if hit is not None and not _from_yolo \
                and not self._color_ok(frame_bgr, (hit[0], hit[1])):
            self.color_rejects += 1
            # 跟踪这一路给一次**宽容档**的机会: 分数不低于最近接受的读数, 只是颜色
            # 偏了 —— 那多半是小地图底色变了, 不该把角色位置整个丢掉。
            _soft = bool(self._good_score > 1e-6
                         and float(hit[3]) >= 0.95 * self._good_score
                         and self._color_ok(frame_bgr, (hit[0], hit[1]), soft=True))
            if not _soft:
                # **重叠时的最后一道慈悲**: 命中就落在上一拍的位置上 (偏移没变)、
                # 分数也没比最近接受的水平差多少 —— 那多半是"图标上压了别的东西"
                # (NPC/商人图标、路标、地名文字) 把颜色带偏了, 而不是认错了对象。
                # 认错的代价是位置跳到几十像素外; 而在原位继续用旧偏移的代价几乎
                # 是零 —— 朝向另有 _gate 把关。少了这一条, 图标一被压住就"丢帧",
                # 丢够几帧就去做全画面重捕获, 那才是"位置跑到别处"的起点。
                _near_prev = False
                try:
                    if self._last_good_xy is not None:
                        _px, _py = float(self._last_good_xy[0]), float(self._last_good_xy[1])
                        if self._off_vel is not None:
                            _px += float(self._off_vel[0])
                            _py += float(self._off_vel[1])
                        _lim = max(2.0, _f(self.st, "icon_offset_hold_px", 6.0))
                        _near_prev = math.hypot(float(hit[0]) - _px,
                                                float(hit[1]) - _py) <= _lim
                except Exception:
                    _near_prev = False
                _sc_ok = float(hit[3]) >= 0.85 * float(
                    getattr(self, "_good_score", 0.0) or 0.0)
                if not (_near_prev and _sc_ok):
                    hit = None              # 颜色差得离谱 -> 当这一拍没抓到
                else:
                    self.color_soft_used += 1
        hit = self._hold_if_unproven(hit)
        if hit is None:
            # 全画面多候选搜索一次要一百多毫秒 —— 只在"第一帧"和"连续丢失"时做,
            # 而且**限流**: 一直找不回来时不能每拍都跑一遍, 否则回放直接卡成幻灯片。
            # 限流用**调用方给的 t**, 不用 time.monotonic(): 引擎的那条时间轴
            # 才是"过了多久"的唯一依据 (离线自检里 t 是仿真时间, 用真实时钟会
            # 把一整段仿真挡在限流窗口外, 表现为"朝向突然没了").
            now = float(t)
            if now - float(getattr(self, "_last_full", -1e9)) >= 0.50:
                self._last_full = now
                hit = self._full_search(frame_bgr)
                _from_full = hit is not None
                if hit is not None and not self._gate(hit[2], hit[3], dt)[0]:
                    hit = None
                # **重捕获也要过"偏移"这一关** —— 现场就是这一步把位置甩到
                # 几十上百像素外的: 图标压在 NPC 图标/地名文字上 -> 跟踪丢几帧
                # -> 全画面重捕获捞到另一个轮廓相似的东西 -> 位置直接跳走。
                # 而且比的是"老位置在**这一帧**里的分数": 人真走了的话那里已经
                # 没有图标, 分数会塌下去, 新位置自然赢 —— 传送/读图照样认得出。
                hit = self._hold_if_unproven(hit, frame_bgr)
        if hit is None and bool(getattr(self, "small_tpl", False)):
            # ══ 模板很小: **最后一条兜底 —— 按颜色找** ═══════════════════════
            # 顺序要紧: 相关通道 (模板已自动放大) 排第一, 颜色只在它真没找到时
            # 才出手。以前颜色排在最前面, 于是"颜色那条路一旦失手就整帧认输",
            # 相关明明能算却一次都不跑 —— 2D 那张 10x11 的灰度模板就是这样每帧
            # 都失败 (灰度模板连颜色都没有, 颜色兜底注定找不到)。
            _byc = self._find_by_color(frame_bgr)
            if _byc is not None:
                self.why = ("图标模板很小 (%dx%d), 相关没找到, 已**按颜色**找到"
                            "图标 (色斑)" % (self.tpl_w, self.tpl_h))
                # ══ **位置有了还不够: 朝向必须一起解出来** ══════════════════
                # 这条兜底原来只给位置 (heading=None), 于是 3D 那一场在引擎侧看到
                # 的是"没有朝向通道" -> PathFollower 走"开环直走"那条退路:
                # **路线照画、角色一路朝前, 不转向** (现场: 开始回放就直接朝前走)。
                # 位置已经由颜色定住了 (可信), 这里要的只是角度: 模板局部匹配 ->
                # 颜色质心方向, 两条都不动位置。
                _byc["heading"] = None
                try:
                    _th_h, _src_h = self._heading_near(
                        frame_bgr, float(_byc["xy"][0]), float(_byc["xy"][1]))
                    if _th_h is not None:
                        _byc["heading"] = _th_h
                        self.why += " / 朝向来自%s" % (_src_h or "?")
                    else:
                        self.why += " / **这一拍没解出朝向**"
                except Exception:
                    pass
                self._smooth_heading(_byc.get("heading"), t)
                self._miss = 0
                self.last_hit_t = float(t)
                self._last_good_xy = (float(_byc["xy"][0]), float(_byc["xy"][1]))
                _byc["why"] = self.why
                return _byc
        if hit is None:
            self._miss += 1
            self.rejects += 1
            if self._miss >= 3:
                # 连续几帧都不合格 -> 位置/朝向先验已经不可信, 下一次放开全画面。
                self.xy = None
                self.heading = None
                self._good_score = 0.0
            return None
        # 朝向可能是 None (YOLO 只给位置、模板又解不出角度) —— 不许 float(None),
        # 也不许退成 0.0 (0.0 会被下游读成"正朝北", 转向环就会朝假方向转)。
        x, y = float(hit[0]), float(hit[1])
        th = None if hit[2] is None else float(hit[2])
        sc = float(hit[3])
        # **重捕获要过"偏移一致性"这一关**: 全画面搜索偶尔会捞到另一个轮廓相似
        # 的东西 (实测: 图标被拿走的那些帧里, 搜到一个 0.44 分的假目标, 位置偏了
        # 77px —— 引擎照着它算位置, 角色就"乱走", 现场正是"在有些位置经常乱走,
        # 起点和真实位置完全不在一个地方")。
        # 判据是小地图的物理常识: 图标相对帧心的偏移**变化很慢**, 隔着大半屏的
        # "重捕获"不是它。跟踪一路 (带先验) 不受这条限制 —— 那里位置本来就连续。
        if _from_full and self._last_good_xy is not None:
            try:
                _h, _w = int(frame_bgr.shape[0]), int(frame_bgr.shape[1])
                _tol = max(8.0, _f(self.st, "icon_reacquire_tol_frac", 0.18)
                           * float(min(_h, _w)))
                if math.hypot(x - self._last_good_xy[0],
                              y - self._last_good_xy[1]) > _tol:
                    self.rejects += 1
                    self.reacquire_rejects += 1
                    self._miss += 1
                    return None
            except Exception:
                pass
        self._miss = 0
        self.last_hit_t = float(t)
        try:
            if self._last_good_xy is not None:
                _dx = x - float(self._last_good_xy[0])
                _dy = y - float(self._last_good_xy[1])
                _ov = self._off_vel
                self._off_vel = ((_dx, _dy) if _ov is None
                                 else (_ov[0] + (_dx - _ov[0]) * 0.5,
                                       _ov[1] + (_dy - _ov[1]) * 0.5))
        except Exception:
            self._off_vel = None
        self._last_good_xy = (x, y)
        self._good_score = (sc if self._good_score <= 1e-6
                            else self._good_score + (sc - self._good_score) * 0.20)
        self.xy = (x, y)
        self.score = sc
        self._smooth_heading(th, t)
        return {"xy": self.xy, "heading": self.heading, "score": sc}

    def _smooth_heading(self, th, t: float):
        """把这一拍的朝向读数并进通道状态 (平滑 + 角速度), 返回并进后的朝向。

        **th 可能是 None** (YOLO/颜色只给位置, 模板又解不出朝向): 那时朝向保持
        "未知" —— 既不许 float(None), 也不许把 None 当成 0.0 记成"正朝北"
        (下游的转向环会照那个假方向转一整圈)。

        抽成函数是因为**"模板太小 -> 按颜色找图标"**那条路也要并朝向: 它原来只
        返回位置, 于是 3D 那一场永远没有朝向可用 (现场: 开始回放就一路朝前)。
        """
        prev = self.heading
        self._mouse_heading_t = t if th is not None else None
        if th is not None:
            if prev is None:
                # 原始读数落在 (-360°, 0°], 统一 wrap 到 (-180°, 180°] —— 后面
                # 所有角度差本来就会 wrap, 但留着两种量纲只会在日志与遥测里误读。
                self.heading = core.wrap_angle(th)
            else:
                k = clamp(_f(self.st, "icon_smooth", 0.45), 0.0, 1.0)
                if k <= 0.0:
                    self.heading = th
                else:
                    d = ang_diff(th, prev)
                    self.heading = core.wrap_angle(prev + d * (1.0 - k))
        if self.last_t is not None and t > self.last_t \
                and self.heading is not None:
            dt = t - self.last_t
            if dt > 1e-3:
                r = ang_diff(self.heading, prev if prev is not None
                             else self.heading) / dt
                self.rate += (r - self.rate) * 0.35
        self.last_t = t
        return self.heading


def player_map_from_fix(mf: "MapFrame", fix, icon_xy, frame_shape,
                        last_off=None, scale=None):
    """帧中心(地图坐标) + 图标相对模板中心的偏移(实时像素) -> **角色**在地图上的位置。

    返回 (x, y, src, off):
      src = "icon"      位置来自角色图标实测
      src = "icon_hold" 这一拍没抓到图标 -> **沿用上一拍实测的图标偏移**
                        (地图像素, 由 last_off 传入)。位置**不会跳** —— 偏移本身
                        变化很慢 (只有走到地图边缘、小地图不再滚动时才变), 比
                        "退回框心"诚实得多。
      src = "center"    从来没有过图标偏移 (没抠模板 / 一直没找到), 只能退回模板
                        中心 (调用方**必须如实显示**这件事)

    **为什么必须有 icon_hold 这一档**: 框心与角色之间差着"图标偏移", 常达几十像素。
    一帧没抓到图标就退回框心, 等于让引擎以为角色瞬移了几十像素 —— 路线是照这个
    假位置算的, 于是"起点和角色完全不在一个地方", 回放就变成乱走。现场报的
    "有些位置经常乱走" 就是这条链: 图标偶尔匹配不上 -> 位置跳到框心 -> 控制器
    去追一个不存在的位置。

    为什么这是单独一个函数而不是塞在引擎里: 起点规划、实时跟踪、③ 页的规划预览
    三处都要用同一条换算。任何一处自己写一份, 迟早会出现"预览的起点和跑起来的不
    一样"—— 而那种偏差在界面上完全看不出来, 只表现为"路线从框心开始, 角色却站在
    几十像素外"。
    """
    try:
        cx, cy = float(fix["map"][0]), float(fix["map"][1])
    except Exception:
        return (0.0, 0.0, "center", (0.0, 0.0))
    if icon_xy is None or frame_shape is None:
        # 这一拍没抓到图标: 沿用上一拍实测的偏移 (没有才退回框心)。
        try:
            if last_off is not None:
                hx, hy = float(last_off[0]), float(last_off[1])
                return (cx + hx, cy + hy, "icon_hold", (hx, hy))
        except Exception:
            pass
        return (cx, cy, "center", (0.0, 0.0))
    try:
        fh, fw = int(frame_shape[0]), int(frame_shape[1])
        # ══ **图标必须真的在框里** ═══════════════════════════════════════════
        # 偏移超过半帧, 说明这一拍认到的**不是角色图标** —— 那个位置根本不
        # 在画面里。现场实测过一次 -174 图素, 而捕捉框只有 152 宽: 拿它去推
        # 位置, 角色会被推到地图上一个用户根本找不着的地方, 而分数照样很高
        # (位置来自匹配, 匹配是准的; 错的只有这一项偏移)。
        # 这是**物理上不可能**, 不是"不太像", 所以直接当"这一拍没抓到"处理:
        # 沿用上一拍实测的偏移, 没有才退回框心 —— 与真正没抓到图标同一条路。
        try:
            _half = min(float(fw), float(fh)) / 2.0
            if abs(float(icon_xy[0]) - fw / 2.0) > _half or \
                    abs(float(icon_xy[1]) - fh / 2.0) > _half:
                raise ValueError("icon outside frame")
        except ValueError:
            try:
                if last_off is not None:
                    hx, hy = float(last_off[0]), float(last_off[1])
                    return (cx + hx, cy + hy, "icon_hold", (hx, hy))
            except Exception:
                pass
            return (cx, cy, "center", (0.0, 0.0))
        cox, coy = (fix.get("center_off") or (0.0, 0.0))
        # 匹配给出的是**模板中心**在地图上的位置; 模板是帧裁掉一圈之后的那一块,
        # 它的中心未必还在帧中心 —— 不加这个偏移, 角色位置会整体偏掉裁掉的那半圈。
        ccx = fw / 2.0 + float(cox)
        ccy = fh / 2.0 + float(coy)
        ox = float(icon_xy[0]) - ccx
        oy = float(icon_xy[1]) - ccy
        # 偏移是**实时像素**, 先转成地图尺度再叠加 (非 1:1 标定时漏掉这一步,
        # 起点会偏出去, 而且只在非 1:1 的情况下才错, 更难发现)。
        #
        # **必须用"这一帧匹配量出来的比例"**, 不能用 ③ 页存下来的标定: 位置本身
        # 来自匹配 (可信), 而标定可能是过时的、甚至根本没对齐过 —— 两者不一致时,
        # 同一个图标偏移会被按旧比例放大/缩小, 起点就被推到另一个地方。现场表现
        # 正是"规划路线的起点和角色的真实位置完全不在一个地方" (而地图上看着
        # 还挺像那么回事)。
        try:
            _s = float(scale or 0.0)
        except Exception:
            _s = 0.0
        if not (_s > 1e-6):
            _s = float(getattr(mf, "scale", 1.0) or 1.0)
        _th = float(getattr(mf, "theta", 0.0) or 0.0)
        rx, ry = core.rot2(ox, oy, -_th)
        mx, my = rx / _s, ry / _s
        return (cx + mx, cy + my, "icon", (float(mx), float(my)))
    except Exception:
        return (cx, cy, "center", (0.0, 0.0))



def locate_player_multi(mf: "MapFrame", frames, st, icon_png=None, prior=None,
                        quads=None):
    """用**几帧**把「角色在哪」定下来 —— 单帧的结果太容易被一次误配或一次误认带走。

    现场两次报的都是同一件事: ③ 页点一下「获取角色当前位置」, 给出来的坐标和角色
    实际位置差着几十上百像素。单帧的两个环节都很脆:
      * 地图匹配: 一帧可能匹配到"分数还不低"的错地方;
      * 图标: 全画面搜索可能认到轮廓相似的东西 (路标/标签/别的箭头)。
    这里连着喂几帧 (一个 Localizer + 一个 IconChannel, 第二帧起都走带先验的跟踪,
    又准又快), 然后:
      * 地图位置取**匹配分最高**的那一帧 (最可信的那一帧说了算);
      * 图标偏移取这几帧的**中位数**, 并给出散布 —— 一帧认错会被中位数挡掉;
        散布大说明图标读不稳, 调用方**必须如实说出来**。

    返回 dict(map=(x,y), src, off, score, spread, frames, icon_xy) 或 None。
    """
    if mf is None or not frames:
        return None
    ich = None
    # 有 360° 图标库时**不需要**模板 PNG —— 库里那张就是模板, 少了 PNG 也照样
    # 定位角色。只按 "icon_png 有没有" 判断的话, 用户辛苦生成的那 360 张会被
    # 一条与它无关的条件挡在门外, 而界面上看不出任何原因。
    if icon_png or (isinstance(st, dict) and st.get("icon360_dir")) \
            or (quads and len(quads) >= 2):
        try:
            ich = IconChannel(icon_png, st, quads=quads)
            if not ich.ok:
                ich = None
        except Exception:
            ich = None
    loc = Localizer(mf, st)
    # **上一次已知的位置**: 自备图上"两处长得一样"时, 只有它能决定是哪一处
    # (见 core.locate_map_multiscale 的 prior_xy)。没给就当没有, 行为不变。
    try:
        if prior is not None and len(prior) == 2:
            loc.prior_xy = (float(prior[0]), float(prior[1]))
    except Exception:
        pass
    best = None
    offs = []
    _each = []          # 每帧的 (score, hit, frame, icon_xy) —— 位置要几帧一起平均
    for i, fr in enumerate(frames):
        if fr is None:
            continue
        # **每一帧都从零开始搜** —— 与 PlaybackEngine._locate_start 同一条纪律,
        # 而这条纪律是那次现场事故换来的 (起点偏 115 图素, 表现为"预览里那条
        # 完美的线, 一按开始回放变成完全不同的另一条")。
        #
        # 不这么做的话, 第 2 帧起是拿第 1 帧的结果做先验去**跟**的: 第 1 帧认错
        # 了, 后面几帧只会在错的地方附近"越跟越像" —— 于是**几帧一致地错**。
        # 而"几帧取中位 / 看散布"这条安全绳防的是"某几帧不一致", 恰恰防不了
        # "几帧一起错": 散布很小、分数很高、看着特别可信。
        # 现场表现就是用户现在遇到的这句: 给了一个坐标, 还挺自信, 但完全不对。
        if i > 0:
            try:
                loc.force_global()
            except Exception:
                pass
        try:
            hit = loc.update(fr, 0.1)
        except Exception:
            hit = None
        if hit is None:
            continue
        icon_xy = None
        if ich is not None:
            try:
                got = ich.update(fr, 0.6 * i)
                if got is not None:
                    icon_xy = (float(got["xy"][0]), float(got["xy"][1]))
            except Exception:
                icon_xy = None
        sc = float(hit.get("score") or 0.0)
        if icon_xy is not None:
            offs.append((icon_xy[0] - fr.shape[1] / 2.0,
                         icon_xy[1] - fr.shape[0] / 2.0))
        _each.append((sc, hit, fr, icon_xy))
        if best is None or sc > best[0]:
            best = (sc, hit, fr, icon_xy)
    if best is None:
        # 没定上也要把"最好的候选分"带回去: 调用方要拿它解释"为什么没定上"。
        return {"map": None, "src": "none", "off": (0.0, 0.0), "score": 0.0,
                "spread": 0.0, "frames": len(frames), "icon_xy": None,
                "scale": 0.0, "pos_spread": 0.0, "pos_used": 0, "margin": 0.0,
                "min_margin": 0.0,
                "cand_score": float(getattr(loc, "cand_score", 0.0) or 0.0)}
    sc, hit, fr, _icon_xy = best
    # **把"图标为什么没抓到"一并带回去**: 界面上的"没找到角色图标"有好几种
    # 原因, 而它们长得一模一样。不写出来, 用户只能猜 (现场就是"明明很明显")。
    _icon_why = ""
    try:
        if ich is not None and _icon_xy is None:
            _icon_why = str(getattr(ich, "why", "") or "")
    except Exception:
        _icon_why = ""
    off = (0.0, 0.0)
    spread = 0.0
    if offs:
        xs = sorted(o[0] for o in offs)
        ys = sorted(o[1] for o in offs)
        off = (xs[len(xs) // 2], ys[len(ys) // 2])
        spread = max(math.hypot(o[0] - off[0], o[1] - off[1]) for o in offs)
    icon_xy = ((fr.shape[1] / 2.0 + off[0]), (fr.shape[0] / 2.0 + off[1])) \
        if offs else None
    x, y, src, moff = player_map_from_fix(
        mf, hit, icon_xy, fr.shape[:2], scale=hit.get("scale"))

    # ── 位置: **几帧一起平均**, 不再"最高分那一帧说了算" ────────────────────
    # 为什么必须改: 单帧的位置自带 ~1 个实时像素级的抖动 (定位亚像素 + 图标
    # 中心的取整)。而"地图上 1 个像素"在实际场景里往往是**半米到一米** ——
    # 用户拿一次测量去"在此加目标点", 回放时就差出去一截, 而且每次差得还不一样。
    # 一帧说了算等于把这些抖动全留下; 几帧取中位再平均能把它们压掉一大半,
    # 代价只是几毫秒 (第 2 帧起的定位都走带先验的局部跟踪)。
    #
    # **先中位数再平均**: 中位数把"某一帧被误配带走"挡在外面, 平均再把剩下的
    # 抖动压小。直接平均的话, 一帧偏 50px 就把结果拽走十几像素。
    _pts = []
    for (_sc, _hit, _fr, _ic) in _each:
        try:
            _px, _py, _src2, _off2 = player_map_from_fix(
                mf, _hit, _ic, _fr.shape[:2], scale=_hit.get("scale"))
        except Exception:
            continue
        # ══ **"退回框心"的那几帧也要参与投票** ═══════════════════════════════
        # 以前这里把它们整批丢掉, 理由是"位置是框心, 不能用"。可**下面那个兜底
        # 用的正是同一批里分数最高的那一帧** —— 丢掉它们没有换来任何安全, 只是把
        # "几帧取中位"这条安全绳**关掉了**: 小地图以角色为中心的游戏 (图标永远
        # 认不出来, 每一帧都是 center) 于是变成"一帧说了算", 而那一帧正好可以
        # 是歧义里错的那一处 (现场: 一次取值跳到几百像素外)。
        # 留着它们: 位置仍然来自"帧心 + 地图匹配"这一条 (语义没变), 但多了
        # 中位/一致性这两道闸。
        _pts.append((float(_px), float(_py), float(_sc), str(_src2),
                     (float(_off2[0]), float(_off2[1])), _hit))
    pos_spread = 0.0
    pos_used = 0
    if len(_pts) >= 2:
        _mx = sorted(p[0] for p in _pts)[len(_pts) // 2]
        _my = sorted(p[1] for p in _pts)[len(_pts) // 2]
        # 只有"跟中位数看得是同一处"的帧才参与平均 (start_agree_px)
        _agree = max(2.0, _f(st, "start_agree_px", 10.0))
        _keep = [p for p in _pts
                 if math.hypot(p[0] - _mx, p[1] - _my) <= _agree]
        if len(_keep) >= 2:
            pos_spread = max(math.hypot(p[0] - _mx, p[1] - _my)
                             for p in _keep)
            _bx = sum(p[0] for p in _keep) / float(len(_keep))
            _by = sum(p[1] for p in _keep) / float(len(_keep))
            _bs = max(_keep, key=lambda p: p[2])   # 报"最可信那一帧"的分数/来源
            x, y = _bx, _by
            src, moff = _bs[3], _bs[4]
            sc = _bs[2]
            hit = _bs[5]
            pos_used = len(_keep)
    return {"map": (float(x), float(y)), "src": str(src),
            "off": (float(moff[0]), float(moff[1])),
            "score": float(sc), "spread": float(spread),
            "frames": len(frames), "icon_xy": icon_xy,
            # 图标没抓到时的原因 (给人看的一句话)。界面上那句"没找到角色图标"
            # 有好几种原因, 而它们长得一模一样 —— 现场就是"明明很明显, 就是
            # 找不到"。不写出来只能靠猜。
            "icon_why": _icon_why,
            "scale": float(hit.get("scale") or 0.0),
            # 几帧位置之间的一致程度 + 真正参与平均的帧数 —— 界面要如实说出来
            "pos_spread": float(pos_spread), "pos_used": int(pos_used),
            # **唯一性余量** (冠军比第二名高多少): 它是"这个位置是不是唯一说得通
            # 的那个"的唯一证据。0.99 分 + 0.98 分的第二名 = 别信; 0.99 分且第二
            # 名只有 0.4 = 可以信。以前它只活在匹配器内部 (不过门就直接返回 None),
            # 界面拿不到 —— 于是一旦"两个地方一样像"却都过了门, 用户看到的只有
            # 一个漂亮的分数和一个错的位置, 完全无从判断。
            "margin": float(hit.get("margin") or 0.0),
            # 取**所有帧**里最小的那个余量 (不是只看参与平均的那几帧): 余量是
            # "地图匹配唯不唯一"的属性, 与图标认没认到无关 —— 只看 _pts 的话,
            # 没抠图标模板时它会恒为 0, 界面上就变成"永远在报警"。
            "min_margin": float(min([e[1].get("margin") or 0.0 for e in _each]
                                    or [hit.get("margin") or 0.0])),
            "cand_score": float(getattr(loc, "cand_score", 0.0) or 0.0)}


def diagnose_route_fail(mf: "MapFrame", start_map, goal_map) -> str:
    """规划失败时判"是谁被堵住了", 返回一个代码给界面翻译:

      "start"        起点 (角色脚下) 落在障碍/水面里, 附近没有可走的地方;
      "goal"         目标点落在障碍/水面里, 附近没有可走的地方;
      "disconnected" 两点各自在互不连通的可走区域里 (中间被障碍隔断);
      ""             说不清 (多半是地图/掩膜本身有问题)。

    为什么值得单独判一次: 现场只写"检查障碍区是否有把路堵死", 用户根本不知道
    从哪儿查起 —— 他随手画的红色障碍可能把**自己脚下**那一块围起来了 (人也站在
    障碍里), 也可能只把**目标点**围起来了; 两种情况的处理方式完全相反 (一个在
    脚边擦一小块, 一个在目标点周围擦), 说清楚是哪一种, 用户三十秒就能修好。
    """
    try:
        if mf is None or not mf.ok or core.np is None:
            return ""
        mask = core.build_passable_mask(block_mask=mf.block,
                                        shape_hint=(mf.map_h, mf.map_w))
        if mask is None:
            return ""
        m = (mask > 127).astype(core.np.uint8)
        if not m.any():
            return ""
        n, lab = core.cv2.connectedComponents(m, connectivity=8)
        if n <= 1:
            return ""
        h, w = m.shape[:2]

        def _which(x, y, r: int = 24):
            xi, yi = int(round(float(x))), int(round(float(y)))
            if not (0 <= xi < w and 0 <= yi < h):
                return ""
            if lab[yi, xi] > 0:
                return int(lab[yi, xi])
            y0, y1 = max(0, yi - r), min(h, yi + r + 1)
            x0, x1 = max(0, xi - r), min(w, xi + r + 1)
            sub = lab[y0:y1, x0:x1]
            ys, xs = core.np.where(sub > 0)
            if ys.size == 0:
                return "blocked"
            k = int(core.np.argmin((ys + y0 - yi) ** 2 + (xs + x0 - xi) ** 2))
            return int(sub[ys[k], xs[k]])

        ls = _which(start_map[0], start_map[1])
        lg = _which(goal_map[0], goal_map[1])
        if ls == "blocked" and lg == "blocked":
            return ""
        if ls == "blocked":
            return "start"
        if lg == "blocked":
            return "goal"
        if not ls or not lg:
            return ""
        if ls != lg:
            return "disconnected"
        return ""
    except Exception:
        return ""


def reachable_ratio(mf: "MapFrame", pt) -> float:
    """从 pt 出发能走到的区域占"地图里所有可走像素"的比例。

    它是"起点被围在死区里"这件事最直观的证据: 现场用户画的红色障碍把整张图盖满、
    只留几条路时, 站在村里的人脚下就是一个几十像素的死区 —— 规划当然失败, 但
    光看地图完全看不出来 (红色也是"障碍", 只是太密了)。
    返回 -1 表示判不出来。
    """
    try:
        if mf is None or not mf.ok or core.np is None:
            return -1.0
        mask = core.build_passable_mask(block_mask=mf.block,
                                        shape_hint=(mf.map_h, mf.map_w))
        if mask is None:
            return -1.0
        m = (mask > 127).astype(core.np.uint8)
        total = int(m.sum())
        if total <= 0:
            return -1.0
        n, lab = core.cv2.connectedComponents(m, connectivity=8)
        if n <= 1:
            return -1.0
        h, w = m.shape[:2]
        xi, yi = int(round(float(pt[0]))), int(round(float(pt[1])))
        if not (0 <= xi < w and 0 <= yi < h):
            return -1.0
        r = 24
        lab_here = int(lab[yi, xi])
        if lab_here <= 0:
            y0, y1 = max(0, yi - r), min(h, yi + r + 1)
            x0, x1 = max(0, xi - r), min(w, xi + r + 1)
            sub = lab[y0:y1, x0:x1]
            ys, xs = core.np.where(sub > 0)
            if ys.size == 0:
                return 0.0
            k = int(core.np.argmin((ys + y0 - yi) ** 2 + (xs + x0 - xi) ** 2))
            lab_here = int(sub[ys[k], xs[k]])
        # 就近取的那一块可能会取到"最近的一条路", 那是好事: 说明脚下只是没画路,
        # 不是被封死。真正被封死时, 最近的开放像素也在很近的地方、但那一块很小。
        return float((lab == lab_here).sum()) / float(total)
    except Exception:
        return -1.0


# ══════════════════════════════════════════════════════════════════════════
# 规划: 障碍 + 道路势场上的 A*
# ══════════════════════════════════════════════════════════════════════════

class RoutePlanner:
    """A* 规划器 (带缓存与"卡死点打洞")。

    要点, 每一条都是现场会踩的坑:
      * **道路是偏好不是禁止**: 用户标出来的路只是"大致这段", 认漏一段就判无解
        是不可接受的。所以道路只进代价图 (road_cost 倍率), 不进可通行掩膜;
        只有用户手画的障碍才真的不可走。
      * **拉直要验证整段可走**(core 里的 string pulling 负责), 而且拉直**必须看
        代价** —— 否则它会把好不容易规划出来的沿路折线一刀切成穿野地的直线。
      * **失效即重规划**: 起点挪得远、目标变了、卡死点打了洞, 都会让缓存失效。
        重规划本身是毫秒级 (栅格上限 640), 不必吝啬。
    """

    def __init__(self, mf: MapFrame, st: Dict[str, Any],
                 log: Optional[Callable[[str], None]] = None):
        self.mf = mf
        self.st = st
        self.log = log or (lambda _m: None)
        self._cost = None
        self._prefer = None
        self._passable_base = None
        self._halos: List[Tuple[float, float, float, float]] = []   # x,y,r,expire
        self.plans = 0
        self.fails = 0
        self._build_base()

    # ------------------------------------------------------------------
    def _build_base(self):
        mf = self.mf
        if not mf.ok:
            return
        self._passable_base = core.build_passable_mask(
            block_mask=mf.block, shape_hint=(mf.map_h, mf.map_w))
        self.road_ratio = 0.0
        if mf.road is not None and _b(self.st, "use_road"):
            try:
                self._cost = core.road_cost_map(
                    mf.road,
                    road_cost=_f(self.st, "road_cost", 0.25),
                    off_cost=_f(self.st, "off_cost", 2.50),
                    edge_cost=_f(self.st, "edge_cost", 1.00))
                self._prefer = mf.road
                self.road_ratio = core.mask_passable_ratio(mf.road)
            except Exception as exc:
                self.log("道路势场构建失败: %r" % (exc,))
                self._cost = None
                self._prefer = None
        self.blocked_ratio = 1.0 - core.mask_passable_ratio(self._passable_base)

    # ------------------------------------------------------------------
    def add_halo(self, x: float, y: float, r: float, ttl: float, now: float):
        """在卡死点周围"打洞": 让重规划绕开这个陷阱, 而不是一次一次撞回去。"""
        try:
            self._halos.append((float(x), float(y), max(6.0, float(r)),
                                float(now) + max(1.0, float(ttl))))
            if len(self._halos) > 32:
                self._halos = self._halos[-32:]
        except Exception:
            pass

    def prune_halos(self, now: float):
        self._halos = [h for h in self._halos if h[3] > now]

    def clear_halos(self):
        self._halos = []

    @property
    def halos(self):
        return list(self._halos)

    # ------------------------------------------------------------------
    def _passable_now(self):
        if self._passable_base is None:
            return None
        if not self._halos:
            return self._passable_base
        m = self._passable_base.copy()
        for (hx, hy, hr, _exp) in self._halos:
            try:
                cv2.circle(m, (int(round(hx)), int(round(hy))),
                           int(round(hr)), 0, -1)
            except Exception:
                pass
        return m

    def plan(self, start_map: Sequence[float], goal_map: Sequence[float]):
        """返回地图像素折线 (list[[x, y]]) 或 None。"""
        if self._passable_base is None or not hasattr(core, "plan_route_astar"):
            return None
        mask = self._passable_now()
        if mask is None:
            return None
        clearance = _i(self.st, "clearance_px", 4)
        common = dict(allow_diag=_b(self.st, "allow_diag", True),
                      grid_max=_i(self.st, "grid_max", 640),
                      simplify_eps=_f(self.st, "simplify_eps_px", 2.0),
                      out_step=_f(self.st, "out_step_px", 6.0))
        tries = []
        tries.append((clearance, self._cost, self._prefer))
        if clearance > 0:
            # 起点被障碍"胀"进死角时, 不放余量往往还能出去 —— 这是最有用的一手。
            tries.append((0, self._cost, self._prefer))
        if self._cost is not None:
            # 道路势场理论上不会让搜索无解, 但代价图异常时要有退路。
            tries.append((0, None, None))
        for (cl, cost, prefer) in tries:
            try:
                pts = core.plan_route_astar(mask, start_map, goal_map,
                                            clearance=cl, cost=cost,
                                            prefer_mask=prefer, **common)
            except Exception as exc:
                self.log("规划异常: %r" % (exc,))
                pts = None
            if pts and len(pts) >= 2:
                self.plans += 1
                return [[float(p[0]), float(p[1])] for p in pts]
        self.fails += 1
        return None

    def plan_via(self, start_map: Sequence[float],
                 stops: Sequence[Sequence[float]]):
        """依次经过 stops 里的每一站 (最后一站是终点), 拼成一条折线。

        每一段单独规划而不是把中途点当"必须经过的格子": 分段规划在有障碍时更
        稳 (一段失败不影响其它段), 而且每段都能享受 A* 自己的拉直与简化。
        一段失败就整条放弃并如实返回 None —— 悄悄跳过某一站会让用户以为
        "路都走到了", 那比失败更糟。
        """
        if not stops:
            return None
        full: List[List[float]] = []
        cur = [float(start_map[0]), float(start_map[1])]
        for stop in stops:
            seg = self.plan(cur, stop)
            if seg is None:
                return None
            if full:
                seg = seg[1:]
            full.extend(seg)
            cur = [float(stop[0]), float(stop[1])]
        return full if len(full) >= 2 else None


# ══════════════════════════════════════════════════════════════════════════
# 路径跟踪: Pure Pursuit + 航向 PWM + 转向速率在线辨识
# ══════════════════════════════════════════════════════════════════════════

class PathFollower:
    """把一条折线变成"按哪个键、按多久"。

    本项目的执行机构只有键 (前/后/左/右/加速), 没有连续的方向盘:
      * **前进** = 按住前进键 (可以 PWM, 有游戏需要点按);
      * **转向** = 在一个调节周期内按住转向键 duty 比例的时间 (PWM)。
    于是 Pure Pursuit 的连续转向量 delta 被换算成 duty:
        duty = |航向误差| / (转向速率 × 调节周期)
    "转向速率"是**在线辨识**出来的: 按住键的时间与实测航向变化做比值, 用 EMA
    收敛。装备/游戏/帧率不同, 这个值差好几倍, 手调一个固定值在现场必然是错的。
    """

    def __init__(self, st: Dict[str, Any]):
        self.st = st
        self.pts: List[List[float]] = []
        self.total = 0.0
        self.s = 0.0
        # 在线辨识的转向速率 (rad/s, 幅值) 与"没按键时的漂移"
        self.turn_rate = math.radians(clamp(_f(st, "turn_rate_deg_s", 180.0),
                                            10.0, 2000.0))
        self.drift_rate = 0.0
        # 鼠标灵敏度 (度/像素)。初值来自设定, 之后一路用实测的"转了这么多度 /
        # 推了这么多像素"校准 —— 它是鼠标转向能不能收敛的唯一关键量。
        self.deg_per_px = max(0.02, _f(st, "mouse_deg_per_px", 0.30))
        self._phase = 0.0
        # 前进键 PWM 的**独立相位**。原来前进 PWM 借用转向的 self._phase, 而那个
        # 相位在「航向已经对准」(死区内) 时每拍都被清零 -> ph 恒为 0 -> 「ph < duty」
        # 恒成立 -> **走直线时占空比完全失效**: 收油和减速一律不生效, 一直满油门
        # 冲过终点。现场就是「明明调小了油门 / 提前收油, 角色还是冲到目标前面去」。
        self._fwd_phase = 0.0
        self._dir = 0
        self._duty = 0.0
        # ---- 2D 引导 (见 pathfinder_2d.py) ----
        # 视图变换**由引擎注入** (只有它知道客户区尺寸与标定), 这里先按设定造一个
        # 默认的 —— 于是本类在离线自检里也能整条跑通。
        self.view = p2d.ViewMap(st)
        self.clicker = p2d.ClickPlanner(st)
        self.keys8 = p2d.Keys8(st)
        self._t2d = 0.0
        self._calib_t0 = None          # 2D 标定期从哪一拍开始 (整场封顶用)
        self._pressed_t = 0.0          # 本帧按住转向键的时长
        self._dir_signed_t = 0.0       # 方向带符号的按住时长
        self._mouse_acc = 0
        self._mouse_deg_acc = 0.0
        self.turning = False
        # 这一拍的朝向是哪来的 ("icon" / "motion" / "") —— 由引擎在每拍喂进来
        # (缺省 "" 就是"图标朝向", 离线自检里的行为逐字节不变)。
        self.hdg_src = ""
        self.heading_err = 0.0
        self.cross_err = 0.0
        self.lookahead = None
        self.foot = None
        self.arrived = False
        self.done = False
        # 贴不上终点时的"停手"判据 (见 step 里到达判定那一段)
        self._stall = 0.0
        self._best_dg = None
        self._brake = False
        # 收尾靠拢 (creep): "松手就站住"的游戏必须靠它走完最后那几个像素
        self._creep_fwd = False
        self._creep_on = False
        self._creep_t = 0.0
        self._creep_best = None
        self._creep_tries = 0
        self._v_cruise = 0.0        # "按住前进键大概跑多快" (地图像素/秒)
        self._prev_xy = None        # 上一拍的实测位置 (用来判"人到底动没动")
        self._still = 0.0           # 连续"位置没变"的时长 (秒)
        # 报给界面用: 最近一次"人到终点的直线距离"和"为什么停"
        self.last_dg = None
        self.arrive_note = ""

    # ------------------------------------------------------------------
    @property
    def mode2d(self) -> bool:
        """这一场是 2D 还是 3D。

        **做成属性而不是构造时定下的布尔量**: 引擎在 prepare() 里会把设定整体
        换掉 (convert_live_px 把"实时像素"换算成地图像素, 并重建 st), 那时候
        move_mode 才最终确定。存成布尔量就会出现"界面上选了 2D, 引擎还在转镜头"
        这种只在真机上才看得见的错位。
        """
        try:
            return str((self.st or {}).get("move_mode", "3d")
                       or "3d").strip().lower() == "2d"
        except Exception:
            return False

    def bind_settings(self, st: Dict[str, Any]) -> None:
        """设定被换掉之后, 2D 那三个子系统要跟着重建 (它们的参数在构造时读)。"""
        self.st = st
        self.view = p2d.ViewMap(st)
        self.clicker = p2d.ClickPlanner(st)
        self.keys8 = p2d.Keys8(st)

    # ------------------------------------------------------------------
    def set_path(self, pts: Sequence[Sequence[float]], keep_progress: bool = False):
        old_s = self.s
        self.pts = [[float(p[0]), float(p[1])] for p in (pts or [])]
        self.total = polyline_length(self.pts)
        self.s = 0.0
        if keep_progress and self.pts:
            # 重规划后尽量接着走 (否则每重规划一次都要从头投影, 进度会回跳)。
            pr = project_on_polyline(self.pts, *(self.foot or self.pts[0]))
            if pr is not None:
                self.s = clamp(pr[0], 0.0, self.total)
        self.arrived = False
        self.done = False
        self._phase = 0.0
        self._dir = 0
        self._duty = 0.0
        self._stall = 0.0
        self._best_dg = None
        self._brake = False
        self._creep_fwd = False
        self._creep_on = False
        self._creep_t = 0.0
        self._creep_best = None
        self._creep_tries = 0
        self._v_cruise = 0.0
        self._prev_xy = None
        self._still = 0.0
        self.last_dg = None
        self.arrive_note = ""
        # 换路线 = 换一条要送达的路点序列。不清空点击器的话, 上一个落点会被当成本
        # 条路线的落点: 新路线起步时它可能"就在脚下", 于是引擎以为这一击已经送到,
        # 立刻改点下一处 —— 现场就是"一开跑就乱抖一下"。
        try:
            self.clicker.reset()
            self.keys8.reset()
        except Exception:
            pass
        del old_s

    def remaining(self) -> float:
        return max(0.0, self.total - self.s)

    @property
    def finishing(self) -> bool:
        """是不是已经在终点跟前收尾 (收油 / 轻点靠拢 / 已经到达)。

        收尾阶段**不能算"卡死"**: 这时角色本来就只走几个像素, "长时间没有位移"
        的判据必然成立 —— 而后退脱离只会把人从目标前面拉走。收尾有它自己的
        三条出路 (踩上了 / 一步之内 / 贴不上), 由到达判定负责收车。
        """
        return bool(self.arrived or self._brake or self._creep_fwd)

    # ------------------------------------------------------------------
    def _lookahead_point(self, x: float, y: float, heading: float,
                         speed: float, tangent: float):
        base = _f(self.st, "l1_min_px", 10.0)
        gain = _f(self.st, "l1_speed_gain", 0.55)
        l1 = base + gain * max(0.0, speed)
        # 曲率自适应: 看前方 L1 这一段的方向变化, 转得越急前视越近 ——
        # 这正是"高速过弯切内角"的解药 (Advanced Pure Pursuit 的 L1 曲率项)。
        ahead = point_at_arclen(self.pts, self.s + l1)
        if ahead is not None:
            tb = bearing_of(ahead[0] - x, ahead[1] - y)
            curve = abs(ang_diff(tb, tangent))
            l1 *= 1.0 / (1.0 + _f(self.st, "l1_curve_gain", 1.60)
                         * curve / (math.pi / 4.0))
        # 下限就是 l1_min: 把前视压到几个像素, 等于让控制器去追一个几乎就在脚下
        # 的点 —— 那是纯反馈, 一点预瞄都没有, 现场就是"一路小幅左右抖"。
        l1 = clamp(l1, _f(self.st, "l1_min_px", 14.0),
                   _f(self.st, "l1_max_px", 90.0))
        tgt = point_at_arclen(self.pts, self.s + l1)
        return tgt, l1

    # ------------------------------------------------------------------
    def step(self, x: float, y: float, heading: Optional[float], speed: float,
             dt: float, prev_err: float = 0.0, now: Optional[float] = None):
        """算一帧的输入意图。

        返回 dict(fwd, back, left, right, mouse=(dx, dy), turning, err, l1,
                  remain, cross, arrived, note)
        2D 模式下还会多出三个键:
            pointer_map = (mx, my) | None  指针应该落在**地图**上的哪个点
            lmb         = bool             左键是否应当按住
            click       = bool             这一拍是不是"新发起的一次点击"
            driving     = bool             这一拍在不在主动推进 (3D/2D 统一给加速用)
        注意: 这里**不关心加速键**, 加速由 SprintGovernor 独立决定。
        """
        out = {"fwd": False, "back": False, "left": False, "right": False,
               "mouse": (0, 0), "turning": False, "err": 0.0, "l1": 0.0,
               "remain": 0.0, "cross": 0.0, "arrived": False, "note": "",
               "pointer_map": None, "lmb": False, "click": False,
               "driving": False}
        # 2D 的点击时机需要**绝对时间** (超时/最小间隔/按住时长都是秒)。
        # 由调用方传进来 (QThread 里那套时间基准与 clock() 不是同一个), 不传就用
        # 本地时钟 —— 离线自检于是可以喂假时间, 把"点了几次、隔了多久"逐拍断言。
        self._t2d = time.monotonic() if now is None else float(now)
        if len(self.pts) < 2:
            out["arrived"] = True
            return out
        pr = project_on_polyline(self.pts, x, y)
        if pr is None:
            out["arrived"] = True
            return out
        s_raw, fx, fy, _seg, _t = pr
        tol = _f(self.st, "backtrack_tol_px", 14.0)
        # 单调进度轴: 允许少量回退 (被挤回去), 但不允许因为自交/邻近段而整体回跳。
        if s_raw > self.s:
            self.s = s_raw
        elif self.s - s_raw > tol:
            self.s = s_raw
        self.foot = (fx, fy)
        remain = self.remaining()
        out["remain"] = remain
        out["l1"] = 0.0

        # 横向误差 (带符号: 正 = 目标在右手边), 供遥测与脱困判断。
        tangent = tangent_at_arclen(self.pts, self.s)
        if heading is not None:
            tb = bearing_of(fx - x, fy - y)
            if math.hypot(fx - x, fy - y) > 1e-6:
                self.cross_err = ang_diff(tb, heading) * math.hypot(fx - x, fy - y)
        out["cross"] = self.cross_err

        arrive = max(0.0, _f(self.st, "arrive_radius_px", 6.0))
        _dg = math.hypot(self.pts[-1][0] - x, self.pts[-1][1] - y)
        _dg_new = _dg          # 后面"收油门"那一段复用同一个距离
        # 报出去给用户看: 「剩余 N px」是**弧长**余量, 和"人到终点还有多远"
        # 不是一回事 —— 侧向偏出去时弧长走完了人却还在旁边。两个数一起给,
        # 才能一眼分清是"判定过早"还是"目标点标偏了"。
        out["dg"] = _dg
        self.last_dg = _dg
        # **"按住前进键大概跑多快"** —— 收尾点按恰好发生在角色**已经停住**的时候,
        # 拿当前速度估"点一下会走多远"必然低估, 于是点过头 (实测: 停在目标 2.8px
        # 处、还在转身时点一下, 人直接被推到 6.9px 外)。所以只在"确实在动"的拍上
        # 更新它, 停住之后保留这份记忆。
        # 人到底动没动 —— **用位置自己算, 不信外部给的速度**: 位置是第一手事实,
        # 速度是别人平滑过的 (还带滞后), 拿它判"站住了没有"会把刚停下那一拍也
        # 算成"还在动", 于是"一步之内"的收车判据迟迟不成立。
        if self._prev_xy is not None:
            if math.hypot(x - self._prev_xy[0], y - self._prev_xy[1]) < 0.05:
                self._still += dt
            else:
                self._still = 0.0
        self._prev_xy = (float(x), float(y))
        _v = max(0.0, float(speed or 0.0))
        if _v > self._v_cruise:
            self._v_cruise += (_v - self._v_cruise) * 0.35   # 跑起来就跟上
        else:
            # 慢下来只**慢慢**忘: 收尾点按就发生在"已经站住"的时候, 这时要按
            # "按住键大概能跑多快"来估这一步, 不能按当前速度 (那是 0)。
            self._v_cruise = max(0.0, self._v_cruise - self._v_cruise * 0.10 * max(0.0, dt))
        # **到达只有一个依据: 再也靠不近** —— 不是"进了半径就算到"。
        #
        # 这里原来还有一条"进圈即到达"(`remain <= arrive` 且 `dg <= arrive*1.6`),
        # 它的后果是**人还在往前走的时候就被判定到达**: 键控接口一拍就走
        # speed/控制频率 个像素 (20Hz、95px/s 就是 4.75px), 判定落在哪一拍, 人就
        # 停在目标前面那 4~6px。现场看到的就是"进度 96%、剩余 5px、角色和目标
        # 差着一段"。
        #
        # 现在剩四条出路, 少一条就是"停早了"或"永远不停":
        #   ① **踩上了**: 人到终点的直线距离进了"贴上"的容差 —— 正常收车;
        #   ② **冲过了**: 曾经到过很近的地方, 现在却在变远 —— 已经越过终点,
        #      再走只会更远, 就地收车 (这是"半径设 0"时的主要出路);
        #   ③ **一步之内**: 收尾点按已经不可能更准 (点一下的落点误差比不动更大),
        #      或者点按次数用完了 —— 键控接口的粒度就到这儿了;
        #   ④ **贴不上**: 收尾点按也点过了, 却一秒没有再更近 —— 定位粒度/游戏
        #      碰撞让人靠不到更近。这是诚实的收车理由, 不是"判定过早"。
        #
        # **武装条件必须是"两个都满足"**: 只剩最后一小段弧长, 而且人确实已经
        # 贴到终点附近。只看距离是不够的 —— 路线在终点前拐弯时, 引擎会先觉得
        # "离终点只有 12px"(其实是切角路过), 接着距离变大, 于是被判成"冲过头了"
        # 并在离终点还很远的地方收车。
        _last_stretch = max(arrive * 4.0,
                            _f(self.st, "arrive_last_px", 40.0))
        _near_r = max(arrive * 1.6, _f(self.st, "arrive_near_px", 12.0))
        _touch_r = max(0.05, _f(self.st, "arrive_touch_px", 2.0))
        _armed = (remain <= _last_stretch) and (_dg <= _near_r)
        if _armed:
            if self._best_dg is None or _dg < self._best_dg - 0.3:
                self._best_dg = _dg
                self._stall = 0.0
            elif not self.turning:
                # 正在原地转向 = 控制器还在干活, 这段"没更近"不算"贴不上"
                # (否则会在"还没转过去"的时候就宣布到达)。
                self._stall += dt
            # 越过终点的余量要**紧**: 它就是"最多冲出去多远"。3px 太松 ——
            # 一个控制拍本来就走 4~5px, 再白送 3px, 用户看到的就是"还差一截"。
            _overshot = (self._best_dg is not None
                         and _dg > self._best_dg + max(1.5, arrive * 0.5))
            # 已经贴到终点了就别再纠结 (定位本身就有亚像素抖动)
            _touching = _dg <= _touch_r
            # **一步之内**: 人已经停住, 而"再点一下"已经不可能更准 (点一下的落点
            # 误差比不动更大), 或者收尾点按的次数已经用完 —— 这就是键控接口能给到的
            # 最准落点 (误差 ≤ 半个控制拍)。既不是"判定过早", 也不是"贴不上"。
            #
            # **不能只看"剩余距离 < 一步"就收车**: 这段判定跑在收尾点按**之前**,
            # 只看距离会抢在点按前面收车 —— 一次都不点, 人正好停在离目标一个
            # 控制拍的地方 (现场: "离目标直线 4.7px" 而一个控制拍正好走 4.7px)。
            _step_px = self._v_cruise * max(
                _f(self.st, "creep_pulse_s", 0.05), max(1e-3, float(dt)))
            _slack_px = max(0.05, _f(self.st, "arrive_touch_px", 2.0))
            _can_press = bool(
                _step_px <= _dg * 2.0 - _slack_px
                and self._creep_tries < max(1, _i(self.st, "creep_max_tries", 4)))
            _in_step = bool(
                not _can_press
                and self._still >= max(0.05, 0.5 * _f(self.st, "creep_pause_s", 0.30))
                and self._stall >= max(0.05, _f(self.st, "creep_pause_s", 0.30))
                and 0.0 < _dg <= max(_touch_r, _step_px))
            if _touching or _overshot or _in_step or \
                    self._stall >= max(0.2, _f(self.st, "arrive_settle_s", 1.0)):
                self.arrived = True
                out["arrived"] = True
                out["note"] = ("touch" if _touching else
                               "overshoot" if _overshot else
                               "step" if _in_step else "stall")
                self.arrive_note = out["note"]
        if self.arrived:
            self._best_dg = None
            self._stall = 0.0
            self._creep_fwd = False
            self._dir = 0
            self._duty = 0.0
            return out

        if heading is None and not self.mode2d:
            # 没有朝向通道 (没抠图标 / 这一帧没抓到): 只能开环往前顶。
            # **2D 不走这条** —— 2D 的引导方向是"落点相对角色", 压根不需要朝向
            # 通道。这是 2D 比 3D 少一个必备前置条件的地方: 3D 没图标模板就只能
            # 开环直走, 2D 照样能拐弯、照样能贴到终点。
            out["fwd"] = True
            out["note"] = "no-heading"
            return out

        # 最后一小段**直接盯终点本身**: 前视点会被 clamp 到路径末端, 那时它离终点
        # 还差一个前视距离, 控制器于是把最后那几个像素"切角"切掉 —— 现场就是
        # "明明还没到就打住了"。这一段不需要预瞄 (没有下一个弯了), 盯死终点最准。
        if remain <= max(arrive * 2.0, _f(self.st, "l1_min_px", 14.0)):
            tgt = (float(self.pts[-1][0]), float(self.pts[-1][1]))
            l1 = remain
            self.lookahead = tgt
            out["l1"] = l1
            # 最后这一段: 贴到跟前就松油门 (见下面 fwd_duty 那段)。
            # **对所有半径都生效**: 引擎"看到"的距离是 10Hz 定位测出来的, 比真实
            # 位置滞后一拍 —— 等它测到"只剩 2.8px"时, 人已经凭惯性冲过去了。
            # 实测: 半径 2 时靠"发现冲过头"来收车, 结果停在 8.2px; 加了收油
            # 之后同一场景停在 2.8px。
            # 收油半径。
            #   * 开着"轻点靠拢"(老行为): 照旧按到达半径提前收油 (arrive x 1.2),
            #     让惯性把人送进去, 剩下那几像素交给点按 —— 这是原来调好的搭配。
            #   * 关掉 (默认): **不再跟着到达半径放大**。那个 1.2 倍正是现场那句
            #     "引导符号还停在前头, 角色就停了"的出处: 到达半径 6 时收油线是
            #     7.2px, 松手就站住的游戏于是停在离符号 6~7px 的地方。
            #     改成只按 arrive_brake_px 收油 —— 人要走到符号跟前才收车。
            # **收车线就是「贴上」容差**: 一直往前走, 走到容差里才松手停车。
            #
            # 老行为是提前在 arrive_brake_px 收油站住, 再用「轻点靠拢」一下一下
            # 挤进去 —— 用户明确不要点按: 要的是"直接走到这个容差对应的位置才停"。
            # 所以轻点靠拢整套删掉, 收油线也不再是一个拍脑袋的固定值。
            #
            # 但"容差"和"收车线"不能直接画等号: 这一拍松手, 人**这一拍还会往前
            # 走 speed×dt**。所以收车线要往前让出正好这一拍的距离 ——
            #   * **松手就站住**的游戏: 目标附近 speed 已经接近 0, 让出的量≈0,
            #     于是就是"走到容差位置才停", 正是用户要的;
            #   * **有惯性**的游戏: speed 还很大, 让出的量自动变大, 提前量随之
            #     变大, 人滑到点上而不是滑过去。
            # 这个提前量是**算出来的、不需要用户调**, 也不该调 —— 它就是"一拍"。
            _lead = max(0.0, float(speed or 0.0)) * max(1e-3, float(dt))
            self._brake = bool(_dg_new <= _touch_r + _lead)
            # 收油是给**有惯性**的游戏用的 ("让惯性把人送进去")。"松手就站住"的
            # 游戏里它等于**自己把角色停在目标前几个像素**, 然后"一秒没更近"还会
            # 把这次自己造成的停车判成"贴不上"。所以收油之后要配一套轻点靠拢:
            # 只在"停住了、还没踩上目标、而且一拍跨不过去"时才点 (见 _creep_step)。
            _aligned = True
            if heading is not None:
                # 朝向还没对准目标时**不许点按**: 这一刻按前进键是往侧面走。
                _des = bearing_of(tgt[0] - x, tgt[1] - y)
                _aligned = abs(ang_diff(_des, heading)) <= math.radians(
                    clamp(_f(self.st, "creep_align_deg", 25.0), 3.0, 120.0))
            self._creep_fwd = False
        else:
            self._brake = False
            self._creep_fwd = False
            tgt, l1 = self._lookahead_point(x, y, heading, speed, tangent)
        if tgt is None:
            out["arrived"] = True
            return out
        self.lookahead = tgt
        out["l1"] = l1
        des = bearing_of(tgt[0] - x, tgt[1] - y)
        # ══ 2D: 从这里开始, 转向环整个换成"落点环" ══
        if self.mode2d:
            self._step_2d(x, y, tgt, heading, dt, speed, des, tangent, out)
            return out
        err = ang_diff(des, heading)
        self.heading_err = err
        out["err"] = err

        dz = math.radians(clamp(_f(self.st, "turn_dead_zone_deg", 6.0), 0.0, 60.0))
        # 迟滞: 进死区要 |err| < dz, 出死区要 |err| > dz*1.6 ——
        # 单阈值会在边界上以控制频率来回抖, 屏幕上就是"角色在抖头"。
        thresh = dz * (1.6 if self.turning else 1.0)
        if abs(err) <= thresh:
            self.turning = False
            self._dir = 0
            self._duty = 0.0
            self._phase = 0.0
        else:
            self.turning = True
            period = max(0.03, _f(self.st, "turn_pwm_period_s", 0.20))
            rate = max(1e-3, abs(self.turn_rate))
            # 基准占空比: 一个周期全按能转 rate*period; 要转 |err| 就按这么多比例。
            duty = abs(err) / (rate * period)
            duty *= _f(self.st, "turn_kp", 1.00)
            # 同鼠标那一路: "移动方向"推出来的朝向滞后, 占空比按同一个系数收小
            # (否则一拍按满, 人转过头再等读数追上来 = 画龙)。
            if str(getattr(self, "hdg_src", "")) == "motion":
                duty *= clamp(_f(self.st, "motion_heading_gain", 0.35),
                              0.02, 1.0)
            # D 项: 误差正在快速收敛时提前收手, 抑制超调摆动。
            kd = _f(self.st, "turn_kd", 0.18)
            if kd > 0.0 and dt > 1e-4:
                d_err = (abs(err) - abs(prev_err)) / dt
                duty += kd * d_err / max(1e-3, rate)
            duty = clamp(duty, _f(self.st, "turn_min_duty", 0.10),
                         _f(self.st, "turn_max_duty", 1.00))
            # 顺时针 (罗盘角增大) = 右, 逆时针 = 左。
            want = 1 if err > 0 else -1
            if _b(self.st, "turn_invert"):
                want = -want
            if want != self._dir:
                self._dir = want
                self._duty = duty
                self._phase = 0.0
            else:
                self._duty = duty
            self._phase += dt
            if self._phase >= period:
                self._phase -= period

        mode = str(self.st.get("turn_mode", "keys") or "keys")
        if self.turning:
            if mode == "mouse":
                # 鼠标转向: 把"还差多少度"换算成"推多少像素"。
                #
                # 三条都是现场踩出来的:
                #  1. **必须用在线辨识出来的灵敏度**, 不能用设定里那个数。
                #     不同游戏/不同 DPI 下"1 像素等于多少度"能差十倍, 拿一个猜的
                #     值去推, 每一拍不是推不够就是推过头 —— 表现就是镜头来回甩、
                #     角色顺着镜头方向斜着走 ("侧着走" 的元凶)。
                #  2. **每拍按角度限幅**: 即使灵敏度一时还不准, 单拍也不可能把
                #     镜头拧过头 (限幅 + 下一拍用新读数纠回来 = 稳定收敛)。
                #  3. 死区外用**增益 < 1** 逼近, 而不是一步到位: 航向读数是 10~20Hz
                #     的离散采样, 一步到位必然过冲。
                deg_need = math.degrees(abs(err))
                gain = clamp(_f(self.st, "mouse_gain", 0.55), 0.05, 1.0)
                # 朝向是**从移动方向推出来**的 (没有图标朝向通道, 见
                # PlaybackEngine._motion_heading): 那条读数天生滞后 —— 镜头转过去
                # 之后要等一小段, 移动方向才跟上来。用图标朝向那一档的增益去推,
                # 每一拍都在"还没看到已经转了"的情况下继续推 -> 过冲 -> 画龙。
                if str(getattr(self, "hdg_src", "")) == "motion":
                    gain = min(gain, clamp(_f(self.st, "motion_heading_gain",
                                              0.35), 0.02, 1.0))
                step_deg = min(deg_need * gain,
                               _f(self.st, "mouse_max_deg", 22.0))
                per_px = max(0.02, float(self.deg_per_px))
                px = int(round(step_deg / per_px)) * self._dir
                cap = max(8, _i(self.st, "mouse_step_px", 60))
                if abs(px) > cap:
                    px = cap if px > 0 else -cap
                if px and getattr(self, '_mouse_feedback_fresh', True):
                    out["mouse"] = (px, 0)
                    self._mouse_acc += px
                    self._mouse_deg_acc += deg_need * self._dir
            else:
                period = max(0.03, _f(self.st, "turn_pwm_period_s", 0.20))
                on = self._phase < self._duty * period
                out["left"] = bool(on and self._dir < 0)
                out["right"] = bool(on and self._dir > 0)
                if on:
                    self._pressed_t += dt
                    self._dir_signed_t += dt * self._dir
        out["turning"] = bool(self.turning)

        if _b(self.st, "auto_forward", True):
            fwd_duty = clamp(_f(self.st, "fwd_duty", 1.0), 0.05, 1.0)
            # ══ 终点前**不再收油** ══
            #
            # 这里原来是"接近终点就把占空比乘一个 0.28~1 的系数收油"。它的现场
            # 后果, 用户描述得非常准:
            #   收油 -> 占空比掉到 0.28 -> 前进键变成 0.25 秒周期里**50 毫秒一下
            #   的点按** -> 点得太快, 这一下游戏根本没让人动 -> 一秒没位移又被
            #   判成卡死 -> **进脱困**。
            #
            # 也就是说: 想用"降占空比"来减速, 在只有按键的接口上等于"把走路变成
            # 一顿一顿地戳", 而戳得太短游戏是不认的。用户的要求只有一句 ——
            #   **永远不会变成一点点前进, 永远直接走到目标位置;**
            #   **贴多近, 由「贴上」容差决定。**
            # 所以这段整个删掉: 前进键要么按着、要么松开, 中间不出现"点一下"。
            # 减速不再靠占空比, 只靠收车线 (见上面 _brake 那一段, 它按"这一拍
            # 会走多远"提前量算, 不需要调、也不会把人戳停)。
            # **进容差才松手** (收车线见上面 _brake 那一段)。
            #
            # 这里删掉了两样东西, 都是用户明确不要的:
            #   * 「轻点靠拢」—— 停在目标前几像素, 再一点一点挤过去;
            #   * 「走到跟前才停」那一套按距离压油门的缓行 —— 它一样是一顿一顿
            #     地挪, 只是换了个说法。
            # 现在的行为只有一句话: **一直往前走, 走到「贴上」容差里就松手停车**。
            if self._brake:
                fwd_duty = 0.0
            # 前进 PWM 的相位**无条件独立推进** (见 __init__ 里 _fwd_phase 的说明):
            # 借用转向相位的话, 航向一对准它就被清零, 占空比等于没有 —— 收油、
            # 减速、慢慢走进容差全都不会生效。
            _period = max(0.05, _f(self.st, "fwd_pwm_period_s", 0.25))
            self._fwd_phase += max(0.0, float(dt))
            while self._fwd_phase >= _period:
                self._fwd_phase -= _period
            if fwd_duty >= 0.99:
                out["fwd"] = True
            elif fwd_duty <= 0.001:
                out["fwd"] = False
            else:
                out["fwd"] = bool(self._fwd_phase / _period < fwd_duty)
        out["driving"] = bool(out.get("fwd")) and not bool(out.get("back"))
        return out

    # ------------------------------------------------------------------
    def _step_2d(self, x: float, y: float, tgt, heading: Optional[float],
                 dt: float, speed: float, des: float, tangent: float,
                 out: Dict[str, Any]) -> None:
        """2D 引导: 把前视点变成"指针落点 / 八向键"。

        与 3D 的转向环一一对应:

            3D 的「航向误差 err」 —— 2D 里不存在: 谁都不用"转", 直接指过去;
            3D 的「转向占空比」   —— 换成 2D 的「点击时机 / 指针位置」;
            3D 的「前进键」       —— 2D 里前进是点击/指针的**副作用**, 不单独按。

        "朝向"在 2D 里只剩一个用途: 脱困时要知道"现在的反方向 / 侧方向是哪边"。
        它来自图标通道 (有就读), 没有就退回**路线切线** —— 两条都有兜底, 所以
        2D 不抠图标模板也能拐弯, 这在 3D 是做不到的。
        """
        # 喂给 accelerated/遥测的 err: 2D 里"面朝哪"不参与运动, 拿朝向误差去卡
        # 加速 (sprint_max_err_deg) 只会让"站着面朝北、路线往东"时永远不加速。
        # 所以对外报 0, 真实的面朝误差只留在 self.heading_err 里给脱困看。
        head = float(heading) if heading is not None else float(tangent)
        self.heading_err = ang_diff(des, head)
        out["err"] = 0.0
        out["face_err"] = self.heading_err
        mode = str((self.st or {}).get("steer_2d", p2d.STEER_CLICK)
                   or p2d.STEER_CLICK)
        if mode == p2d.STEER_KEYS8:
            # 八向键盘: 方向来自**地图角**, 与视图投影无关 (见 Keys8 的说明)。
            keys = self.keys8.step(des)
            if self._brake:
                # 收尾: 松手让角色停在容差里 (没有"最后一击在路上"这回事)。
                keys = {"fwd": False, "back": False, "left": False, "right": False}
            for k in ("fwd", "back", "left", "right"):
                out[k] = bool(keys.get(k))
            out["driving"] = any(bool(keys.get(k)) for k in keys)
            out["note"] = "keys8 %d°" % int(round(math.degrees(des) % 360.0))
            return
        # 初始标定期: 让"到达落点"这条软判据先让一让 —— 角色停不停得下来,
        # 是比例在线辨识唯一的观测来源 (见 ClickPlanner.step 里那段说明)。
        #
        # ⚠ **标定期必须有终点**。原来它只由"比例学到了没有"决定, 而"比例学不出来"
        # 是自备大地图上的常见现场 (采样门限过不去), 于是标定期**整场为真**:
        # 每一击都被让路吞满 view_calib_hold_s 秒, 角色一路拿着作废的落点直走 ——
        # 现场原话就是"导航标转了, 鼠标不跟着转, 还是直走"。
        # 现在给它一个**整场封顶** (view_calib_phase_s, 默认 8 秒): 到点无论比例
        # 学没学到都回到正常跟踪。学不到只是"比例还是先验值" (点得不准),
        # 挂着一整场是"整局脱轨" —— 两者代价差着数量级。
        if self.view is not None and bool(getattr(self.view, "auto", False)) \
                and int(getattr(self.view, "samples", 0) or 0) <= 0 \
                and getattr(self, "_calib_t0", None) is None:
            self._calib_t0 = float(self._t2d)
        _calib = bool(self.view is not None and self.view.auto
                      and self.view.samples <= 0
                      and (float(self._t2d) - float(getattr(self, "_calib_t0",
                                                            0.0) or 0.0))
                      <= max(0.0, _f(self.st, "view_calib_phase_s", 8.0)))
        if _calib:
            # **标定期的落点故意放远一点**。比例是"屏幕位移 / 地图位移"的比值,
            # 位移太短时, 游戏"停在离落点几个像素的地方"这份固有粒度就会把比值
            # 带偏一两成 (离线实测: 10 图素的腿量出 0.66, 真值 0.80)。一只长一点
            # 的腿能把这份粒度摊薄, 而标定只发生一次、之后一直用。
            _probe = max(10.0, _f(self.st, "view_calib_probe_px", 60.0))
            _far = point_at_arclen(self.pts, self.s + _probe)
            # ══ **长腿不许把方向拐跑** ═══════════════════════════════════════
            # 放远是为了量得准, 但路线要正好在这中间拐了弯, 那个"60 图素外的点"
            # 就落在拐角的**另一侧**: 从角色看过去方向能偏出几十度。
            # 离线实测 (现场那张卡片): 脚下切线 -16°, 而 60 图素外的点在正西
            # -90° —— 偏 74°。角色于是**一直朝那个方向往前走、完全偏离路线**;
            # 而"比例学不出来"的自备大地图 (采样门限过不去) 会让这个偏方向**一直
            # 挂着**, 整场都在脱轨走。判据: 远点与正常前视点的方位差太大就不用它
            # (宁可这一击短一点、比例学得慢一点)。
            if _far is not None and tgt is not None:
                _b_near = bearing_of(float(tgt[0]) - x, float(tgt[1]) - y)
                _b_far = bearing_of(float(_far[0]) - x, float(_far[1]) - y)
                _tol = math.radians(clamp(_f(self.st, "view_calib_probe_deg", 25.0),
                                          5.0, 90.0))
                if abs(ang_diff(_b_far, _b_near)) <= _tol:
                    tgt = (float(_far[0]), float(_far[1]))
                else:
                    out["note"] = ("标定: 远点偏 %.0f° (超过 %.0f°), 这一击按前视点走"
                                   % (math.degrees(abs(ang_diff(_b_far, _b_near))),
                                      math.degrees(_tol)))
        res = self.clicker.step(self._t2d, dt, (x, y), tgt, speed,
                                bool(self._brake), False, calib_hold=_calib)
        out["pointer_map"] = res.get("aim")
        out["lmb"] = bool(res.get("lmb"))
        out["click"] = bool(res.get("click"))
        out["driving"] = bool(res.get("aim") is not None) and not self._brake
        out["note"] = str(res.get("reason") or "2d")

    # ------------------------------------------------------------------
    def _creep_step(self, dg: float, aligned: bool, dt: float) -> bool:
        """终点前的"轻点靠拢": 返回这一拍要不要按住前进键。

        **为什么需要它**: 收油 (见 step 里的 _brake) 对**有惯性**的游戏是"让惯性
        把人送进去"; 对"松手就站住"的游戏却是**自己把角色停在了目标前面几个
        像素** —— 紧接着"一秒没有再更近"再把这次自己造成的停车判成"贴不上",
        回放就此结束。现场就是"剩余 5px 死活走不到"。

        四个条件必须同时成立, 少一个都会把落点弄得更差 (前两个都是实测踩出来的):
          ① **朝向已经对准目标**: 还没转过去就点 = 往侧面走 (停在 2.8px 处点了
             一下, 人反而被推到 6.9px 外);
          ② **停住了**: 还在变近就不点 —— 交给纯跟踪, 这一拍点下去只会冲过头;
          ③ **点一下的落点更准才点**: 点一下约走 巡航速度 × 点按时长。不点的误差
             是"还差 dg", 点一下的误差是 |一步 - dg| —— 只要后者更小就点。
             (以前是"一步比剩余距离长就不点", 结果恰好把"一步 ≈ 剩余距离"这个
             **最该点**的情形挡掉了: 人停在离目标正好一个控制拍的地方不动。);
          ④ **点按次数没用完**: 连续几次都没换来更近 = 真的贴不上, 交回
             "贴不上"判据收车 —— 所以这里绝不会变成"永远不停"。
        """
        if not _b(self.st, "arrive_creep", False):
            # 轻点靠拢整体关掉 (默认): 走到跟前就收车, 不再一寸一寸挤过去。
            # 关掉不等于放弃到达 —— 收油停下之后, 落在 arrive_radius_px 内判到达;
            # 一秒没能更近则按"贴不上"收车, 两条路都还在。
            return False
        if self._creep_best is None or dg < self._creep_best - 0.2:
            self._creep_best = dg          # 确实更近了 -> 重新给足点按次数
            self._creep_tries = 0
        if not aligned:
            return False                              # ① 还没转向目标
        if self._creep_tries >= max(1, _i(self.st, "creep_max_tries", 4)):
            return False                              # ④ 试够了
        pulse = max(0.02, _f(self.st, "creep_pulse_s", 0.05))
        pause = max(0.05, _f(self.st, "creep_pause_s", 0.30))
        if self._creep_on:                            # 点按中
            self._creep_t += dt
            if self._creep_t >= pulse:
                # **按满就松, 这一拍不再按**: 引擎是在 step 之后才下发按键的,
                # 多返回一个 True 就是多按一整个控制周期 —— 实测那样会从
                # "还差 2.8px" 直接冲到目标外 6.7px (点按步长翻倍)。
                self._creep_on = False
                self._creep_t = 0.0
                return False
            return True
        if self._stall < pause:
            return False                              # ② 还在变近 / 刚停下
        # ③ **点一下的误差要比不点小**: 不点的误差 = dg, 点一下的误差 =
        # |step - dg| —— 只要点一下更准就点 (step < 2*dg - 容差)。
        # 关键在 step ≈ dg 这一段 (误差 ≈ 0): 那正是最该点的时候。以前的判据
        # 是"step > 0.8*dg 就不点", 恰好把这一段挡掉了 —— 现场就是
        # "人停在离目标 4.7px 的地方不动了, 而一个控制拍正好走 4.7px"。
        # 容差留一个"贴上"的量, 免得位置估计偏一点就从"差一点"变成"冲过头"。
        _step = self._v_cruise * max(max(1e-3, float(dt)), pulse)
        _slack = max(0.05, _f(self.st, "arrive_touch_px", 2.0))
        if _step > dg * 2.0 - _slack:
            return False
        self._creep_on = True
        self._creep_t = 0.0
        self._creep_tries += 1
        # 这一下是我们自己按下去的, 不能拿它当"贴不上"的证据 —— 把计时清零,
        # 点完再看结果 (没更近就自然又攒满, 次数用完就收车)。
        self._stall = 0.0
        return True

    # ------------------------------------------------------------------
    def identify(self, d_heading: float, dt: float, pressed_t: float,
                 signed_t: float, mouse_dx: int, mouse_dheading: float):
        """用实测的航向变化校正转向速率 (在线辨识)。

        d_heading  —— 这一个定位间隔里航向的实际变化 (rad, 已 wrap)
        pressed_t  —— 同期按住转向键的时长 (s)
        signed_t   —— 同期带方向的按住时长 (右为正)
        """
        try:
            if mouse_dx:
                from mainapp.script_engine.pathfinding_turn import calibrate_mouse
                calibrate_mouse(self, d_heading, dt, mouse_dx)
                return
            if dt <= 1e-3:
                return
            if pressed_t <= 0.08:
                # 没按键时的漂移: 有些游戏松开方向键角色仍在缓慢转向,
                # 不扣掉它, 辨识出来的速率会整体偏大。
                r = d_heading / dt
                self.drift_rate += (r - self.drift_rate) * 0.10
                return
            # 方向一致性: 只有"实测转向方向与按键方向一致"的样本才用来辨识
            # (不一致说明这一段里被墙/被撞/被别的输入干扰了)。
            if abs(signed_t) > 1e-6:
                if (d_heading > 0) != (signed_t > 0):
                    return
            rate = abs(d_heading) / max(1e-3, pressed_t)
            rate -= abs(self.drift_rate)
            lo = self.turn_rate * _f(self.st, "turn_gain_min", 0.25)
            hi = self.turn_rate * _f(self.st, "turn_gain_max", 3.00)
            if rate <= 1e-3:
                return
            if rate < lo * 0.5 or rate > hi * 2.0:
                return
            self.turn_rate += (rate - self.turn_rate) * 0.25
            self.turn_rate = clamp(self.turn_rate, math.radians(8.0),
                                   math.radians(2000.0))
        except Exception:
            pass

    def take_press_stats(self):
        r = (self._pressed_t, self._dir_signed_t, self._mouse_acc,
             self._mouse_deg_acc)
        self._pressed_t = 0.0
        self._dir_signed_t = 0.0
        self._mouse_acc = 0
        self._mouse_deg_acc = 0.0
        return r


# ══════════════════════════════════════════════════════════════════════════
# 加速: 占空比 + 由实测速度判定"时效已过"
# ══════════════════════════════════════════════════════════════════════════

class SprintGovernor:
    """加速键的自动间隔控制。

    现场问题: 加速在多数游戏里是"冲刺一段" —— 按住会一直冲, 但体力/冷却耗尽
    后速度掉回基础值, 而键还按着。此时正确做法不是"一直按住"(白按), 也不是
    "按固定节奏点"(和游戏冷却对不上), 而是:
        按下 -> 观察速度 -> 速度掉回基准 = 时效已过 -> 松开 -> 间隔一段 -> 再来
    也就是用户要的"根据角色前进速度判断是否过了加速时效, 自动间隔一段时间加速"。
    速度观测不到 (没有定位) 时退化成固定节奏 (sprint_hold_s / sprint_gap_s)。

    状态机: off -> burst -> cooldown -> burst -> ...
    两个防抖: 最短冲刺时间与最短间隔 —— 少了它们, 速度在阈值附近抖动会让
    加速键以控制频率疯狂开关。
    """

    def __init__(self, st: Dict[str, Any]):
        self.st = st
        self.state = "off"
        self.t_state = 0.0
        self.base_speed = 0.0        # 未加速时的基准速度 (EMA)
        self.peak_speed = 0.0
        self.below_t = 0.0
        self.bursts = 0
        self.last_reason = ""
        # ---- toggle 模式 (单击切换加速) 专用 ----
        # 这个模式下真正要跟踪的是"**游戏现在是不是在加速**", 而不是"我们的键按着
        # 没有": 键早就松开了, 人还在冲。所以 on 是游戏的状态, _tap_left 是"这一次
        # 点击还要按住多久才能被游戏认成一次点击"。
        self.on = False
        self._tap_left = 0.0
        # ---- 速度闭环 (两种模式共用; 见 _feed_speed) ----
        self.ref_speed = 0.0        # "在加速"时的参考速度 (跑得最快的那一档)
        self.slow_t = 0.0           # 当前速度持续低于门限的时长
        self.move_t = 0.0           # 连续"在走"的时长 (爬速期不判)
        self.lost = False           # 速度判据: 加速已经掉了
        self.retaps = 0             # 连续几次重开没换回速度 (换回来了就清零)
        self.retap_total = 0        # 累计重开次数 (只增, 给日志用)
        self.clock_t = 0.0          # 本状态机自己的时间轴 (只有 dt 可用)
        self.t_retap = -1e9
        self.pause_until = -1e9

    def reset(self):
        self.state = "off"
        self.t_state = 0.0
        self.peak_speed = 0.0
        self.below_t = 0.0
        self.on = False
        self._tap_left = 0.0
        self.ref_speed = 0.0
        self.slow_t = 0.0
        self.move_t = 0.0
        self.lost = False
        self.retaps = 0
        self.retap_total = 0
        self.clock_t = 0.0
        self.t_retap = -1e9
        self.pause_until = -1e9

    # ------------------------------------------------------------------
    def _feed_speed(self, dt: float, speed: float, moving: bool,
                    sprinting: bool) -> None:
        """用实测速度维护"参考速度", 并判断**游戏现在到底还在不在加速**。

        为什么要单独一层: 两种加速方式都有"我们以为在加速、游戏早就没了"的窗口
        (hold 体力耗尽后键还按着; toggle 游戏自己关掉了而 self.on 还记着开着),
        而**唯一能从外部看见它的量就是移动速度**。

        判据 (用户给的, 又便宜又稳): **刚起步那一阵一定是快的**, 之后突然掉下来
        就是加速没了。所以
          * 参考速度 = "在加速"期间跑得最快的那一档 (缓慢衰减, 换地形/上坡时跟着降);
          * 基准速度 = "没加速"期间的 EMA (用来确认"加速确实比不加速快", 看不出
            差别的地图就不猜 —— 免得把游戏的加速开开关关);
          * 当前速度持续低于参考速度的 sprint_drop_ratio 就判 lost。

        moving  = 我们**意图**在前进 (引擎这一拍给了 fwd)
        sprinting = 我们**认为**游戏正在加速 (hold: state==burst; toggle: self.on)
        """
        self.clock_t += dt
        if not _b(self.st, "sprint_speed_loop", True) \
                or not _b(self.st, "sprint_enable"):
            self.lost = False
            self.slow_t = 0.0
            return
        sp = float(speed or 0.0)
        floor = _f(self.st, "sprint_min_speed", 1.0)
        if not moving or sp <= floor:
            # 停了 / 几乎没动: 这一段读数没有意义 —— 既不算"慢", 也不刷新参考,
            # 而且下次走起来时爬速期要重新计 (speed 从 0 爬上来那一段必然"低于参考")。
            self.move_t = 0.0
            self.slow_t = 0.0
            self.lost = False
            return
        self.move_t += dt
        if sprinting:
            if sp > self.ref_speed:
                self.ref_speed = sp
            else:
                dec = _f(self.st, "sprint_ref_decay_s", 8.0)
                if dec > 0.0:
                    self.ref_speed = max(
                        sp, self.ref_speed - self.ref_speed * dt / dec)
        else:
            if self.base_speed <= 1e-6:
                self.base_speed = sp
            else:
                self.base_speed += (sp - self.base_speed) * 0.15
        if self.move_t < _f(self.st, "sprint_arm_s", 0.9) \
                or self.ref_speed <= 1e-6:
            self.slow_t = 0.0
            self.lost = False
            return
        # 加速与不加速的速度差本来就看不出来 -> 这一张图上不猜 (宁可不动, 也别把
        # 游戏的加速开开关关)。
        if self.base_speed > floor and \
                self.ref_speed < self.base_speed * 1.25:
            self.slow_t = 0.0
            self.lost = False
            return
        if sp < self.ref_speed * _f(self.st, "sprint_drop_ratio", 0.75):
            self.slow_t += dt
        else:
            self.slow_t = 0.0
            self.lost = False
            self.retaps = 0          # 速度回来了 -> 上一次重开是有效的
            return
        self.lost = self.slow_t >= max(0.1, _f(self.st, "sprint_drop_hold_s", 0.55))

    def _allow_retap(self) -> bool:
        """现在允不允许"再点一下/再按一次"把加速重新打开。"""
        if self.clock_t < self.pause_until:
            return False
        if self.clock_t - self.t_retap < _f(self.st, "sprint_retap_gap_s", 1.5):
            return False
        if self.retaps >= int(_f(self.st, "sprint_retap_giveup", 3)):
            # 连着几次都没把速度换回来 -> 多半不是"没加速", 再把游戏的加速开开关关
            # 只会更糟。歇一段时间再说 (换了地形后参考速度会重新学)。
            self.pause_until = self.clock_t + _f(self.st, "sprint_retap_pause_s", 15.0)
            self.retaps = 0
            return False
        self.t_retap = self.clock_t
        return True

    def _mark_retap(self) -> None:
        self.retaps += 1
        self.retap_total += 1
        self.slow_t = 0.0

    # ------------------------------------------------------------------
    def step(self, dt: float, want: bool, speed: float,
             err_deg: float) -> bool:
        """返回本帧是否应该按住加速键 (toggle 模式下 = 这一拍正在"点击")。"""
        if str(self.st.get("sprint_mode", "hold")) == "toggle":
            return self._step_toggle(dt, want, err_deg, speed)
        if not _b(self.st, "sprint_enable"):
            self.state = "off"
            self.lost = False
            return False
        dt = max(0.0, float(dt))
        # 速度闭环: "加速时跑得最快的那一档"与"不加速时的基准"都在这一层里学。
        # (老实现只在 state != burst 时更新 base_speed, 而且没有任何"参考速度";
        #  现在两个都由 _feed_speed 统一维护, 两种模式共用同一套判据。)
        self._feed_speed(dt, speed, bool(want), self.state == "burst")
        # 不该加速的情形: 没在前进 / 航向误差太大 (会一头撞墙) / 压根没动。
        if not want or abs(err_deg) > _f(self.st, "sprint_max_err_deg", 35.0):
            if self.state == "burst":
                self.last_reason = "条件不满足"
            self.state = "cooldown"
            self.t_state = 0.0
            self.below_t = 0.0
            return False
        if self.state == "cooldown":
            self.t_state += dt
            if self.t_state >= max(0.0, _f(self.st, "sprint_gap_s", 0.80)):
                self.state = "burst"
                self.t_state = 0.0
                self.peak_speed = 0.0
                self.below_t = 0.0
                self.bursts += 1
                self.last_reason = "开始加速"
                return True
            return False
        if self.state == "off":
            self.state = "burst"
            self.t_state = 0.0
            self.peak_speed = 0.0
            self.below_t = 0.0
            self.bursts += 1
            self.last_reason = "开始加速"
            return True
        # ---- burst ----
        self.t_state += dt
        self.peak_speed = max(self.peak_speed, speed)
        hard = max(0.05, _f(self.st, "sprint_hold_s", 1.20))
        if self.t_state >= hard:
            self.last_reason = "到时长上限"
            self.state = "cooldown"
            self.t_state = 0.0
            self.below_t = 0.0
            return False
        if _b(self.st, "sprint_speed_check", True) \
                and self.t_state >= _f(self.st, "sprint_min_burst_s", 0.35):
            ref = self.peak_speed if self.peak_speed > 1e-6 else speed
            if speed <= ref * max(1.0, _f(self.st, "sprint_expire_ratio", 1.10)) \
                    and self.base_speed > _f(self.st, "sprint_min_speed", 1.0):
                self.below_t += dt
            else:
                self.below_t = 0.0
            if self.below_t >= max(0.05, _f(self.st, "sprint_expire_hold_s", 0.45)):
                self.last_reason = "加速时效已过 (速度回落)"
                self.state = "cooldown"
                self.t_state = 0.0
                self.below_t = 0.0
                return False
        # 速度闭环: 参考速度是"加速时跑得最快的那一档", 现在整段掉下来了 -> 这一轮
        # 加速已经没用, 立刻收手进间隔, 到点再按一次 (比干等到 sprint_hold_s 更早,
        # 而且"体力耗尽后键还一直按着"的那段白按也没了)。
        if self.lost and self.t_state >= _f(self.st, "sprint_arm_s", 0.9) \
                and self._allow_retap():
            self.last_reason = "加速失效 (速度回落), 隔一下再来"
            self.state = "cooldown"
            self.t_state = 0.0
            self.below_t = 0.0
            self._mark_retap()
            return False
        return True

    def _step_toggle(self, dt: float, want: bool, err_deg: float,
                     speed: float = 0.0) -> bool:
        """单击切换加速的游戏: 按键是**点击**, 不是按住。

        这类游戏按一下开、再按一下关, 而键松开之后人还在加速。所以这里跟踪的是
        "**游戏当前是不是在加速**"这个状态 (self.on), 只在需要翻转的那一瞬点一下。

        「单次加速时长 / 加速间隔 / 时效判定比值」全是"按住"才有的概念, 这个模式
        下一概不参与: 想加速就一直让它开着, 不想加速了才去点一下关掉。这就是
        "参数得适配对应的方式" —— 不是把几个秒数翻译一下, 而是换一套控制量。
        """
        dt = max(0.0, float(dt))
        self._feed_speed(dt, speed, bool(want), bool(self.on))
        # 上一次点击还没按够时长 -> 继续按着, 这一下游戏才认
        if self._tap_left > 0.0:
            self._tap_left -= dt
            return True
        if not _b(self.st, "sprint_enable"):
            want_on = False
        else:
            want_on = bool(want) and abs(err_deg) <= _f(
                self.st, "sprint_max_err_deg", 35.0)
        # ---- 速度闭环: toggle 模式**唯一**的失效出口 ----
        # 「点了一下开」之后, 游戏可能因为体力耗尽 / 被打断 / 我们那一下被误读成
        # 第二次点击而自己关掉, 而 self.on 还记着"开着" —— 于是这里**再也不会去
        # 点第二下**, 现场就是"加速一会儿就停了, 之后再也不加速"。
        # 速度整段掉下来是唯一看得见的证据: 把它翻成 self.on = False, 下面那段
        # 就会自然地点第二下把加速重新打开。
        if want_on and self.on and self.lost and self._allow_retap():
            self.on = False
            self._mark_retap()
            self.last_reason = "加速掉了 (速度回落), 重新点开"
        if want_on == self.on:
            return False
        self.on = want_on
        self._tap_left = max(0.02, _f(self.st, "sprint_tap_s", 0.08))
        if want_on:
            self.bursts += 1
        self.last_reason = "点一下开加速" if want_on else "点一下关加速"
        return True

    def snapshot(self) -> Dict[str, Any]:
        boost = (self.peak_speed / self.base_speed) if self.base_speed > 1e-6 else 0.0
        _tog = str(self.st.get("sprint_mode", "hold")) == "toggle"
        return {"state": ("on" if self.on else "off") if _tog else self.state,
                "mode": "toggle" if _tog else "hold",
                "on": self.on,
                "bursts": self.bursts,
                "base_speed": self.base_speed, "peak_speed": self.peak_speed,
                "boost": boost, "note": self.last_reason,
                # 速度闭环的三个读数 (回放日志/自检要看得见"为什么又加了一次"):
                "ref_speed": self.ref_speed, "lost": bool(self.lost),
                "retaps": self.retap_total}


# ══════════════════════════════════════════════════════════════════════════
# 脱困: 卡死检测 + 分级恢复
# ══════════════════════════════════════════════════════════════════════════

class Recovery:
    """一次脱困动作的输出 (引擎据此覆盖 PathFollower 的按键)。

    脱困动作要**同时**用两种语言表达, 因为 3D 与 2D 的执行机构根本不同:

      * keys   —— 3D 的说法: "按住后退键 + 右转" (键);
      * escape —— 2D 的说法: "往反方向 / 侧方向走一段" (一个方向 + 一段距离)。

    2D 里没有"转身"这个动作 —— 转身就是"点别处"。所以 3D 的「原地转向」在 2D
    落成"朝侧面点一个短距离", 两者是同一个意图的两种执行方式, 而不是两套策略。
    """

    __slots__ = ("active", "level", "keys", "note", "replan", "halo", "escape")

    def __init__(self, active=False, level=0, keys=None, note="",
                 replan=False, halo=None, escape=None):
        self.active = bool(active)
        self.level = int(level)
        self.keys = dict(keys or {})
        self.note = str(note)
        self.replan = bool(replan)
        self.halo = halo
        # (mode, sign): mode ∈ back|side|diag|seek, sign ∈ {-1, +1} (脱离方向)
        self.escape = escape


class StuckGovernor:
    """卡死检测与分级脱困。

    窗口内**同时**看三个量, 因为它们对应现场三种不同的"卡住":
      net  净位移 —— 太小 = 顶在墙上原地磨;
      trav 走过的弧长 —— net 小但 trav 大 = 绕着障碍转圈 (比原地磨更常见,
           而且"走过的路足够长"恰好会把只看净位移的检测骗过去);
      err  航向误差 —— 长时间压不下去 = 撞在墙角, 转也转不动。
    三个里任意一个成立就进入脱困, 而且**逐级升级**: 后退 -> 原地转向 ->
    侧向脱离 -> 把卡死点当障碍重规划 -> 放弃并如实上报。

    最后那一级 (打洞重规划) 是这套里最值钱的一步: 不做它, 重规划一定会算出
    同一条路, 于是"卡住 -> 重规划 -> 又卡住"无限循环。
    """

    def __init__(self, st: Dict[str, Any], rng=None):
        self.st = st
        self.rng = rng
        self.state = "idle"          # idle | backoff | pivot | sidestep | cooldown
        self.level = 0
        self.t_state = 0.0
        self.recoveries = 0
        self.giveups = 0
        self.reason = ""
        self.escape_dir = 1          # +1 = 往右脱离, -1 = 往左
        self._hist: List[Tuple[float, float, float, float]] = []
        self._pending_replan = False
        self._last_trigger = None    # (x, y) 上一次触发点
        self._same_spot = 0
        self._pivot_from = None      # L2 开始时的朝向
        self._pivot_turned = 0.0

    # ------------------------------------------------------------------
    def reset(self):
        self.state = "idle"
        self.level = 0
        self.t_state = 0.0
        self._hist = []
        self._pending_replan = False
        self.reason = ""

    def note(self, t: float, x: float, y: float, err: float):
        """每帧喂位置与航向误差 (只保留判定窗口内的样本)。"""
        self._hist.append((float(t), float(x), float(y), float(err)))
        win = max(1.0, _f(self.st, "stuck_time_s", 3.0)) * 2.5 + 1.0
        t0 = float(t) - win
        while self._hist and self._hist[0][0] < t0:
            self._hist.pop(0)
        if len(self._hist) > 4000:
            del self._hist[:len(self._hist) - 4000]

    # ------------------------------------------------------------------
    def _rand(self) -> float:
        if self.rng is not None:
            try:
                return float(self.rng.random())
            except Exception:
                pass
        return (time.monotonic() * 1000.0) % 1.0

    def _detect(self, t: float) -> Optional[str]:
        need = max(0.5, _f(self.st, "stuck_time_s", 3.0))
        win = [h for h in self._hist if h[0] >= t - need]
        if len(win) < 3 or (win[-1][0] - win[0][0]) < need * 0.85:
            return None
        x0, y0 = win[0][1], win[0][2]
        x1, y1 = win[-1][1], win[-1][2]
        net = math.hypot(x1 - x0, y1 - y0)
        trav = sum(math.hypot(win[i][1] - win[i - 1][1],
                              win[i][2] - win[i - 1][2])
                   for i in range(1, len(win)))
        r = max(1.0, _f(self.st, "stuck_radius_px", 6.0))
        if net < r and trav < r * 2.0:
            return "长时间没有位移"
        if trav > _f(self.st, "stuck_orbit_px", 45.0) and net < r:
            return "原地绕圈"
        # 「航向压不下去」必须是**持续**的, 不能是窗口里某一瞬间很大:
        # 跟着一条拐弯的路线走时, 误差本来就会短暂冲到八九十度 —— 用"窗口内最大值"
        # 判定, 每一个正常的弯道都会判成卡死, 然后脱困; 脱困本身又把角色甩得更远。
        # 这里要求窗口内**绝大多数样本**都超阈值, 而且窗口足够长。
        need_t = _f(self.st, "stuck_turn_time_s", 2.5)
        if (win[-1][0] - win[0][0]) >= need_t:
            thr = math.radians(_f(self.st, "stuck_turn_deg", 65.0))
            bad = sum(1 for h in win if abs(h[3]) > thr)
            if bad >= 0.85 * len(win):
                return "航向长时间压不下去"
        return None

    # ------------------------------------------------------------------
    def step(self, t: float, dt: float, moving: bool, mean_err: float,
             heading: Optional[float] = None) -> Recovery:
        """返回本帧的脱困动作 (没有脱困时 active=False)。"""
        r = Recovery()
        if not _b(self.st, "stuck_enable", True):
            return r
        dt = max(0.0, float(dt))
        max_rec = max(1, _i(self.st, "max_recoveries", 6))

        if self.state == "idle":
            if not moving:
                return r
            why = self._detect(t)
            if why is None:
                return r
            # 同一个点上反复触发 -> 说明上一轮脱困根本没解决问题, 直接跳到打洞级。
            try:
                last = self._hist[-1]
                if self._last_trigger is not None and \
                        math.hypot(last[1] - self._last_trigger[0],
                                   last[2] - self._last_trigger[1]) < \
                        max(4.0, _f(self.st, "stuck_radius_px", 6.0)):
                    self._same_spot += 1
                else:
                    self._same_spot = 0
                self._last_trigger = (last[1], last[2])
            except Exception:
                pass
            if self.recoveries >= max_rec:
                self.giveups += 1
                self.reason = "脱困次数已达上限 (%d)" % max_rec
                self.state = "cooldown"
                self.t_state = 0.0
                return Recovery(active=True, level=99, note="giveup")
            self.recoveries += 1
            self.reason = why
            # 脱离方向: 往"刚才想转的反方向"走。想往右却被挡住, 那右边多半是墙。
            self.escape_dir = -1 if mean_err > 0 else 1
            if self._same_spot >= 1:
                self.escape_dir = -self.escape_dir
            if self._rand() < 0.35:
                self.escape_dir = -self.escape_dir
            self.level = 4 if self._same_spot >= 1 else 1
            self.state = "backoff"
            self.t_state = 0.0
            self._pivot_from = None
            self._pivot_turned = 0.0

        if self.state == "giveup":
            return Recovery(active=True, level=99, note="giveup")

        self.t_state += dt
        esc_left = (self.escape_dir < 0)

        if self.state == "backoff":
            if self.t_state >= max(0.05, _f(self.st, "backup_s", 0.70)):
                self.state = "pivot"
                self.t_state = 0.0
            else:
                # 先松开前进、往后撤: 顶在墙上时前进键毫无作用, 只有退开才有空间。
                return Recovery(True, self.level,
                                {"back": True, "left": esc_left,
                                 "right": not esc_left},
                                "后退脱离 (%s)" % self.reason,
                                escape=("back", self.escape_dir))

        if self.state == "pivot":
            # 原地转向**要有终点**: 定时长的话, 一秒多的全速转向就是两百多度,
            # 角色被甩到与脱离方向相反的一侧, 重规划只会把它送回原地。
            # 这里按"朝向已经转过去多少"收手 (没有朝向通道时才退回定时长)。
            limit = max(0.05, _f(self.st, "escape_s", 1.20))
            if self._pivot_from is None and heading is not None:
                self._pivot_from = float(heading)
            if self._pivot_from is not None and heading is not None:
                self._pivot_turned = abs(ang_diff(float(heading), self._pivot_from))
            done = (self._pivot_turned
                    >= math.radians(_f(self.st, "pivot_deg", 95.0)))
            if done or self.t_state >= limit:
                self.state = "sidestep"
                self.t_state = 0.0
            else:
                return Recovery(True, self.level,
                                {"left": esc_left, "right": not esc_left},
                                "原地转向 (%s)" % self.reason,
                                escape=("side", self.escape_dir))

        if self.state == "sidestep":
            if self.t_state >= max(0.05, _f(self.st, "escape_s", 1.20)):
                self.state = "cooldown"
                self.t_state = 0.0
                self._hist = []
                # 这一轮走完 -> 要求规划器绕开这个陷阱再继续。
                self._pending_replan = True
                return Recovery(active=True, level=4, keys={"fwd": True},
                                note="重规划绕行", replan=True,
                                halo=self._last_trigger,
                                escape=("seek", self.escape_dir))
            else:
                # 斜着走: 前进 + 侧向同时按住, 大多数 3D 游戏里就是 45° 脱离。
                return Recovery(True, self.level,
                                {"fwd": True, "left": esc_left,
                                 "right": not esc_left},
                                "侧向脱离 (%s)" % self.reason,
                                escape=("diag", self.escape_dir))

        if self.state == "cooldown":
            self.t_state += dt
            if self.t_state >= 0.8:
                self.state = "idle"
                self.t_state = 0.0
                self._hist = []
            if self._pending_replan:
                self._pending_replan = False
                return Recovery(active=True, level=4, note="重规划绕行",
                                replan=True, halo=self._last_trigger)
        return r

    def snapshot(self) -> Dict[str, Any]:
        return {"state": self.state, "recoveries": self.recoveries,
                "reason": self.reason, "giveups": self.giveups,
                "level": self.level}


# ══════════════════════════════════════════════════════════════════════════
# 注入接口 (由调用方实现; 引擎自己不认识任何驱动)
# ══════════════════════════════════════════════════════════════════════════

class InputSink:
    """按键/鼠标的下发接口。

    引擎只表达"意图", 由实现方决定走前台还是后台、普通键鼠还是驱动。整个引擎
    因此完全离线可测。

    两套意图, 对应两种移动方式:

      * **3D**: 前/后/左/右/加速 是否按下 + **鼠标相对位移** (推镜头);
      * **2D**: **指针的绝对位置** (pointer, 游戏**客户区**坐标) + **左键状态**
        (lmb)。2D 的点击是一个屏幕位置, 只能用绝对移动 —— 相对位移对它没有
        意义。pointer=None 表示"这一拍别碰鼠标" (点击模式下点完就不该再动,
        因为很多游戏鼠标移动本身也会带朝向)。

    为什么把 pointer/lmb 放在同一个 apply 里, 而不是另开一个方法: 引擎每一拍
    表达的是"这一拍的完整输入状态", 拆成两次调用会让按键与鼠标落在两个不同的
    时刻上 —— 点下去的那一瞬游戏读到的键态可能是上一拍的。
    """

    def apply(self, keys: Dict[str, bool],
              mouse: Tuple[int, int] = (0, 0),
              pointer: Optional[Tuple[float, float]] = None,
              lmb: bool = False) -> None:
        raise NotImplementedError

    def release_all(self) -> None:
        raise NotImplementedError


class NullSink(InputSink):
    """什么都不做的 sink —— 离线自检/只看路线预览时用。"""

    def __init__(self):
        self.history: List[Dict[str, Any]] = []
        self.held: Dict[str, bool] = {}
        self.mouse_total = [0, 0]
        self.pointer = None
        self.lmb = False
        self.clicks = 0

    def apply(self, keys, mouse=(0, 0), pointer=None, lmb=False):
        self.held = dict(keys or {})
        self.mouse_total[0] += int(mouse[0])
        self.mouse_total[1] += int(mouse[1])
        if pointer is not None:
            self.pointer = (float(pointer[0]), float(pointer[1]))
        if bool(lmb) and not self.lmb:
            self.clicks += 1          # 离线自检靠它数"点了几下"
        self.lmb = bool(lmb)
        self.history.append({"keys": dict(self.held),
                             "mouse": (int(mouse[0]), int(mouse[1])),
                             "pointer": self.pointer, "lmb": bool(lmb)})

    def release_all(self):
        self.held = {}
        self.lmb = False
        self.history.append({"keys": {}, "mouse": (0, 0), "pointer": None,
                             "lmb": False, "release": True})


# ══════════════════════════════════════════════════════════════════════════
# 引擎: 主循环编排
# ══════════════════════════════════════════════════════════════════════════

STATE_IDLE = "idle"
STATE_PREP = "prep"
STATE_RUNNING = "running"
STATE_ARRIVED = "arrived"
STATE_FAILED = "failed"
STATE_STOPPED = "stopped"


class PlaybackEngine:
    """一次寻路回放的完整生命周期。

    调用方每帧调一次 tick(frame):
        frame 可以隔几帧才给 (定位有独立频率), 控制环照常跑 —— 中间那些帧用
        里程计外推。这既是性能考虑 (定位是整条链路里最贵的一步), 也是稳定性
        考虑: 控制频率不该被图像处理拖到不确定。
    引擎本身**不起线程、不开定时器**: 由 Qt 侧用 QThread + QTimer 驱动。
    """

    def __init__(self, rec, settings: Optional[Dict[str, Any]] = None,
                 sink: Optional[InputSink] = None,
                 log: Optional[Callable[[str], None]] = None,
                 clock: Callable[[], float] = time.monotonic,
                 rng=None):
        self.rec = rec
        self._st_in = settings
        self.st = make_settings(settings)
        self.sink = sink or NullSink()
        self.clock = clock
        self.rng = rng
        self.messages: List[str] = []
        # ══ 调用方给的那个回调 (回放日志面板 / 执行侧日志) **必须真的被调用** ══
        # 它曾经只被存进 self.extra_log 就再没人读过 —— 于是一整场回放里引擎打的
        # 每一行日志 (每秒一条的 2D 落点追踪、"跟丢太久 -> 先停住不动"那条带检查
        # 清单的说明、重规划 / 脱困 / 起步纠错…) 在界面上**一条都看不到**。
        # 现场表现就是用户报的这句: "2D 回放走着走着就停了", 而日志里只有
        # "回放结束: 已停止" —— 因为"为什么停"那一行被丢掉了, 只能靠猜。
        _extra = log

        def _log(m):
            self.messages.append("%.2f %s" % (self.clock(), m))
            if len(self.messages) > 400:
                del self.messages[:200]
            if _extra is not None:
                try:
                    _extra(m)
                except Exception:
                    pass        # 日志回调出错绝不能把控制环带停
        self.log = _log
        self.extra_log = _extra

        self.mf: Optional[MapFrame] = None
        self.planner: Optional[RoutePlanner] = None
        self.loc: Optional[Localizer] = None
        self.icon: Optional[IconChannel] = None
        self.odo = Odometry()
        self.follower = PathFollower(self.st)
        self.sprint = SprintGovernor(self.st)
        self.stuck = StuckGovernor(self.st, rng=rng)
        # 2D 的视图变换 (地图 <-> 游戏客户区)。客户区尺寸与标定只能由调用方给
        # (引擎不碰窗口); 缺了它就不做落点钳制, 直接按锚点输出 —— 仍然能走,
        # 只是落点可能压到小地图/HUD 上。
        self.view = p2d.ViewMap(self.st)

        self.state = STATE_IDLE
        self.t0 = 0.0
        self.last_t = 0.0
        self.last_locate_t = -1e9
        self._t_started = False
        self.frame_n = 0
        self.route: List[List[float]] = []
        self.route_id = 0
        self.route_start: Optional[Tuple[float, float]] = None  # 当前这条路线是从哪算的
        self.start_shift = 0.0      # 实测位置与起步位置差了多少 (遥测用)
        self.start_fixed = False    # 是否因"起步不对"重新规划过
        self._start_verified = True  # 起步已核对过 (起点是调用方给定的就直接算核过)
        self._verify_buf: List[Tuple[float, float]] = []
        self.goal_map: Optional[Tuple[float, float]] = None
        self.stops: List[Tuple[float, float]] = []
        self.pos_map: Optional[Tuple[float, float]] = None
        self.heading: Optional[float] = None
        # 这一拍**实际喂给控制器**的朝向 (图标朝向, 或退而求其次的移动方向) ——
        # 与 self.heading (图标通道的原样读数, 用于在线辨识) 分开记, 否则
        # "朝向是推出来的"这件事在下游会被当成实测值。
        self.heading_used: Optional[float] = None
        self.last_fix: Optional[Dict[str, Any]] = None
        self.replans = 0
        self._dev_t = 0.0
        self._last_replan_t = -1e9
        self._prev_err = 0.0
        self._prev_heading = None
        self._prev_locate_t = None
        self._locate_dt = 0.0
        self._icon_dt = 0.0
        self.arrived_t = None
        self.fail_reason = ""
        self.pressed: Dict[str, bool] = {}
        # 2D 遥测: 这一拍指针落在客户区哪儿、左键按着没有
        self.pointer: Optional[Tuple[float, float]] = None
        self.lmb = False
        self._view_note = ""
        # 2D 脱困点击的节流 (脱困是"挪一小段", 不是"一直点")
        self._esc_last_t = -1e9
        self._esc_until = -1e9
        # 2D 收车用的"踩一脚刹车" (见 _stop_click_2d)
        self._stop_ptr: Optional[Tuple[float, float]] = None
        self._stop_lmb_until = -1e9
        self.pos_src = "center"     # icon | icon_hold | center —— 位置从哪来
        self._icon_stop_logged = False
        self.pos_off = (0.0, 0.0)   # 角色相对框心/模板中心的偏移 (地图像素)
        # 上一拍**提交出去**的位置 (与 _player_map 叠加后的最终值)。用来做提交口的
        # 连续性检查 —— 见 _step_locate 里那一段的说明。
        self._prev_pos_map = None
        self.pos_jump_rejected = 0   # 因为"跳太远"而没采信的拍数 (排查用)
        # 位置来源的可数指标 (见 _player_map 末尾): 连续没抓到图标的拍数、
        # 这一拍图标偏移与上一拍的差。用来分辨"匹配不准"还是"图标偏移不可信"。
        self._icon_miss = 0
        self._pos_off_prev = None
        self._pos_off_delta = 0.0
        # 盲走 (见 _coast_step): 最后一次成功定位的时刻 / 本轮盲走的起点与弧长
        self._last_fix_t: Optional[float] = None
        self._coast_t0: Optional[float] = None
        self._coast_s = 0.0
        self.coasting = False       # 这一拍是不是"沿记忆里的路线盲走"
        # 跟丢太久、盲走额度也走完了 -> **停住不动**等定位回来 (见 tick 里那一段)。
        # 它必须能透出去: 这是"角色为什么站着不动而回放还在跑"的唯一解释。
        self.lost_parked = False
        self._lost_note = ""        # 已经就哪个原因打过日志 (同一条只打一次)
        self._noview_logged = False # "拿不到客户区尺寸 -> 不发落点"那条只打一次
        self._rec_note = ""         # 已经就哪一条脱困动作打过日志 (同一条只打一次)
        # ══ 朝向的来源 ═══════════════════════════════════════════════════════
        # "icon"   = 图标通道给的 (最可信, 3D 的转向环要的就是它);
        # "motion" = 图标通道这一场压根给不出朝向时, 拿**移动方向**顶上
        #            (见 _motion_heading);
        # ""       = 没有 (只能开环直走)。
        self.heading_src = ""
        self._motion_note = ""      # 已经就哪个原因打过日志

    # ------------------------------------------------------------------
    def _motion_heading(self):
        """没有图标朝向时, 用**移动方向**当镜头朝向 (3D 专用)。

        为什么可以这么代: 3D 里"按住前进键往哪走"就是"镜头朝哪看" —— 移动方向
        里本来就带着镜头朝向。这条兜底要治的是一个**静默退化**:

            图标模板太小 / 只有颜色通道 / 只有 YOLO(位置-only) / 这一场没抠图标
              -> IconChannel 的 heading 一直是 None
              -> PathFollower.step 走 "heading is None" 那条退路: fwd=True,
                 **一格转向都不发**
              -> 现场看到的就是"开始回放就开始一直朝前走, 怎么都不转向",
                 而界面上路线、进度、位置全都正常 (位置是地图匹配给的)。

        只在**按着前进键**时采信: 后退/侧移时移动方向与镜头朝向不是一回事。
        也只在速度够大时采信 (站着不动时方向是噪声)。
        """
        if not _b(self.st, "motion_heading", True):
            return None
        if not bool((self.pressed or {}).get("fwd")):
            return None
        try:
            _min_v = max(1.0, _f(self.st, "motion_heading_min_speed", 25.0))
            if float(self.odo.speed) < _min_v:
                return None
            b = self.odo.bearing()
        except Exception:
            return None
        if not self._motion_note:
            self._motion_note = "motion"
            self.log("这一场**没有图标朝向** (图标模板太小 / 只有颜色或 YOLO 通道 / "
                     "没抠图标): 3D 改用「移动方向」当镜头朝向 —— 按着前进键时"
                     "往哪走就是朝哪看, 转向环照常工作。想回到图标朝向那条路, "
                     "请在 ③ 页把角色图标抠准一点 (或把 motion_heading 设为 0)。")
        return b

    # ------------------------------------------------------------------
    def _mode2d(self) -> bool:
        """这一场是不是 2D 引导 (设定里的 move_mode)。

        做成方法而不是构造时定下的布尔量: prepare() 里会把设定整体换成
        convert_live_px 之后的版本, move_mode 要到那时才最终确定。
        """
        try:
            return str((self.st or {}).get("move_mode", "3d")
                       or "3d").strip().lower() == "2d"
        except Exception:
            return False

    # ------------------------------------------------------------------
    # 准备
    # ------------------------------------------------------------------
    def prepare(self, frame_bgr=None,
                initial_map_xy: Optional[Sequence[float]] = None,
                frames: Optional[Sequence[Any]] = None) -> Dict[str, Any]:
        self.state = STATE_PREP
        self.mf = MapFrame(self.rec, log=self.log)
        if not self.mf.ok:
            return self._fail("地图解码失败 (缺少大地图或图像为空)")
        self.log(self.mf.describe())
        # 阈值统一到地图像素后再交给各子系统 (自备图非 1:1 时这一步是必须的)。
        self.st = convert_live_px(make_settings(self._st_in), self.mf.scale)
        self.follower.bind_settings(self.st)
        self.sprint.st = self.st
        self.stuck.st = self.st
        # 2D 视图变换要用**换算之后**的设定重建 (长度阈值这时才是地图像素)
        self.view = p2d.ViewMap(self.st)
        self.follower.view = self.view
        self.follower.turn_rate = math.radians(
            clamp(_f(self.st, "turn_rate_deg_s", 180.0), 10.0, 2000.0))
        self.follower.deg_per_px = max(
            0.02, _f(self.st, "mouse_deg_per_px", 0.30))
        self.planner = RoutePlanner(self.mf, self.st, log=self.log)
        self.loc = Localizer(self.mf, self.st, log=self.log)
        self.icon = IconChannel(_icon_png_of(self.rec, self.st), self.st,
                                log=self.log,
                                bank_dir=str(self.st.get("icon360_dir") or "") or None,
                                # 四个朝向各抠一张时的真实形状 (见 IconChannel.__init__)
                                quads=_icon_quads_of(self.rec, self.st))
        if self._mode2d():
            # 2D 的"为什么它这么点"全在这几个词上 —— 与 3D 那边把转向方式/速率
            # 打进日志同一个道理: 出问题时第一眼要能看出它按的是哪套换算。
            # **指针半径也要报出来, 而且要报"它是从哪来的"**: 现场最常问的一句
            # 就是"鼠标为什么只在这么远的地方转", 而几个来源 (盘外环 / 角色圈+设定
            # / 自动推算) 在界面上长得一模一样。算法与引擎同一个函数, 不会走样。
            _rr0, _rsrc = track_radius_px(self.st)
            if _rr0 <= 0.0:
                _rsrc = "自动 安全区 %.0f x %.2f" % (self.view.safe_span_px(),
                                                     _f(self.st, "view_aim_span",
                                                        1.0))
            else:
                _rsrc = "%s = %.0f" % (_rsrc, _rr0)
            self.log("2D 引导: %s / %s%s / 比例 %s / 指针半径 %s"
                     % (str(self.st.get("steer_2d") or p2d.STEER_CLICK),
                        str(self.st.get("view_proj") or "rot"),
                        (" 旋转 %.0f°" % _f(self.st, "view_rot_deg", 0.0))
                        if _f(self.st, "view_rot_deg", 0.0) else "",
                        ("自动学习" if self.view.auto
                         else "%.3f 像素/图素" % self.view.scale),
                        _rsrc))
        if self._mode2d() and _f(self.st, "nav_outer_px", 0.0) <= 0.0:
            # 这不是"信息", 是**故障**: 2D 的指针长度与角色屏幕位置全靠盘的那几个
            # 数。没有盘, 引擎只能按一个没标定的比例换算 —— 换算出来离角色只有几
            # 十像素, 现场就是"鼠标贴在内圈/角色身上点, 角色几乎不动"。
            # 必须在日志里明说, 否则用户只能看到"鼠标不听话"。
            # **盘是必须的** (④ 页那个距离只是相对内圈的微调, 它不能替代盘):
            # 所以这里只给一条出路 —— 去摆盘。
            self.log("2D 警告: 卡片里**没有导航盘参数** (nav_outer_px=0) —— "
                     "指针只能按屏幕比例换算, 会贴在角色脚边(内圈)点击。"
                     "2D 寻路必须先到 ① 页摆一个「2D 导航盘」"
                     "(盘心=角色在屏幕上的位置, 外环=鼠标最远能到哪)")
        if self.icon is not None and self.icon.ok:
            _src = []
            if getattr(self.icon, "tpl_ok", False):
                _src.append("模板")
            if getattr(self.icon, "yolo", None) is not None:
                _src.append("YOLO")
            self.log("角色图标通道就绪 (%s%s)"
                     % ("+".join(_src) or "?",
                        ", 朝向可解算" if getattr(self.icon, "tpl_ok", False)
                        else ", 只有位置 —— 朝向解不出来"))
        else:
            self.log("没有可用的角色图标模板: 只能开环前进, 无法主动校正朝向")

        # ---- 目标点 ----
        marks = [m for m in (getattr(self.rec, "marks", None) or [])
                 if isinstance(m, dict)]
        pts = [(float(m.get("x", 0.0)), float(m.get("y", 0.0))) for m in marks]
        mode = str(self.st.get("goal_mode", "last") or "last")
        goal = None
        if mode == "xy" and self.st.get("goal_xy"):
            try:
                goal = (float(self.st["goal_xy"][0]), float(self.st["goal_xy"][1]))
            except Exception:
                goal = None
        elif mode == "index" and pts:
            gi = _i(self.st, "goal_index", -1)
            if -len(pts) <= gi < len(pts):
                goal = pts[gi]
        if goal is None and pts:
            goal = pts[-1]
        if goal is None:
            return self._fail("这张地图里没有目标点: 请在「③ 地图编辑」页点出目标点")
        self.goal_map = goal
        use_via = _b(self.st, "via_points")
        try:
            gidx = pts.index(goal)
        except ValueError:
            gidx = len(pts) - 1
        if use_via and gidx > 0:
            self.stops = pts[:gidx + 1]
        else:
            self.stops = [goal]

        # ---- 起点 ----
        if initial_map_xy is not None:
            self.loc.seed(initial_map_xy)
            self.pos_map = (float(initial_map_xy[0]), float(initial_map_xy[1]))
        else:
            # **起步和「寻路设定」页的「按当前设定预览规划」走同一条路: 连喂几帧**。
            # 一帧定生死太脆 —— 单帧既可能被一次误配带走 (分数还不低), 图标也
            # 可能认到轮廓相似的东西; 而 A* 是从起点算的, 起点差一百像素, 整条
            # 路线就换成另一条, 地图上却完全看不出是谁错了。现场实测: 起点偏
            # 115 图素, 表现就是"预览里那条完美的线, 一按开始回放变成另一条"。
            # 帧由调用方抓 (PlaybackController.start 连抓 start_frames 帧):
            # 引擎这一层不碰屏幕、不睡觉, 才能在没有游戏的情况下逐帧自检。
            fr_list = [fr for fr in (frames or []) if fr is not None]
            if frame_bgr is not None and not any(fr is frame_bgr for fr in fr_list):
                fr_list.insert(0, frame_bgr)
            if not fr_list:
                return self._fail("需要一帧实时小地图才能确定起点")
            seed, _note = self._locate_start(fr_list)
            if seed is None:
                return self._fail(
                    "没能在实时小地图里定位到当前位置: 这几帧最好的匹配只有 "
                    "%.2f 分 (要求 %.2f) —— 请确认捕捉框只框住小地图, "
                    "并到「③ 地图编辑」做一次『地图匹配(手动对齐)』"
                    % (float(getattr(self.loc, "cand_score", 0.0) or 0.0),
                       _f(self.st, "locate_min_score", 0.45)))
            if _note:
                self.log(_note)
        self.log("起点 (%.1f, %.1f) -> 终点 (%.1f, %.1f)"
                 % (self.pos_map[0], self.pos_map[1], goal[0], goal[1]))

        if not self._plan():
            # **说清是谁被堵住了**: 只写"检查障碍区是否有把路堵死", 用户不知道
            # 从哪儿查 —— 他画的障碍可能把自己脚下围住了, 也可能只围住了目标点,
            # 两种情况的改法完全相反 (见 diagnose_route_fail)。
            _why = diagnose_route_fail(self.mf, self.pos_map, goal)
            # **把"从起点能走到多大地方"一起报出来**: 这是"脚下被自己的障碍封死"
            # 最直观的证据 (现场: 用户把障碍涂满全图只留几条路, 站在村里的人脚下
            # 就是一个几十像素的死区 —— 光看地图看不出来, 因为红色本身也是障碍)。
            _sr = reachable_ratio(self.mf, self.pos_map)
            _gr = reachable_ratio(self.mf, goal)
            _extra = {
                "start": ": **角色脚下**那一块被障碍围住了 (附近没有可走的地方)"
                         " —— 到「③ 地图编辑」把脚边一小块红色障碍擦掉",
                "goal": ": **目标点**被障碍围住了 (附近没有可走的地方)"
                        " —— 到「③ 地图编辑」把目标点周围的红色障碍擦掉",
                "disconnected": ": 起点与目标点各自在**互不连通**的可走区域里,"
                                " 中间被障碍隔断了 —— 沿两点之间的连线检查",
            }.get(_why, " (检查障碍区是否有把路堵死)")
            if _sr >= 0.0 and _gr >= 0.0:
                _extra += ("。从起点能走到地图可走面积的 %.1f%%, 从目标点是 %.1f%%"
                           % (_sr * 100.0, _gr * 100.0))
                if _why == "disconnected" and min(_sr, _gr) < 0.06:
                    _extra += (" —— 两者中较小的那块太小了, 基本可以断定是被"
                               "障碍围住的死区")
            return self._fail("规划失败: 起点到终点之间没有可通行的路线" + _extra)
        self.state = STATE_RUNNING
        # 时钟原点**不在这里定**: tick() 可能被传入调用方自己的时间戳
        # (QThread 里那一套), 与 self.clock() 不是同一个时间基准 —— 在 prepare
        # 里把 last_locate_t 记成 monotonic, 而 tick 传进来的是从 0 开始的秒数,
        # "(t - last_locate_t) >= 定位周期" 就永远不成立, 于是**定位一次都不跑**,
        # 位置永远停在起点上 (现场看起来像"它压根没在寻路")。
        self._t_started = False
        self.t0 = self.last_t = 0.0
        self.last_locate_t = -1e9
        # 起点是调用方**给定**的 (离线自检、手动指定) -> 不去事后质疑它; 由几帧画面
        # 定出来的起点才需要开跑后用实时定位核一次 (见 _verify_start)。
        self._start_verified = bool(initial_map_xy is not None)
        self._verify_buf = []
        self.start_shift = 0.0
        self.start_fixed = False
        return {"ok": True, "message": "", "route": self.route,
                "goal": self.goal_map, "start": self.pos_map}

    def _locate_start(self, frames) -> Tuple[Optional[Dict[str, Any]], str]:
        """连喂几帧把**起点**定下来 (与「寻路设定」页的「预览规划」同一套判据)。

        返回 (fix, note): fix 是选中那一帧的定位结果, 并且 self.pos_map /
        self.heading / self.loc 的状态都已经按它对齐; fix 为 None 表示这几帧
        一帧都没定上 (调用方负责报错, 这里不吞掉失败)。

        三条判据, 每条都对应一种现场事故:
          * **每帧各自做一次全局搜索** (force_global), 不许前一帧的解给后一帧当
            先验 —— 否则第一帧认错了, 后面几帧只会在错的地方附近"越跟越像",
            多抓的那几帧等于白抓;
          * **位置取匹配分最高的那一帧** (最可信的那一帧说了算);
          * **图标偏移取几帧的中位数** —— 位置靠整图匹配, 偏移只是"图标在帧内
            哪儿", 两个通道互相独立, 中位数能把一帧认错挡掉。

        与预览的唯一差别: 预览复用一条"全局 -> 跟踪"的链, 这里每帧都全局搜。
        多花的是一次搜索的时间 (开跑前一次性), 换来的是**第一帧不再能毒害后面
        几帧** —— 而这次的现场事故正是第一帧被误配带走 (起点偏 115 图素)。
        """
        dt = 1.0 / max(1.0, _f(self.st, "locate_hz", 10.0))
        recs: List[Dict[str, Any]] = []
        fed = 0
        # ⚠ 起步这几帧的**时间戳必须与跑起来用的时钟同源**。以前这里传的是
        # "0.6 * i" (0, 0.6, 1.2 …), 而每一拍 tick 用的是 time.monotonic
        # (开机以来的秒数) —— 于是**跑起来的第一拍**算出"图标已经丢了 113305 秒"
        # (那台机器开机 31 小时), 引擎当场按"跟丢太久"处理: 先盲走 2 秒再停住。
        # 现场就是"一按开始它就站着不动", 日志里还写着一句莫名其妙的
        # 「图标连续没认出来 (图标 113305.8 秒)」—— 而图标其实刚在起步帧里认到过。
        # 现在按 0.6 秒一帧往回排, 起步认到的那颗图标在跑起来时就是"新鲜的"。
        _t_now = float(self.clock())
        _n_fr = max(1, len(frames))
        for i, fr in enumerate(frames):
            if fr is None:
                continue
            fed += 1
            icon_xy = None
            heading = None
            if self.icon is not None:
                try:
                    got = self.icon.update(fr, _t_now - 0.6 * (_n_fr - 1 - i))
                except Exception:
                    got = None
                if got is not None:
                    icon_xy = (float(got["xy"][0]), float(got["xy"][1]))
                    # **朝向可以是 None** —— "按颜色找图标"那条兜底只给位置, 没有
                    # 朝向 (色斑算不出朝向)。以前这里直接 float(), 于是整场回放
                    # 在 prepare 里就崩了: 现场弹一个
                    # "TypeError: float() argument must be ... not 'NoneType'"。
                    # None 的语义与"还没有朝向"完全一致, 下游本来就吃得下 (2D 的
                    # 转向靠路线切线, 不靠图标朝向)。
                    try:
                        _hd = got.get("heading")
                        heading = float(_hd) if _hd is not None else None
                    except Exception:
                        heading = None
                    if heading is not None:
                        self.heading = heading
                else:
                    # 这一帧没认出图标 -> 清掉先验, 让下一帧从零重认: 否则第一帧
                    # 认到的假图标会一直当先验, 后面几帧全白给 (见 forget_prior)。
                    try:
                        self.icon.forget_prior()
                    except Exception:
                        pass
            if i > 0 and self.loc is not None:
                # 每一帧都从零开始搜: 上一帧的解不许当这一帧的先验。
                try:
                    self.loc.force_global()
                except Exception:
                    pass
            try:
                hit = self.loc.update(fr, dt,
                                      heading=(self.heading
                                               if _b(self.st, "map_rotates")
                                               else None))
            except Exception:
                hit = None
            if hit is None:
                continue
            recs.append({"hit": hit, "fr": fr, "icon_xy": icon_xy,
                         "heading": heading})
        if not recs:
            return None, ""
        best = recs[0]
        for r in recs[1:]:
            _sc = float(r["hit"].get("score") or 0.0)
            if _sc > float(best["hit"].get("score") or 0.0):
                best = r
        hit = best["hit"]
        best_xy = (float(hit["map"][0]), float(hit["map"][1]))
        # 图标偏移: 只拿**地图位置与选中帧一致**的那几帧来投票 (再取中位数)。
        # 偏移("图标在帧内哪儿")与地图匹配是两条独立通道, 但只有这一帧确实在看
        # 同一个地方时它才有意义: 认到别处的那一帧里, 图标也可能认到轮廓相似的
        # 东西, 它的偏移是垃圾 —— 混进中位数会把起点整个推走 (离线自检抓到过:
        # 坏帧的假图标把起点推偏 60 图素, 而地图匹配本身是对的)。
        agree = []
        for r in recs:
            try:
                _d = math.hypot(float(r["hit"]["map"][0]) - best_xy[0],
                                float(r["hit"]["map"][1]) - best_xy[1])
            except Exception:
                _d = 1e9
            if r is best or _d <= _f(self.st, "start_agree_px", 10.0):
                agree.append(r)
        offs = []
        for r in agree:
            if r["icon_xy"] is None or r["fr"] is None:
                continue
            try:
                _h, _w = int(r["fr"].shape[0]), int(r["fr"].shape[1])
                offs.append((r["icon_xy"][0] - _w / 2.0,
                             r["icon_xy"][1] - _h / 2.0))
            except Exception:
                pass
        icon_xy = None
        if offs and best["fr"] is not None:
            xs = sorted(o[0] for o in offs)
            ys = sorted(o[1] for o in offs)
            try:
                _h, _w = int(best["fr"].shape[0]), int(best["fr"].shape[1])
                icon_xy = (_w / 2.0 + xs[len(xs) // 2],
                           _h / 2.0 + ys[len(ys) // 2])
            except Exception:
                icon_xy = None
        # 跟踪状态拨回**选中的那一帧**: 循环里已经喂过更晚的帧, 不拨回来的话
        # 下一拍会在"别的帧"的位置附近做局部搜索, 与规划用的起点不是同一个地方。
        try:
            self.loc.seed(best_xy)
        except Exception:
            pass
        if best["heading"] is not None:
            self.heading = float(best["heading"])
        if _b(self.st, "map_rotates") and hit.get("heading_est") is not None:
            self.heading = float(hit["heading_est"])
        self.last_fix = hit
        self.pos_map = self._player_map(
            hit, {"xy": icon_xy, "heading": self.heading,
                  "score": float(hit.get("score") or 0.0)},
            best["fr"])
        return hit, self._start_note(recs, best, fed, len(agree))

    def _start_note(self, recs, best, fed: int, agree: int = 0) -> str:
        """把"起点是怎么来的"写成一句话 —— 状态行与日志里必须看得见。

        为什么值得单独写出来: 起点错了以后, 界面上的表现只是"路线不对",
        **看不出是起点错了**。把"取了几帧、最高分多少、各帧差多少"摆在状态行上,
        现场三十秒就能判断该去重新对齐地图, 还是该收紧捕捉框。
        """
        try:
            best_xy = (float(best["hit"]["map"][0]), float(best["hit"]["map"][1]))
        except Exception:
            return ""
        # **每一帧的结果都写出来** (位置 + 分数, 选中的那个带星): 现场只要把这一行
        # 拍下来, 就能分清"是这一帧的画面不对"还是"几帧都认到同一个错地方" ——
        # 这两种病的改法完全不同, 而地图上看起来一模一样。
        parts = []
        for r in recs:
            try:
                parts.append("(%.0f,%.0f)%.2f%s"
                             % (float(r["hit"]["map"][0]),
                                float(r["hit"]["map"][1]),
                                float(r["hit"].get("score") or 0.0),
                                "*" if r is best else ""))
            except Exception:
                continue
        note = ("起步定位: %d 帧 %s (带*为选中帧)"
                % (len(recs), " | ".join(parts)))

        if len(recs) > 1:
            spread = 0.0
            for r in recs:
                try:
                    spread = max(spread, math.hypot(
                        float(r["hit"]["map"][0]) - best_xy[0],
                        float(r["hit"]["map"][1]) - best_xy[1]))
                except Exception:
                    pass
            note += ", 各帧位置最大相差 %.0f 图素" % spread
            if spread > _f(self.st, "start_spread_warn_px", 12.0):
                note += (" —— ⚠ 几帧定出来的位置不一致, 起点可能不准: 到「③ 地图编辑」"
                         "做一次『地图匹配(手动对齐)』, 或把捕捉框收紧到小地图")
        if 0 < agree < len(recs):
            note += ", 其中 %d 帧位置一致" % agree
        if fed > len(recs):
            note += " (%d 帧没定上)" % (fed - len(recs))
        return note

    def _dist_to_route(self, x: float, y: float):
        """点到当前路线的最近距离 (图素)。路线为空/取不到时返回 None。

        只读工具, 不改变任何状态 —— 起步纠错那道门用它判断"这个实测位置到底
        像不像起步误差" (见 _verify_start 里的说明)。
        """
        try:
            pts = None
            for attr in ("route", "route_pts", "path_pts", "route_xy"):
                _v = getattr(self, attr, None)
                if _v:
                    pts = _v
                    break
            if not pts:
                return None
            best = None
            for p in pts:
                try:
                    px, py = float(p[0]), float(p[1])
                except Exception:
                    continue
                d = math.hypot(px - x, py - y)
                if best is None or d < best:
                    best = d
            return best
        except Exception:
            return None

    def _verify_start(self, t: float):
        """用实时定位核对起步位置; 差得多就**按实测重新规划一次**。

        为什么必须有这一道 (现场实测): 起步那几帧画面与跑起来之后的实时画面只要
        不是同一路 (切窗口的过渡、画面被挡、抓帧回退到屏幕抓取), 起步就会定到别
        处 —— 而且几帧会**一致地**定到同一个错地方 (取最高分也救不回来)。A* 是从
        起点算的, 于是整条路线换一条, 而地图上完全看不出是起点错了: 现场看到的是
        "预览里那条完美的线, 一按开始回放变成另一条"。

        判据刻意保守, 宁可不动手:
          * 只在开跑后的 start_verify_s 秒内看;
          * 要求**连续两拍**的实时定位互相吻合 (单拍可能是误配) 且分数过门;
          * 差得超过 start_verify_px 才动手, 而且只动一次。
        这是一次"起步纠错", 不是跑动中改主意 —— keep_progress=False 从头走。
        """
        if self._start_verified or self.pos_map is None or self.route_start is None:
            return
        if (t - self.t0) > _f(self.st, "start_verify_s", 3.0):
            self._start_verified = True
            return
        try:
            _sc = float(getattr(self.loc, "score", 0.0) or 0.0)
        except Exception:
            _sc = 0.0
        if _sc < _f(self.st, "locate_min_score", 0.45):
            self._verify_buf = []
            return
        _px, _py = float(self.pos_map[0]), float(self.pos_map[1])
        self._verify_buf.append((_px, _py))
        if len(self._verify_buf) > 2:
            del self._verify_buf[:-2]
        if len(self._verify_buf) < 2:
            return
        (x0, y0), (x1, y1) = self._verify_buf[-2], self._verify_buf[-1]
        _lim = _f(self.st, "start_verify_px", 45.0)
        if math.hypot(x1 - x0, y1 - y0) > max(6.0, _lim * 0.5):
            return                  # 两拍自己都对不上 (还在动/还在晃) -> 不算数
        _shift = math.hypot(x1 - self.route_start[0], y1 - self.route_start[1])
        self.start_shift = _shift
        self._start_verified = True
        if _shift <= _lim:
            return
        # ── 一道只拦"**突然跳到极远处**"的物理门 ────────────────────────────
        # 现场那一次: 起步位置 (1441,240) 明明对, 三秒后定位认到 (314.5,51.9)
        # —— 两处相隔一千多图素, 而"起步那几帧与实时帧不是同一路画面"最多也只
        # 偏几十像素。所以: 新位置离**起步位置**远到这个程度时, 只能是认到了地图
        # 上另一处很像的地方, 不可能是起步误差。
        # 为什么把这里当成合适的拦截点: 起步纠错会**整条路线重规划**(用户看到的
        # 就是"路线连终点一起换成另一条"), 破坏力最大, 所以它必须最保守。
        # 阈值取得很宽 (默认 400 图素), 正常纠错(几十像素)一律不受影响。
        try:
            _hard = max(120.0, _f(self.st, "start_verify_far_px", 400.0))
            if _shift > _hard:
                self.start_fix_rejected = getattr(self, "start_fix_rejected", 0) + 1
                if self.start_fix_rejected in (1, 5, 20):
                    self.log("⚠ 起步纠错**已否决**: 实测定位 (%.0f, %.0f) 离起步位置 "
                             "%.0f 图素 (超过 %.0f) —— 这不像起步误差, 更像认到了地图上"
                             "另一处很像的地方。**继续按起步位置走, 不换路线**。"
                             % (x1, y1, _shift, _hard))
                return
        except Exception:
            pass
        # (逐拍路线核对已经在上面做过, 走到这里说明两拍都落在路线附近)
        self.pos_map = (x1, y1)
        if not self._plan(keep_progress=False):
            self.log("⚠ 起步位置 (%.0f, %.0f) 与实测 (%.0f, %.0f) 相差 %.0f 图素, 但按实测"
                     "重新规划失败 (这条路上没有可行解)"
                     % (self.route_start[0], self.route_start[1], x1, y1, _shift))
            return
        self.replans += 1
        self.start_fixed = True
        self.log("⚠ 起步位置 (%.0f, %.0f) 与实测定位 (%.0f, %.0f) 相差 %.0f 图素 —— "
                 "起步那几帧的画面与实时画面不是同一路 (切窗口/被挡/抓帧回退), "
                 "已按实测位置重新规划。若反复出现: 重做一次「③ 地图编辑」的"
                 "『地图匹配(手动对齐)』, 或把捕捉框收紧到小地图"
                 % (self.route_start[0] if self.route_start else 0.0,
                    self.route_start[1] if self.route_start else 0.0,
                    x1, y1, _shift))

    def _plan(self, keep_progress: bool = False) -> bool:
        if self.planner is None or self.pos_map is None or not self.stops:
            return False
        pts = self.planner.plan_via(self.pos_map, self.stops)
        if not pts or len(pts) < 2:
            return False
        self.route = pts
        self.route_id += 1
        try:
            self.route_start = (float(self.pos_map[0]), float(self.pos_map[1]))
        except Exception:
            self.route_start = None
        self.follower.set_path(pts, keep_progress=keep_progress)
        return True

    def _fail(self, why: str) -> Dict[str, Any]:
        self.state = STATE_FAILED
        self.fail_reason = str(why)
        self.log("失败: %s" % why)
        # 失败也要把角色踩停 —— "它没走到, 但一直在走"是最糟的收场。
        try:
            self.stop()
            self.state = STATE_FAILED
        except Exception:
            pass
        try:
            self.sink.release_all()
        except Exception:
            pass
        return {"ok": False, "message": str(why), "route": self.route,
                "goal": self.goal_map, "start": self.pos_map}

    # ------------------------------------------------------------------
    # 丢失期间的盲走 (沿"记忆里的路线"继续走一小段)
    # ------------------------------------------------------------------
    def _coast_reason(self, t: float) -> str:
        """这一拍是不是"丢太久了"; 返回原因 ("位置" / "图标" / "位置+图标") 或 ""。

        位置与朝向是两路独立的读数, 丢哪一路都要能说出是哪一路 —— 现场排查时
        "图标上压着别的东西"和"整张小地图对不上"要做的事完全不同。
        """
        why = []
        if self._last_fix_t is not None:
            _lim = max(0.1, _f(self.st, "locate_lost_stop_s", 1.0))
            if (float(t) - float(self._last_fix_t)) >= _lim:
                why.append("位置")
        if self.icon is not None:
            _lim = max(0.1, _f(self.st, "icon_lost_stop_s", 1.5))
            if float(self.icon.lost_seconds(t)) >= _lim:
                why.append("图标")
        return "+".join(why)

    def _coast_step(self, t: float, dt: float, why: str):
        """盲走: 按**记忆里的路线 + 上一拍的速度**继续走一小段。

        为什么要有它: 起点已经靠定位建立、路线也规划好了, 中途掉一两秒就等于
        停车 —— 现场代价是实打实的 (重新起步要重新加速、停下就掉队/被怪贴上),
        而经验上"再走 1~2 秒基本就又能抓到了"。老策略"丢太久一律松手"要防的是
        **拿几秒前的位置继续瞎走**, 而不是"沿已知路线多走两步"。

        做法 (位置与朝向分开想办法):
          * 位置还新鲜 -> 直接用实测位置 (图标丢了不影响整图匹配);
          * 位置也丢了 -> **沿路线外推**: 从最近一次投影出来的弧长出发, 用里程计
            记住的速度往前走 v*dt, 取路线上的那个点当"人在哪"。这样"下一段该往
            哪拐"仍然由路线说了算, 而不是由漂移说了算;
          * 朝向没读数 -> 按住上一拍的朝向, Pure Pursuit 的航向误差本来就以路线
            切线为目标, 于是转向仍然照着路线走。

        三道闸门 (缺一不可):
          * **只在中途**: 必须有路线、有过成功定位、而且真的认准过
            (loc._good_score 够高)。起点/从来没认准 -> 一步都不走 (没有"记忆");
          * **有上限**: 从第一次触发算起最多 locate_coast_s 秒; 到点仍没恢复 ->
            松手停住 (调用方负责);
          * **终点跟前不走**: 收尾阶段判的是"贴没贴上", 外推出来的位置会把到达
            判错 —— 那段交给到达判定收车。
        返回 (keys, mouse, pointer_map); 不允许盲走时返回 None。
        """
        if self.follower is None or self.pos_map is None:
            return None
        if self.last_fix is None or self._last_fix_t is None:
            return None                  # 从来没定位到过 = 起点问题, 不许盲走
        if not getattr(self.follower, "pts", None):
            return None                  # 没有路线可记
        if float(_f(self.st, "locate_coast_s", 2.0)) <= 0.0:
            return None                  # 用户关掉了盲走
        if self.follower.finishing:
            return None                  # 终点跟前: 由到达判定收车
        _gs = (float(getattr(self.loc, "_good_score", 0.0))
               if self.loc is not None else 0.0)
        if self.loc is not None and _gs <= 0.55:
            return None                  # 一直没认准过 -> 没有可信的"记忆"
        if self._coast_t0 is None:
            self._coast_t0 = float(t)
            self._coast_s = float(self.follower.s)
            self.log("定位丢失 (%s): 先沿记住的路线盲走, 最多 %.1f 秒"
                     % (why, _f(self.st, "locate_coast_s", 2.0)))
        if (float(t) - float(self._coast_t0)) > _f(self.st, "locate_coast_s", 2.0):
            return None                  # 盲走的额度用完了
        v = min(COAST_MAX_SPEED_PX_S,
                max(0.0, float(getattr(self.odo, "speed", 0.0) or 0.0)))
        _fresh = ((float(t) - float(self._last_fix_t))
                  <= max(0.0, _f(self.st, "locate_lost_stop_s", 1.0)))
        if _fresh:
            px, py = float(self.pos_map[0]), float(self.pos_map[1])
        else:
            self._coast_s = clamp(self._coast_s + v * max(0.0, float(dt)),
                                  0.0, float(self.follower.total))
            pt = point_at_arclen(self.follower.pts, self._coast_s)
            if pt is None:
                return None
            px, py = float(pt[0]), float(pt[1])
        # 外推出来的位置**不算"走到终点"**: 到没到必须由实测位置说了算, 否则
        # 一次漂移就能让引擎以为到站了 (然后真的松手停住)。实测位置那一档不还原
        # —— 那时位置是真的, 该判到达就判。
        _keep = None
        if not _fresh:
            _keep = (self.follower.arrived, self.follower._brake,
                     self.follower._creep_fwd, self.follower._creep_on)
        try:
            _hd = self.heading_used if self.heading_used is not None \
                else self.heading
            fo = self.follower.step(px, py, _hd, v, dt,
                                    self._prev_err, now=t)
            self._prev_err = float(fo.get("err", 0.0))
        except Exception as exc:
            self.log("盲走异常: %r" % (exc,))
            return None
        if _keep is not None:
            (self.follower.arrived, self.follower._brake,
             self.follower._creep_fwd, self.follower._creep_on) = _keep
        # 盲走不加速: 看不见的时候冲得越快, 偏得越远。
        try:
            self.sprint.step(max(0.0, float(dt)), False, v,
                             math.degrees(self._prev_err))
        except Exception:
            pass
        keys = {"fwd": bool(fo.get("fwd")), "back": bool(fo.get("back")),
                "left": bool(fo.get("left")), "right": bool(fo.get("right")),
                "sprint": False}
        # 盲走也必须把 2D 的落点带出去 —— 否则 2D 下"丢失 1~2 秒继续走"这条
        # 完全失效: 键一个没按、指针一个没动, 角色当场站住, 与"盲走"的初衷相反。
        return keys, tuple(fo.get("mouse") or (0, 0)), fo.get("pointer_map")

    # ------------------------------------------------------------------
    # 主循环
    # ------------------------------------------------------------------
    def tick(self, frame_bgr=None, now: Optional[float] = None) -> Dict[str, Any]:
        t = float(self.clock() if now is None else now)
        if not getattr(self, "_t_started", False):
            # 第一拍才定时间基准, 而且**用调用方给的那个 t** —— 引擎因此同时
            # 兼容"自己取时钟"和"外部喂时间戳"两种用法。
            self._t_started = True
            self.t0 = t
            self.last_t = t
            self.last_locate_t = -1e9
        dt = 0.0 if t < self.last_t else clamp(t - self.last_t, 0.0, 0.5)
        self.last_t = t
        self.frame_n += 1

        if self.state not in (STATE_RUNNING, STATE_ARRIVED):
            return self.telemetry(t, dt)

        if _f(self.st, "max_runtime_s", 0.0) > 0 and (t - self.t0) > \
                _f(self.st, "max_runtime_s", 0.0):
            self._fail("超过最大运行时间")
            return self.telemetry(t, dt)

        # ---- 1) 朝向: 每个控制节拍都读 ----
        # 位置与朝向是两个不同速率的传感器: 位置靠整图匹配 (贵, locate_hz), 朝向
        # 只是在图标附近做一次小搜索 (便宜)。把朝向压到定位频率上, 转向控制器就
        # 只能拿到"半秒前"的航向 —— 急转时必然过冲, 现场就是画龙。
        if frame_bgr is not None and self.icon is not None:
            ic_hit = self.icon.update(frame_bgr, t)
            if ic_hit is not None:
                # 朝向**可以是 None** (按颜色找图标那条兜底只给位置) —— 那时保留
                # 上一拍的朝向 (没有就保持 None), 绝不能 float(None) 把整场带走。
                try:
                    _hd = ic_hit.get("heading")
                    if _hd is not None:
                        self.heading = float(_hd)
                except Exception:
                    pass

        # ---- 1b) 定位 (独立频率) ----
        loc_period = 1.0 / max(1.0, _f(self.st, "locate_hz", 10.0))
        if frame_bgr is not None and (t - self.last_locate_t) >= loc_period:
            self._step_locate(frame_bgr, t)
            self.last_locate_t = t
            # 里程计与转向辨识都必须踩在**定位节拍**上: 位置和航向只有这一拍才
            # 更新, 按控制节拍去算会得到"一半的间隔里位移为 0、另一半里位移翻倍"
            # —— 速度被高估一倍, 前视距离跟着变长, 控制器就开始画龙。
            if self.pos_map is not None:
                self.odo.update(t, self.pos_map[0], self.pos_map[1],
                                self.heading)
            self._identify_turn(t, self._locate_dt)
            # 起步核对: 起步那几帧定出来的位置, 用**跑起来之后的实时定位**再确认一次。
            self._verify_start(t)

        # ---- 1c) 这一拍**用哪个朝向** ----
        # 图标通道给得出就用它; 给不出 (模板太小 / 只有颜色或 YOLO 位置-only /
        # 没抠图标) 就退到"移动方向" —— 那仍然是一个能闭环的朝向。两条都没有才是
        # 真正的开环直走, 而那条退路**只该在没有任何传感器时**走: 以前只要图标
        # 朝向是 None 就一路朝前, 现场就是"3D 开始回放之后怎么都不转向"。
        self.heading_src = "icon" if self.heading is not None else ""
        _hd = self.heading
        if _hd is None and not self._mode2d():
            _hd = self._motion_heading()
            if _hd is not None:
                self.heading_src = "motion"
        self.heading_used = _hd
        try:
            # 供控制器区分"这是从移动方向推出来的": 那条读数天生滞后, 增益要收小,
            # 否则每一拍都按一个"半秒前"的角度去推镜头, 必然过冲 (画龙)。
            self.follower.hdg_src = self.heading_src
            from mainapp.script_engine.pathfinding_turn import mouse_feedback_ready
            self.follower._mouse_feedback_fresh = mouse_feedback_ready(
                self, t, frame_bgr is not None)
        except Exception:
            pass

        # ---- 3) 到达 / 停止 ----
        if self.follower.arrived:
            if self.arrived_t is None:
                self.arrived_t = t
                self._stop_click_2d(t)     # 2D: 先把它踩停 (见 _stop_click_2d)
            self.state = STATE_ARRIVED
            _sp, _sl = self._stop_state(t)
            self._apply({}, (0, 0), t, pointer=_sp, lmb=_sl)
            if t - self.arrived_t >= _f(self.st, "arrive_hold_s", 0.30):
                self.state = STATE_STOPPED
            return self.telemetry(t, dt)
        self.arrived_t = None

        # ---- 4) 偏离路线 -> 重规划 ----
        self._maybe_replan_on_deviation(t, dt)

        # ---- 5) 卡死检测 / 脱困 ----
        # ══ **"我们现在在让它走吗" 这一个信号, 2D 与 3D 不是同一件事** ═════════
        # 3D 看的是"前进键是不是按着"; 而 2D **根本没有前进键** —— 它靠"点击
        # 画面上的某个点"。这里原来只有 3D 那一个判据, 于是 2D 里 moving **恒为
        # False** -> StuckGovernor.step 第一句就 "if not moving: return" ->
        # **2D 的脱困从来没有触发过**。
        # 现场表现与用户报的一模一样: "角色被卡住了, 2D 的脱困好像没起作用,
        # 它只会一直点着鼠标往前走" —— 因为卡死检测压根没跑, 控制环还在按前视点
        # 往前点。2D 自己的"在推进"信号有几个, 任一成立就算:
        #   * 手上有一击在路上 (clicker.last_aim 有值) —— 点击类的三种引导方式;
        #   * 正按着方向键 —— 键盘八向那一档;
        #   * 指针/左键正在下发 (按住 / 指针跟随)。
        _m2d = self._mode2d()
        _moving = bool(self.follower.finishing) or bool(self.pressed.get("fwd"))
        if _m2d:
            # 「跟丢太久 -> 主动停住等定位」(lost_parked) **不算"我们在让它走"**:
            # 那是我们**故意**让它站着的, 拿去喂卡死检测就会在"等定位"的时候
            # 触发脱困, 把角色盲着推走。
            _driving2d = bool(self.lmb or self.pointer is not None
                              or any(bool(self.pressed.get(k))
                                     for k in ("fwd", "back", "left", "right")))
            _moving = bool(_moving or (_driving2d and not self.lost_parked)
                           or (not self.lost_parked and getattr(
                               getattr(self.follower, "clicker", None),
                               "last_aim", None) is not None))
        recovery = self.stuck.step(t, dt,
                                  # **收尾阶段一律不算卡死。**
                                  # 这里原来是「按着前进键 and not finishing」——
                                  # 也就是终点跟前**恒为"没动"**, 于是收尾时的"没位移"
                                  # 会把卡死计时器喂满。现场报的就是这个: 快到目标时
                                  # 前进键变成一点点戳、人没动, 过一会儿直接进脱困,
                                  # 把收尾搅得更乱。
                                  # 终点跟前走不动的原因是"已经在收车了", 不是被卡住;
                                  # 收尾自己有一条诚实的出口 (再也靠不近 -> 如实收车,
                                  # 见 step 里的 _stall), 不需要脱困来插手。
                                  moving=_moving,
                                  # ⚠ 「航向长时间压不下去」是 **3D 专有**的判据
                                  # (镜头转不过来)。2D 里 heading_err 是"落点方向与
                                  # 切线方向之差", 路线一拐就大 —— 拿它去判卡死,
                                  # 每个弯道都会触发脱困。2D 一律报 0。
                                  mean_err=(0.0 if _m2d
                                            else self.follower.heading_err),
                                  heading=(None if _m2d else self.heading_used))
        self.stuck.note(t, *(self.pos_map or (0.0, 0.0)),
                        0.0 if _m2d else self.follower.heading_err)
        # ══ 脱困**开始**必须留一行日志 ═══════════════════════════════════════
        # 现场最常问的一句就是"它到底有没有在脱困"。以前整条 2D 脱困根本没触发
        # (见上面那一段), 而日志里一个字都没有 —— 只能靠猜。
        # 2D 还要把"这一拍改成往哪点"说清楚: 用户看到的是鼠标换了个地方点。
        try:
            _note = str(getattr(recovery, "note", "") or "")
            if recovery.active and _note and _note != self._rec_note:
                self._rec_note = _note
                _kind = _note.split(" ")[0]
                if _m2d:
                    _what = {"后退脱离": "改成朝**后方**点一下",
                             "原地转向": "改成朝**侧方**点一下",
                             "侧向脱离": "改成朝**斜前方**点一下",
                             "重规划绕行": "绕开卡死点重新规划一条路线"}
                    self.log("2D 脱困: %s (%s) —— %s (不是继续照着前视点往前点)"
                             % (_kind, self.stuck.reason,
                                _what.get(_kind, "换个方向点")))
                else:
                    self.log("脱困: %s (%s)" % (_kind, self.stuck.reason))
            elif not recovery.active:
                self._rec_note = ""
        except Exception:
            pass
        if recovery.active and recovery.level >= 99:
            self._fail(self.stuck.reason or "脱困失败")
            return self.telemetry(t, dt)
        if recovery.replan:
            self._replan_with_halo(recovery.halo, t)

        # ---- 5b) 位置/图标丢太久: 先沿记忆里的路线盲走, 走完还没恢复才松手 ----
        # 老策略是"丢太久一律松手停住"。它要防的是**拿几秒前的位置继续瞎走**
        # (现场"角色在地图上乱走、路线和真实位置完全对不上"); 但起点已经认准、
        # 路线也规划好时, 掉一两秒就停车是另一回事 —— 而经验上"再走 1~2 秒基本
        # 就又能抓到了"。所以分两档: 先盲走 (上限 locate_coast_s), 到点还没恢复
        # 才松手 (松手/盲走都由 _coast_step 的门槛说了算)。
        _why = self._coast_reason(t)
        if _why:
            _coast = self._coast_step(t, dt, _why)
            if _coast is not None:
                self.coasting = True
                _cptr = self._pointer_client(_coast[2])
                # 盲走不算"新点击": 位置是外推出来的, 拿它当比例辨识的样本会
                # 把 k 带偏 (外推的位置本来就不是角色真到的地方)。hold 模式
                # 维持按住, click 模式不再发起新点击 —— 只有位置是真的时候
                # (第一档 _fresh) 才继续点。
                _steer = str((self.st or {}).get("steer_2d", p2d.STEER_CLICK)
                             or p2d.STEER_CLICK)
                _lmb = bool(_steer == p2d.STEER_HOLD and _cptr is not None)
                self._apply(_coast[0], _coast[1], t, pointer=_cptr, lmb=_lmb)
                return self.telemetry(t, dt)
            self.coasting = False
            self.lost_parked = True
            if self._lost_note != _why:
                self._lost_note = _why
                _il = (self.icon.lost_seconds(t) if self.icon is not None
                       else -1.0)
                self.log("%s连续没认出来 (图标 %.1f 秒) -> 先停住不动。盲走额度"
                         "(%.1f 秒) 已经用完。检查: 捕捉框是否盖住小地图、图标模板"
                         "是否还是当前游戏里的样子、小地图上是否有别的东西压在角色"
                         "图标上、小地图是否半透明 (「定位与节拍」页那个勾选) "
                         "(累计被门限否掉 %d 次, 其中颜色 %d 次)"
                         % (_why, _il, _f(self.st, "locate_coast_s", 2.0),
                            (self.icon.rejects if self.icon else 0),
                            (self.icon.color_rejects if self.icon else 0)))
            self._apply({}, (0, 0), t)
            return self.telemetry(t, dt)
        self._coast_t0 = None
        self._coast_s = 0.0
        self.coasting = False
        self.lost_parked = False
        self._lost_note = ""
        self._icon_stop_logged = False

        # ---- 6) 路径跟踪 ----
        keys: Dict[str, bool] = {}
        mouse = (0, 0)
        pointer_map = None
        lmb = False
        driving = False
        fo: Dict[str, Any] = {}
        mode2d = self._mode2d()
        if recovery.active:
            if mode2d:
                # 2D 的脱困不是"按键", 而是"换个地方点" —— 见 _escape_2d 的说明。
                esc = self._escape_2d(recovery, t)
                f_keys = {"fwd": False, "back": False, "left": False, "right": False}
                f_keys.update(esc.get("keys") or {})
                pointer_map = esc.get("pointer_map")
                lmb = bool(esc.get("lmb"))
                driving = bool(esc.get("driving")) and not bool(esc.get("keys"))
            else:
                keys.update(recovery.keys)
                f_keys = {k: bool(keys.get(k))
                          for k in ("fwd", "back", "left", "right")}
        else:
            self._esc_last_t = -1e9
            try:
                fo = self.follower.step(self.pos_map[0], self.pos_map[1],
                                        self.heading_used, self.odo.speed, dt,
                                        self._prev_err, now=t)
            except Exception as exc:
                self.log("跟踪异常: %r" % (exc,))
                fo = {"fwd": True, "back": False, "left": False, "right": False,
                      "mouse": (0, 0), "err": 0.0}
            self._prev_err = float(fo.get("err", 0.0))
            f_keys = {"fwd": bool(fo.get("fwd")), "back": bool(fo.get("back")),
                      "left": bool(fo.get("left")), "right": bool(fo.get("right"))}
            mouse = tuple(fo.get("mouse") or (0, 0))
            pointer_map = fo.get("pointer_map")
            lmb = bool(fo.get("lmb"))
            driving = bool(fo.get("driving"))

        # 地图落点 -> 客户区落点。**必须在这里做, 不能交给注入层**: 落点钳制
        # (视口边界 / 安全区) 要知道客户区尺寸与锚点, 那是引擎侧的知识。
        pointer = None
        if pointer_map is not None and mode2d:
            pointer = self._pointer_client(pointer_map)
            if (not recovery.active) and pointer is not None                     and bool(fo.get("click")):
                # 这一拍真的点下去了 -> 给比例辨识登记一个样本。必须用**点击
                # 当拍**的锚点, 所以紧挨着注入之前登记, 不能等下一拍。
                try:
                    self.view.note_click(t, pointer, self.pos_map)
                except Exception:
                    pass

        # ---- 7) 加速 ----
        if mode2d:
            # 2D 没有"前进键"这个信号, 用"这一拍在不在主动推进"代替。
            want_sprint = bool(driving) and not self.follower.finishing
        else:
            want_sprint = bool(f_keys.get("fwd")) and not bool(f_keys.get("back"))
        pressed_sprint = self.sprint.step(dt, want_sprint, self.odo.speed,
                                          math.degrees(self._prev_err))
        f_keys["sprint"] = bool(pressed_sprint)

        self._apply(f_keys, mouse, t, pointer=pointer, lmb=lmb)

        # ── 2D 跟踪: 每秒一行, 把"指针为什么在那儿"写下来 ────────────────
        # 2D 的现场问题几乎都是"鼠标不按想的那样动": 要么一直不动, 要么总是回到
        # 同一个地方。而这三种原因的**界面表现一模一样** ——
        #   * 引导方式选了「点击」: 指针只在点击那一拍才更新, 其余时间就停在原地;
        #   * 每一拍都被判成"收尾": 指针被收回角色身上 (= 摄像机跟随时那个固定
        #     的屏幕点), 于是看起来就是"总是回到同一处";
        #   * 落点算出来就等于锚点: 比例 screen_per_map 没标定 / 为 0 时, 地图上
        #     再远的点换算到客户区也只有那么几个像素。
        # 只报数字没法区分, 所以把**落点、指针、锚点、比例、原因**一起打出来。
        if mode2d:
            try:
                _now2 = float(t)
                if _now2 - float(getattr(self, "_t2d_trace_t", -99.0)) >= 1.0:
                    self._t2d_trace_t = _now2
                    _ax = _ay = float("nan")
                    try:
                        _ax, _ay = self.view.anchor_center()
                    except Exception:
                        pass
                    # 点击**累计次数**必须在这一行里: "点击频率改了没反应"这类
                    # 问题只有把它数出来才能回答 (引擎的点击节流有几道门, 光看
                    # 界面上的一个数分不清是哪一道在起作用)。
                    try:
                        _nclick = int(self.follower.clicker.clicks)
                    except Exception:
                        _nclick = -1
                    self.log(L('pf_2d_trace') % (
                        str(self.pos_map), str(pointer_map),
                        "无" if pointer is None else "(%.0f,%.0f)" % pointer,
                        "(%.0f,%.0f)" % (_ax, _ay),
                        "按下" if lmb else "松开", _nclick,
                        # 比例就是 ViewMap.scale (手工值 > 在线辨识 > 保守先验)。
                        # 这里以前读的是 view.screen_per_map —— ViewMap 根本没有
                        # 这个属性, 于是每一行都印「比例=0.000」, 而这一行存在的
                        # 理由恰恰是让人一眼看出"比例是不是还没学到"。
                        float(getattr(self.view, "scale", 0.0) or 0.0),
                        str(fo.get("note") or fo.get("reason") or "")))
            except Exception:
                pass

        # ---- 8) 收尾 ----
        if self.planner is not None:
            self.planner.prune_halos(t)
        return self.telemetry(t, dt)

    # ------------------------------------------------------------------
    def _step_locate(self, frame_bgr, t: float):
        if self.loc is None:
            return
        loc_dt = max(1e-3, (t - self._prev_locate_t)) if self._prev_locate_t \
            else max(1e-3, 1.0 / max(1.0, _f(self.st, "locate_hz", 10.0)))
        self._prev_locate_t = t
        self._locate_dt = loc_dt
        # 朝向由**每次控制节拍**去读 (见 tick 里的 self.icon.update), 这里只负责
        # 位置; 小地图随角色旋转时, 定位要用当前朝向才能把帧转回北朝上。
        ic = self._icon_hit()
        fix = self.loc.update(frame_bgr, loc_dt,
                              heading=(self.heading if _b(self.st, "map_rotates")
                                       else None))
        if fix is None:
            return
        # 旋转小地图: 朝向由"转到哪个角度才对得上地图"给出 (图标恒朝上, 不含信息)。
        if _b(self.st, "map_rotates") and fix.get("heading_est") is not None:
            self.heading = float(fix["heading_est"])
        self.last_fix = fix
        self._last_fix_t = float(t)      # 盲走要判"位置多久没更新了"
        self._locate_dt = loc_dt
        # ══ **位置提交的最后一道出口: 与上一拍比连续性** ══════════════════════
        # 为什么必须在这里、而不是在 update() 里面: update() 返回的 fix 是**帧心**
        # 在地图上的位置, 而最终位置还要再叠一次"图标相对帧心的偏移"
        # (见 _player_map)。前面所有门 (分数门/传送门限/全局确认) 都只检查了 fix,
        # **叠加之后的最终位置从来没人检查过** —— 图标这一拍没抓到 (icon_hold)
        # 或者抓错时, 位置就被那个偏移推出去了, 而界面上完全看不出来。
        #
        # 现场画面 (用户截图): 橙色路线走到一半没问题, 快到终点时**角色标记突然
        # 出现在路线右下方很远处**, 然后从那里长出一堆乱路线。那一下就是这个缺口。
        #
        # 判据: 与本拍**预测位置** (上一拍位置 + 速度×dt) 比。超出门限就**不采信
        # 这一拍** —— 位置停在上一拍、当作丢失处理 (车会按盲走策略继续, 而不是
        # 从错位置重新规划)。门限是物理量, 不随地图大小变。
        try:
            _new = self._player_map(fix, ic, frame_bgr)
        except Exception:
            _new = None
        if _new is not None and self._prev_pos_map is not None and loc_dt > 1e-3:
            try:
                _vmax = float(_f(self.st, "locate_max_speed_px_s", 900.0))
            except Exception:
                _vmax = 900.0
            _allow = _vmax * float(loc_dt) * 2.0 + 24.0
            _jx = float(_new[0]) - float(self._prev_pos_map[0])
            _jy = float(_new[1]) - float(self._prev_pos_map[1])
            _jump = math.hypot(_jx, _jy)
            if _jump > _allow:
                self.pos_jump_rejected = int(getattr(self, "pos_jump_rejected", 0)) + 1
                if self.pos_jump_rejected in (1, 5, 25):
                    self.log("⚠ 这一拍的位置**没采信**: 从 (%.0f, %.0f) 跳到 "
                             "(%.0f, %.0f) = %.0f 图素, 超过一拍的合理上限 %.0f —— "
                             "看着像认到了地图上另一处很像的地方。位置停在上一拍, "
                             "**不按它重新规划**。"
                             % (float(self._prev_pos_map[0]),
                                float(self._prev_pos_map[1]),
                                float(_new[0]), float(_new[1]), _jump, _allow))
                return
        if _new is not None:
            self.pos_map = _new
            self._prev_pos_map = (float(_new[0]), float(_new[1]))
        # 2D: 比例在线辨识的观测口。每次定位成功都喂一拍 —— 它自己判"角色停没停
        # 下来、走的方向对不对", 不满足就什么都不做 (见 ViewMap.observe)。
        if self._mode2d() and self.view is not None:
            try:
                self.view.observe(t, self.pos_map, self.odo.speed)
                # 比例的学习进度**必须写进日志**: 它决定"点得准不准", 而现场只看
                # 画面是分不出"它还在学"与"它学歪了"的。
                _n = str(getattr(self.view, "last_note", "") or "")
                if _n and _n != self._view_note:
                    self._view_note = _n
                    self.log(_n)
            except Exception:
                pass

    def _icon_hit(self):
        """当前这一拍的角色图标读数 (没找到就是 None)。"""
        xy = self.icon.xy if self.icon is not None else None
        if xy is None:
            return None
        return {"xy": xy, "heading": self.heading,
                "score": (self.icon.score if self.icon is not None else 0.0)}

    def _player_map(self, fix: Dict[str, Any], ic, frame_bgr):
        """帧中心在地图上的位置 -> **角色**在地图上的位置。

        两步之差就是「图标相对帧心的像素偏移」。这一步错了从界面上完全看不出来:
        地图还是那张地图、路线还是那条路线, 只是角色永远走在路线旁边。所以位置
        只能靠找图标本身 —— 拿帧心顶替是这类引擎最经典的隐性偏差。
        """
        xy = ic.get("xy") if isinstance(ic, dict) else None
        shape = frame_bgr.shape[:2] if frame_bgr is not None else None
        # 上一拍实测的图标偏移 (地图像素)。这一拍没抓到图标时用它顶住 —— 只有
        # **从来没抓到过**才允许退回框心 (那才是真的没有信息)。
        _last = self.pos_off if str(self.pos_src) in ("icon", "icon_hold") else None
        # 比例一律取**这一帧匹配量出来的**(fix["scale"]), 见 player_map_from_fix。
        x, y, src, off = player_map_from_fix(
            self.mf, fix, xy, shape, last_off=_last,
            scale=(fix or {}).get("scale"))
        self.pos_src = src
        self.pos_off = off
        # ── 把"位置从哪来"变成可数的东西 ────────────────────────────────────
        # 现场那个病 (角色标记出现在路线外很远处, 分数却很高) 的根因就在**这一项**:
        # 匹配给的是帧心位置 (准的), 而角色位置 = 帧心 + "图标相对框心的偏移"。
        # 偏移抓错/过期时, 位置就被推到地图上另一个地方, 而**分数完全正常** ——
        # 光看分数永远查不出来。所以这里把三件事记下来, 遥测里露出去:
        #   * 连续多少拍没抓到图标 (icon_hold 顶太久的偏移一定过期)
        #   * 这一拍偏移与上一拍差了多少 (突然变几十像素 = 那个偏移不可信)
        try:
            if str(src) == "icon":
                self._icon_miss = 0
            else:
                self._icon_miss = int(getattr(self, "_icon_miss", 0)) + 1
            _po = tuple(float(v) for v in off)
            _pv = getattr(self, "_pos_off_prev", None)
            self._pos_off_delta = (math.hypot(_po[0] - _pv[0], _po[1] - _pv[1])
                                   if _pv is not None else 0.0)
            self._pos_off_prev = _po
        except Exception:
            pass
        return (x, y)

    def _identify_turn(self, t: float, span: float):
        """把"这一段时间里航向实际转了多少"回灌给控制器做在线辨识。"""
        if self.follower is None:
            return
        pressed_t, signed_t, mouse_dx, mouse_dh = self.follower.take_press_stats()
        if self.heading is None:
            return
        if self._prev_heading is None:
            self._prev_heading = self.heading
            return
        dh = ang_diff(self.heading, self._prev_heading)
        self._prev_heading = self.heading
        self.follower.identify(dh, max(0.02, float(span)), pressed_t,
                               signed_t, mouse_dx, mouse_dh)

    def _pointer_client(self, aim_map):
        """地图落点 -> 游戏**客户区**坐标 (屏幕原点由注入层加)。

        两道安全化都在 ViewMap.aim_client 里做, 而且都是"沿射线拉回":
        **绝不改方向** —— 落点被轴对齐裁到旁边, 角色就会朝一个我们没规划过的
        方向走, 而地图上那条路线看起来完全正常。
        """
        if aim_map is None or self.view is None:
            return None
        # ══ **拿不到客户区尺寸时, 一个落点都不发** ═══════════════════════════
        # 锚点 = 客户区中心 + 盘偏移 (view_anchor_x/y 是**相对中心的偏移**)。尺寸
        # 未知 (view_w/h <= 0) 时 anchor_center() 会退成"直接把盘偏移当绝对坐标",
        # 于是锚点≈(0,0) = 客户区左上角 —— 每一击都指向屏幕左上角那个世界点,
        # 角色朝着一个固定方向越走越远, 而地图上的路线看着完全正常。
        # 宁可这一拍不动 (位置/朝向照旧更新, 下一位姿再试), 也不发一个错落点。
        try:
            if float(getattr(self.view, "view_w", 0.0) or 0.0) <= 0.0 \
                    or float(getattr(self.view, "view_h", 0.0) or 0.0) <= 0.0:
                if not getattr(self, "_noview_logged", False):
                    self._noview_logged = True
                    self.log("⚠ 拿不到游戏客户区尺寸 -> **这一拍不发落点**: "
                             "锚点会退成客户区左上角, 角色会朝一个固定方向一直走。"
                             "请检查捕捉器/窗口绑定是否还在 (客户区尺寸由它给出)。")
                return None
        except Exception:
            pass
        try:
            self.view.set_player(self.pos_map)
            # 「指针贴在哪条轨道上」= track_radius_px (盘的外环 / 内圈+设定 / 自动),
            # 算法只有那一份 —— 诊断脚本读的是同一个函数, 不会出现"界面说一套、
            # 引擎做另一套"。
            _ride, _rsrc = track_radius_px(self.st)
            if _ride <= 0.0:
                # 连盘都没有 (老卡片 / 还没摆盘): 老规矩 —— 安全区 × 比例。
                span = self.view.safe_span_px()
                max_len = span * clamp(_f(self.st, "view_aim_span", 1.0),
                                       0.05, 1.0)
            else:
                max_len = _ride
            # **这里曾经有一个"内环死区" (nav_inner_px), 已经删掉。**
            #
            # 当时的想法是"落点离角色太近就不指方向", 防目标跟前的抖动。但它
            # 把**路线自己的事**当成了用户的事: 落点离角色多远, 是由"前视点在
            # 地图上离角色多远"决定的 —— 那通常只有几十像素。于是一个 158 像素
            # 的内环会**吞掉每一拍的落点**, 每拍都返回角色自己 = 零方向 =
            # 指针一动不动。现场就是"开始回放后鼠标不会移动", 而盘在屏幕上看
            # 起来完全正常。
            #
            # 而且它本来就多余: "该不该停"由 PathFollower 的收尾 (_brake) 与
            # 到达判定管, 不归用户画的那个圈管。现在内环只剩一个作用 ——
            # **用它的圆心标出角色在屏幕上的位置** (那就是 view_anchor)。
            pt = self.view.aim_client(aim_map, max_len_px=max_len)
            if _ride > 0.0:
                # ══ **有轨道就按"摇杆"来: 指针贴在这条轨道上走** ═════════════════
                # 方向朝着下一步要去的地方 —— 这正是用户画那个圈时说的: "在外圈
                # 顺时针/逆时针转着调方向, 在外圈点击画面"。
                # 下面说的"外环半径"就是这个 _ride (见 track_radius_px): 没填距离
                # 时它就是盘的外环(0.95 倍), 填了就是"角色圈 + 那个数", 仍然被外环
                # 压着 —— 两者是同一条轨道, 不再分岔 (分岔就会出现"填了数却不生效"
                # 这种查不出来的事)。
                #
                # 为什么必须这样, 而不是"把地图位置换算成屏幕位置":
                #   * **方向与比例无关**。换算要用 screen_per_map, 而它没标定时
                #     (或标错了) 一个 60 图素的前视点换算到客户区只剩几个像素,
                #     于是指针**一直落在角色身上** —— 现场就是"鼠标只会点击角色
                #     身上, 不会在外圈点击"。
                #   * 放多远由**用户亲手画的**外环决定, 不由一个猜出来的比例决定。
                #   * 指向远处的目标时, 外环上的点比"真实世界点"更稳: 它不会因为
                #     路线拐弯而在屏幕上乱跳。
                #
                # 方向取自 aim_client 的结果 —— 那里面已经做过"沿射线拉回", 方向
                # 是可信的; 这里只把**长度**换成外环半径。
                try:
                    ax, ay = self.view.anchor_center()
                except Exception:
                    return pt
                _dx = float(pt[0]) - float(ax)
                _dy = float(pt[1]) - float(ay)
                _d = math.hypot(_dx, _dy)
                if _d < 1e-6:
                    # 没有方向 (落点就在角色身上) = 零方向 = 停。这时指针就该在
                    # 角色身上 —— 这是唯一说得通的落点。
                    return (float(ax), float(ay))
                _ux, _uy = _dx / _d, _dy / _d
                # **放多远: 就是这条轨道半径** (没填距离时 = 外环的 95%, 免得正压
                # 在圈线上 —— 有些游戏把圈线本身当成"圈外")。
                #
                # 这里曾经是"落点越近, 指针往回收得越多" (0.25~0.85 x 外环), 两个
                # 理由现在都不成立:
                #   * 比例一坏, 收的就是**每一拍** —— 现场正是"鼠标只在中心黄圈里
                #     动、永远不上外圈" (用户报的就是这个);
                #   * "落点近了就点近一点 = 角色慢下来" 是拿**路线自己的事**去改
                #     用户画的圈。该不该停由收尾 (_brake) 与到达判定管, 收车还有
                #     主动踩停 (_stop_click_2d)。
                #
                # 内圈 (nav_inner_px) 在这里有两个身份:
                #   * 没填距离时 —— 它只是那条不许越过的底线, 而它天然满足
                #     (内圈最多只有外环的 0.90, 指针走在 0.95 x 外环上), 引擎侧
                #     不必再单独夹一次;
                #   * 填了距离时 —— 它就是**量距离的起点**: 指针 = 内圈 + 那个数
                #     (见 track_radius_px, 外环仍然是天花板)。
                _len = _ride
                # ══ **路线感知: 一击不许切掉超过 click_leg_turn_deg 的弯** ═══════
                # 点击移动里角色是**直线**走向落点的, 而落点长度是"用户画的盘半径
                # ÷ 比例" —— 实测能到几百地图像素。路线一弯, 这一击就把弯切掉了:
                # 绿线系统性贴在内侧, 弯越多偏得越远 (现场就是"绿线和橙线走着走着
                # 就不重合了, 导航标在转、鼠标却没跟着转")。
                #
                # 判据与 view_calib_probe_deg 那条**同源**: 沿路线往前走, 切线转过
                # 这个角度的地方就是这一击最远能到的地方。直路上切线一路上都不转,
                # 于是它等于"不限制" —— 正常情况一个字节都不改。
                try:
                    _turn = math.radians(clamp(_f(self.st, "click_leg_turn_deg",
                                                  25.0), 0.0, 90.0))
                    _pts_l = getattr(self.follower, "pts", None)
                    # ⚠ **这一刀只在用户显式开了 click_leg_max_px 时才收**。
                    # 理由: "指针永远贴在外环上"是用户画那个盘时看得见的约定
                    # (tools/pf_2d_check 里也有硬断言), 不能因为路线弯就偷偷把
                    # 指针收回圈里 —— 那等于改了用户画的盘。默认 0 = 一个字节不变。
                    _cap_on = _f(self.st, "click_leg_max_px", 0.0) > 0.0
                    if _turn > 0.0 and _cap_on and _pts_l and len(_pts_l) >= 2:
                        _s0 = float(getattr(self.follower, "s", 0.0) or 0.0)
                        _total = polyline_length(_pts_l)
                        _t0 = tangent_at_arclen(_pts_l, _s0)
                        _reach = max(0.0, _total - _s0)
                        _s = _s0
                        while _s < min(_total, _s0 + 600.0):
                            _s += 4.0
                            _t1 = tangent_at_arclen(_pts_l, _s)
                            if _t1 is None or _t0 is None:
                                break
                            if abs(ang_diff(_t1, _t0)) > _turn:
                                _reach = max(0.0, _s - _s0)
                                break
                        _sc_l = float(getattr(self.view, "scale", 0.0) or 0.0)
                        if _sc_l > 1e-9 and _reach > 0.0:
                            _len = min(float(_len), float(_reach) * _sc_l)
                except Exception:
                    pass
                # ══ **可选: 给"一击"的地图长度封顶** (click_leg_max_px) ═══════════
                # 盘半径是**客户区像素**, 换算到地图上还要除以比例 —— 比例估偏时
                # 一击能横跨几百地图像素 (实测: 150 客户区像素 / 0.5 = 300 图素),
                # 而"该不该重新点"盯的前视点只有 10~100 图素。只要重新点击被拖慢
                # 一次 (最小间隔/让路/节拍), 角色就是拿着一条几百图素的直线去切弯
                # ——绿线于是系统性切在橙线内侧。
                # 这个上限**只缩短、不改方向** (方向由 aim_client 保证), 落在
                # "点近了只是点得勤"的安全侧; 0 = 不限制 (老卡片一个字节不变,
                # 盘上"指针贴外环"那条约定也不受影响)。
                # 现场对症: 盘半径 ÷ 比例可能给出几百图素的一击, 而路线是弯的
                # —— 角色直线走过去就把弯切掉了 (绿线贴内侧、越走越偏)。用户想
                # 收这一刀时填 click_leg_max_px (建议先试 80~120), 配合
                # click_leg_turn_deg (沿路线转过这个角度就不再走更远)。
                try:
                    _leg = _f(self.st, "click_leg_max_px", 0.0)
                    if _leg > 0.0:
                        _sc = float(getattr(self.view, "scale", 0.0) or 0.0)
                        if _sc > 1e-9:
                            _len = min(float(_len), float(_leg) * _sc)
                except Exception:
                    pass
                #
                # ══ **例外: 终点已经在圈里的时候, 那一击必须点在终点上** ═══════ —— 顺着方向
                # 点到圈上去就等于把角色送到终点**外面**, 它会一路冲过去, 直到收车
                # 的"踩一脚刹车"才停下。离线实测 (外环 114 客户区像素 / 比例 0.5):
                # 一律点外环 -> 冲过终点 18 地图像素; 终点在圈里就点终点 -> 3.8,
                # 与老的"按比例换算"行为一致 (那一条本来就走得到)。
                #
                # 判据只看"终点在屏幕上离角色多远": 比外环近 -> 点到终点上。
                # (方向仍然取自落点 —— 它才是"下一步该往哪走", 终点只是那一击的
                #  长度上限。)
                _d_goal = None
                try:
                    _gp = None
                    _pts = getattr(self.follower, "pts", None)
                    if _pts:
                        _gp = (float(_pts[-1][0]), float(_pts[-1][1]))
                    elif self.goal_map is not None:
                        _gp = (float(self.goal_map[0]), float(self.goal_map[1]))
                    if _gp is not None:
                        _mx, _my = self.view.map_to_client(_gp)
                        _d_goal = math.hypot(_mx - float(ax), _my - float(ay))
                except Exception:
                    _d_goal = None
                # **这一条只在"终点在屏幕上多远"可信的时候成立** —— 那个距离是
                # 用屏幕比例 (screen_per_map) 算出来的。比例没手填、又还没学到样本
                # 时它和猜没两样, 拿它当半径上限就会把指针从外环拉回圈里:
                # 现场 (Albion: 小地图比主画面缩略几十倍, 比例初值 1.5 而真值大两个
                # 数量级) 目标明明在十几个屏幕之外, 指针却只走到 60% 半径 —— 用户
                # 看到的就是"还是不上外圈、角色也动不起来"。
                # 比例不可信时老老实实贴外环: 长度本来就该由用户画的圈决定, 方向
                # 才是这个盘要表达的东西。
                _guess = True
                try:
                    _guess = bool(self.view.prior_is_conservative())
                except Exception:
                    _guess = True
                if (not _guess) and _d_goal is not None and _d_goal < _len:
                    _len = max(0.0, float(_d_goal))
                # **安全区优先**: 长度一旦换成常数, aim_client 的第二道保险
                # (沿射线拉回安全区) 就没人做了 —— 一个画得比安全区还大的盘会把
                # 指针推到画面外, 点到的就是别的窗口 (HUD/血条/小地图之外)。
                # 所以沿**同一条射线**再夹一次; 方向依然一个字节都不改, 只是点近
                # 一点 —— 与 aim_client 同一条纪律。
                try:
                    _lim = float(self.view.ray_limit_px(_ux, _uy))
                except Exception:
                    _lim = float("inf")
                if math.isfinite(_lim) and _len > _lim:
                    _len = max(0.0, _lim)
                return (float(ax) + _ux * _len, float(ay) + _uy * _len)
            return pt
        except Exception:
            return None

    def _escape_2d(self, recovery, t: float) -> Dict[str, Any]:
        """2D 的脱困: 把 Recovery.escape 那个"方向 + 距离"变成落点/按键。

        为什么不能直接拿 recovery.keys 去按: 2D 的执行机构是"指针落在哪"。按前进
        键在 2D 里等于"朝角色**当前面朝**的方向走" —— 而"卡住"十有八九就是面朝着
        墙。所以方向必须由引擎按当前朝向 (没有就用路线切线) 重新算出来。
        两条都没有时退回按键 (与 3D 逐字节一样), 而不是瞎点一个位置。
        """
        out: Dict[str, Any] = {"keys": {}, "pointer_map": None, "lmb": False,
                               "driving": False}
        esc = getattr(recovery, "escape", None)
        if esc is None or self.pos_map is None:
            out["keys"] = {k: bool(v) for k, v in (recovery.keys or {}).items()}
            return out
        mode, sign = esc
        tangent = None
        try:
            if self.route and len(self.route) >= 2:
                tangent = tangent_at_arclen(self.route, self.follower.s)
        except Exception:
            tangent = None
        # ══ **兜底方向: 2D 的脱困必须永远给得出一个方向** ═══════════════════
        # escape_aim 在"朝向与切线都没有"时返回 None, 而调用方会退回**按键** ——
        # 可 2D 游戏 (点击移动那一类) 根本不认 WASD: 现场就是"角色卡住了, 鼠标
        # 一动不动", 卡死在那里。
        #
        # 而这两个都没有是很常见的: 朝向来自**图标通道** (图标偶尔认不出来),
        # 切线要求路线至少两个点。所以这里再兜一层 —— 拿"角色 -> 前视点"这个
        # 方向。它只要在沿路线走就一定存在, 而且正是"本来想去的方向"。
        if tangent is None:
            try:
                _la = getattr(self.follower, "lookahead", None)
                if _la is not None and self.pos_map is not None:
                    _bx = float(_la[0]) - float(self.pos_map[0])
                    _by = float(_la[1]) - float(self.pos_map[1])
                    if math.hypot(_bx, _by) > 1e-6:
                        tangent = bearing_of(_bx, _by)
            except Exception:
                pass
        d = max(4.0, _f(self.st, "escape_2d_px", 40.0))
        # ══ **脱困方向: 切线优先, 朝向只在它新鲜时才用** ═════════════════════
        # escape_aim / seek_aim 都是"有朝向就优先用朝向"。在 2D 里这是**错的**:
        #   * 2D 的朝向来自图标通道, 而它是可选的、还可能停在几秒前的读数上
        #     (图标这一拍没抓到就不会更新) —— 拿一个陈旧的朝向去脱困, 角色会被
        #     甩向一个与路线无关的方向, 反复脱困 = 反复往路线外走;
        #   * 路线切线是**这一拍现算的**, 而且它正是"本来想去的方向"。
        # 所以只有"图标这一拍确实新鲜"时才把朝向交给脱困。
        _hd = None
        try:
            _fresh_s = max(0.05, _f(self.st, "escape_heading_fresh_s", 0.30))
            if self.heading is not None and self.icon is not None \
                    and float(self.icon.lost_seconds(t)) <= _fresh_s:
                _hd = self.heading
        except Exception:
            _hd = None
        if str(mode) == "seek":
            aim = p2d.seek_aim(self.pos_map, _hd, tangent, 0.6 * d)
        else:
            aim = p2d.escape_aim(self.pos_map, _hd, tangent,
                                 str(mode), int(sign), d)
        if aim is None:
            out["keys"] = {k: bool(v) for k, v in (recovery.keys or {}).items()}
            return out
        steer = str((self.st or {}).get("steer_2d", p2d.STEER_CLICK)
                    or p2d.STEER_CLICK)
        if steer == p2d.STEER_KEYS8:
            h = p2d.bearing_of(aim[0] - self.pos_map[0], aim[1] - self.pos_map[1])
            out["keys"] = self.follower.keys8.step(h)
            out["driving"] = True
            return out
        out["pointer_map"] = aim
        if steer == p2d.STEER_HOLD:
            out["lmb"] = True                 # 按住不放: 一直朝落点走
        elif steer == p2d.STEER_CLICK:
            # 脱困是"挪一小段", 不是"一直点": 按最小间隔重新点, 每次按住
            # click_hold_s —— 与正常引导用同一条纪律, 免得把游戏自己的寻路
            # 点得一顿一顿。
            gap = max(0.20, _f(self.st, "click_min_gap_s", 0.20))
            if (float(t) - self._esc_last_t) >= gap:
                self._esc_last_t = float(t)
                self._esc_until = float(t) + max(
                    0.02, _f(self.st, "click_hold_s", 0.06))
            out["lmb"] = float(t) < self._esc_until
        out["driving"] = True
        return out

    # ------------------------------------------------------------------
    def _stop_click_2d(self, t: float) -> None:
        """**收车时踩一脚刹车**: 把角色的目标点改到它自己脚下。

        点击移动里"我们松手"**不等于**"它停下" —— 角色会一直走到最后一次点击的
        落点为止。不做这一步, 现场就是: 日志写着"已到达", 角色却继续往前走出
        屏幕 —— 而且它偏偏是在"已经判定到达"之后才走掉的, 看起来像灵异事件。
        点一下角色自己站着的位置 (= 画面锚点), 游戏就把它的目标点改到脚下, 当场
        停住。这也是所有点击移动类自动化都在用的一招。
        """
        if not self._mode2d() or self.view is None:
            return
        if not _b(self.st, "click_stop_on_finish", True):
            return
        steer = str((self.st or {}).get("steer_2d", p2d.STEER_CLICK)
                    or p2d.STEER_CLICK)
        if steer not in (p2d.STEER_CLICK, p2d.STEER_HOLD):
            return
        try:
            self._stop_ptr = tuple(self.view.anchor_center())
        except Exception:
            self._stop_ptr = None
        self._stop_lmb_until = float(t) + max(
            0.02, _f(self.st, "click_hold_s", 0.06))

    def _stop_state(self, t: float):
        """这一拍要不要继续按着"刹车"那一下 (按满 click_hold_s 再松)。"""
        if self._stop_ptr is None:
            return None, False
        if float(t) < self._stop_lmb_until:
            return self._stop_ptr, True
        return None, False

    def _apply(self, keys: Dict[str, bool], mouse, t: float,
               pointer=None, lmb: bool = False):
        try:
            self.sink.apply(dict(keys or {}), tuple(mouse or (0, 0)),
                            pointer=pointer, lmb=bool(lmb))
        except TypeError:
            # 老 sink 只认两个参数 (第三方实现) —— 退回按键通道, 至少不炸。
            try:
                self.sink.apply(dict(keys or {}), tuple(mouse or (0, 0)))
            except Exception as exc:
                self.log("注入失败: %r" % (exc,))
        except Exception as exc:
            self.log("注入失败: %r" % (exc,))
        self.pressed = dict(keys or {})
        self.pointer = pointer
        self.lmb = bool(lmb)

    # ------------------------------------------------------------------
    def _maybe_replan_on_deviation(self, t: float, dt: float):
        if str(self.st.get("replan_mode", "once")) != "deviation":
            # 只规划一次是**默认**: 偏离就改路线会让"定位抖一下"直接变成
            # "路线换一条", 现场看到的就是"它一直在重新规划"。
            return
        if self.follower.foot is None or self.pos_map is None:
            return
        dev = math.hypot(self.pos_map[0] - self.follower.foot[0],
                         self.pos_map[1] - self.follower.foot[1])
        lim = _f(self.st, "deviate_replan_px", 34.0)
        if dev <= lim:
            self._dev_t = 0.0
            return
        self._dev_t += dt
        if self._dev_t < _f(self.st, "deviate_replan_s", 0.60):
            return
        if (t - self._last_replan_t) < _f(self.st, "replan_cooldown_s", 1.20):
            return
        self._dev_t = 0.0
        self._last_replan_t = t
        if self._plan(keep_progress=True):
            self.replans += 1
            self.log("偏离路线 %.0fpx, 已重规划 (%d)" % (dev, self.replans))

    def _replan_with_halo(self, halo, t: float):
        if str(self.st.get("replan_mode", "once")) == "once":
            # 只规划一次: 卡住时仍然做后退/转向/侧移, 但**不改路线**。
            self.log("脱困: 按只规划一次的策略, 不改路线, 只做脱困动作")
            return
        if self.planner is None or self.pos_map is None:
            return
        if halo:
            try:
                self.planner.add_halo(halo[0], halo[1],
                                      _f(self.st, "halo_radius_px", 42.0),
                                      _f(self.st, "halo_ttl_s", 25.0), t)
            except Exception:
                pass
        if (t - self._last_replan_t) < 0.4:
            return
        self._last_replan_t = t
        if self._plan(keep_progress=False):
            self.replans += 1
            self.log("脱困重规划 (%d), 已绕开卡死点" % self.replans)
        else:
            self.log("脱困重规划失败: 起终点之间已无可行路线")

    # ------------------------------------------------------------------
    def stop(self):
        self.state = STATE_STOPPED
        # **顺序不能反**: 2D 里"抬键"对角色没有任何作用 (它压根不是靠按住走的),
        # 必须先点一下脚下把它的目标点改掉, 再抬键。点这一下要**按满**
        # click_hold_s —— 很多游戏读不到同一拍里按下又抬起的点击, 所以这里是
        # 阻塞的几十毫秒。停机路径上一次性的代价, 换的是"回放结束后角色还在跑"。
        try:
            self._stop_click_2d(self.clock())
            if self._stop_ptr is not None:
                self.sink.apply({}, (0, 0), pointer=self._stop_ptr, lmb=True)
                time.sleep(max(0.02, min(0.2, _f(self.st, "click_hold_s", 0.06))))
                self.sink.apply({}, (0, 0), pointer=self._stop_ptr, lmb=False)
        except Exception:
            pass
        self._stop_ptr = None
        try:
            self.sink.release_all()
        except Exception:
            pass
        self.pressed = {}

    # ------------------------------------------------------------------
    def telemetry(self, t: Optional[float] = None, dt: float = 0.0) -> Dict[str, Any]:
        t = self.clock() if t is None else t
        prog = 0.0
        if self.follower.total > 1e-6:
            prog = clamp(self.follower.s / self.follower.total, 0.0, 1.0)
        # 「剩余 N px」是**弧长**余量, 「离目标直线 N px」才是"人离终点还有多远"。
        # 界面两条都写出来, 才能一眼分清是"判定过早"、"定位偏了"还是"目标点本身
        # 就标在那儿" —— 只给弧长余量时, 用户看到"剩余 5px"却觉得"还差好几米",
        # 会把这两个数当成同一个。(这里现算: 到达后定位还在更新, 用最新位置。)
        dg = None
        try:
            if self.pos_map is not None and self.goal_map is not None:
                dg = math.hypot(float(self.goal_map[0]) - float(self.pos_map[0]),
                                float(self.goal_map[1]) - float(self.pos_map[1]))
        except Exception:
            dg = None
        if dg is None:
            dg = self.follower.last_dg
        return {
            "state": self.state,
            "t": t,
            "elapsed": (t - self.t0) if self.t0 else 0.0,
            "dt": dt,
            "frame": self.frame_n,
            "pos": self.pos_map,
            # 位置来源: icon=图标实测 / icon_hold=沿用上拍偏移 / center=退回框心。
            # 配上"连续没抓到几拍"和"偏移变化", 现场一眼就能分清是匹配不准还是
            # 那一项偏移不可信 —— 这两件事的表现完全一样 (位置跑到别处), 改法却不同。
            "pos_src": str(self.pos_src),
            "icon_miss": int(getattr(self, "_icon_miss", 0)),
            "pos_off": tuple(self.pos_off) if self.pos_off else (0.0, 0.0),
            "pos_off_delta": float(getattr(self, "_pos_off_delta", 0.0)),
            "heading": self.heading,
            # 这一拍真正喂给转向环的朝向 + 它是哪来的:
            #   icon   = 图标通道实测 (最可信);
            #   motion = 图标给不出朝向, 用**移动方向**顶的 (按前进键时移动方向
            #            就是镜头朝向) —— 界面上要能看见这件事, 否则"3D 不转向"
            #            只能靠猜;
            #   ""     = 两条都没有 -> 这一拍是开环直走。
            "heading_used": getattr(self, "heading_used", None),
            "heading_src": str(getattr(self, "heading_src", "")),
            "speed": self.odo.speed,
            "rate": self.odo.heading_rate,
            "loc": {"mode": (self.loc.mode if self.loc else "idle"),
                    "score": (self.loc.score if self.loc else 0.0),
                    "lost": (self.loc.lost if self.loc else 0),
                    "scale": (self.mf.scale if self.mf else 0.0)},
            "icon": {"ok": bool(self.icon and self.icon.ok),
                     "score": (self.icon.score if self.icon else 0.0),
                     "found": bool(self.icon and self.icon.xy is not None),
                     # 排查用: 被门限否掉多少次 / 颜色否掉多少次 / 丢了多久
                     "rejects": (self.icon.rejects if self.icon else 0),
                     "color_rejects": (self.icon.color_rejects if self.icon else 0),
                     "lost_s": (self.icon.lost_seconds(t)
                                if self.icon is not None else -1.0),
                     # ---- YOLO 通道 (没填模型时全 0/空, 界面上不必显示) ----
                     "yolo_model": (getattr(self.icon, "yolo_model", "")
                                    if self.icon is not None else ""),
                     "yolo_uses": (getattr(self.icon, "yolo_uses", 0)
                                   if self.icon is not None else 0),
                     "yolo_score": (getattr(self.icon, "yolo_last_score", 0.0)
                                    if self.icon is not None else 0.0),
                     "yolo_heading": (getattr(self.icon, "yolo_heading_src", "")
                                      if self.icon is not None else ""),
                     "yolo_note": (getattr(self.icon, "yolo_note", "")
                                   if self.icon is not None else "")},
            "pos_src": self.pos_src,
            "pos_off": tuple(self.pos_off),
            # 这一拍是不是"沿记忆里的路线盲走" (界面上要如实显示, 见面板)
            "coasting": bool(self.coasting),
            # 盲走额度也走完了 -> **已经停住不动**在等定位回来。这是"角色为什么
            # 站着不动而回放还在跑"的唯一解释, 必须能透到界面上 (以前只写进引擎
            # 日志, 而那个日志回调是死的 —— 用户什么都看不到)。
            "lost_parked": bool(getattr(self, "lost_parked", False)),
            "lost_reason": str(self._lost_note or ""),
            "route": self.route,
            "route_id": self.route_id,
            "goal": self.goal_map,
            "s": self.follower.s,
            "total": self.follower.total,
            "remain": self.follower.remaining(),
            "progress": prog,
            "dg": dg,
            "reached": bool(self.follower.arrived),
            "arrive_note": self.follower.arrive_note,
            "lookahead": self.follower.lookahead,
            "foot": self.follower.foot,
            "err_deg": math.degrees(self.follower.heading_err),
            "cross": self.follower.cross_err,
            "keys": dict(self.pressed),
            "sprint": self.sprint.snapshot(),
            "stuck": self.stuck.snapshot(),
            "replans": self.replans,
            "start_shift": self.start_shift,
            "start_fixed": bool(self.start_fixed),
            "route_start": self.route_start,
            "turn_rate_deg_s": math.degrees(self.follower.turn_rate),
            "halos": len(self.planner.halos) if self.planner else 0,
            # ---- 2D 遥测 ----
            # 界面上不显示这些也能跑, 但"2D 到底在点哪儿、为什么点"没有这几个
            # 数就完全看不出来 —— 与 3D 那边把航向误差/前视点摆出来同一个理由。
            "move_mode": ("2d" if self._mode2d() else "3d"),
            "pointer": self.pointer,
            "lmb": bool(self.lmb),
            "steer2d": (self.follower.clicker.snapshot()
                        if self.follower is not None else None),
            "view": (self.view.snapshot() if self.view is not None else None),
            "message": self.fail_reason,
        }


# ══════════════════════════════════════════════════════════════════════════
# 与卡片参数对接的小工具
# ══════════════════════════════════════════════════════════════════════════

def merge_settings(base: Optional[Dict[str, Any]],
                   over: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """两份「寻路设定」合并: **over 优先, base 里其余的键原样保留**。

    **绝不许用"整份替换"**: ⑤ 页面板只管它自己有的那些键, 卡片里还有别的来源写
    进去的键 —— 最典型的就是 ① 页「2D 导航盘」写进去的 nav_outer_px /
    nav_inner_px / view_anchor_x/y (盘心 = 角色在屏幕上的位置, 半径 = 鼠标轨道)。

    整份替换会把它们悄悄抹掉, 而**界面上一点异常都看不出来**: 盘还在屏幕上好好
    摆着 (它的几何存在「寻路录制配置」里), 只是引擎读不到了 —— 于是退回"没有盘"
    的老路: 指针按一个没标定的比例换算, 贴在角色脚边/内圈里点击, 角色几乎不动。
    现场原话就是"鼠标总是在内圈点击一下, 怎么都不上外环"。
    """
    out = dict(base) if isinstance(base, dict) else {}
    if isinstance(over, dict):
        out.update(over)
    return out


def settings_from_params(params: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """卡片参数 -> 引擎设定。

    两份参数合并:
      「寻路按键配置」—— ④ 页那一栏键位 (前/后/左/右/加速/自动加速);
      「寻路设定」    —— ⑤ 页的全部可调项。
    单独拆开是为了让键位保持它原来的位置不动 (老卡片的参数一个字节都不用改),
    同时 ⑤ 页可以自由增删参数。
    """
    st = make_settings(None)
    params = dict(params or {}) if isinstance(params, dict) else {}
    keys = params.get("寻路按键配置")
    if isinstance(keys, dict):
        mapping = {"前": "key_fwd", "后": "key_back", "左": "key_left",
                   "右": "key_right", "加速": "key_sprint",
                   "自动加速": "auto_sprint"}
        for src, dst in mapping.items():
            if keys.get(src) not in (None, ""):
                st[dst] = keys.get(src)
    conf = params.get("寻路设定")
    if isinstance(conf, dict):
        for k, v in conf.items():
            if v is None:
                continue
            st[k] = v
    # 「④ 回放测试」页那个「自动加速」勾选框与 ⑤ 页的「启用自动加速」是**同一个
    # 开关**: 勾上就一定开 (用户勾它就是要加速, 不该被另一页的默认值悄悄压掉)。
    if bool(st.get("auto_sprint")):
        st["sprint_enable"] = True
    return st


def params_from_settings(st: Dict[str, Any]) -> Dict[str, Any]:
    """引擎设定 -> 只留**与默认值不同**的那些 (卡片参数保持精简)。"""
    out: Dict[str, Any] = {}
    for k, v in (st or {}).items():
        if k not in DEFAULTS:
            continue
        if isinstance(v, float) and isinstance(DEFAULTS[k], (int, float)):
            if abs(float(v) - float(DEFAULTS[k])) < 1e-9:
                continue
        if v == DEFAULTS[k]:
            continue
        out[k] = v
    return out


def icon_png_candidates(pfz_path: str) -> List[str]:
    """角色图标模板可能待的地方 (按可信度排序)。

    录制页把模板同时放在两个地方: .pfz 旁边的 <名字>.icon.png (给人看、可替换),
    以及卡片参数里的 base64 (跟着卡片走)。两个都认。
    """
    out = []
    p = str(pfz_path or "").strip()
    if p:
        out.append(p + ".icon.png")
        base, _ext = os.path.splitext(p)
        out.append(base + ".icon.png")
    return out


def load_icon_png(pfz_path: str,
                  params: Optional[Dict[str, Any]] = None) -> Optional[bytes]:
    """取角色图标模板的 PNG 字节 (没有就 None)。"""
    for cand in icon_png_candidates(pfz_path):
        try:
            if os.path.isfile(cand):
                with open(cand, "rb") as fh:
                    data = fh.read()
                if data:
                    return data
        except Exception:
            continue
    try:
        b64 = str((params or {}).get("寻路图标模板") or "").strip()
        if b64:
            import base64
            return base64.b64decode(b64)
    except Exception:
        pass
    return None


# 四个朝向的标称角度 (罗盘角: 0=正北, 顺时针) —— 与"第 N 张模板 = 朝向 N 度"
# 那条约定同一套。文件名后缀也在这里定: 正北沿用老的 <名字>.icon.png (老卡片、
# 老脚本一个字节都不用改), 东/南/西各加一个后缀。
ICON_QUAD_ANGLES = (0.0, 90.0, 180.0, 270.0)
ICON_QUAD_SUFFIX = {0.0: "", 90.0: "_e", 180.0: "_s", 270.0: "_w"}
ICON_QUAD_PARAM = "寻路图标四向"


def icon_quad_candidates(pfz_path: str):
    """四个朝向的抠图可能待的地方 -> [(角度, 路径), ...] (按可信度排序)。

    为什么要有这一路 (用户的原话): "这款 2D 游戏里角色前后左右不同朝向的图标会
    被**拉伸变形**, 而我只抠了正北一张, 拿它旋转出来的 360° 模板对不上实际的
    图标"。四个朝向各抠一张之后, 引擎就能按**实测形状**生成 360° 模板, 而不是
    拿一张硬转 (见 core.IconNCC 的 anchors)。

    正北仍然是老文件名 (<名字>.icon.png): 老卡片/老脚本不用改任何东西, 也是
    "只抠了正北"那一档的默认来源。
    """
    out = []
    p = str(pfz_path or "").strip()
    if not p:
        return out
    for deg in ICON_QUAD_ANGLES:
        suf = ICON_QUAD_SUFFIX.get(deg, "")
        for base in (p, os.path.splitext(p)[0]):
            out.append((float(deg), base + ".icon" + suf + ".png"))
    return out


def load_icon_quads(pfz_path: str,
                    params: Optional[Dict[str, Any]] = None):
    """四个朝向的抠图 -> [(角度, PNG 字节), ...] (缺哪个就少哪个)。

    只在**真的有两张以上**时才返回 (一张 = 与单模板完全等价, 走老路更省) ——
    少了这条判断, 只有一个正北模板的卡片会被塞进"锚点"那条路, 白白多一次画布
    搬移, 日志里还会说"四朝向真实形状 1 张"。
    """
    got = {}
    for deg, path in icon_quad_candidates(pfz_path):
        if deg in got:
            continue
        try:
            if os.path.isfile(path):
                with open(path, "rb") as fh:
                    data = fh.read()
                if data:
                    got[deg] = data
        except Exception:
            continue
    try:
        blob = (params or {}).get(ICON_QUAD_PARAM)
        if isinstance(blob, dict):
            import base64
            for k, v in blob.items():
                try:
                    deg = float(k) % 360.0
                except Exception:
                    continue
                if deg in got or not v:
                    continue
                got[deg] = base64.b64decode(str(v))
    except Exception:
        pass
    if len(got) < 2:
        return []
    return sorted(got.items(), key=lambda kv: kv[0])


def _icon_quads_of(rec, st: Dict[str, Any]):
    """从 RecData 上挂的"四朝向抠图"里取锚点 (与 _icon_png_of 同一条纪律:
    引擎不碰文件系统, 由调用方读好挂在 rec 上)。"""
    for attr in ("play_icon_quads", "icon_quads"):
        try:
            v = getattr(rec, attr, None)
            if v:
                return list(v)
        except Exception:
            continue
    return []


def _icon_png_of(rec, st: Dict[str, Any]) -> Optional[bytes]:
    """从 RecData 上挂的图标信息里取模板。

    引擎不碰文件系统 —— 图标由调用方读好挂在 rec 上 (rec.icon_png 或
    rec.play_icon_png), 这样离线自检只要塞一个字节串就能覆盖整条图标链路。
    """
    for attr in ("play_icon_png", "icon_png"):
        try:
            v = getattr(rec, attr, None)
            if v:
                return bytes(v)
        except Exception:
            continue
    return None
