"""HUD page — edits the theme's effective hud.toml (the wallpaper-corner
status panel drawn by system-hud.py).

rice-config owns `corner`, `width`, and the row list. `header` / `subtitle`
belong to the theme editor and are shown read-only here.
"""
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw  # noqa: E402

from ..fields import Fields

KIND = "hud"
TITLE = "HUD"
ICON = "utilities-system-monitor-symbolic"

CORNERS = ["top-right", "top-left", "bottom-right", "bottom-left"]
ROW_KINDS = ["host", "uptime", "clock", "cpu", "mem", "disk", "net",
             "gpu", "temp", "now_playing", "text", "cmd", "rule"]
# per-kind extra scalar fields beyond `label`
EXTRA = {"clock": ("format", "%H:%M"), "text": ("value", ""), "cmd": ("cmd", "true")}


class HudPage(Adw.PreferencesPage):
    def __init__(self, settings, on_change):
        super().__init__(title=TITLE, icon_name=ICON)
        self.s = settings
        self.on_change = on_change
        self.f = Fields(settings, on_change)
        self.s.setdefault("row", [])
        self._groups = []
        self._build()

    def reload(self, settings):
        self.s = settings
        self.f.reload(settings)
        self.s.setdefault("row", [])
        self._build()

    def _build(self):
        for g in self._groups:
            self.remove(g)
        self._groups = []

        layout = Adw.PreferencesGroup(title="Layout")
        layout.add(self.f.combo("Corner", ["corner"], CORNERS))
        layout.add(self.f.spin("Width", ["width"], 200, 640, 10))
        hdr = Adw.ActionRow(
            title="Header / subtitle",
            subtitle=f"{self.s.get('header') or '(theme name)'} — set in the theme editor")
        hdr.set_sensitive(False)
        layout.add(hdr)
        self._add(layout)

        rows = Adw.PreferencesGroup(title="Rows", description="Top to bottom on screen")
        rows.set_header_suffix(self._add_button())
        if not self.s["row"]:
            e = Adw.ActionRow(title="—", subtitle="no rows")
            e.set_sensitive(False)
            rows.add(e)
        for i, row in enumerate(self.s["row"]):
            rows.add(self._row_widget(i, row))
        self._add(rows)

    def _add(self, g):
        self.add(g)
        self._groups.append(g)

    # ------------------------------------------------------------- rows --
    def _btn(self, icon, tip, cb):
        b = Gtk.Button(icon_name=icon, tooltip_text=tip, valign=Gtk.Align.CENTER)
        b.add_css_class("flat")
        b.connect("clicked", cb)
        return b

    def _add_button(self):
        mb = Gtk.MenuButton(icon_name="list-add-symbolic", tooltip_text="Add a row",
                            valign=Gtk.Align.CENTER)
        mb.add_css_class("flat")
        pop = Gtk.Popover()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for k in ROW_KINDS:
            b = Gtk.Button(label=k)
            b.add_css_class("flat")
            b.set_halign(Gtk.Align.FILL)
            b.get_child().set_xalign(0)
            b.connect("clicked", lambda _b, kind=k: (pop.popdown(), self._add_row(kind)))
            box.append(b)
        pop.set_child(box)
        mb.set_popover(pop)
        return mb

    def _row_widget(self, idx, row):
        kind = row.get("kind", "text")
        label = row.get("label", "")
        extras = [f"{k}={row[k]}" for k in ("format", "value", "cmd") if k in row]
        subtitle = " · ".join(x for x in [label] + extras if x) or "—"
        w = Adw.ActionRow(title=kind, subtitle=subtitle if kind != "rule" else "divider")
        box = Gtk.Box(spacing=2, valign=Gtk.Align.CENTER)
        box.append(self._btn("go-up-symbolic", "Move up", lambda *_: self._reorder(idx, -1)))
        box.append(self._btn("go-down-symbolic", "Move down", lambda *_: self._reorder(idx, +1)))
        if kind != "rule":
            box.append(self._btn("document-edit-symbolic", "Edit", lambda *_: self._edit_row(idx)))
        box.append(self._btn("user-trash-symbolic", "Remove", lambda *_: self._remove(idx)))
        w.add_suffix(box)
        return w

    # ---------------------------------------------------------- actions --
    def _add_row(self, kind):
        row = {"kind": kind}
        if kind != "rule":
            row["label"] = kind.upper()
        if kind in EXTRA:
            row[EXTRA[kind][0]] = EXTRA[kind][1]
        self.s["row"].append(row)
        self.on_change()
        self._build()

    def _remove(self, idx):
        del self.s["row"][idx]
        self.on_change()
        self._build()

    def _reorder(self, idx, delta):
        j = idx + delta
        rows = self.s["row"]
        if 0 <= j < len(rows):
            rows[idx], rows[j] = rows[j], rows[idx]
            self.on_change()
            self._build()

    def _edit_row(self, idx):
        row = self.s["row"][idx]
        dlg = Adw.PreferencesDialog(title=f"Row {idx + 1}")
        page = Adw.PreferencesPage()
        grp = Adw.PreferencesGroup()

        kc = Adw.ComboRow(title="Kind", model=Gtk.StringList.new(ROW_KINDS))
        kc.set_selected(ROW_KINDS.index(row.get("kind", "text")))

        def kind_changed(c, _p):
            new = ROW_KINDS[c.get_selected()]
            row["kind"] = new
            for old_k in ("format", "value", "cmd"):
                row.pop(old_k, None)
            if new in EXTRA:
                row[EXTRA[new][0]] = EXTRA[new][1]
            self.on_change()
            dlg.close()
            self._edit_row(idx)

        kc.connect("notify::selected", kind_changed)
        grp.add(kc)

        if row.get("kind") != "rule":
            lr = Adw.EntryRow(title="Label")
            lr.set_text(str(row.get("label", "")))
            lr.connect("changed", lambda e: (row.__setitem__("label", e.get_text()), self.on_change()))
            grp.add(lr)
        for k in ("format", "value", "cmd"):
            if k in row:
                er = Adw.EntryRow(title=k)
                er.set_text(str(row[k]))
                er.connect("changed", lambda e, key=k: (row.__setitem__(key, e.get_text()), self.on_change()))
                grp.add(er)

        page.add(grp)
        dlg.add(page)
        dlg.connect("closed", lambda *_: self._build())
        dlg.present(self.get_root())
