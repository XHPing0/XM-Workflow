"""识别卡片设置窗口的全局快捷键绑定 (颜色识别 / OCR 识别 / 图片识别)。

现场需求
========
三张识别卡片按钮都要能在「软件设置 - 识别卡片快捷键」里配全局快捷键:

    【颜色识别】取色(单点) / 截取范围(多点) / 获取(多次) / 开始-停止 / 框选范围
    【OCR 识别】框选识别
    【图片识别】范围 / 截图 / 开始-停止

而且**同一个键可以被不同卡片重复使用** —— 用户把「取色」和图片卡片的「范围」
都设成 F12 时:

    打开颜色卡片的设置窗口, F12 = 取色;
    打开图片卡片的设置窗口, F12 = 框选范围。

所以绑定是**跟着对话框的开/关走的**: 窗口显示 (Show) 时按当前设置订阅一遍,
隐藏 / 关闭时全部退订。任何时候都只有"当前打开的那张卡片"的快捷键是活的。

工程要点
========
* 所有卡片共用**一支** GlobalInputMonitor: 低层键盘钩子是系统级回调, 每敲一个
  键都要过一遍, 不为每张卡片各装一个 (没人用卡片快捷键时把它停掉);
* 低层钩子的回调跑在**输入线程**上, 里面绝对不能碰控件 —— 回调只 emit 一个
  Qt 信号, 靠 Qt 的队列连接 (接收者住在 GUI 线程) 把动作送回 GUI 线程执行;
* 按下 (down) 触发一次, 松开 (up) 丢掉;
* 快捷键文本用的是软件设置里那一套 (hotkey_config.parse_hotkey), 与全局热键
  同一套键名与规范化 —— 用户在两个地方看到的键名是一样的;
* 读不到设置 / 没配快捷键 / 订阅失败都静默跳过: 卡片本身照常能用;
* 订阅时声明 **swallow=True** (「快捷键独占」): 这些键就是设计成"在游戏里按"的
  (取色 / 截图 / 框选), 命中时钩子返回 1, 前台游戏收不到 —— 现场问题就是软件以
  管理员身份运行时, 按 F12 取色的同时游戏里的 F12 也触发了一遍。编辑器快捷键
  (Ctrl+C/V/A、Delete、F2、Ctrl+G) 走的是 Qt QAction, 根本不经过这个钩子;
* 按钮文案 = 基础文案 + 当前配的键 (取色（F12）), 见 hotkey_suffix_text。
"""

import weakref

from PySide6.QtCore import QEvent, QObject, Signal

from mainapp.zujian.hotkey_config import parse_hotkey


# ---- 「基础文案 + 快捷键」---------------------------------------------------
def hotkey_suffix_text(base_text, setting_key, values=None):
    """把按钮的基础文案与**软件设置里配的快捷键**拼起来: "取色" -> "取色（F12）"。

    没配快捷键就原样返回基础文案 (老行为一个字都不变)。

    values 可以传一份 app_settings.load_settings() 的快照: 一张卡片一次刷新好几个
    按钮, 每次都去读一遍 ini 太浪费。读不到设置 / 键名对不上都退回基础文案 ——
    一个显示后缀绝不能把窗口搭进去。
    """
    base = str(base_text or "")
    try:
        if values is None:
            from mainapp.zujian import app_settings
            values = app_settings.load_settings()
        raw = str(values.get(str(setting_key), "") or "").strip()
        if not raw:
            return base
        from mainapp.zujian.hotkey_config import normalize_hotkey_text
        display = str(normalize_hotkey_text(raw) or "").strip()
        if not display:
            # 解析不出来的文本 (正常进不来: app_settings 读的时候已经规范化过) ——
            # 这种键根本注册不上, 按钮上就别显示了, 免得误导。
            return base
        return "{0}（{1}）".format(base, display)
    except Exception:
        return base


def set_hotkey_label(button, base_text, setting_key, values=None):
    """给按钮上"基础文案 + 配的快捷键", 并把按钮的**最小宽度**顶到装得下。

    只 setText 是不够的: 按钮在那一行里会被布局压扁 —— 实测「范围（Ctrl+Shift+F12）」
    的 sizeHint 是 230px, 布局只给 202px, 右边缘直接切掉 (用户看到的还是半截)。
    这里把最小宽度按 sizeHint 顶上去, 行容器/对话框会顺着 minimumSizeHint 放宽
    (见卡片里的 _align_row_right_edges 与 fit_dialog_to_content)。

    第一次调用时记下卡片原本的设计最小宽度, 快捷键被清空后还能缩回去。
    """
    text = hotkey_suffix_text(base_text, setting_key, values)
    try:
        button.setText(text)
    except Exception:
        return text
    try:
        base_min = button.property('_af_hotkey_base_min_w')
        if base_min is None:
            base_min = int(button.minimumWidth())
            button.setProperty('_af_hotkey_base_min_w', base_min)
        need = max(int(base_min), int(button.sizeHint().width()))
        if int(button.minimumWidth()) != need:
            button.setMinimumWidth(need)
            button.updateGeometry()
    except Exception:
        pass
    return text


