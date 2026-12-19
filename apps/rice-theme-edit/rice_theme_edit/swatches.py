"""Swatch grid + a single-role HSL/hex editor panel."""
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Gdk  # noqa: E402

from .ricelib import color

CORE_ROLES = ["background", "foreground", "accent", "accent_deep", "cursor",
              "dim", "muted", "chrome", "selection_bg"]
ANSI_ROLES = [f"color{i}" for i in range(16)]


class ColorDot(Gtk.DrawingArea):
    def __init__(self, size=40, hexv="#000000"):
        super().__init__()
        self.hexv = hexv
        self.set_content_width(size)
        self.set_content_height(size)
        self.set_draw_func(self._draw)

    def set_hex(self, hexv):
        self.hexv = hexv
        self.queue_draw()

    def _draw(self, _a, cr, w, h):
        r, g, b = (x / 255 for x in color.hex_to_rgb(self.hexv))
        cr.set_source_rgb(r, g, b)
        cr.rectangle(0, 0, w, h)
        cr.fill()
        cr.set_source_rgba(1, 1, 1, 0.12)
        cr.set_line_width(1)
        cr.rectangle(0.5, 0.5, w - 1, h - 1)
        cr.stroke()


class SwatchGrid(Gtk.Box):
    def __init__(self, on_select):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        self.on_select = on_select
        self.colors = {}
        self._chips = {}      # role -> (button, ColorDot, hex label)
        self._selected = None
        for title, roles in (("Core", CORE_ROLES), ("ANSI 0–15", ANSI_ROLES)):
            lbl = Gtk.Label(label=title, xalign=0)
            lbl.add_css_class("heading")
            self.append(lbl)
            fb = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE,
                             max_children_per_line=9, min_children_per_line=4,
                             homogeneous=True, column_spacing=6, row_spacing=6)
            self.append(fb)
            for role in roles:
                fb.append(self._chip(role))

    def _chip(self, role):
        dot = ColorDot(40, "#000000")
        hexl = Gtk.Label(label="", xalign=0.5)
        hexl.add_css_class("dim-label")
        hexl.add_css_class("caption")
        namel = Gtk.Label(label=role.replace("color", "c"), xalign=0.5)
        namel.add_css_class("caption")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        box.append(dot)
        box.append(namel)
        box.append(hexl)
        btn = Gtk.Button(child=box)
        btn.add_css_class("flat")
        btn.connect("clicked", lambda *_: self._select(role))
        self._chips[role] = (btn, dot, hexl)
        return btn

    def set_palette(self, colors):
        self.colors = dict(colors)
        for role, (_btn, dot, hexl) in self._chips.items():
            v = self.colors.get(role, "#000000")
            dot.set_hex(v)
            hexl.set_text(v)

    def update_role(self, role, hexv):
        self.colors[role] = hexv
        if role in self._chips:
            _b, dot, hexl = self._chips[role]
            dot.set_hex(hexv)
            hexl.set_text(hexv)

    def _select(self, role):
        if self._selected and self._selected in self._chips:
            self._chips[self._selected][0].remove_css_class("suggested-action")
        self._selected = role
        self._chips[role][0].add_css_class("suggested-action")
        self.on_select(role)


class RoleEditor(Gtk.Box):
    """H/S/L + hex for one role. on_change(role, hex)."""

    def __init__(self, on_change):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.on_change = on_change
        self.role = None
        self._quiet = False

        head = Gtk.Box(spacing=8)
        self.dot = ColorDot(48, "#000000")
        self.title = Gtk.Label(xalign=0)
        self.title.add_css_class("title-4")
        head.append(self.dot)
        head.append(self.title)
        self.lock = Gtk.CheckButton(label="Lock (Extract won't touch it)")
        head.append(Gtk.Box(hexpand=True))
        head.append(self.lock)
        self.append(head)

        self.hex = Gtk.Entry(placeholder_text="#rrggbb", max_length=7)
        self.hex.connect("activate", lambda *_: self._from_hex())
        self.hex.connect("changed", lambda *_: self._from_hex(soft=True))
        self.append(self.hex)

        self.h = self._scale("Hue", 0, 360)
        self.s = self._scale("Saturation", 0, 100)
        self.l = self._scale("Lightness", 0, 100)

    def _scale(self, label, lo, hi):
        row = Gtk.Box(spacing=8)
        cap = Gtk.Label(label=label, xalign=0, width_chars=10)
        cap.add_css_class("caption")
        sc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, lo, hi, 1)
        sc.set_hexpand(True)
        sc.set_draw_value(True)
        sc.set_value_pos(Gtk.PositionType.RIGHT)
        sc.connect("value-changed", lambda *_: self._from_hsl())
        row.append(cap)
        row.append(sc)
        self.append(row)
        return sc

    def load(self, role, hexv, locked):
        self._quiet = True
        self.role = role
        self.title.set_text(role)
        self.dot.set_hex(hexv)
        self.hex.set_text(hexv)
        self.lock.set_active(locked)
        h, s, l = color.hex_to_hsl(hexv)
        self.h.set_value(round(h))
        self.s.set_value(round(s * 100))
        self.l.set_value(round(l * 100))
        self._quiet = False

    def is_locked(self):
        return self.lock.get_active()

    def _emit(self, hexv):
        self.dot.set_hex(hexv)
        if self.role and not self._quiet:
            self.on_change(self.role, hexv)

    def _from_hsl(self):
        if self._quiet:
            return
        hexv = color.hsl_to_hex(self.h.get_value(),
                                self.s.get_value() / 100, self.l.get_value() / 100)
        self._quiet = True
        self.hex.set_text(hexv)
        self._quiet = False
        self._emit(hexv)

    def _from_hex(self, soft=False):
        if self._quiet:
            return
        t = self.hex.get_text().strip()
        if not t.startswith("#"):
            t = "#" + t
        if len(t) != 7:
            return
        try:
            color.hex_to_rgb(t)
        except ValueError:
            return
        h, s, l = color.hex_to_hsl(t)
        self._quiet = True
        self.h.set_value(round(h))
        self.s.set_value(round(s * 100))
        self.l.set_value(round(l * 100))
        self._quiet = False
        self._emit(t)

    def set_external(self, hexv):
        """A colour picked from the wallpaper -> reflect in the editor."""
        self.load(self.role, hexv, self.lock.get_active())
        self._emit(hexv)
