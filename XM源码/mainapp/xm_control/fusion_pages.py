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
    raise ValueError(f"未知工作区 {page}")
