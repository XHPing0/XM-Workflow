"""Load the same editor extensions used by the offline launcher."""
import functools


def install_editor():
    from mainapp import ui
    from mainapp.script_engine.number_parameters import install_editor as install_numbers
    from . import canvas_undo, connection_interaction, workflow_clipboard
    if getattr(ui.MainWindow, '_af_editor_extensions', False):
        return
    install_numbers()
    workflow_clipboard.install_editor()
    connection_interaction.install_editor()
    canvas_undo.install_editor()
    initialize = ui.MainWindow.__init__

    @functools.wraps(initialize)
    def init(self, *args, **kwargs):
        initialize(self, *args, **kwargs)
        from . import breakpoint_debug, runtime_debug
        runtime_debug.install_runtime_debug(self)
        breakpoint_debug.install_editor(self)

    ui.MainWindow.__init__ = init
    ui.MainWindow._af_editor_extensions = True
