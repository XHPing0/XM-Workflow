# -*- coding: utf-8 -*-
"""工具栏「ID/名称搜索」的匹配与排序 —— 纯逻辑, 不碰 Qt 控件。

现场要的行为
============
* 输入**卡片ID** (画布上卡片右上角那串, 如 ET88) -> 直接定位到它;
* 输入**卡片名** (如"键盘") -> 命中多张时先定位第一张, 再按回车跳下一张;
* "不带前缀": 起过名字的卡片标题是「键盘：我的名字」, 那么
    - 输入"键盘" (本地化名) 命中,
    - 输入"我的名字" (冒号后面那段, 也就是"不带前缀"的名字) 同样命中,
    - 名字前面带序号/符号的写法 (「1.键盘」「#键盘」「①键盘」)
      以及磁盘上的「键盘_ET88」写法, 输入哪一段都能命中。

顺序
====
命中多张时按**画布阅读顺序**排 (先上下、再左右) —— 用户眼里的"第一张"是
最上面那一行最左边那张, 而不是卡片创建顺序 (创建顺序跟他看到的画面对不上)。

为什么单独一个模块
==================
"哪些算命中 / 先跳哪一张 / 回车怎么循环"这三件事是纯数据问题, 放在这里就能
完全离线地自检 (见 tools/card_search_check.py), 不用起界面、不用开脚本。
"""

try:
    from mainapp.zujian.lang_table import spec_title as _spec_title
except Exception:      # 语言表拿不到也不能让搜索整块失效
    _spec_title = None


# 同一行的判定容差 (像素): 手摆的卡片 y 差几个像素很常见, 直接按 y 排会把
# 同一行拆成两行、跳转顺序看起来就是乱的。
_ROW_TOLERANCE = 40.0

# 「前缀」字符: 序号、符号、分隔符。名字前带这些东西时, 去掉之后也要能搜到。
_PREFIX_CHARS = " \t#*+-_.,:;!?/\\|~·、，。：；！？（）()[]【】{}①②③④⑤⑥⑦⑧⑨⑩⑪⑫"
_PREFIX_CHARS += "".join(chr(0xFF10 + i) for i in range(10))       # 全角数字 ０-９
_PREFIX_CHARS += "".join(chr(0x2460 + i) for i in range(20))       # ①..⑳


def _text(value) -> str:
    try:
        return str(value or "").strip()
    except Exception:
        return ""


def _norm(value) -> str:
    """比较用归一化: 去首尾空白 + 大小写不敏感。"""
    return _text(value).casefold()


def strip_prefix(value) -> str:
    """去掉名字前面的序号/符号 (「1.键盘」-> 「键盘」); 全是前缀时原样返回。"""
    t = _text(value)
    i = 0
    while i < len(t) and (t[i] in _PREFIX_CHARS or t[i].isdigit()):
        i += 1
    out = t[i:].strip()
    return out or t


def is_group(item) -> bool:
    """编组还是卡片: 编组带 group_id, 卡片带 node_id (两者 ID 长得一样, 都是 4 位)。"""
    try:
        return hasattr(item, "group_id") and not hasattr(item, "node_id")
    except Exception:
        return False


def group_id_of(group) -> str:
    try:
        return _text(getattr(group, "group_id", ""))
    except Exception:
        return ""


def group_name_of(group) -> str:
    """编组头上显示的名字 (默认叫「编组」, 可以重命名)。"""
    return _text(getattr(group, "name", ""))


def item_id_of(item) -> str:
    return group_id_of(item) if is_group(item) else card_id_of(item)


def group_search_names(group) -> tuple:
    """一个编组的可搜名字: 编号 / 名字 / 「名字_编号」/ 去掉前缀的写法。"""
    out = []

    def add(value):
        s = _text(value)
        if s and s not in out:
            out.append(s)

    gid = group_id_of(group)
    name = group_name_of(group)
    add(gid)
    add(name)
    add("#" + gid if gid else "")
    if gid and name:
        add("%s_%s" % (name, gid))
        add("%s %s" % (name, gid))
    for value in list(out):
        add(strip_prefix(value))
    return tuple(out)


def item_search_names(item) -> tuple:
    return group_search_names(item) if is_group(item) else card_search_names(item)


def card_id_of(node) -> str:
    try:
        return _text(getattr(node, "card_id", ""))
    except Exception:
        return ""


def card_title_of(node) -> str:
    """卡片上显示的那行字 (「键盘」或「键盘：我的名字」)。"""
    try:
        fn = getattr(node, "effective_title", None)
        if callable(fn):
            return _text(fn())
    except Exception:
        pass
    return ""


def card_display_name_of(node) -> str:
    """用户给这张卡片起的名字 (没起过就是空)。"""
    return _text(getattr(node, "_display_name", ""))


def card_spec_name_of(node) -> str:
    try:
        return _text(getattr(getattr(node, "spec", None), "name", ""))
    except Exception:
        return ""