def fit_dialog_to_content(dialog, min_width=None):
    """按钮文案变长以后把对话框撑到"装得下"的宽度。

    顶层窗口**不会**因为子控件的 sizeHint 变大就自己长大 —— 不主动撑一下,
    「框选范围（Ctrl+Shift+F12）」这种长文案会被窗口边缘直接切掉。
    只加不减: 用户自己拉大过的窗口不会被拽回来。

    min_width: 传了就顺手把对话框的最小宽度设成这个设计值 (卡片自己的最小宽度
    会在两种模式之间切来切去, 这里只是一次对齐); 传 None 则不动既有最小宽度。
    """
    try:
        lay = dialog.layout()
        if lay is not None:
            lay.activate()
        if min_width is not None:
            try:
                dialog.setMinimumWidth(int(min_width))
            except Exception:
                pass
        need = int(dialog.sizeHint().width())
        if need > int(dialog.width()):
            dialog.resize(int(need), int(dialog.height()))
    except Exception:
        pass


# ---- 共用的输入监听器 -------------------------------------------------------
# GlobalInputMonitor 的 start() 会装 WH_KEYBOARD_LL 钩子并起一条消息循环线程,
# 所以按"使用者计数"来开 / 关: 最后一张卡片关掉时把它停了。
_MONITOR = None
_USERS = 0

# 活着的绑定器: 软件设置点「应用」时由 notify_settings_applied() 挨个推一把,
# 不依赖"卡片的窗口重新激活"(模态的设置窗口关掉以后卡片窗口不一定收到激活)。
_BINDERS: 'weakref.WeakSet' = weakref.WeakSet()


def notify_settings_applied():
    """软件设置「应用」之后调: 开着的卡片窗口立刻按新设置重绑 + 刷新按钮文案。"""
    for binder in tuple(_BINDERS):
        try:
            binder.rebind_if_changed()
        except Exception:
            pass


def _acquire_monitor():
    global _MONITOR, _USERS
    from mainapp.script_engine.hotkeys import GlobalInputMonitor
    if _MONITOR is None:
        monitor = GlobalInputMonitor()
        monitor.start()
        _MONITOR = monitor
    _USERS = int(_USERS) + 1
    return _MONITOR


def _release_monitor():
    global _MONITOR, _USERS
    try:
        _USERS = max(0, int(_USERS) - 1)
    except Exception:
        _USERS = 0
    if _USERS > 0:
        return
    monitor = _MONITOR
    _MONITOR = None
    if monitor is not None:
        try:
            monitor.stop()
        except Exception:
            pass


