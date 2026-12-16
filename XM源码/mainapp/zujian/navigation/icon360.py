"""Navigation icon360. See pathfinder_core.py for compatibility imports."""
from __future__ import annotations
from .core import (
    Optional, _st_bool, _st_float, _st_int, cv2, json, math, np, os, to_gray_bgr, wrap_angle,
)
from .tracking import (
    decode_icon_template,
)
from .localization import (
    _subpixel_peak,
)


ICON360_DIRNAME = "icon360"
ICON360_COUNT = 360
ICON360_META = "meta.json"
ICON360_MASK = "mask.bmp"
# **颜色参照图** (24 位彩色, 未旋转的基础朝向, 与 mask.bmp 同源)。
# 为什么单独存一张而不是从 icon_000.bmp 拿: 那张是"第 0 张朝向图", 用户重新
# 生成库的中间态、或者以后换了序列化方式时它未必还在; 而颜色门要的是"这张图标
# 本来是什么颜色", 与朝向无关。没有它的时候颜色门只能拿灰度图当彩色比 ——
# 表现是"只有图标库、没有模板 PNG"那种配置下, 同形状不同色的假目标一律放行。
ICON360_COLOR = "color.bmp"
ICON360_VERSION = 2


def icon360_dir_for(base_dir) -> str:
    """图标库该放在哪 (跟着卡片目录走)。目录为空时返回空串。"""
    try:
        b = str(base_dir or "").strip()
        return os.path.join(b, ICON360_DIRNAME) if b else ""
    except Exception:
        return ""


def icon360_path(out_dir, deg: int) -> str:
    return os.path.join(str(out_dir), "icon_%03d.bmp" % (int(deg) % ICON360_COUNT))


def _icon360_decode(icon_png):
    """模板 PNG -> (BGR, alpha)。alpha 缺失时退回「自动抠主体」。"""
    if not icon_png or cv2 is None or np is None:
        return None
    try:
        buf = np.frombuffer(bytes(icon_png), dtype=np.uint8)
        img = cv2.imdecode(buf, cv2.IMREAD_UNCHANGED)
        if img is None:
            return None
        alpha = None
        if img.ndim == 3 and img.shape[2] == 4:
            alpha = img[:, :, 3].copy()
            bgr = img[:, :, :3].copy()
        elif img.ndim == 3:
            bgr = img[:, :, :3].copy()
        else:
            bgr = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
        if bgr.shape[0] < 6 or bgr.shape[1] < 6:
            return None
        if alpha is None:
            dec = decode_icon_template(icon_png)
            m = dec[1] if dec is not None else None
            if m is None:
                return None
            alpha = m.astype(np.uint8)
        if alpha.shape[:2] != bgr.shape[:2]:
            alpha = cv2.resize(alpha, (bgr.shape[1], bgr.shape[0]),
                               interpolation=cv2.INTER_NEAREST)
        if int((alpha >= 128).sum()) < 8:
            return None
        return bgr, alpha
    except Exception:
        return None