def card_search_names(node) -> tuple:
    """一张卡片的全部"可搜名字" (ID / 标题 / 本地化名 / 自定义名 / 前缀变体)。"""
    out = []

    def add(value):
        s = _text(value)
        if s and s not in out:
            out.append(s)

    cid = card_id_of(node)
    title = card_title_of(node)
    disp = card_display_name_of(node)
    spec_name = card_spec_name_of(node)
    localized = ""
    if _spec_title is not None and spec_name:
        try:
            localized = _text(_spec_title(spec_name))
        except Exception:
            localized = ""
    if not title:
        title = localized or spec_name

    add(cid)
    add(title)
    add(disp)
    add(spec_name)
    add(localized)
    # 「A：B」这种标题: 冒号两边的部分各自也要能单独搜到。
    for sep in ("：", ":", "::"):
        if sep in title:
            head, tail = title.split(sep, 1)
            add(head)
            add(tail.strip())
            break
    # 磁盘上的文件夹名 / 导出名: 「标题_卡片ID」。
    if cid:
        for base in (disp, localized, spec_name, title):
            if base:
                add("%s_%s" % (base, cid))
    # 前缀变体: 「1.键盘」能当「键盘」搜, 反过来也一样 (两边都过一遍 strip_prefix)。
    for name in list(out):
        add(strip_prefix(name))
    return tuple(out)


def _node_xy(node):
    """卡片在场景里的左上角 (拿不到就给 0,0 —— 排序退化成稳定但无意义)。"""
    try:
        rect = node.sceneBoundingRect()
        return float(rect.x()), float(rect.y())
    except Exception:
        pass
    try:
        pos = node.pos()
        return float(pos.x()), float(pos.y())
    except Exception:
        return 0.0, 0.0


def sort_reading_order(nodes) -> list:
    """按画布阅读顺序排 (先上下、再左右); 同一行用容差带成一组再按 x 排。"""
    entries = []
    for node in list(nodes or []):
        x, y = _node_xy(node)
        entries.append((x, y, node))
    rows = []
    for x, y, node in sorted(entries, key=lambda t: (t[1], t[0])):
        if rows and abs(y - rows[-1][0]) <= _ROW_TOLERANCE:
            rows[-1][1].append((x, node))
        else:
            rows.append((y, [(x, node)]))
    out = []
    for _row_y, row in rows:
        out.extend(node for _x, node in sorted(row, key=lambda t: t[0]))
    return out


def _match(entries, predicate) -> list:
    return [item for item in entries if predicate(item)]


def find_items(items, query) -> list:
    """在**卡片 + 编组**里找 query; 返回已按阅读顺序排好的命中列表。

    卡片与编组一起参与分档匹配 (两者 ID 长得一样, 都是画布上那 4 位),
    所以「输入 ID」这一步会把同号的卡片和编组都命中 (正常情况不会重号)。

    分档匹配 (前面的档有结果就不看后面的, 免得"精确命中"被模糊结果挤到后面):
      ① ID 精确 (卡片ID / 编组ID, 大小写不敏感);
      ② 名字精确 (卡片标题 / 自定义名 / 本地化名 / 「名字_ID」/ 去掉前缀的写法;
                  编组名 / 「编组名_ID」);
      ③ 名字前缀;
      ④ 名字包含 (打一半也能定位 —— 比如刚敲了 "ET8")。
    """
    q = _norm(query)
    if not q:
        return []
    entries = []
    for item in list(items or []):
        if item is None:
            continue
        entries.append((item, [_norm(n) for n in item_search_names(item)]))

    hits = _match(entries, lambda it: _norm(item_id_of(it[0])) == q)
    if hits:
        return sort_reading_order([it[0] for it in hits])
    for predicate in (
        lambda names: any(n == q for n in names),
        lambda names: any(n.startswith(q) for n in names),
        lambda names: any(q in n for n in names),
    ):
        hits = _match(entries, lambda it, _p=predicate: _p(it[1]))
        if hits:
            return sort_reading_order([it[0] for it in hits])
    return []


def find_cards(nodes, query) -> list:
    """只搜卡片 (老接口: 只喂卡片进来时就是原来的行为)。"""
    return find_items(nodes, query)


class CardSearchWalker(object):
    """「回车跳到下一张」的状态机 (纯逻辑, 与界面无关)。

    规则:
      * 查询变了        -> 从第一张重新开始;
      * 同一份查询回车  -> 下一张, 到底回头;
      * 没有命中        -> 返回 -1 (调用方不动画面), 并丢掉进度。
    """

    def __init__(self):
        self.query = ""
        self.index = -1

    def reset(self):
        self.query = ""
        self.index = -1

    def next(self, query, hits) -> int:
        hits = list(hits or [])
        if not hits:
            self.reset()
            return -1
        text = _text(query)
        if text != self.query or self.index < 0:
            self.query = text
            self.index = 0
        else:
            self.index = (int(self.index) + 1) % len(hits)
        if self.index < 0 or self.index >= len(hits):
            self.index = 0
        return int(self.index)
