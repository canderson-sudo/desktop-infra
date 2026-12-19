"""Waybar page — edits the theme's effective waybar.toml.

Bar-level fields + three reorderable module lists (left / center / right).
Per-module scalar options are edited in a sub-dialog. Writes back the plain
dict the window saves via rice.themes.save_settings(theme, "waybar", ...).
"""
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw  # noqa: E402

from ..fields import Fields

KIND = "waybar"
TITLE = "Waybar"
ICON = "view-list-symbolic"

SECTIONS = [("modules-left", "Left"), ("modules-center", "Centre"), ("modules-right", "Right")]
POSITIONS = ["top", "bottom"]
LAYERS = ["top", "bottom", "overlay", "background"]

# Modules offered by the "Add" menu (on top of whatever the theme already uses).
AVAILABLE = [
    "hyprland/workspaces", "hyprland/window", "hyprland/language", "hyprland/submap",
    "clock", "cpu", "memory", "disk", "temperature", "load",
    "battery", "backlight", "network", "bluetooth", "pulseaudio", "wireplumber",
    "tray", "mpris", "idle_inhibitor", "keyboard-state", "privacy",
    "custom/updates", "custom/power", "custom/weather", "custom/media",
]


def _coerce(old, text):
    if isinstance(old, bool):
        return text.strip().lower() in ("1", "true", "yes", "on")
    if isinstance(old, int):
        try:
            return int(text)
        except ValueError:
            return old
    if isinstance(old, float):
        try:
            return float(text)
        except ValueError:
            return old
    return text