class CardHotkeyBinder(QObject):
    """把一张卡片的按钮动作绑到软件设置里的全局快捷键上。

    actions: ((设置键, 无参回调), ...) —— 回调由本类在 **GUI 线程** 里调用。
    labels:  ((设置键, 刷新回调), ...) —— 刷新回调收到一份设置快照, 自己把
             "基础文案 + 快捷键" setText 到按钮上 (见 hotkey_suffix_text)。
    """

    # 输入线程只负责 emit 这个信号; 真正的动作在 GUI 线程的槽里跑。
    _fired = Signal(str)

    def __init__(self, dialog, actions=None, labels=None):
        super().__init__(dialog)
        self._dialog = dialog
        self._actions = {}
        for key, callback in tuple(actions or ()):
            if callable(callback):
                self._actions[str(key)] = callback
        self._labels = {}
        for key, callback in tuple(labels or ()):
            if callable(callback):
                self._labels[str(key)] = callback
        # 订阅和按钮文案看的是同一份设置: 一起参与"设置改没改过"的比对, 免得
        # 只改了卡片快捷键文案那几项时 rebind_if_changed 认为"没变"而不刷新。
        self._watch_keys = tuple(dict.fromkeys(
            list(self._actions) + list(self._labels)))
        self._values = None
        self._handles = []
        self._monitor = None
        # 上次订阅时的设置快照: 窗口重新激活时对一下, 改了设置就重绑 (用户可能
        # 开着卡片的设置窗口去软件设置里改快捷键, 改完回来必须立刻生效)。
        self._signature = None
        try:
            self._fired.connect(self._run)
        except Exception:
            pass
        try:
            dialog.installEventFilter(self)
        except Exception:
            pass
        try:
            dialog.destroyed.connect(lambda *_: self.release())
        except Exception:
            pass
        try:
            _BINDERS.add(self)
        except Exception:
            pass

    # --- 事件: 窗口显示就绑, 隐藏 / 关闭就解 --------------------------------
    def eventFilter(self, obj, event):
        try:
            if obj is self._dialog and event is not None:
                etype = event.type()
                if etype == QEvent.Show:
                    self.bind()
                elif etype in (QEvent.Hide, QEvent.Close):
                    self.release()
                elif etype == QEvent.WindowActivate:
                    self.rebind_if_changed()
        except Exception:
            pass
        return False

    # --- 绑定 / 解绑 --------------------------------------------------------
    def _read_pairs(self):
        """读一遍设置 -> ((设置键, 快捷键文本), ...); 读不到返回 None。"""
        try:
            from mainapp.zujian import app_settings
            values = app_settings.load_settings()
        except Exception:
            return None
        # 留一份快照给 refresh_labels 用: 一次刷新好几个按钮, 不重复读盘。
        self._values = dict(values)
        pairs = []
        for key in self._watch_keys:
            try:
                text = str(values.get(key, "") or "").strip()
            except Exception:
                text = ""
            pairs.append((str(key), text))
        return tuple(sorted(pairs))

    def refresh_labels(self):
        """按当前设置把"基础文案 + 快捷键"刷到按钮上 (GUI 线程调用)。

        刷新回调收到一份设置快照 (dict), 卡片自己决定基础文案 —— 「取色」那颗
        按钮的基础文案会跟着取色模式变 (取色 / 截取范围 / 获取), 所以这里不能
        把文案定死。
        """
        if not self._labels:
            return
        values = self._values
        if values is None:
            if self._read_pairs() is None:
                return
            values = self._values
        # 同一支回调可以登记在好几个设置键上 (一张卡片的文案是一起刷的):
        # 按身份去重, 只跑一次。
        seen = set()
        for _key, callback in tuple(self._labels.items()):
            if id(callback) in seen:
                continue
            seen.add(id(callback))
            try:
                callback(values)
            except Exception:
                pass

    def rebind_if_changed(self):
        """窗口重新激活 / 软件设置点应用时调: 改过这几项就重绑一次 + 刷文案。"""
        if not self._watch_keys:
            return
        pairs = self._read_pairs()
        if pairs is None or pairs == self._signature:
            return
        self.bind()

    def bind(self):
        """按当前设置订阅一遍 (每次显示都重读设置: 改完设置不用重启软件)。"""
        self.release()
        if not self._watch_keys:
            return
        pairs = self._read_pairs()
        if pairs is None:
            return
        self._signature = pairs
        # 按钮文案先刷: 就算一个键都没配 / 订阅失败, 文案也得跟着设置走。
        self.refresh_labels()
        if not self._actions:
            return
        items = []
        for key, text in pairs:
            parts = parse_hotkey(text) if text else None
            if not parts:
                continue
            items.append((tuple(str(p) for p in parts), key))
        if not items:
            return
        try:
            from mainapp.script_engine.hotkeys import HotkeySpec
        except Exception:
            return
        try:
            monitor = _acquire_monitor()
        except Exception:
            return
        self._monitor = monitor
        for keys, key in items:
            def _callback(edge, _spec, _key=key):
                # 输入线程: 只转发, 不碰任何控件。
                if str(edge) != "down":
                    return
                try:
                    self._fired.emit(str(_key))
                except Exception:
                    pass
            _spec = HotkeySpec("keyboard", tuple(keys), "")
            try:
                # swallow=True = 「快捷键独占」: 这个键就是设计成在游戏里按的,
                # 命中时把按键从系统级钩子里吞掉, 别让前台游戏也触发一遍同名功能。
                # 总开关在软件设置里 (app_settings '快捷键独占', 默认开), 关掉就
                # 回到"只看不吞"。前台是本进程 / 注入事件都不会吞, 见 hotkeys.py。
                handle = monitor.subscribe(_spec, _callback, swallow=True)
            except TypeError:
                # 鸭子类型的 monitor 不认识 swallow 参数 (离线自检里的替身就是这种):
                # 退化成"只看不吞", 不能因为多了一个参数就把整张卡片的快捷键废掉。
                try:
                    handle = monitor.subscribe(_spec, _callback)
                except Exception:
                    continue
            except Exception:
                continue
            try:
                self._handles.append(handle)
            except Exception:
                pass
        if not self._handles:
            self._monitor = None
            _release_monitor()

    def release(self):
        monitor = getattr(self, "_monitor", None)
        handles = list(getattr(self, "_handles", []) or [])
        self._handles = []
        self._monitor = None
        if monitor is None:
            return
        for handle in handles:
            try:
                monitor.unsubscribe(handle)
            except Exception:
                pass
        _release_monitor()

    # --- 真正执行 (GUI 线程) ------------------------------------------------
    def _run(self, key: str):
        # 排队期间窗口可能已经关了 -> 不再触发 (否则会给一个看不见的窗口框选)。
        try:
            if not bool(self._dialog.isVisible()):
                return
        except Exception:
            return
        callback = self._actions.get(str(key))
        if callback is None:
            return
        try:
            callback()
        except Exception:
            pass


def bind_card_hotkeys(dialog, actions=None, labels=None):
    """给一张卡片的设置窗口挂上快捷键绑定 + 按钮文案刷新。

    labels: ((设置键, 刷新回调), ...) —— 回调收到一份设置快照, 形如

        lambda values: self.btn.setText(
            hotkey_suffix_text(L('dlg_range'), HK_CARD_IMG_RANGE, values))

    拿不到环境时返回 None (卡片照常能用)。
    """
    try:
        return CardHotkeyBinder(dialog, actions, labels)
    except Exception:
        return None
