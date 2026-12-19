import copy
import os

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib  # noqa: E402

from .ricelib import themes, apply
from .pages import look_feel
from .pages.waybar import WaybarPage
from .pages.hud import HudPage

PREVIEW_TIMEOUT = 20  # seconds before an un-kept preview auto-reverts

# stack child name -> settings kind, in tab order
PAGES = [("look_feel", "hypr", look_feel.TITLE, look_feel.ICON),
         ("waybar", "waybar", "Waybar", "view-list-symbolic"),
         ("hud", "hud", "HUD", "utilities-system-monitor-symbolic")]
KINDS = [k for _, k, _, _ in PAGES]


def _make_page(kind, settings, on_change):
    if kind == "hypr":
        return look_feel.build(settings, on_change)
    if kind == "waybar":
        return WaybarPage(settings, on_change)
    return HudPage(settings, on_change)


class RiceConfigWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Rice Config",
                         default_width=600, default_height=800)

        self.themes = themes.list_themes()
        self.theme = themes.current_theme() or (self.themes[0] if self.themes else "")
        self.settings = {}      # kind -> effective dict (edited in place)
        self.pristine = {}      # kind -> deep copy as loaded
        self._token = None
        self._backups = None    # kind -> (existed: bool, text: str)
        self._timeout_id = 0

        self.toasts = Adw.ToastOverlay()
        self.set_content(self.toasts)
        tv = Adw.ToolbarView()
        self.toasts.set_child(tv)
        hb = Adw.HeaderBar()
        tv.add_top_bar(hb)

        self.dd = Gtk.DropDown.new_from_strings(self.themes or ["(no themes)"])
        if self.theme in self.themes:
            self.dd.set_selected(self.themes.index(self.theme))
        self.dd.set_tooltip_text("Theme being edited")
        self.dd.connect("notify::selected", self._on_theme_changed)
        hb.pack_start(self.dd)

        self.apply_btn = Gtk.Button(label="Apply")
        self.apply_btn.add_css_class("suggested-action")
        self.apply_btn.connect("clicked", lambda *_: self._apply())
        hb.pack_end(self.apply_btn)

        self.try_btn = Gtk.Button(label="Try")
        self.try_btn.add_css_class("flat")
        self.try_btn.set_tooltip_text(f"Apply live for {PREVIEW_TIMEOUT}s, then keep or revert")
        self.try_btn.connect("clicked", lambda *_: self._try())
        hb.pack_end(self.try_btn)

        self.reset_btn = Gtk.Button(label="Reset page")
        self.reset_btn.add_css_class("flat")
        self.reset_btn.set_tooltip_text("Drop this theme's overrides for the visible page")
        self.reset_btn.connect("clicked", lambda *_: self._reset_page())
        hb.pack_end(self.reset_btn)

        self.banner = Adw.Banner(revealed=False, button_label="Keep")
        tv.add_top_bar(self.banner)
        self.banner.connect("button-clicked", lambda *_: self._keep())
        sc = Gtk.ShortcutController()
        sc.add_shortcut(Gtk.Shortcut.new(
            Gtk.ShortcutTrigger.parse_string("Escape"),
            Gtk.CallbackAction.new(lambda *_: self._revert() or True)))
        self.add_controller(sc)

        self.stack = Adw.ViewStack()
        self.stack.connect("notify::visible-child-name", lambda *_: self._sync())
        switcher = Adw.ViewSwitcher(stack=self.stack,
                                    policy=Adw.ViewSwitcherPolicy.WIDE)
        hb.set_title_widget(switcher)
        tv.set_content(self.stack)

        if not self.themes:
            self.stack.add_titled(
                Adw.StatusPage(title="No themes", icon_name="dialog-warning-symbolic",
                               description="Nothing in rice-themes/ to edit."),
                "empty", "Empty")
            for w in (self.apply_btn, self.try_btn, self.reset_btn, self.dd):
                w.set_sensitive(False)
            return

        self._load_theme()

    # ---------------------------------------------------------- loading ---
    def _load_theme(self):
        for kind in KINDS:
            self.settings[kind] = themes.load_settings(self.theme, kind)
            self.pristine[kind] = copy.deepcopy(self.settings[kind])
        self._build_pages()
        self._sync()

    def _build_pages(self):
        keep = self.stack.get_visible_child_name()
        for name, *_ in PAGES:
            old = self.stack.get_child_by_name(name)
            if old:
                self.stack.remove(old)
        for name, kind, title, icon in PAGES:
            page = _make_page(kind, self.settings[kind], self._on_edit)
            self.stack.add_titled(page, name, title).set_icon_name(icon)
        names = [n for n, *_ in PAGES]
        self.stack.set_visible_child_name(keep if keep in names else names[0])

    def _rebuild_page(self, kind):
        name, _, title, icon = next(p for p in PAGES if p[1] == kind)
        old = self.stack.get_child_by_name(name)
        if old:
            self.stack.remove(old)
        page = _make_page(kind, self.settings[kind], self._on_edit)
        self.stack.add_titled(page, name, title).set_icon_name(icon)
        self.stack.set_visible_child_name(name)

    # ----------------------------------------------------------- state ----
    def _current_kind(self):
        name = self.stack.get_visible_child_name()
        return next((k for n, k, *_ in PAGES if n == name), KINDS[0])

    def _dirty_kinds(self):
        return [k for k in KINDS if self.settings.get(k) != self.pristine.get(k)]

    def _dirty(self):
        return bool(self._dirty_kinds())

    def _has_override(self):
        k = self._current_kind()
        return self.settings.get(k) != themes.base_settings(k)

    def _previewing(self):
        return self._token is not None

    def _on_edit(self):
        self._sync()

    def _sync(self):
        editable = not self._previewing()
        self.apply_btn.set_sensitive(editable and self._dirty())
        self.try_btn.set_sensitive(editable and self._dirty())
        self.reset_btn.set_sensitive(editable and self._has_override())
        self.dd.set_sensitive(editable)

    def _toast(self, text):
        self.toasts.add_toast(Adw.Toast.new(text))

    # -------------------------------------------------------- save/apply --
    def _save_dirty(self):
        for k in self._dirty_kinds():
            themes.save_settings(self.theme, k, self.settings[k])

    def _apply(self):
        self._save_dirty()
        if apply.apply_theme(self.theme):
            self._toast("Apply failed — see terminal")
            return
        for k in KINDS:
            self.pristine[k] = copy.deepcopy(self.settings[k])
        self._toast(f"Applied to {self.theme}")
        self._sync()

    def _try(self):
        self._backups = {}
        for k in KINDS:
            p = themes.settings_path(self.theme, k)
            self._backups[k] = (os.path.exists(p),
                                open(p).read() if os.path.exists(p) else "")
        self._save_dirty()
        token, errs = apply.preview(self.theme)
        if token is None:
            self._restore_backups()
            self._toast("Preview failed: " + "; ".join(errs))
            return
        self._token = token
        self.banner.set_title(f"Previewing {self.theme} — Esc to revert")
        self.banner.set_revealed(True)
        self._timeout_id = GLib.timeout_add_seconds(PREVIEW_TIMEOUT, self._revert)
        self._sync()

    def _keep(self):
        if not self._previewing():
            return
        apply.commit(self._token)
        for k in KINDS:
            self.pristine[k] = copy.deepcopy(self.settings[k])
        self._end_preview()
        self._toast("Kept")

    def _revert(self):
        if not self._previewing():
            return False
        apply.revert(self._token)
        self._restore_backups()
        self._end_preview()
        self._toast("Reverted")
        return False

    def _restore_backups(self):
        if not self._backups:
            return
        for k, (existed, text) in self._backups.items():
            p = themes.settings_path(self.theme, k)
            if existed:
                with open(p, "w") as f:
                    f.write(text)
            elif os.path.exists(p):
                os.remove(p)
        self._backups = None

    def _end_preview(self):
        if self._timeout_id:
            GLib.source_remove(self._timeout_id)
            self._timeout_id = 0
        self._token = None
        self.banner.set_revealed(False)
        self._sync()

    def _reset_page(self):
        k = self._current_kind()
        self.settings[k] = copy.deepcopy(themes.base_settings(k))
        self._rebuild_page(k)
        self._sync()
        self._toast(f"{k} reset to base — Apply to save")

    # ------------------------------------------------------ theme switch --
    def _on_theme_changed(self, dd, _p):
        idx = dd.get_selected()
        if idx < 0 or idx >= len(self.themes):
            return
        new = self.themes[idx]
        if new == self.theme:
            return
        if self._previewing():
            dd.set_selected(self.themes.index(self.theme))
            self._toast("Finish the preview first")
            return
        if self._dirty():
            self._confirm_discard(new, dd)
            return
        self.theme = new
        self._load_theme()

    def _confirm_discard(self, new, dd):
        dlg = Adw.AlertDialog(heading="Discard changes?",
                              body=f"Unsaved edits to {self.theme} on: "
                                   + ", ".join(self._dirty_kinds()))
        dlg.add_response("cancel", "Cancel")
        dlg.add_response("discard", "Discard")
        dlg.set_response_appearance("discard", Adw.ResponseAppearance.DESTRUCTIVE)
        dlg.set_default_response("cancel")
        dlg.set_close_response("cancel")

        def done(d, res):
            if d.choose_finish(res) == "discard":
                self.theme = new
                self._load_theme()
            else:
                dd.set_selected(self.themes.index(self.theme))

        dlg.choose(self, None, done)