class WaybarPage(Adw.PreferencesPage):
    def __init__(self, settings, on_change):
        super().__init__(title=TITLE, icon_name=ICON)
        self.s = settings
        self.on_change = on_change
        self.f = Fields(settings, on_change)
        self._groups = []
        self._build()

    def reload(self, settings):
        self.s = settings
        self.f.reload(settings)
        self._build()

    # ------------------------------------------------------------ build --
    def _build(self):
        for g in self._groups:
            self.remove(g)
        self._groups = []

        bar = Adw.PreferencesGroup(title="Bar")
        bar.add(self.f.combo("Position", ["position"], POSITIONS))
        bar.add(self.f.combo("Layer", ["layer"], LAYERS))
        bar.add(self.f.spin("Height", ["height"], 16, 80, 1))
        bar.add(self.f.spin("Module spacing", ["spacing"], 0, 40, 1))
        self._add_group(bar)

        for key, label in SECTIONS:
            self.s.setdefault(key, [])
            grp = Adw.PreferencesGroup(title=f"{label} modules")
            grp.set_header_suffix(self._add_button(key))
            mods = self.s[key]
            if not mods:
                empty = Adw.ActionRow(title="—", subtitle="nothing here")
                empty.set_sensitive(False)
                grp.add(empty)
            for i, name in enumerate(mods):
                grp.add(self._module_row(key, i, name))
            self._add_group(grp)

    def _add_group(self, g):
        self.add(g)
        self._groups.append(g)

    # ------------------------------------------------------------- rows --
    def _icon_btn(self, icon, tip, cb):
        b = Gtk.Button(icon_name=icon, tooltip_text=tip, valign=Gtk.Align.CENTER)
        b.add_css_class("flat")
        b.connect("clicked", cb)
        return b

    def _add_button(self, key):
        mb = Gtk.MenuButton(icon_name="list-add-symbolic", tooltip_text="Add a module",
                            valign=Gtk.Align.CENTER)
        mb.add_css_class("flat")
        pop = Gtk.Popover()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        box.set_size_request(220, -1)
        sw = Gtk.ScrolledWindow(max_content_height=360, propagate_natural_height=True,
                                hscrollbar_policy=Gtk.PolicyType.NEVER)
        lb = Gtk.ListBox()
        lb.add_css_class("boxed-list")
        present = set(self.s.get("modules-left", []) + self.s.get("modules-center", [])
                      + self.s.get("modules-right", []))
        for m in AVAILABLE:
            r = Adw.ActionRow(title=m + ("  ·  in use" if m in present else ""))
            r._mod = m
            lb.append(r)
        lb.connect("row-activated", lambda _lb, row: (pop.popdown(), self._add_module(key, row._mod)))
        sw.set_child(lb)
        box.append(sw)
        pop.set_child(box)
        mb.set_popover(pop)
        return mb

    def _module_row(self, key, idx, name):
        row = Adw.ActionRow(title=name)
        opts = self.s.get("modules", {}).get(name)
        if opts:
            row.set_subtitle(", ".join(f"{k}" for k in list(opts)[:4]))
        box = Gtk.Box(spacing=2, valign=Gtk.Align.CENTER)
        box.append(self._icon_btn("go-up-symbolic", "Move up",
                                  lambda *_: self._reorder(key, idx, -1)))
        box.append(self._icon_btn("go-down-symbolic", "Move down",
                                  lambda *_: self._reorder(key, idx, +1)))
        box.append(self._move_menu(key, idx, name))
        box.append(self._icon_btn("document-edit-symbolic", "Edit options",
                                  lambda *_: self._edit_options(name)))
        box.append(self._icon_btn("user-trash-symbolic", "Remove",
                                  lambda *_: self._remove(key, idx)))
        row.add_suffix(box)
        return row

    def _move_menu(self, key, idx, name):
        mb = Gtk.MenuButton(icon_name="view-more-symbolic", tooltip_text="Move to…",
                            valign=Gtk.Align.CENTER)
        mb.add_css_class("flat")
        pop = Gtk.Popover()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for dst, label in SECTIONS:
            if dst == key:
                continue
            b = Gtk.Button(label=f"Move to {label}")
            b.add_css_class("flat")
            b.connect("clicked", lambda _b, d=dst: (pop.popdown(), self._move(key, idx, d)))
            box.append(b)
        pop.set_child(box)
        mb.set_popover(pop)
        return mb

    # ---------------------------------------------------------- actions --
    def _add_module(self, key, name):
        self.s.setdefault(key, []).append(name)
        self.on_change()
        self._build()

    def _remove(self, key, idx):
        del self.s[key][idx]
        self.on_change()
        self._build()

    def _reorder(self, key, idx, delta):
        lst = self.s[key]
        j = idx + delta
        if 0 <= j < len(lst):
            lst[idx], lst[j] = lst[j], lst[idx]
            self.on_change()
            self._build()

    def _move(self, key, idx, dst):
        name = self.s[key].pop(idx)
        self.s.setdefault(dst, []).append(name)
        self.on_change()
        self._build()

    def _edit_options(self, name):
        opts = self.s.setdefault("modules", {}).setdefault(name, {})
        dlg = Adw.PreferencesDialog(title=f"{name} options")
        page = Adw.PreferencesPage()
        grp = Adw.PreferencesGroup(
            title="Options",
            description="Scalar values only here — nested tables are left as-is.")
        for k, v in list(opts.items()):
            if isinstance(v, (dict, list)):
                r = Adw.ActionRow(title=k, subtitle="[table] — edit in the .toml")
                r.set_sensitive(False)
                grp.add(r)
                continue
            er = Adw.EntryRow(title=k)
            er.set_text(str(v))
            er.connect("changed", lambda e, key=k: self._set_opt(name, key, e.get_text()))
            rm = Gtk.Button(icon_name="user-trash-symbolic", valign=Gtk.Align.CENTER)
            rm.add_css_class("flat")
            rm.connect("clicked", lambda _b, key=k: (opts.pop(key, None), self.on_change(),
                                                     dlg.close(), self._edit_options(name)))
            er.add_suffix(rm)
            grp.add(er)

        add = Adw.EntryRow(title="+ new option key")
        add.connect("entry-activated", lambda e: (
            opts.setdefault(e.get_text().strip(), "") if e.get_text().strip() else None,
            self.on_change(), dlg.close(), self._edit_options(name)))
        grp.add(add)

        page.add(grp)
        dlg.add(page)
        dlg.connect("closed", lambda *_: self._build())
        dlg.present(self.get_root())

    def _set_opt(self, name, key, text):
        opts = self.s["modules"][name]
        opts[key] = _coerce(opts.get(key, ""), text)
        self.on_change()
