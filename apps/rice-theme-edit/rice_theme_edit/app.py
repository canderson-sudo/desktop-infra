import gi

gi.require_version("Adw", "1")
from gi.repository import Adw  # noqa: E402

from . import APP_ID
from .window import ThemeEditWindow


class ThemeEditApp(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)

    def do_startup(self):
        Adw.Application.do_startup(self)
        self.get_style_manager().set_color_scheme(Adw.ColorScheme.PREFER_DARK)

    def do_activate(self):
        win = self.props.active_window or ThemeEditWindow(self)
        win.present()
