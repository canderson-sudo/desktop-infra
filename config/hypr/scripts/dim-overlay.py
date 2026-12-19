#!/usr/bin/env python3
"""Full-screen dim overlay. A real wlr-layer-shell surface at OVERLAY, so
it sits above literally everything including waybar and a fullscreen mpv
screensaver -- same proven pattern as the HUD/theme-picker. Used two ways
by screensaver-start.sh: alone (higher alpha) when the active theme has
no screensaver.mp4 yet, or layered on top of the playing video (lower
alpha) so the screensaver actually dims the monitor, not just plays video.

Usage: dim-overlay.py <monitor-manufacturer-substring> [alpha]
       dim-overlay.py lenovo
       dim-overlay.py acer 0.4
"""

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gtk, Gdk, GtkLayerShell

import sys
import cairo

MATCH = sys.argv[1].lower() if len(sys.argv) > 1 else ""
ALPHA = float(sys.argv[2]) if len(sys.argv) > 2 else 0.82


class DimOverlay(Gtk.Window):
    def __init__(self):
        super().__init__()
        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.NONE)
        # -1 = ignore other layers' reserved space (waybar's exclusive
        # zone) and cover the full output, not just the leftover area.
        GtkLayerShell.set_exclusive_zone(self, -1)
        for edge in (GtkLayerShell.Edge.TOP, GtkLayerShell.Edge.BOTTOM,
                     GtkLayerShell.Edge.LEFT, GtkLayerShell.Edge.RIGHT):
            GtkLayerShell.set_anchor(self, edge, True)

        display = Gdk.Display.get_default()
        for i in range(display.get_n_monitors()):
            mon = display.get_monitor(i)
            if MATCH in (mon.get_manufacturer() or "").lower():
                GtkLayerShell.set_monitor(self, mon)
                break

        self.set_decorated(False)

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual:
            self.set_visual(visual)
        css = Gtk.CssProvider()
        css.load_from_data(b"window { background-color: rgba(0,0,0,0); }")
        Gtk.StyleContext.add_provider_for_screen(screen, css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        # Drawing must happen on a child DrawingArea, not via
        # set_app_paintable() directly on the window — this Hyprland build
        # reports app_paintable layer-shell windows with alpha=0 (never
        # composited/invisible), confirmed empirically while building the HUD.
        da = Gtk.DrawingArea()
        da.connect("draw", self.on_draw)
        self.add(da)
        self.connect("realize", self.on_realize)

    def on_realize(self, *_):
        # Click-through -- this overlay must never intercept input. It was
        # missing this (unlike the HUD, which has it) when the screensaver
        # got stuck and needed a hard restart to clear.
        win = self.get_window()
        win.input_shape_combine_region(cairo.Region(), 0, 0)

    def on_draw(self, widget, cr):
        cr.set_source_rgba(0, 0, 0, ALPHA)
        cr.paint()
        return False


if __name__ == "__main__":
    win = DimOverlay()
    win.show_all()
    Gtk.main()