def _icon360_rotated(bgr, alpha, deg, uv=None):
    """按 **IconHeading._rotated 的同一套约定** 旋转一张图标。

    uv: 可选的**投影基向量** (u, v) —— 斜角/等距地图上, 屏幕空间的变换不是纯旋转
        而是"旋转 + 压扁 + 切变" (圆变成椭圆)。给了它就用 M = B·Bᵀ·R(θ)
        **不给 = 逐字节等于老行为**, 所以老库、没测到变形的情况一个字节都不变。

    约定必须一模一样, 否则「第 N 张 = 朝向 N°」这条链整个歪掉:
      * 旋转中心 = 图心, cv2.getRotationMatrix2D(..., deg, 1.0) (deg 逆时针为正);
      * 颜色用 BORDER_REPLICATE (与匹配时喂进去的那张同源);
      * alpha 用 BORDER_CONSTANT 0 (转出去的地方就是「没有图标」);
      * 掩膜外的像素清零 —— BMP 是 24 位的, 没有 alpha 通道, 留着边缘复制出来的
        那一圈只会让人打开文件时看不懂 (匹配时那一圈本来也被掩膜排除)。
    """
    h, w = bgr.shape[:2]
    m = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), float(deg), 1.0)
    if uv is not None and uv[0] is not None and uv[1] is not None:
        try:
            _u = np.asarray(uv[0], float)
            _v = np.asarray(uv[1], float)
            _B = np.column_stack([_u, _v])
            _M2 = _B @ _B.T @ m[:, :2]
            _det = abs(float(np.linalg.det(_M2)))
            if _det > 1e-9:
                _M2 = _M2 / math.sqrt(_det)
            _c = np.array([w / 2.0, h / 2.0])
            m = np.zeros((2, 3), np.float32)
            m[:, :2] = _M2
            m[:, 2] = _c - _M2 @ _c
        except Exception:
            m = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), float(deg), 1.0)
    rgb = cv2.warpAffine(bgr, m, (w, h), flags=cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_REPLICATE)
    al = cv2.warpAffine(alpha, m, (w, h), flags=cv2.INTER_NEAREST,
                        borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    # **写出去的是彩色 24 位** (bgr 本身就是彩色的)。匹配侧读的时候仍然按灰度
    # (IMREAD_GRAYSCALE), 所以匹配结果一个字节都没变 —— 但"只有图标库、没有模板
    # PNG"那条路终于有真实颜色可用了 (见 icon360_angle0): 以前它读 IMREAD_COLOR
    # 拿到的是灰度, 于是颜色门在那种配置下等于失效。
    out = np.where((al > 0)[:, :, None], rgb, np.uint8(0)).astype(np.uint8)
    return out, al


def _icon360_sha1(data) -> str:
    try:
        import hashlib
        return hashlib.sha1(bytes(data or b"")).hexdigest()
    except Exception:
        return ""


def icon360_status(out_dir, icon_png=None) -> dict:
    """图标库现在是什么状态 —— 界面那一行就照这个说。

    返回 {ok, count, dir, stale, size}:
        ok     库齐 (meta 在 + 360 张在)
        stale  库是**另一张模板**生成的 (与现在这份 icon_png 指纹对不上)
    """
    d = str(out_dir or "")
    info = {"ok": False, "count": 0, "dir": d, "stale": False,
            "size": (0, 0), "built_sha1": ""}
    try:
        if not d or not os.path.isdir(d):
            return info
        meta_path = os.path.join(d, ICON360_META)
        if not os.path.isfile(meta_path):
            return info
        with open(meta_path, "r", encoding="utf-8") as fh:
            meta = json.load(fh)
        info["count"] = int(meta.get("count") or 0)
        info["size"] = (int(meta.get("w") or 0), int(meta.get("h") or 0))
        info["built_sha1"] = str(meta.get("source_sha1") or "")
        info["ok"] = bool(info["count"] == ICON360_COUNT
                          and os.path.isfile(os.path.join(d, ICON360_MASK)))
        if info["ok"]:
            for deg in range(ICON360_COUNT):
                if not os.path.isfile(icon360_path(d, deg)):
                    info["ok"] = False
                    break
        if info["ok"] and icon_png and info["built_sha1"]:
            info["stale"] = (_icon360_sha1(icon_png) != info["built_sha1"])
    except Exception:
        pass
    return info


def _icon360_imwrite_bmp(path, img) -> bool:
    try:
        ok, buf = cv2.imencode(".bmp", img)
        if not ok:
            return False
        buf.tofile(str(path))
        return os.path.isfile(path)
    except Exception:
        return False


def icon360_build(icon_png, out_dir, progress=None, uv=None) -> Optional[dict]:
    """用抠好的模板 PNG 生成 360 张朝向图 (BMP), 落在 out_dir 里。

    产出四样, 缺一不可 —— 齐了才算一份可用的图标库:
        icon_000.bmp … icon_359.bmp   24 位**彩色** BMP, 第 N 张 = 逆时针转 N°。
                                      匹配时按灰度读 (模板本来就是灰度高通),
                                      彩色只是为了别的地方也拿得到真实颜色。
        mask.bmp                      基础 alpha (灰度)。第 N 张配哪块掩膜 =
                                      拿它再转 N° —— 与生成时同一套矩阵, 完全
                                      确定, 所以不必存 360 份掩膜。
        color.bmp                     基础朝向的**彩色**参照图, 与 mask.bmp 逐像素
                                      对齐。颜色门在没有模板 PNG 时靠它 —— 少了
                                      它, 那道门只能拿灰度图当彩色比, 等于失效。
        meta.json                     尺寸 / 版本 / 每张对应多少度。**最后写**:
                                      它不在就说明这次没生成完, 读的一侧直接当
                                      「库里不全」, 不会拿半份去匹配。

    返回 meta dict; 任何一步失败返回 None。
    """
    if cv2 is None or np is None:
        return None
    dec = _icon360_decode(icon_png)
    if dec is None:
        return None
    bgr, alpha = dec
    h, w = bgr.shape[:2]
    try:
        os.makedirs(str(out_dir), exist_ok=True)
    except Exception:
        return None
    meta_path = os.path.join(str(out_dir), ICON360_META)
    try:
        if os.path.isfile(meta_path):
            os.remove(meta_path)      # 先摘掉凭证: 中途断电也不会被当成完整的
    except Exception:
        pass
    if not _icon360_imwrite_bmp(os.path.join(str(out_dir), ICON360_MASK), alpha):
        return None
    # 颜色参照 (与 mask.bmp 逐像素对齐): 颜色门用它, 与朝向无关。
    _icon360_imwrite_bmp(os.path.join(str(out_dir), ICON360_COLOR), bgr)
    for deg in range(ICON360_COUNT):
        img, _al = _icon360_rotated(bgr, alpha, deg)
        if not _icon360_imwrite_bmp(icon360_path(out_dir, deg), img):
            return None
        if progress is not None and (deg % 12 == 0 or deg == ICON360_COUNT - 1):
            try:
                progress(deg + 1, ICON360_COUNT)
            except Exception:
                pass
    meta = {
        "version": ICON360_VERSION,
        "count": ICON360_COUNT,
        "w": int(w),
        "h": int(h),
        "angle_step": 1.0,
        "angle_dir": "ccw",
        "rotate_call": "cv2.getRotationMatrix2D((w/2,h/2), deg, 1.0)",
        "color_sheet": ICON360_COLOR,
        "source": "icon_png",
        # 生成时那张模板的指纹: 用户后来重新抠了图标, 界面就能说清"这个库是旧
        # 模板生成的, 要重新生成" —— 否则库会一直悄悄按旧图标比, 而界面上
        # 图标明明换过了。
        "source_sha1": _icon360_sha1(icon_png),
        "note": "第 N 张 = 模板逆时针转 N 度; 掩膜 = mask.bmp 同角度旋转; "
                "掩膜外像素为 0 (BMP 无 alpha 通道); 颜色参照 = color.bmp",
    }
    try:
        with open(meta_path, "w", encoding="utf-8") as fh:
            json.dump(meta, fh, ensure_ascii=False, indent=1)
    except Exception:
        return None
    return meta


def icon360_load(out_dir, verbose_log=None, hp_sigma: float = 0.0) -> Optional[dict]:
    """把 360 张读回来并预处理成匹配用的模板。

    返回 dict: {size, meta, templs, masks, dir}
        templs  360 张的 **float32 灰度** (hp_sigma > 0 时先做一次高通)
        masks   360 张各自的掩膜 (float32, 0/1), 供带掩膜的打分用

    **hp_sigma 默认 0 (不做高通)** —— 这是实测改过来的: 图标本身是一小块**低频**
    的软边亮斑, 减掉低频等于把它自己减掉。真实抓帧上的实测 (122×109 帧, 20×20 模板):

        特征            掩膜内最高分   真峰−亚军
        原始灰度          0.751        0.270
        σ=0.6 高通        0.401        0.168
        σ=1.2 高通        0.467        0.199

    也就是说现在这套预处理让图标的分数**掉了一半**, 而它正是 min_score (0.35)
    用来判"像不像"的那把尺子 —— 于是"有些点位就是认不到, 但拿图片识别一认就中
    (70%+)"。地图匹配那一半用高通是对的 (它要压掉底层 3D 画面的低频), 图标这一半
    不是同一件事, 不该沿用。
    """
    return _icon360_load_impl(out_dir, verbose_log=verbose_log, hp_sigma=hp_sigma)


def _icon360_load_impl(out_dir, verbose_log=None, hp_sigma: float = 0.0) -> Optional[dict]:
    """icon360_load 的实现体 (文档在包装函数上, 免得两份说明走偏)。

    **一张都不能少**: 少一张就返回 None。要求的语义就是「360 张都对比」, 拿 359 张
    悄悄跑起来, 只会让人以为「这个角度天生认不出来」。
    """
    d = str(out_dir or "")
    if not d or cv2 is None or np is None or not os.path.isdir(d):
        return None
    meta_path = os.path.join(d, ICON360_META)
    mask_path = os.path.join(d, ICON360_MASK)
    try:
        if not os.path.isfile(meta_path) or not os.path.isfile(mask_path):
            return None
        with open(meta_path, "r", encoding="utf-8") as fh:
            meta = json.load(fh)
        if int(meta.get("count") or 0) != ICON360_COUNT:
            return None
        base_mask = cv2.imdecode(np.fromfile(mask_path, dtype=np.uint8),
                                 cv2.IMREAD_GRAYSCALE)
        if base_mask is None:
            return None
        h, w = base_mask.shape[:2]
        templs = []
        masks = []
        # 模板梯度 (朝向通道用) 与这里的高通无关 —— 它在 _tgrad_of 里按需自己算,
        # 用的是**同一份** templs, 所以两边永远同源。
        for deg in range(ICON360_COUNT):
            p = icon360_path(d, deg)
            if not os.path.isfile(p):
                if verbose_log:
                    verbose_log("图标库不全: 缺 %s" % os.path.basename(p))
                return None
            # **按灰度读** (库里的 BMP 是彩色 24 位, 那条彩色只给 color.bmp 用)
            img = cv2.imdecode(np.fromfile(p, dtype=np.uint8),
                               cv2.IMREAD_GRAYSCALE)
            if img is None:
                return None
            if img.shape[:2] != (h, w):
                img = cv2.resize(img, (w, h), interpolation=cv2.INTER_LINEAR)
            g = img.astype(np.float32)
            _hs = float(hp_sigma or 0.0)
            templs.append(g if _hs <= 0.0
                          else g - cv2.GaussianBlur(g, (0, 0), _hs))
            _m = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), float(deg), 1.0)
            mk = cv2.warpAffine(base_mask, _m, (w, h),
                                flags=cv2.INTER_NEAREST,
                                borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            mk = (mk >= 128).astype(np.float32)
            if float(mk.sum()) < 12.0:
                mk = np.ones((h, w), np.float32)
            masks.append(mk)
        return {"size": (int(w), int(h)), "meta": meta,
                "templs": templs, "masks": masks, "dir": d}
    except Exception as exc:
        if verbose_log:
            verbose_log("图标库读取失败: %r" % (exc,))
        return None


def icon360_angle0(out_dir):
    """库里的**基础朝向 (BGR, alpha)** —— 给「没有模板 PNG、只有库」的调用方取颜色用。

    优先读 `color.bmp` (v2 起由 icon360_build 落的彩色参照图, 与 mask.bmp 同源);
    老库 (v1) 没有它, 就退回第 0 张朝向图 —— 但**那张也是彩色的** (v2 起的 BMP 就是
    24 位彩色; v1 的库是灰度, 那种情况下取到的颜色只能是灰的, 见下面注释)。
    返回值可能是 None (库不全), 调用方按"没有颜色依据"处理。
    """
    d = str(out_dir or "")
    if not d or cv2 is None or np is None:
        return None
    try:
        pm = os.path.join(d, ICON360_MASK)
        if not os.path.isfile(pm):
            return None
        bgr = None
        pc = os.path.join(d, ICON360_COLOR)
        if os.path.isfile(pc):
            bgr = cv2.imdecode(np.fromfile(pc, dtype=np.uint8), cv2.IMREAD_COLOR)
        if bgr is None:
            # 老库 (v1): 第 0 张朝向图。v1 里它也是灰度的 —— 那时颜色门本来就没
            # 依据, 这里只是"能拿到什么算什么", 不假装它有颜色。
            p0 = icon360_path(d, 0)
            if os.path.isfile(p0):
                bgr = cv2.imdecode(np.fromfile(p0, dtype=np.uint8),
                                   cv2.IMREAD_COLOR)
        al = cv2.imdecode(np.fromfile(pm, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
        if bgr is None or al is None:
            return None
        if al.shape[:2] != bgr.shape[:2]:
            al = cv2.resize(al, (bgr.shape[1], bgr.shape[0]),
                            interpolation=cv2.INTER_NEAREST)
        return bgr, al
    except Exception:
        return None


def _icon360_heading(deg: float) -> float:
    """把「第 N 张最贴合」换成朝向读数 (弧度)。

    **要取负**: IconHeading._rotated 用的是 getRotationMatrix2D(..., deg, ...) 的
    deg, 而它 locate() 报出来的朝向是 -deg —— 真机标定过的那条链 (录制写进
    .pfz 的 icon0、回放的转向控制、旋转小地图的反解) 全都按这个符号在用。
    这里少一个负号, 表现就是「角色原地打转」：控制器拿到反号的航向, 越纠越偏。

    实测对照 (合成帧, 图标按 +deg 转): 老通道 45->315 / 90->270 / 200->160,
    新通道必须给出同一个数。
    """
    return wrap_angle(-math.radians(float(deg)))


class Icon360:
    """360 张朝向图标组成的匹配器 —— 接口与 IconHeading 一致, 角度不抽稀。

    与 IconHeading 的两处**刻意不同**:

      1. **角度永远是全部 360 张**。IconHeading 按 coarse 度一档粗扫再局部精修,
         急转时会跨档、插值会糊细节; 这里逐张比, 没有档、没有插值。
         search_deg / prior 收下但**不用来缩减角度** —— 「少比几张」的优化正是
         这一套要消灭的东西。
      2. **位置与角度是两个轴**。prior_xy/radius_px 只缩小**空间**搜索窗口
         (图标上一拍在哪, 这一拍不可能跑到半屏外), 角度照样 360 张全比。
         这是唯一允许的省法: 它不改变「比了哪些朝向」。
    """

    is_icon360 = True

    def __init__(self, bank, min_score: float = 0.30, upscale: int = 1,
                 full_mask: bool = False, mask_topk: int = 32,
                 track_radius: int = 16, angle_support: int = 2,
                 settings=None):
        self.ok = False
        self.count = 0
        self.min_score = float(min_score)
        # **跨角度一致性**要求: 冠军位置至少要能被几张角度同时认出来 (见 locate)。
        # 0 = 关掉这一档。
        self.angle_support = max(0, int(angle_support))
        self.last_support = 0
        # 设定快照: 亚像素开关 (icon_subpixel) 等开关读它。
        # 以前这里没有 st, 于是 locate() 里那句 (self.st or {}) 抛 AttributeError
        # 被吞掉 —— 开关写了也永远关不掉。
        try:
            self.st = dict(settings or {})
        except Exception:
            self.st = {}
        self.scale = max(1, min(6, int(upscale)))
        # 预处理高通 σ (0 = 原图)。实测真实抓帧: 原始灰度下掩膜内最高分 0.751,
        # σ=1.2 高通后只剩 0.467 —— 图标是一小块低频软边亮斑, 减低频等于减它自己。
        self.hp_sigma = max(0.0, _st_float(self.st, "icon360_hp_sigma", 0.0))
        self.full_mask = bool(full_mask)
        self.mask_topk = max(0, int(mask_topk))
        # 给了上一拍位置时, 空间窗口默认收在它 ±track_radius 像素内。
        # 这不是"少比几张朝向"—— 角度照样 360 张全比; 收的只是**在哪找**。
        # 不设的话, 每拍都是"整帧 × 360", 一百多毫秒, 录制/回放直接被拖垮。
        self.track_radius = max(2, int(track_radius))
        # 掩膜内轮廓相关系数的候选数 (见 _masked_at): 自己算只要几十微秒,
        # 所以从 12 提到 32 —— 被 NPC 图标压住的真图标排名会掉, 得给它进决赛的机会。
        #
        # ── 遮挡鲁棒重打分 (见 _robust_at) ────────────────────────────────
        # 「无掩膜整块相关」在图标被 NPC 标 / 地名文字压住时会给**压上来的那块
        # 结构**很高的分, 真图标的名次掉到十几名开外; 而决赛名额与地板又是按它
        # 定的 —— 于是"掩膜内重打分"这套为遮挡准备的东西, 恰好被绕过。
        # 这里把重打分换成两路: 像素轮廓 (老) + **梯度方向 + 截断残差** (新),
        # 并按鲁棒分重排候选池; locate_peaks 再把每张角度的前几名都收进池子,
        # 让真图标有路进决赛。
        #   robust     总开关。关掉 -> 逐字节回到老行为。
        #   robust_topk 决赛名额 (鲁棒重打分的候选数)。
        #   robust_alpha 报告分 = alpha*鲁棒 + (1-alpha)*掩膜轮廓。纯鲁棒分的量纲
        #               与老通道不同, 而下游的门限 (icon_min_score / 颜色门的
        #               0.85·最近读数) 都是按老量纲标定的 —— 掺一点老分, 让读数
        #               落在同一区间; 0.0 = 完全按老的报, 1.0 = 完全按鲁棒的报。
        #   robust_pool 候选池上限 (每个位置的鲁棒打分只要几十微秒, 上限是给
        #               全画面多峰那种情形兜底的)。
        self.robust = bool(_st_bool(self.st, "icon360_robust", True))
        self.robust_topk = max(1, int(_st_int(self.st, "icon360_robust_topk", 24)
                                      or 24))
        self.robust_alpha = _st_float(self.st, "icon360_robust_alpha", 0.70)
        self.robust_alpha = max(0.0, min(1.0, float(self.robust_alpha)))
        self.robust_pool = max(16, int(_st_int(self.st, "icon360_robust_pool", 640)
                                       or 640))
        self.robust_w_cos = _st_float(self.st, "icon360_robust_w_cos", 0.70)
        # ── 朝向先验 (只在"这一拍的角度证据本身不可信"时参与) ────────────────
        # 位置抓到了不等于朝向对: 遮挡改写的正是**形状**, 而形状是解朝向的唯一
        # 依据 (实测 60% 遮挡时位置 0.7px、朝向却能翻几十度)。所以给朝向加一条
        # 先验: 分数 = 本拍证据 + w · cos(角度 − 上一拍朝向)。
        # **只在两个条件之一成立时才算这条先验**:
        #   * 冠军角度的可见比 vis 低 (图标被压住);
        #   * 冠军与亚军的分数差小 (形状证据本身分不出胜负)。
        # 干净帧因此逐字节保持原行为 —— 这一条是为了修遮挡, 不该动正常帧的读数。
        self.robust_angle_prior_w = _st_float(self.st, "icon360_angle_prior_w", 0.30)
        self.robust_vis_lo = _st_float(self.st, "icon360_vis_lo", 0.45)
        self.robust_angle_margin = _st_float(self.st, "icon360_angle_margin", 0.05)
        # 决赛名单: **位置去重后**最多几个位置、每个位置最多几张角度。
        # 位置去重是关键 (同一个真实位置会在几十张角度上重复出现), 角度留几张是
        # 为了不把"真角度"丢掉 —— 冠军位置常常来自"刚好和背景对上"的那一张。
        self.robust_spots = _st_int(self.st, "icon360_robust_spots", 24)
        self.robust_angles = _st_int(self.st, "icon360_robust_angles", 2)
        self.robust_spots = max(4, int(self.robust_spots))
        self.robust_angles = max(1, int(self.robust_angles))
        self.robust_vis = _st_float(self.st, "icon360_robust_vis", 0.30)
        # 决赛门槛 = min_score × 它。鲁棒分与老分的量纲不同 (前者在梯度场上算),
        # 拿同一个绝对数当门会把本来合格的读数全否掉, 所以单独给一档。
        self.robust_min_frac = _st_float(self.st, "icon360_robust_min_frac", 0.75)
        # 冠军的**粗扫分**门槛 = min_score × 它。1.0 = 与老通道同样严格。
        # 调小 = 更愿意在遮挡下收下, 代价是背景纹理更容易被"编"成图标 —— 实测
        # 0.6 那一档就会在**没有图标**的画面里每帧都报"找到了"。
        # 0.75 是扫出来的最低"零误报"档 (0.60 会在**没有图标**的画面里每帧编一个
        # 出来, 0.75/0.90 都是 0 次); 再往上就是白丢召回。
        self.robust_ncc_frac = _st_float(self.st, "icon360_robust_ncc_frac", 0.75)
        # 几何支持票数下限 (去重时数出来的"有几张角度指着这儿")。0 = 退回老判据。
        self.robust_support_min = _st_int(self.st, "icon360_robust_support_min", 0)
        self.last_robust = []      # 最近一次决赛的 (鲁棒分, 位置, 角度) —— 排查用
        self.last_geom = 0         # 最近一次被"这块太平"否掉的候选数
        self.last_prior_used = False   # 最近一次朝向先验有没有参与 (排查用)
        self._tgrad = {}           # deg -> {"g","cx","cy"} 懒加载的模板梯度
        self._gate_templs = None   # 门限专用的高通模板 (懒加载, 见 _gate_at)
        self._gate_flat = None     # 门限专用的掩膜内均值向量
        self._flat = []
        self._mask_bool = None
        self.templ = None
        self.mask = None
        self.coarse = 1.0          # 只为与 IconHeading 的接口对齐: 本通道不抽稀
        self.last_ranked = 0       # 最近一次真的比了多少张 (排查用)
        self.last_masked = 0       # 其中带掩膜重打分的张数
        self._templs = None
        self._masks = None
        try:
            if not isinstance(bank, dict) or not bank.get("templs"):
                return
            w, h = bank["size"]
            s = float(self.scale)
            ts = bank["templs"]
            ms = bank["masks"]
            if len(ts) != ICON360_COUNT or len(ms) != ICON360_COUNT:
                return
            if s > 1.0:
                ts = [cv2.resize(t, None, fx=s, fy=s,
                                 interpolation=cv2.INTER_CUBIC) for t in ts]
                ms = [cv2.resize(m, None, fx=s, fy=s,
                                 interpolation=cv2.INTER_NEAREST) for m in ms]
            self._templs = [t.astype(np.float32) for t in ts]
            self._masks = [(m > 0.5).astype(np.float32) for m in ms]
            self.count = len(self._templs)
            self.templ = self._templs[0]
            self.mask = self._masks[0]
            # 每张角度的**掩膜内扣均值向量** (给 _masked_at 的轮廓相关系数用)。
            # 预先摊平, 打分时只剩一次点积 —— 这是"能复算几十张候选"的前提。
            try:
                self._flat = []
                for _i in range(self.count):
                    _mk = self._masks[_i] > 0.5
                    _v = self._templs[_i][_mk].astype(np.float32)
                    if _v.size < 8:
                        _v = self._templs[_i].astype(np.float32).ravel()
                    _v = _v - float(_v.mean())
                    self._flat.append(np.ascontiguousarray(_v))
                self._mask_bool = [m > 0.5 for m in self._masks]
            except Exception:
                self._flat = []
                self._mask_bool = None
            self.ok = True
        except Exception:
            self.ok = False

    # ------------------------------------------------------------------
    def _highpass(self, gray):
        """画面侧的预处理。**σ = 0 就是原图** —— 与库模板同一档 (见 icon360_load)。

        两边必须用同一套: 库是原始灰度而画面做了高通 (或反过来), 分数会被系统性
        压低 —— 真机上就表现为"图标明明在那儿, 分数却只有 0.3"。
        """
        g = gray.astype(np.float32)
        _s = float(self.hp_sigma) * float(self.scale)
        if _s <= 0.0:
            return g
        return g - cv2.GaussianBlur(g, (0, 0), _s)

    def _score_all(self, patch_hp):
        """**逐张比对全部 360 张** —— 本类的核心, 不做任何角度抽稀。

        返回 [(score, cx, cy, deg), …] (score 降序); cx/cy 是 patch 内坐标。
        """
        out = []
        th, tw = self.templ.shape[:2]
        ph, pw = patch_hp.shape[:2]
        if ph < th or pw < tw:
            return out
        for deg in range(self.count):
            try:
                res = cv2.matchTemplate(patch_hp, self._templs[deg],
                                        cv2.TM_CCOEFF_NORMED)
            except Exception:
                continue
            if res is None:
                continue
            res = np.nan_to_num(res, nan=-1.0, posinf=-1.0, neginf=-1.0)
            _mn, mx, _mnl, mxl = cv2.minMaxLoc(res)
            out.append((float(mx), float(mxl[0]) + tw / 2.0,
                        float(mxl[1]) + th / 2.0, int(deg)))
        self.last_ranked = len(out)
        out.sort(key=lambda r: -r[0])
        return out

    # ------------------------------------------------------------------
    # 遮挡鲁棒重打分
    # ------------------------------------------------------------------
    def _tgrad_of(self, deg):
        """第 deg 张的**梯度** (幅值 + 单位方向), 懒加载。

        为什么可以懒加载而不必跟库一起落盘: 旋转是线性的, 梯度跟着模板一起转,
        所以"这一张的梯度"永远可以从**那一张自己**现算 —— 不变式不必存 360 份。
        实测一张 23×23 的图算一次约 0.1ms, 而一帧只碰得到几十个角度
        (候选池里的角度), 缓存下来之后每帧是零成本。
        """
        g = self._tgrad.get(int(deg))
        if g is not None:
            return g
        try:
            t = self._templs[int(deg) % max(1, self.count)]
            gx = cv2.Sobel(t, cv2.CV_32F, 1, 0, ksize=3)
            gy = cv2.Sobel(t, cv2.CV_32F, 0, 1, ksize=3)
            mag = cv2.magnitude(gx, gy)
            safe = np.maximum(mag, 1e-6)
            g = {"mag": mag, "cx": gx / safe, "cy": gy / safe}
        except Exception:
            g = {"mag": None, "cx": None, "cy": None}
        self._tgrad[int(deg)] = g
        return g

    def _robust_at(self, patch_hp, cx, cy, deg):
        """**遮挡鲁棒**的一次打分: 梯度方向一致 + 截断的像素残差。

        为什么不能继续只用"掩膜内灰度轮廓相关" (老 _masked_at):
            压上来的 NPC 图标 / 地名文字会把模板那一块像素**整片改写**。老打分
            是"掩膜内灰度的零均值相关", 遮挡物只要在掩膜里塞进一片亮结构, 就能
            把分数抬起来 —— 于是"被压住的真图标"和"压上来的假结构"分数挨得很近,
            颜色门再来误杀一刀, 这一帧就没了。
        这里换两路证据, 都是**局部**的、对"整片被改写"不敏感的:
            * 梯度方向一致 (权重 w_cos): 逐个像素比"边缘朝向"。重合物带来的
              朝向差会被直接扣分, 而它不会像灰度相关那样把分母一起改写;
            * 截断的像素残差 (权重 1-w_cos): 差得离谱的像素**按上限计损**, 不再
              线性拖累 —— 被压住的那 30% 像素最多只能把分数压到某个地板, 而
              没有遮挡的 70% 仍然说得上话。
        另外**按梯度能量加权**: 平坦区没有边缘, 方向在那儿是噪声, 不该参与投票
        (这也顺手压掉了"两片平坦区互相很像"那类假峰)。

        返回 (分数, 可见比) 或 None。可见比 = 像素真正对得上的比例, 给颜色门
        判断"这一拍是不是被压住了"用。分数与老通道同为"去均值后的相关系数"的
        量纲 ([-1, 1]), 所以下游门限不必换尺子。
        """
        try:
            if np is None or cv2 is None or patch_hp is None:
                return None
            th, tw = self.templ.shape[:2]
            h, w = patch_hp.shape[:2]
            if h < th or w < tw:
                return None
            x0 = int(round(float(cx) - tw / 2.0))
            y0 = int(round(float(cy) - th / 2.0))
            x0 = max(0, min(w - tw, x0))
            y0 = max(0, min(h - th, y0))
            sub = patch_hp[y0:y0 + th, x0:x0 + tw]
            if sub.shape[:2] != (th, tw):
                return None
            tg = self._tgrad_of(deg)
            if tg.get("mag") is None:
                return None
            if self._mask_bool is None:
                self._mask_bool = [m > 0.5 for m in self._masks]
            _i = int(deg) % max(1, len(self._mask_bool))
            mk = self._mask_bool[_i]
            # **梯度只在 sub 这一小块上算**。早期版本为了"一张帧只算一次"改成整块
            # ROI 上一个像素级迭代的 Python 循环 —— 必须整块算。这里每个候选各算
            # 一次自己的 23×23: 打分是局部的, 25 个候选多花的是 25 次 Sobel
            # (每次几十微秒), 换掉的是一万多个像素的 Python 级运算。
            # 阈值一律放在 **@(mask, 4)** 上取, 不必为了几个数复制出 n 个元素
            # 的中间数组。
            sig = max(0.6, 1.2 * float(self.scale))
            p = sub.astype(np.float32)
            p = p - cv2.GaussianBlur(p, (0, 0), sig)
            gx = cv2.Sobel(p, cv2.CV_32F, 1, 0, ksize=3)
            gy = cv2.Sobel(p, cv2.CV_32F, 0, 1, ksize=3)
            pmag = cv2.magnitude(gx, gy)
            n = int(mk.sum())
            if n < 8 or int(tg["mag"][mk].size) != n:
                return None
            # 两边的边缘能量都得够 —— 否则这一块本来就没有"轮廓"可言 (见
            # IconHeading.MIN_PATCH_STD / MIN_GRAD_ENERGY 的同一条理由)。
            if float(pmag[mk].mean()) < 4.0 or float(tg["mag"][mk].mean()) < 4.0:
                self.last_geom += 1
                return None
            # ① 梯度方向一致 (按能量加权)
            _cos = gx[mk] * tg["cx"][mk] + gy[mk] * tg["cy"][mk]
            np.clip(_cos, -1.0, 1.0, out=_cos)
            _w = pmag[mk] * tg["mag"][mk]
            sw = float(_w.sum())
            if sw <= 1e-6:
                return None
            cos_w = float((_cos * _w).sum() / sw)
            # ② 截断的像素残差: 差得离谱的像素按上限计损。
            #    "离谱"的尺子取平均绝对差 (稳健, 且比 percentile 便宜得多) ——
            #    这里要的是"给残差定个量纲", 不是要精确分位数。
            d = sub[mk].astype(np.float32) - self._flat[_i]
            if d.size < 8:
                return None
            ad = np.abs(d)
            mx = float(ad.mean())
            if mx <= 1e-3:
                aff = 1.0
                vis = 1.0
            else:
                _r = d / (0.5 * mx)
                _l = np.minimum(_r * _r, 4.0)
                aff = max(-1.0, min(1.0, 1.0 - float(_l.mean()) / 4.0))
                vis = float((ad <= (float(self.robust_vis) * mx + 3.0)).mean())
            wc = max(0.0, min(1.0, float(self.robust_w_cos)))
            score = wc * cos_w + (1.0 - wc) * aff
            return (float(score), float(vis))
        except Exception:
            return None

    def _gate_at(self, patch_hp, cx, cy, deg):
        """**门限专用**的两把尺子 (整块相关 / 掩膜内相关), 都算在高通那一版上。

        为什么门限和匹配要分开: 匹配要的是"分数高、位置准" —— 原图那一版明显更好
        (真实抓帧实测: 原图掩膜内相关 0.751, 高通后 0.467)。而门限要的是"像不像、
        是不是被编出来的" —— 原图下**白亮的方块和箭头在整块相关上打平** (实测地名
        文字条 0.595 顶掉真图标 0.30), 高通把低频压掉之后才分得开。
        于是: **匹配走原图, 门限走高通**。两边各自用最适合自己的那一版。

        返回 (整块相关, 掩膜内相关), 任一项算不出来给 None。
        """
        try:
            if np is None or cv2 is None or patch_hp is None:
                return (None, None)
            th, tw = self.templ.shape[:2]
            h, w = patch_hp.shape[:2]
            if h < th or w < tw:
                return (None, None)
            if self._gate_templs is None:
                self._gate_templs = [t - cv2.GaussianBlur(t, (0, 0), 1.2)
                                     for t in self._templs]
                self._gate_flat = None
            _i = int(deg) % max(1, self.count)
            gf = patch_hp - cv2.GaussianBlur(patch_hp, (0, 0), 1.2)
            res = cv2.matchTemplate(gf, self._gate_templs[_i],
                                    cv2.TM_CCOEFF_NORMED)
            res = np.nan_to_num(res, nan=-1.0, posinf=-1.0, neginf=-1.0)
            gx = int(round(float(cx) - tw / 2.0))
            gy = int(round(float(cy) - th / 2.0))
            gx = max(0, min(res.shape[1] - 1, gx))
            gy = max(0, min(res.shape[0] - 1, gy))
            coarse = float(res[gy, gx])
            # 掩膜内相关: 与 _masked_at 同一套算法, 只是模板/画面都换成高通那一版。
            if self._gate_flat is None:
                self._gate_flat = []
                for _j in range(self.count):
                    _mk = self._mask_bool[_j]
                    _v = self._gate_templs[_j][_mk].astype(np.float32)
                    if _v.size < 8:
                        _v = self._gate_templs[_j].astype(np.float32).ravel()
                    self._gate_flat.append(np.ascontiguousarray(_v - float(_v.mean())))
            sub = gf[gy:gy + th, gx:gx + tw]
            if sub.shape[:2] != (th, tw):
                return (coarse, None)
            mk = self._mask_bool[_i]
            b = self._gate_flat[_i]
            a = sub[mk].astype(np.float32)
            if a.size < 8 or b.size != a.size:
                return (coarse, None)
            a = a - float(a.mean())
            den = float(np.sqrt(float(np.dot(a, a)) * float(np.dot(b, b))))
            if den <= 1e-6:
                return (coarse, None)
            return (coarse, float(np.dot(a, b) / den))
        except Exception:
            return (None, None)

    def _score_peaks(self, patch_hp, per_angle: int = 2):
        """每张角度取**前几名峰值** —— 候选池, 不再只留每张的冠军。

        为什么要改: 老做法是"每张角度只留冠军, 再按无掩膜分数取前 32 名进决赛"。
        图标被压住时, 冠军是**压上来的那块结构**, 真图标在它自己的那些角度上
        连前几名都排不进 32 —— 于是"掩膜内重打分"这套为遮挡准备的东西从来没
        轮到过真图标。这里把每张角度的前几名都收进池子, 决赛由鲁棒分说了算。
        """
        out = []
        th, tw = self.templ.shape[:2]
        ph, pw = patch_hp.shape[:2]
        if ph < th or pw < tw:
            return out
        # **每张角度留几个峰**: 只留冠军会漏掉被压住的那个 (它常常是第二名),
        # 但也不能每张都留一堆 —— 预算 (robust_pool) 是按整帧定的, 而帧里
        # 位置数的上限是 (ph-th+1)×(pw-tw+1)。跟踪那一拍的有效位置可能只有
        # 几百个, 于是 360 张统统留第二峰 = 几乎每个位置被重复收 360 遍,
        # 决赛名单被同一个峰塞满 (现场就是"跟踪变慢"而且没变准)。
        _cap = max(1, int((ph - th + 1) * (pw - tw + 1)))
        k = max(1, min(int(per_angle), 8, _cap))
        for deg in range(self.count):
            try:
                res = cv2.matchTemplate(patch_hp, self._templs[deg],
                                        cv2.TM_CCOEFF_NORMED)
            except Exception:
                continue
            if res is None:
                continue
            res = np.nan_to_num(res, nan=-1.0, posinf=-1.0, neginf=-1.0)
            for (_sc, _px, _py) in self._peaks_of(res, k):
                out.append((float(_sc), float(_px) + tw / 2.0,
                            float(_py) + th / 2.0, int(deg)))
        self.last_ranked = len(out)
        out.sort(key=lambda t: -t[0])
        return out

    @staticmethod
    def _peaks_of(res, k):
        """一张分数图上的前 k 个**互相隔开**的峰 -> [(分, x, y), …]。

        为什么不用 np.argpartition: 全画面 (168×168, 模板 23) 的分数图有一万四千
        个位置, argpartition 一次要 2~3ms —— 乘上 360 张就是**一秒**, 直接把定位
        拖垮 (实测: 冷启动 1.4 秒)。这里改成"取最大值 -> 把它周围挖掉 -> 再取",
        k 只有个位数, 每次 argmax 几十微秒, 快一个数量级。
        挖掉的半径取模板半宽: 同一个峰的邻居不是"另一个候选", 是同一个位置。
        """
        out = []
        try:
            m = np.array(res, dtype=np.float32, copy=True)
            h, w = m.shape[:2]
            rad = max(1, min(h, w) // 2)
            for _i in range(max(1, int(k))):
                _j = int(np.argmax(m))
                _py, _px = divmod(_j, w)
                _v = float(m[_py, _px])
                out.append((_v, int(_px), int(_py)))
                if _i + 1 >= max(1, int(k)):
                    break
                y0 = max(0, _py - rad)
                y1 = min(h, _py + rad + 1)
                x0 = max(0, _px - rad)
                x1 = min(w, _px + rad + 1)
                m[y0:y1, x0:x1] = -1.0
        except Exception:
            pass
        return out

    def _masked_at(self, patch_hp, cx, cy, deg):
        """在指定位置、指定角度上打一次**掩膜内的轮廓相关系数**。

        分数语义: 把模板与画面**在掩膜内各自扣掉均值**, 再算相关系数 —— 也就是
        "这个轮廓像不像", 与那一块的亮暗、底色冷暖都无关。

        为什么不用 OpenCV 的 masked matchTemplate (TM_CCORR_NORMED):
          * 它**不扣均值** —— 掩膜里只要压进来一片亮结构 (角色图标重叠在 NPC
            图标 / 地名文字上时正是这样) 就能拿到不低的分, 真轮廓反而被比下去;
          * 每次调用有几百微秒固定开销, 于是只敢复算十来张候选 —— 而被压住的
            那个**真**图标在"无掩膜整块相关"的排名里早就掉到十几名开外, 根本
            轮不到进复算名单, 分数再准也没用。
        自己按掩膜取像素算只要几十微秒, 于是 mask_topk 从 12 提到 32: 让被压住
        的真图标有机会进决赛, 而且决赛用的就是"轮廓分数"。
        """
        try:
            if np is None:
                return None
            th, tw = self.templ.shape[:2]
            h, w = patch_hp.shape[:2]
            if h < th or w < tw:
                return None
            x0 = int(round(float(cx) - tw / 2.0))
            y0 = int(round(float(cy) - th / 2.0))
            x0 = max(0, min(w - tw, x0))
            y0 = max(0, min(h - th, y0))
            sub = patch_hp[y0:y0 + th, x0:x0 + tw]
            if sub.shape[:2] != (th, tw):
                return None
            if self._mask_bool is None:
                self._mask_bool = [m > 0.5 for m in self._masks]
            _i = int(deg) % max(1, len(self._flat))
            mk = self._mask_bool[_i]
            b = self._flat[_i]
            a = sub[mk].astype(np.float32)
            if a.size < 8 or b.size != a.size:
                return None
            a = a - float(a.mean())
            den = float(np.sqrt(float(np.dot(a, a)) * float(np.dot(b, b))))
            if den <= 1e-6:
                return None            # 那一块是平的 -> 没有"轮廓"可言, 不算分
            return float(np.dot(a, b) / den)
        except Exception:
            return None

    def _roi(self, gray, prior_xy, radius_px):
        """空间搜索窗口。prior 有效就裁一小块, 否则整帧。"""
        th, tw = self.templ.shape[:2]
        fh, fw = gray.shape[:2]
        if prior_xy is None:
            return gray, 0, 0
        r = int(radius_px) if radius_px else int(self.track_radius)
        if r <= 0:
            return gray, 0, 0
        oh = min(fh, th + 2 * r)
        ow = min(fw, tw + 2 * r)
        try:
            cx, cy = float(prior_xy[0]), float(prior_xy[1])
        except Exception:
            return gray, 0, 0
        x0 = int(round(cx - ow / 2.0))
        y0 = int(round(cy - oh / 2.0))
        x0 = max(0, min(fw - ow, x0))
        y0 = max(0, min(fh - oh, y0))
        return gray[y0:y0 + oh, x0:x0 + ow], x0, y0

    def locate_top(self, frame_bgr, want: int = 12, prior_xy=None,
                   radius_px=None):
        """全 360 张比一遍, 返回前 want 个**位置互不相邻**的候选。

        给 IconChannel 的「多候选 + 颜色门」用: 那张图要的是若干个**互相隔开**的
        峰去逐个核验, 而不是同一个峰的 12 个邻居。
        """
        if not self.ok or frame_bgr is None or cv2 is None:
            return []
        try:
            g = to_gray_bgr(frame_bgr)
            if g is None:
                return []
            roi, x0, y0 = self._roi(g, prior_xy, radius_px)
            patch = self._highpass(roi)
            th, tw = self.templ.shape[:2]
            if self.robust:
                # 候选池每张角度只留冠军 (整帧搜索最多几千个位置, 全画面重打分
                # 太贵), 但**排序换成鲁棒分** —— 被压住的真图标在"谁排前面"这件
                # 事上要被算进去, 而不是靠"分数最高的那几个"分配名额。
                ranked = self._score_peaks(patch, per_angle=1)
                if not ranked:
                    return []
                scored = []
                for (sc, cx, cy, deg) in ranked[:int(self.robust_pool)]:
                    mv = self._robust_at(patch, cx, cy, deg)
                    self.last_masked += 1
                    if mv is None:
                        continue
                    rob, vis = mv
                    sel = (self.robust_alpha * rob
                           + (1.0 - self.robust_alpha) * float(sc))
                    scored.append((float(sel), float(cx), float(cy), int(deg),
                                   float(rob)))
                if not scored:
                    return []
                scored.sort(key=lambda t: -t[0])
                cands = [(t[1], t[2], t[3], t[0]) for t in scored]
            else:
                ranked = self._score_all(patch)
                if not ranked:
                    return []
                # **统一成 (cx, cy, deg, 分)**: _score_all 给的是 (分, cx, cy, deg)。
                # 少这一次重排, 下面那个 for 会按"分当 x、角度当分"去挑候选 ——
                # 老通道于是整帧都挑不出东西来 (实测: 老路召回 0%, 而 locate
                # 单独调它明明是对的)。
                cands = [(float(t[1]), float(t[2]), int(t[3]), float(t[0]))
                         for t in ranked]
            picks = []
            for (cx, cy, deg, sc) in cands:
                if len(picks) >= max(1, int(want)):
                    break
                fx, fy = cx + x0, cy + y0
                if any(math.hypot(fx - p[0], fy - p[1]) < tw * 0.5
                       for p in picks):
                    continue
                picks.append((fx, fy, deg, sc))
            return picks
        except Exception:
            return []

    def locate(self, frame_bgr, prior_xy=None, prior=None,
               search_deg=None, radius_px=None):
        """帧内找图标: 返回 (x, y, theta_rad, score) 或 None。

        prior / search_deg 收下但只当**空间**窗口的线索, 不缩减角度 —— 角度永远
        是 360 张全比 (见类文档)。
        """
        if not self.ok or frame_bgr is None or cv2 is None:
            return None
        try:
            g = to_gray_bgr(frame_bgr)
            if g is None:
                return None
            roi, x0, y0 = self._roi(g, prior_xy, radius_px)
            patch = self._highpass(roi)
            best = None
            self.last_masked = 0
            self.last_robust = []
            self.last_geom = 0
            if self.robust:
                # ── 遮挡鲁棒重打分 ────────────────────────────────────────────
                # 候选池不再"每张角度只留冠军、按无掩膜分数取前 mask_topk 名":
                # 那个前 32 名里坐着的常常是**压上来的那块结构**, 而被压住的真
                # 图标早就掉出 32 名开外, 永远轮不到"掩膜内重打分"。这里每张
                # 角度都留前几名, 决赛名额按**鲁棒分**(梯度方向 + 截断残差) 排。
                ranked = self._score_peaks(patch, per_angle=1)
                if not ranked:
                    return None
                _rmin = float(self.min_score) * float(self.robust_min_frac)
                # 池子是按"每张角度留几个峰"拼出来的, 同一个真实位置会在很多张角度
                # 上重复出现 (它本来就在那儿)。**先去重再打分**:
                #   * 半径取模板半宽 —— 比这更近的两个候选选出来的像素块几乎重合,
                #     在位置上等价, 留着只是让决赛名单被同一个峰塞满;
                #   * 每个位置保留**若干张不同的角度** (不是只留一张): 冠军位置
                #     常常来自"刚好和背景对上"的那张角度, 只留它就把真角度丢了 ——
                #     实测同一帧两次跑出来的读数会因此不一样;
                #   * 位置去重后按位置整批打分, sub 的梯度只算一次。
                # (tw 在这里就得取: 老的 else 分支是在下面才取的 —— 少了这一行,
                #  异常会被 locate 最外层那个 except 吞掉, 表现就是"图标一个都认
                #  不出来了", 而计数器全是 0, 界面上完全看不出原因。)
                tw = self.templ.shape[1]
                _near = float(tw) * 0.5
                # **跨角度一致性的容忍窗**: 与 locate 下面那一段的老约定一致
                # (±2px, 真图标的外观随角度连续变化, 峰值位置几乎是同一个点)。
                _sup_r = min(3.0, _near)
                _ags = max(1, int(self.robust_angles))
                _spots = []
                for _t in ranked:
                    _x, _y = float(_t[1]), float(_t[2])
                    if any(math.hypot(_x - _s[0], _y - _s[1]) < _near
                           for _s in _spots):
                        continue
                    _spots.append([_x, _y, [], 0])
                    if len(_spots) >= int(self.robust_spots):
                        break
                # 每个位置挂上"和它自己同一张角度"的前几张 —— 位置去重了, 角度
                # 不能只留一张: 冠军位置常常来自"刚好和背景对上"的那张角度。
                for _t in ranked:
                    _x, _y = float(_t[1]), float(_t[2])
                    for _s in _spots:
                        _d = math.hypot(_x - _s[0], _y - _s[1])
                        if _d >= _near:
                            continue
                        # **几何支持票**: 有多少张不同的角度在同一个位置上给峰。
                        # 这就是下面「跨角度一致性」要数的那个数 —— 去重的时候
                        # 顺手数掉, 否则"位置去重"会把这条判据赖以成立的多样性
                        # 一起丢掉 (实测: 真图标那个位置只剩 2 张角度, 判据要 2 张
                        # 才过, 而它自己占掉一张 -> 真图标被自己的判据否掉)。
                        if _d < _sup_r:
                            _s[3] += 1
                        if len(_s[2]) < _ags:
                            _s[2].append((float(_t[0]), int(_t[3])))
                        break
                # 每个 (位置, 角度) 算一次鲁棒分, **算过的存下来** —— 朝向先验那段
                # 还要用同一批读数, 不能重算 (重算一次就是几百微秒 × 几十个)。
                _pairs = []
                for _s in _spots:
                    _cx, _cy = float(_s[0]), float(_s[1])
                    for (_sc0, _deg0) in _s[2]:
                        mv = self._robust_at(patch, _cx, _cy, _deg0)
                        self.last_masked += 1
                        if mv is None:
                            continue
                        rob, vis = mv
                        self.last_robust.append((float(rob), float(vis),
                                                 _cx, _cy, int(_deg0)))
                        _pairs.append((float(rob), float(vis), float(_sc0),
                                       _cx, _cy, int(_deg0), int(_s[3])))
                if not _pairs:
                    return None
                # ── 朝向先验: 只在"角度证据本身不可信"时参与 ──────────────────
                # 位置≥99% 能锁住, 但遮挡改写的正是**形状** —— 形状是解朝向的唯一
                # 依据, 所以被压住的那几帧角度可以翻几十度。判据取两条, 任一条成立
                # 才启用: 冠军可见比低 (图标被挡住) / 冠军与亚军的分数差小 (证据
                # 本身分不出胜负)。干净帧两条都不成立 -> 逐字节保持原行为。
                _use_prior = False
                if prior is not None and float(self.robust_angle_prior_w) > 0.0:
                    try:
                        _v0 = max(float(t[1]) for t in _pairs)
                        _srt = sorted((float(t[0]) for t in _pairs), reverse=True)
                        _m = ((_srt[0] - _srt[1]) if len(_srt) > 1
                              else float("inf"))
                        # 分数差取**相对**判据 (与分数同量纲): 干净帧上冠军与亚军
                        # 差 0.08 看着小, 但那已经是"这一块确实像它"的水平; 而遮挡
                        # 帧上的 0.08 意味着两个角度几乎打平。绝对阈值分不开这两者。
                        _lim = (float(self.robust_angle_margin)
                                * max(abs(float(_srt[0])), 0.05))
                        _use_prior = (_v0 < float(self.robust_vis_lo)
                                      or _m < _lim)
                    except Exception:
                        _use_prior = False
                    self.last_prior_used = bool(_use_prior)
                _ranked = []
                for (_rob, _vis, _sc0, _cx, _cy, _deg0, _sup) in _pairs:
                    sel = (self.robust_alpha * _rob
                           + (1.0 - self.robust_alpha) * float(_sc0))
                    if _rob < _rmin and _sc0 < _rmin:
                        continue    # 两路都差 -> 连决赛都不进
                    _ranked.append((float(sel), float(_rob), float(_vis),
                                    float(_sc0), float(_cx), float(_cy),
                                    int(_deg0), int(_sup)))
                if not _ranked:
                    return None
                # 朝向先验只做**并列区内的仲裁**, 不当分数用:
                #   早期做法是把 w·cos(角度−先验) 直接加到分数上再排序。实测那会
                #   把"本拍本来略强、但离先验远"的那个角度顶掉, 换上一个分数更低
                #   的候选 —— 而它过不了后面 min_score 那道门, 于是**干净帧的召回
                #   从 100% 掉到 71%**。现在只在"与最高分相差不超过这一档"的并列区
                #   里比较, 且比较的是 cos 值 (量纲与分数无关), 冠军的分数一分不减。
                if _use_prior:
                    _ranked.sort(key=lambda t: -t[0])
                    _top = float(_ranked[0][0])
                    _band = (float(self.robust_angle_margin)
                             * max(abs(_top), 0.05))
                    _head = [t for t in _ranked if float(t[0]) >= _top - _band]
                    _tail = _ranked[len(_head):]

                    def _pkey(t):
                        try:
                            return -math.cos(abs(wrap_angle(
                                math.radians(float(t[6])) - float(prior))))
                        except Exception:
                            return 0.0

                    _head.sort(key=_pkey)
                    _ranked = _head + _tail
                else:
                    _ranked.sort(key=lambda t: -t[0])
                # 下面「跨角度一致性」要在**同一套度量**上数票: 老通道数的是
                # 无掩膜相关, 这里换成决赛分 (鲁棒分混一点老分)。两个量纲混着数
                # 会把真图标判成"旁边几档都不认" (它旁边几档的**鲁棒分**才高)。
                ranked = [(float(t[0]), float(t[4]), float(t[5]), int(t[6]))
                          for t in _ranked]
                # **元组是 8 个, 只解前 7 个**: 第 8 个是几何支持票数。写成 7 个目标
                # 收 8 个值会抛 ValueError, 而它会被 locate 最外层那个 except 吞掉
                # —— 表现就是"图标一个都认不出来", 计数器还都正常 (实测踩过)。
                _champ_sup = int(_ranked[0][7])
                sel, rob, vis, sc, cx, cy, deg = _ranked[0][:7]
                # **别"编一个出来"** (实测踩过): 画面里根本没有图标时, 背景纹理
                # 也能在个别角度上凑出漂亮的方向一致分 (实测: 7 帧全误报, 鲁棒分
                # 0.41 比真图标被压住时还高) —— 只按鲁棒分收下, "丢帧"这件事就再也
                # 不会发生, 而脱困/放弃那几段逻辑全靠"丢了多久"。所以冠军位置的
                # **粗扫分**仍然要过老通道那道门, 鲁棒分只负责"挑哪个位置"。
                # 换句话说: 鲁棒分解决"在哪儿", min_score 仍然守着"像不像"。
                # 门限用**高通那一版**算: 原始灰度下"白亮的方块"和"白亮的箭头"在
                # 整块相关上打平 (实测: 地名文字条 0.595 把真图标顶掉, 而真图标在
                # 同一帧只有 0.30), 高通压掉低频之后才是"形状像不像"。匹配与报分
                # 继续走原图 (那一版分数高得多, 见 icon360_load 的实测)。
                _ns = float(self.min_score)
                _gsc, _gmasked = self._gate_at(patch, cx, cy, deg)
                self.last_masked += 1
                _ncc_ok = (_gsc is not None
                           and _gsc >= _ns * float(self.robust_ncc_frac))
                if _gmasked is not None and float(_gmasked) >= _ns:
                    # 扣掉掩膜之后它仍然像自己 —— 这正是"图标被压住"该有的样子
                    # (压上来的那块像素在掩膜外/边缘, 掩膜内那 70% 还是它)。
                    _ncc_ok = True
                    sc = max(float(sc), float(_gmasked))
                if (float(sel) < _ns * float(self.robust_min_frac) or not _ncc_ok):
                    # 两条都不过 -> 这一拍认输比认错好 (认错要等 _hold_if_unproven
                    # 去兜, 那时位置已经在漂了)。
                    return None
                # 报出去的分数用**决赛分** (鲁棒 + 一点老分): 下游的门限
                # (icon_min_score / 颜色门里的 0.85·最近读数) 是按"去均值相关系数"
                # 这个量纲标定的, 直接报原始鲁棒分会让量纲整体平移。
                sc = float(sel)
            else:
                ranked = self._score_all(patch)
                if not ranked:
                    return None
                self.last_robust = []
                if self.full_mask:
                    # 最严格: 360 张全部带掩膜重算 (慢, 由调用方决定要不要开)
                    for (sc, cx, cy, deg) in ranked:
                        mv = self._masked_at(patch, cx, cy, deg)
                        self.last_masked += 1
                        if mv is None:
                            continue
                        cand = (float(mv), cx, cy, deg)
                        if best is None or cand[0] > best[0]:
                            best = cand
                elif self.mask_topk > 0:
                    floor = max(float(self.min_score), ranked[0][0] - 0.25)
                    for (sc, cx, cy, deg) in ranked[:self.mask_topk]:
                        if sc < floor:
                            break
                        mv = self._masked_at(patch, cx, cy, deg)
                        self.last_masked += 1
                        if mv is None:
                            continue
                        cand = (float(mv), cx, cy, deg)
                        if best is None or cand[0] > best[0]:
                            best = cand
                if best is None:
                    sc, cx, cy, deg = ranked[0]
                    best = (float(sc), cx, cy, deg)
                sc, cx, cy, deg = best
                # **自洽门** (两支通道共用): 细扫用的是"掩膜内灰度相关", 而它在
                # "白亮的方块"上也能有 0.4~0.55 (实测: 没有图标的画面里, 地名文字条
                # 掩膜内拿到 0.545) —— 于是那种帧会被当成"找到了", 而脱困/放弃那几段
                # 逻辑全靠"丢了多久", 永远不触发。整块相关在**高通那一版**上分得开
                # (同一条文字条只有 0.20): 压掉低频之后, "方块"和"箭头"才真的不同。
                _nsf = float(self.min_score)
                _gsc, _gmasked = self._gate_at(patch, cx, cy, deg)
                self.last_masked += 1
                _ok = (_gsc is not None
                       and _gsc >= _nsf * float(self.robust_ncc_frac))
                if not _ok and _gmasked is not None and float(_gmasked) >= _nsf:
                    _ok = True
                    sc = max(float(sc), float(_gmasked))
                if not _ok or float(sc) < _nsf:
                    return None
            # ── 跨角度一致性 (位置投票) ────────────────────────────────────
            # 真图标在相邻的十来张角度上都能在**同一个位置**拿到几乎一样的高分
            # (外观随角度连续变化); 而"和路标边缘对齐"的假峰只在个别角度成立 ——
            # 它赢在"某一档刚好更贴合", 输在"旁边几档都不认"。
            # 判据不需要任何标定: 数一数有几张角度在同一个位置附近给出接近的分。
            # 已经压着图标 (有先验) 时这条能挡住"顺着路标滑过去"的第一步 ——
            # 那一步正是后面一路走错的起点。
            self.last_support = 0
            if self.robust:
                # 鲁棒这一路: 票是**去重的时候顺手数好的** —— 有多少张不同的角度
                # 在冠军位置附近给峰 (见上面 _spots 的第四个元素)。不能再拿"决赛
                # 名单里的分数"去数票: 那张名单每个位置最多留两张角度, 于是"自己
                # 占掉一张"之后**永远只有一票**, 判据必然不过 —— 真图标会被自己
                # 的判据否掉 (实测就是这样: 位置分 0.81, 却报"没找到")。
                self.last_support = int(_champ_sup)
                # 票数下限: angle_support (老判据, 2 票) 只够挡"个别角度刚好对上",
                # 挡不住"背景纹理在几十张角度上都指着同一块" —— 实测**画面里没有
                # 图标**时, 背景能凑出 29 票的假峰, 而真图标是 47 票。所以这里
                # 另给一档下限 (0 = 只用老判据)。
                if self.last_support < max(int(self.angle_support),
                                           int(self.robust_support_min)):
                    return None
            elif self.angle_support > 0:
                try:
                    # **参照分必须取"无掩膜那一轮里冠军角度的分"**: 上面若走了带掩膜
                    # 复算, sc 是另一套度量 (TM_CCORR_NORMED), 与 ranked 里的分数
                    # 不是一个尺度 —— 拿它当门槛会把所有角度都判成"不够高", 于是
                    # 明明认到了也返回"没找到"。
                    _ref = float(sc)
                    for (sc2, cx2, cy2, deg2) in ranked:
                        if int(deg2) == int(deg):
                            _ref = float(sc2)
                            break
                    for (sc2, cx2, cy2, deg2) in ranked:
                        if int(deg2) == int(deg):
                            continue
                        if float(sc2) < _ref - 0.10:
                            break      # ranked 按分数降序 -> 后面只会更低
                        if math.hypot(float(cx2) - cx, float(cy2) - cy) <= 2.0:
                            self.last_support += 1
                    if self.last_support < self.angle_support:
                        return None
                except Exception:
                    pass
            # ── 亚像素: 在冠军那一张的分数峰上做抛物线拟合 ──────────────────
            # 图标在帧里只有一二十个像素, 整数峰值自带 ±0.5 像素的抖动。而
            # "1 个实时像素 = 1.43 个地图像素" (比例 0.70 时) —— 这点抖动换算过去
            # 就是 ±0.7 个地图像素, 实际场景里是**半米到一米**。用户正是拿这个
            # 坐标去「在此加目标点」的, 所以这里值得多花一次 matchTemplate。
            # 注意: 这里**不能**用 playback 那边的 _b() —— 它不在本模块里, 抛出的
            # NameError 会被下面那层 try 吞掉, 表现成"图标突然一个都认不出来了"。
            try:
                _sub_on = bool((self.st or {}).get("icon_subpixel", True))
            except Exception:
                _sub_on = True
            if _sub_on:
                try:
                    # **这两个必须在这里取**: 亚像素要用它们把"峰的位置"换算成
                    # 模板索引。少了这一行, 整段会被下面的 except 吞掉 ——
                    # 表现就是"亚像素精修一直没生效", 而界面上完全看不出来
                    # (图标位置永远只有整数精度: ±0.5 实时像素 ≈ 地图上 0.7 px)。
                    th, tw = self.templ.shape[:2]
                    _res = cv2.matchTemplate(patch, self._templs[deg],
                                             cv2.TM_CCOEFF_NORMED)
                    _res = np.nan_to_num(_res, nan=-1.0, posinf=-1.0,
                                         neginf=-1.0)
                    _ix = int(round(cx - tw / 2.0))
                    _iy = int(round(cy - th / 2.0))
                    # 峰贴在最外一圈时不做拟合 (抛物线要左右/上下各一格邻居)
                    if (0 < _ix < _res.shape[1] - 1
                            and 0 < _iy < _res.shape[0] - 1):
                        _fx, _fy = _subpixel_peak(_res, _ix, _iy)
                        cx, cy = float(_fx) + tw / 2.0, float(_fy) + th / 2.0
                except Exception:
                    pass
            return (float(cx) + x0, float(cy) + y0,
                    _icon360_heading(float(deg)), float(sc))
        except Exception:
            return None

    def angle(self, frame_bgr, prior=None, search_deg=None):
        """图标在画面正中时只解朝向 (与 IconHeading.angle 同语义)。

        **仍然是 360 张全比** —— 这里最容易被顺手优化成「只在上一拍附近找」,
        而急转时正是它最先出错的地方。
        """
        if not self.ok or frame_bgr is None or cv2 is None:
            return None
        try:
            g = to_gray_bgr(frame_bgr)
            if g is None:
                return None
            th, tw = self.templ.shape[:2]
            fh, fw = g.shape[:2]
            x0 = max(0, min(fw - tw, fw // 2 - tw // 2))
            y0 = max(0, min(fh - th, fh // 2 - th // 2))
            ranked = self._score_all(self._highpass(g[y0:y0 + th, x0:x0 + tw]))
            if not ranked:
                return None
            sc, _px, _py, deg = ranked[0]
            if float(sc) < float(self.min_score):
                return None
            return (_icon360_heading(float(deg)), float(sc))
        except Exception:
            return None
