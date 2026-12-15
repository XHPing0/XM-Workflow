"""Lazy page factories keep optional dependencies out of startup."""


def create(shell, page, **kwargs):
    if page == "library":
        from .fusion_library import LibraryPage
        return LibraryPage(shell), 0
    if page == "detail":
        from .fusion_node import Detail
        return Detail(shell, **kwargs), 0
    if page == "properties":
        from .fusion_mouse import MousePage
        return MousePage(shell, **kwargs), 0
    if page == "pixels":
        from .fusion_workspace import PixelPage
        return PixelPage(shell, **kwargs), shell.tab()
    if page == "recognition":
        from .fusion_recognition import RecognitionPage
        return RecognitionPage(shell, **kwargs), shell.tab()
    if page == "window":
        from .fusion_capture import WindowPage
        return WindowPage(shell, **kwargs), shell.tab()
    if page == "scenes":
        from .fusion_scenes import ScenesPage
        return ScenesPage(shell, **kwargs), 0
    if page == "subflows":
        from .fusion_calls import CallPage
        return CallPage(shell, **kwargs), 0
    if page == "debug":
        from .fusion_debug import DebugPage
        return DebugPage(shell, **kwargs), 1
    if page == "performance":
        from .fusion_stats import Stats
        return Stats(shell, **kwargs), 1
    if page in ("triggers","watchdog"):
        try:
            if page=="triggers":
                from .fusion_triggers import TriggerPage
                return TriggerPage(shell), shell.tab()
            from .fusion_watchdog import WatchPage
            return WatchPage(shell), shell.tab()
        except (OSError, KeyError, TypeError, ValueError) as exc:
            shell.message(str(exc))
            return None, shell.tab()
    if page == "incidents":
        from .fusion_incidents import IncidentsPage
        return IncidentsPage(shell, **kwargs), 1
    if page == "history":
        from .fusion_history import HistoryPage
        return HistoryPage(shell, **kwargs), shell.tab() if kwargs.get("receiver") else 1
    if page == "demo":
        from .fusion_demo import DemoPage
        return DemoPage(shell, **kwargs), 1
    if page == "actions":
        from .fusion_actions import ActionsPage
        return ActionsPage(shell, **kwargs), 0
    if page == "routes":
        from .fusion_routes import RoutePage
        return RoutePage(shell, **kwargs), 0
    if page == "yolo":
        from .fusion_yolo import YoloPage
        return YoloPage(shell, **kwargs), shell.tab()
    if page == "package":
        from .fusion_package import PackagePage
        return PackagePage(shell, **kwargs), shell.tab()
    if page == "settings":
        from .fusion_settings import SettingsPage
        return SettingsPage(shell, **kwargs), shell.tab()
    raise ValueError(f"未知工作区 {page}")
