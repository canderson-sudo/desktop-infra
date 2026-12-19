"""Adw rows bound to a path inside a plain dict, firing on_change after edits."""
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw  # noqa: E402


def get_path(d, path):
    for k in path:
        d = d[k]
    return d


def set_path(d, path, v):
    for k in path[:-1]:
        d = d[k]
    d[path[-1]] = v


class Fields:
    def __init__(self, data, on_change):
        self.data = data
        self.on_change = on_change
        self._quiet = False           # suppress on_change while (re)loading

    def reload(self, data):
        self.data = data

    # -- builders --
    def spin(self, title, path, lo, hi, step, digits=0, subtitle=None):
        row = Adw.SpinRow.new_with_range(lo, hi, step)
        row.set_title(title)
        if subtitle:
            row.set_subtitle(subtitle)
        row.set_digits(digits)
        row.set_value(float(get_path(self.data, path)))

        def on_value(r, _p):
            if self._quiet:
                return
            v = r.get_value()
            set_path(self.data, path, int(round(v)) if digits == 0 else round(v, digits))
            self.on_change()

        row.connect("notify::value", on_value)
        return row

    def switch(self, title, path, subtitle=None):
        row = Adw.SwitchRow(title=title)
        if subtitle:
            row.set_subtitle(subtitle)
        row.set_active(bool(get_path(self.data, path)))

        def on_active(r, _p):
            if self._quiet:
                return
            set_path(self.data, path, r.get_active())
            self.on_change()

        row.connect("notify::active", on_active)
        return row

    def combo(self, title, path, options, subtitle=None):
        row = Adw.ComboRow(title=title)
        if subtitle:
            row.set_subtitle(subtitle)
        row.set_model(Gtk.StringList.new(options))
        cur = str(get_path(self.data, path))
        if cur in options:
            row.set_selected(options.index(cur))

        def on_sel(r, _p):
            if self._quiet:
                return
            set_path(self.data, path, options[r.get_selected()])
            self.on_change()

        row.connect("notify::selected", on_sel)
        return row
