"""运行管理窗口、列表、配置和批量操作。"""
from PySide6.QtCore import QTimer
from .theme import _afd


class RunManager:
    # ── 运行管理 (顶部工具栏「运行管理」) ─────────────────────────────────
    # 一块常驻桌面的小面板: 总控 (全部运行 / 全部停止) + 每个脚本一行状态。
    # 主程序最小化 / 收进托盘时它照样挂在桌面上, 所以"只看它就够"。
    # 外观与配置都在 mainapp.zujian.run_manager 里 (存 软件设置.ini 的「运行管理」一行);
    # 这里只做三件事: 拿引擎的真实状态喂给它、把它的点击翻译成启停、管它的生老病死。
    def _run_manager_module(self):
        try:
            from mainapp.zujian import run_manager
            return run_manager
        except Exception:
            return None

    def _run_manager_config(self):
        cached = getattr(self, "_run_manager_cfg", None)
        if isinstance(cached, dict) and cached:
            return dict(cached)
        mod = self._run_manager_module()
        cfg = {}
        if mod is not None:
            try:
                cfg = mod.load_config()
            except Exception:
                cfg = {}
        self._run_manager_cfg = dict(cfg or {})
        return dict(self._run_manager_cfg)

    def _run_manager_ensure(self):
        """拿到那块面板 (第一次调用时才建)。失败返回 None, 一切调用点都要容错。"""
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is not None:
            return overlay
        mod = self._run_manager_module()
        if mod is None:
            return None
        cfg = self._run_manager_config()
        try:
            workspace = getattr(self, "fusion", None)
            overlay = workspace.manager_overlay(cfg) if workspace else mod.RunManagerOverlay(cfg)
        except Exception:
            return None
        overlay.on_toggle = self._run_manager_toggle
        overlay.on_start_all = self._run_manager_start_all
        overlay.on_stop_all = self._run_manager_stop_all
        overlay.on_close = self._run_manager_hide
        overlay.on_activate_main = self._run_manager_activate_main
        overlay.on_setup = self.on_run_manager
        overlay.on_position_changed = self._run_manager_position_changed
        self._run_manager_overlay = overlay
        return overlay

    def on_run_manager(self):
        """工具栏「运行管理」: 打开设置窗口 —— 那块真身同时切进"编辑中"当预览。"""
        dlg = getattr(self, "_run_manager_dialog", None)
        try:
            if dlg is not None and dlg.isVisible():
                dlg.raise_()
                dlg.activateWindow()
                return
        except Exception:
            pass
        mod = self._run_manager_module()
        overlay = self._run_manager_ensure()
        if overlay is not None:
            try:
                overlay.show()
                overlay.raise_()
            except Exception:
                pass
        self._run_manager_refresh()
        if overlay is not None:
            self._run_manager_start_timer()
        if mod is None:
            return
        try:
            dlg = mod.open_settings(host=self, overlay=overlay,
                                    config=self._run_manager_config(),
                                    on_apply=self._run_manager_apply_config)
        except Exception:
            return
        self._run_manager_dialog = dlg
        try:
            dlg.finished.connect(lambda _r=0: self._run_manager_on_dialog_closed())
        except Exception:
            pass

    def _run_manager_on_dialog_closed(self):
        self._run_manager_dialog = None
        cfg = self._run_manager_config()
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is not None:
            try:
                overlay.apply_config(cfg, keep_position=True)
            except Exception:
                pass
        self._run_manager_apply_visibility(cfg)
        # 关掉设置窗口 = 面板退出预览态: 必须**立刻重灌一遍真实脚本列表**。
        # 面板自己会把记下的真实数据摆回来 (见 RunManagerPanel.set_rows), 但宿主
        # 这层"内容没变就不灌"的去重缓存也要作废 —— 它记的是预览期间灌过的内容,
        # 不清掉的话下一拍会被整段跳过, 列表就得等到某个脚本状态变了才冒出来
        # (现场报的正是"应用完要手动跑一次脚本才刷得出来")。
        # 脚本名那份 2 秒缓存一起作废: 设置窗口开着的时候工作流可能已经改了名。
        self._run_manager_last_rows = None
        self._run_manager_names_cache = None
        self._run_manager_refresh()

    def _run_manager_retranslate(self):
        """换语言: 把运行管理那块 (常驻面板 + 已打开的设置窗口) 的文字重刷一遍。"""
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is not None:
            try:
                overlay.retranslate()
            except Exception:
                pass
        dlg = getattr(self, "_run_manager_dialog", None)
        if dlg is not None:
            try:
                dlg.retranslate()
            except Exception:
                pass

    def _run_manager_persist(self, cfg):
        """运行管理配置落盘 —— 只有这里能写这一行。

        为什么不能直接调 mod.save_config: 主窗口那份 软件设置.ini 是**从启动时的
        内存快照 _saved_settings 拼**出来的 (_collect_settings -> _write_settings_ini),
        而运行管理有自己的写入口。不同步的话, 用户刚在运行管理里点完「应用」、
        刚把面板拖到位, 下一次主窗口存设置就把这一行盖回启动时的旧值 ——
        现场表现就是"参数设置好、重启软件又全变回默认, 位置也忘了"。
        所以这里写完盘, 顺手把快照里那一行也更新掉。
        """
        mod = self._run_manager_module()
        if mod is None:
            return False
        try:
            cfg = mod.normalize_config(cfg)
        except Exception:
            return False
        self._run_manager_cfg = dict(cfg)
        ok = False
        try:
            ok = bool(mod.save_config(cfg))
        except Exception:
            ok = False
        try:
            self._saved_settings[mod.CONFIG_KEY] = mod.config_to_json(cfg)
        except Exception:
            pass
        return ok

    def _run_manager_apply_config(self, cfg):
        """设置窗口点「应用」: 落盘 + 立刻生效。返回 False 表示没存成。"""
        mod = self._run_manager_module()
        if mod is None:
            return False
        try:
            cfg = mod.normalize_config(cfg)
        except Exception:
            return False
        if self._run_manager_persist(cfg) is False:
            return False
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is not None:
            try:
                overlay.apply_config(cfg, keep_position=True)
                overlay.set_locked(bool(cfg.get("锁定", False)))
            except Exception:
                pass
        self._run_manager_apply_visibility(cfg)
        try:
            t = getattr(self, "_run_manager_timer", None)
            if t is not None:
                t.setInterval(max(1, int(cfg.get("刷新间隔", 1000))))
        except Exception:
            pass
        return True

    def _run_manager_apply_visibility(self, cfg=None):
        if cfg is None:
            cfg = self._run_manager_config()
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is None:
            return
        try:
            if bool(cfg.get("显示控件", True)):
                overlay.show()
                overlay.raise_()
                self._run_manager_start_timer()
            else:
                overlay.hide()
                self._run_manager_stop_timer()
        except Exception:
            pass

    def _run_manager_show(self):
        overlay = self._run_manager_ensure()
        if overlay is None:
            return
        try:
            overlay.apply_config(self._run_manager_config(), keep_position=True)
        except Exception:
            pass
        try:
            overlay.show()
            overlay.raise_()
        except Exception:
            pass
        self._run_manager_refresh()
        self._run_manager_start_timer()

    def _run_manager_toggle_visible(self):
        """快捷键: 显示 / 隐藏面板 (藏起来的那次也存进配置, 下次启动跟着走)。"""
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is not None:
            try:
                if overlay.isVisible():
                    cfg = self._run_manager_config()
                    cfg["显示控件"] = False
                    self._run_manager_persist(cfg)
                    self._run_manager_hide()
                    return
            except Exception:
                pass
        cfg = self._run_manager_config()
        cfg["显示控件"] = True
        self._run_manager_persist(cfg)
        self._run_manager_show()
        self._run_manager_toast("rm_toast_shown")

    def _run_manager_toggle_lock(self):
        """快捷键: 锁定 / 解锁 —— 锁上就拖不动, 免得误拖。"""
        overlay = self._run_manager_ensure()
        if overlay is None:
            return
        locked = True
        try:
            locked = not bool(overlay.is_locked())
            overlay.set_locked(locked)
        except Exception:
            return
        cfg = self._run_manager_config()
        cfg["锁定"] = bool(locked)
        self._run_manager_persist(cfg)
        self._run_manager_toast("rm_toast_locked" if locked else "rm_toast_unlocked")
        # 设置窗口正开着的话, 那个勾也得跟着翻 (否则关窗时又被写回去)
        try:
            dlg = getattr(self, "_run_manager_dialog", None)
            if dlg is not None and dlg.isVisible():
                dlg.chk_locked.blockSignals(True)
                dlg.chk_locked.setChecked(bool(locked))
                dlg.chk_locked.blockSignals(False)
                dlg._cfg["锁定"] = bool(locked)
                dlg._saved_cfg["锁定"] = bool(locked)
        except Exception:
            pass

    def _run_manager_hide(self):
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is not None:
            try:
                overlay.hide()
            except Exception:
                pass
        self._run_manager_stop_timer()
        self._run_manager_toast("rm_toast_hidden")

    def _run_manager_activate_main(self):
        """把主界面从托盘 / 最小化里叫回来 (面板标题栏那颗绿点 / 双击标题)。"""
        try:
            self._show_from_tray()
        except Exception:
            pass
        try:
            if bool(self.isMinimized()):
                self.showNormal()
        except Exception:
            pass
        try:
            self.raise_()
            self.activateWindow()
        except Exception:
            pass

    def _run_manager_position_changed(self, x, y):
        """用户把面板拖到别处 —— 立刻记住 (下次开软件还在那儿)。

        这是**唯一**的位置来源: 九宫格与"精确坐标"两个设置项已经删了,
        没拖过就摆屏幕正中 (见 run_manager.resolve_position)。
        """
        cfg = self._run_manager_config()
        cfg["位置已保存"] = True
        cfg["位置X"] = int(x)
        cfg["位置Y"] = int(y)
        self._run_manager_persist(cfg)

    # ── 状态 ─────────────────────────────────────────────────────────
    def _run_manager_state_key(self, name):
        mgr = getattr(self, _afd('b7b4BX0kmN4bc4vFfZBY'), None)
        st = getattr(self, _afd('b7b4BX0kmN4Fd5bXc5pE14s3kMkm'), None)
        if mgr is None or st is None:
            return "idle"
        try:
            state = str(mgr.state(name) or "")
        except Exception:
            return "idle"
        table = (
            (getattr(st, "RUNNING", None), "running"),
            (getattr(st, "STARTING", None), "starting"),
            (getattr(st, "VALIDATING", None), "starting"),
            (getattr(st, "STOPPING", None), "stopping"),
            (getattr(st, "FINALIZING", None), "finalizing"),
            (getattr(st, "ARMED", None), "armed"),
            (getattr(st, "FAILED", None), "failed"),
            (getattr(st, "COMPLETED", None), "completed"),
            (getattr(st, "STOPPED", None), "stopped"),
        )
        for value, key in table:
            if value is not None and state == value:
                return key
        return "idle"

    def _run_manager_is_active(self, name):
        mgr = getattr(self, _afd('b7b4BX0kmN4bc4vFfZBY'), None)
        if mgr is None:
            return False
        try:
            if bool(mgr.is_active(name)):
                return True
        except Exception:
            pass
        return self._run_manager_state_key(name) in (
            "running", "starting", "stopping", "finalizing", "armed")

    def _run_manager_script_names(self):
        """面板里要列哪些脚本: 先把"活动的"排前面, 再补磁盘上 / 树里的。"""
        names = []
        seen = set()

        def _add(raw):
            s = str(raw or "").strip()
            if s and s not in seen:
                seen.add(s)
                names.append(s)

        mgr = getattr(self, _afd('b7b4BX0kmN4bc4vFfZBY'), None)
        if mgr is not None:
            try:
                for n in (mgr.active_scripts() or ()):
                    _add(n)
            except Exception:
                pass
        # 内存里的工作流缓存**每拍都读** —— 就是一次 dict.keys(), 但"刚新建 /
        # 刚打开的脚本"必须立刻出现在面板上, 不能等缓存。
        # 注意: 这里是主窗口的 self.scripts; 引擎那边叫 _scripts ——
        # 两个名字看着几乎一样, 用错了就一个脚本都列不出来。
        try:
            for n in sorted((getattr(self, "scripts", {}) or {}).keys()):
                _add(n)
        except Exception:
            pass
        # 磁盘 + 目录树要 os.listdir / 遍历控件树, 慢得多, 而刷新间隔最低 50ms ——
        # 这两份缓存 2 秒。它们只影响"别处新建的脚本多久冒出来", 慢一点没关系。
        try:
            import time as _time
            now = _time.monotonic()
        except Exception:
            now = 0.0
        cached = getattr(self, "_run_manager_names_cache", None)
        if cached is None or (now - cached[0]) > 2.0:
            rest = []
            try:
                rest.extend(sorted(self._disk_script_names() or ()))
            except Exception:
                pass
            try:
                rest.extend(sorted(self._tree_script_names() or ()))
            except Exception:
                pass
            cached = (now, tuple(rest))
            self._run_manager_names_cache = cached
        for n in cached[1]:
            _add(n)
        return names

    def _run_manager_rows(self):
        cfg = self._run_manager_config()
        started = getattr(self, "_run_manager_started", None)
        if not isinstance(started, dict):
            started = {}
            self._run_manager_started = started
        try:
            import time as _time
            now = _time.monotonic()
        except Exception:
            now = 0.0
        rows = []
        for name in self._run_manager_script_names():
            key = self._run_manager_state_key(name)
            active = key in ("running", "starting", "stopping", "finalizing", "armed")
            elapsed = 0.0
            if active or key == "completed":
                t0 = started.get(name)
                if t0 is None:
                    t0 = started[name] = now
                try:
                    elapsed = max(0.0, float(now) - float(t0))
                except Exception:
                    elapsed = 0.0
            else:
                started.pop(name, None)
            rows.append({"name": name, "state": key,
                         "active": active, "elapsed": elapsed})
        if str(cfg.get("显示范围") or "") == "仅活动脚本":
            rows = [r for r in rows if r.get("active")]
        return rows

    # ── 刷新 ─────────────────────────────────────────────────────────
    def _run_manager_start_timer(self):
        t = getattr(self, "_run_manager_timer", None)
        if t is None:
            t = QTimer(self)
            t.timeout.connect(self._run_manager_refresh)
            self._run_manager_timer = t
        try:
            # 下限 1ms: 现场要拿它验证"折叠顿挫是不是刷新率造成的"。
            # 不夹 200 了 —— 夹住的话设置 1ms 也只会按 200ms 跑, 测了个假的。
            t.setInterval(max(1, int(self._run_manager_config().get("刷新间隔", 1000))))
        except Exception:
            try:
                t.setInterval(1000)
            except Exception:
                return
        try:
            if not t.isActive():
                t.start()
        except Exception:
            pass

    def _run_manager_stop_timer(self):
        try:
            t = getattr(self, "_run_manager_timer", None)
            if t is not None and t.isActive():
                t.stop()
        except Exception:
            pass

    def _run_manager_refresh(self):
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is None:
            return
        try:
            if not overlay.isVisible():
                self._run_manager_stop_timer()
                return
        except Exception:
            pass
        try:
            rows = self._run_manager_rows()
        except Exception:
            rows = []
        # 刷新间隔最低可以设到 1ms: 那种频率下"每拍都灌一遍"纯属白烧。
        # 内容 (名字/状态/耗时) 和上一拍完全一样就直接跳过。
        try:
            if rows == getattr(self, "_run_manager_last_rows", None):
                return
            self._run_manager_last_rows = rows
        except Exception:
            pass
        try:
            overlay.set_rows(rows)
        except Exception:
            pass

    def _run_manager_on_engine_event(self, event):
        """引擎事件 -> 面板。事件很密, 这里按时间戳限流 (200ms 一次足够)。"""
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is None:
            return
        visible = False
        try:
            visible = bool(overlay.isVisible())
        except Exception:
            visible = False
        try:
            import time as _time
            now = _time.monotonic()
        except Exception:
            now = 0.0
        state = ""
        try:
            state = str(getattr(event, _afd('Q6f3FnE='), "") or "")
        except Exception:
            state = ""
        st = getattr(self, _afd('b7b4BX0kmN4Fd5bXc5pE14s3kMkm'), None)
        live = False
        if st is not None and state:
            live = state in {
                getattr(st, "RUNNING", None),
                getattr(st, "STARTING", None),
                getattr(st, "ARMED", None),
                getattr(st, "FINALIZING", None),
            }
        # 有脚本真的跑起来了 -> 面板还没露脸就把它叫出来 (用户要的就是这个)
        if live and not visible:
            try:
                if bool(self._run_manager_config().get("自动弹出", False)):
                    self._run_manager_show()
                    visible = True
            except Exception:
                pass
        if not visible:
            return
        last = float(getattr(self, "_run_manager_event_ts", 0.0) or 0.0)
        if now and (now - last) < 0.2 and not live:
            return
        self._run_manager_event_ts = now
        self._run_manager_refresh()

    # ── 启停 ─────────────────────────────────────────────────────────
    def _run_manager_toast(self, key, **kwargs):
        try:
            from mainapp.zujian.lang_table import get_text
            lang = str(getattr(self, _afd('b6b/PXgrk+YpcYrAfw=='), _afd('SrvJIVo=')) or _afd('SrvJIVo='))
            text = get_text(lang, key)
        except Exception:
            text = str(key)
        try:
            if kwargs:
                text = str(text).format(**kwargs)
        except Exception:
            pass
        try:
            self.view.show_toast(text, duration=1800)
        except Exception:
            pass
        try:
            if hasattr(self, _afd('Q6f3FmE5')) and self.status is not None:
                self.status.showMessage(text, 2200)
        except Exception:
            pass

    def _run_manager_start(self, name):
        """启动一个脚本。当前正在编辑的那个走老路子 (自动保存/自检/报错弹窗都在里面)。"""
        name = str(name or "").strip()
        mgr = getattr(self, _afd('b7b4BX0kmN4bc4vFfZBY'), None)
        if mgr is None or not name:
            return False
        try:
            if bool(mgr.is_active(name)):
                return True
        except Exception:
            pass
        active = str(getattr(self, _afd('UbDiC2IvovIVYIzUbg=='), "") or "").strip()
        if name == active:
            try:
                self.on_run_script()
            except Exception:
                return False
            return True
        try:
            self._load_workflow_from_disk_if_needed(name)
        except Exception:
            pass
        snapshot = None
        try:
            snapshot = (getattr(self, "scripts", {}) or {}).get(name)
        except Exception:
            snapshot = None
        if not isinstance(snapshot, dict):
            self._run_manager_toast("rm_toast_bad_script", name=name)
            return False
        try:
            script_dir = self._script_dir(name)
        except Exception:
            script_dir = ""
        try:
            mgr.run_script(snapshot, name, script_dir)
        except Exception as exc:
            try:
                self._append_engine_diag("run manager: start %r failed: %r" % (name, exc))
            except Exception:
                pass
            self._run_manager_toast("rm_toast_start_fail", name=name)
            return False
        try:
            self._refresh_run_buttons()
        except Exception:
            pass
        self._run_manager_toast("rm_toast_started", name=name)
        return True

    def _run_manager_stop(self, name):
        name = str(name or "").strip()
        mgr = getattr(self, _afd('b7b4BX0kmN4bc4vFfZBY'), None)
        if mgr is None or not name:
            return False
        active = str(getattr(self, _afd('UbDiC2IvovIVYIzUbg=='), "") or "").strip()
        if name == active:
            try:
                self.on_stop_script()
            except Exception:
                return False
            return True
        try:
            done = bool(mgr.stop_script(name))
        except Exception:
            done = False
        try:
            self._refresh_run_buttons()
        except Exception:
            pass
        return done

    def _run_manager_toggle(self, name):
        name = str(name or "").strip()
        if not name:
            return
        if self._run_manager_is_active(name):
            self._run_manager_stop(name)
        else:
            self._run_manager_start(name)
        self._run_manager_refresh()

    def _run_manager_start_all(self):
        names = self._run_manager_script_names()
        if not names:
            self._run_manager_toast("rm_toast_no_script")
            return
        started = 0
        for name in names:
            try:
                if self._run_manager_is_active(name):
                    continue
                if self._run_manager_start(name):
                    started += 1
            except Exception:
                continue
        if started:
            self._run_manager_toast("rm_toast_all_started", count=started)
        self._run_manager_refresh()

    def _run_manager_stop_all(self):
        names = self._run_manager_script_names()
        stopped = 0
        for name in names:
            try:
                if not self._run_manager_is_active(name):
                    continue
                if self._run_manager_stop(name):
                    stopped += 1
            except Exception:
                continue
        if stopped:
            self._run_manager_toast("rm_toast_all_stopped", count=stopped)
        else:
            self._run_manager_toast("rm_toast_none_active")
        self._run_manager_refresh()

    def shutdown_run_manager(self):
        self._run_manager_stop_timer()
        dlg = getattr(self, "_run_manager_dialog", None)
        if dlg is not None:
            try:
                dlg.close()
            except Exception:
                pass
        self._run_manager_dialog = None
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is not None:
            try:
                overlay.hide()
            except Exception:
                pass
            try:
                overlay.deleteLater()
            except Exception:
                pass
        self._run_manager_overlay = None
