import copy
import os
import shutil

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, Gio  # noqa: E402

from .ricelib import themes, apply, color, extract
from . import pixels
from .swatches import SwatchGrid, RoleEditor

PREVIEW_TIMEOUT = 20
CONTRAST_PAIRS = [("foreground", "background", "text"),
                  ("accent", "background", "accent"),
                  ("muted", "background", "muted"),
                  ("foreground", "color0", "fg/c0")]


class ThemeEditWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Rice Theme Editor",
                         default_width=720, default_height=880)
        self.themes = themes.list_themes()
        self.theme = themes.current_theme() or (self.themes[0] if self.themes else "")
        self.palette = {}
        self.pristine = {}
        self.locked = set()
        self.wallpaper_path = None
        self._token = None
        self._backup = None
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
        self.dd.connect("notify::selected", self._on_theme_changed)
        hb.pack_start(self.dd)
        newb = Gtk.Button(icon_name="list-add-symbolic", tooltip_text="New theme")
        newb.connect("clicked", lambda *_: self._new_theme())
        hb.pack_start(newb)

        self.apply_btn = Gtk.Button(label="Apply")
        self.apply_btn.add_css_class("suggested-action")
        self.apply_btn.connect("clicked", lambda *_: self._apply())
        hb.pack_end(self.apply_btn)
        self.try_btn = Gtk.Button(label="Try")
        self.try_btn.add_css_class("flat")
        self.try_btn.connect("clicked", lambda *_: self._try())
        hb.pack_end(self.try_btn)
        self.reset_btn = Gtk.Button(label="Revert edits")
        self.reset_btn.add_css_class("flat")
        self.reset_btn.connect("clicked", lambda *_: self._reset())
        hb.pack_end(self.reset_btn)

        self.banner = Adw.Banner(revealed=False, button_label="Keep")
        tv.add_top_bar(self.banner)
        self.banner.connect("button-clicked", lambda *_: self._keep())
        sc = Gtk.ShortcutController()
        sc.add_shortcut(Gtk.Shortcut.new(
            Gtk.ShortcutTrigger.parse_string("Escape"),
            Gtk.CallbackAction.new(lambda *_: self._revert() or True)))
        self.add_controller(sc)

        # ---- body ----
        scroller = Gtk.ScrolledWindow(hexpand=True, vexpand=True)
        tv.set_content(scroller)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16,
                       margin_top=16, margin_bottom=24, margin_start=16, margin_end=16)
        scroller.set_child(body)

        wpbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.pic = Gtk.Picture(content_fit=Gtk.ContentFit.COVER, height_request=200)
        self.pic.add_css_class("card")
        click = Gtk.GestureClick()
        click.connect("pressed", self._on_wallpaper_click)
        self.pic.add_controller(click)
        wpbox.append(self.pic)
        wprow = Gtk.Box(spacing=8)
        b1 = Gtk.Button(label="Load image…")
        b1.connect("clicked", lambda *_: self._load_image())
        b2 = Gtk.Button(label="Extract palette")
        b2.add_css_class("suggested-action")
        b2.connect("clicked", lambda *_: self._extract())
        self.hint = Gtk.Label(label="Select a swatch, then click the image to sample.", xalign=0)
        self.hint.add_css_class("dim-label")
        self.hint.add_css_class("caption")
        wprow.append(b1)
        wprow.append(b2)
        wprow.append(self.hint)
        wpbox.append(wprow)
        body.append(wpbox)

        self.contrast = Gtk.Box(spacing=14)
        body.append(self.contrast)

        self.grid = SwatchGrid(self._on_role_selected)
        body.append(self.grid)

        self.editor = RoleEditor(self._on_role_edited)
        self.editor.set_visible(False)
        self.editor.add_css_class("card")
        self.editor.set_property("margin-top", 6)
        for pad in ("margin-start", "margin-end", "margin-top", "margin-bottom"):
            self.editor.set_property(pad, 12)
        body.append(self.editor)

        if not self.themes:
            for w in (self.apply_btn, self.try_btn, self.reset_btn, self.dd, newb, b2):
                w.set_sensitive(False)
            return
        self._load_theme()

    # ---------------------------------------------------------- loading ---
    def _load_theme(self):
        self.palette = themes.load_palette(self.theme)
        self.palette.setdefault("colors", {})
        self.pristine = copy.deepcopy(self.palette)
        self.locked = set()
        wp = self.palette.get("wallpaper", {}).get("dp1", "wallpaper-dp1.jpg")
        cand = os.path.join(themes.theme_dir(self.theme), wp)
        self.wallpaper_path = cand if os.path.exists(cand) else None
        self._refresh_image()
        self.grid.set_palette(self.palette["colors"])
        self.editor.set_visible(False)
        self._refresh_contrast()
        self._sync()

    def _refresh_image(self):
        if self.wallpaper_path and os.path.exists(self.wallpaper_path):
            self.pic.set_filename(self.wallpaper_path)
        else:
            self.pic.set_paintable(None)

    # ----------------------------------------------------------- state ----
    def _colors(self):
        return self.palette["colors"]

    def _dirty(self):
        return self.palette != self.pristine

    def _previewing(self):
        return self._token is not None

    def _sync(self):
        e = not self._previewing()
        self.apply_btn.set_sensitive(e and self._dirty())
        self.try_btn.set_sensitive(e and self._dirty())
        self.reset_btn.set_sensitive(e and self._dirty())
        self.dd.set_sensitive(e)

    def _toast(self, s):
        self.toasts.add_toast(Adw.Toast.new(s))

    # -------------------------------------------------------- contrast ----
    def _refresh_contrast(self):
        while (c := self.contrast.get_first_child()):
            self.contrast.remove(c)
        cols = self._colors()
        for a, b, label in CONTRAST_PAIRS:
            if a not in cols or b not in cols:
                continue
            ratio = color.contrast_ratio(cols[a], cols[b])
            lvl = color.wcag_level(ratio)
            chip = Gtk.Label(label=f"{label} {ratio}  {lvl}")
            chip.add_css_class("caption")
            chip.add_css_class("success" if lvl != "fail" else "error")
            self.contrast.append(chip)

    # ------------------------------------------------------- role edits ---
    def _on_role_selected(self, role):
        self.editor.set_visible(True)
        self.editor.load(role, self._colors().get(role, "#000000"), role in self.locked)

    def _on_role_edited(self, role, hexv):
        self._colors()[role] = hexv
        if self.editor.is_locked():
            self.locked.add(role)
        else:
            self.locked.discard(role)
        self.grid.update_role(role, hexv)
        self._refresh_contrast()
        self._sync()

    # ------------------------------------------------------- wallpaper ---
    def _load_image(self):
        dlg = Gtk.FileDialog(title="Choose a wallpaper")
        f = Gtk.FileFilter()
        f.set_name("Images")
        for m in ("image/jpeg", "image/png", "image/webp"):
            f.add_mime_type(m)
        dlg.set_default_filter(f)

        def done(d, res):
            try:
                gfile = d.open_finish(res)
            except GLib.Error:
                return
            self.wallpaper_path = gfile.get_path()
            self._refresh_image()
            self._toast("Loaded — hit Extract palette")

        dlg.open(self, None, done)

    def _extract(self):
        if not self.wallpaper_path or not os.path.exists(self.wallpaper_path):
            self._toast("No image to extract from")
            return
        px, _ = pixels.load_rgb(self.wallpaper_path)
        roles = extract.assign_roles(extract.dominant(px, 8), px)
        for role, hexv in roles.items():
            if role in self.locked:
                continue
            self._colors()[role] = hexv
        self.grid.set_palette(self._colors())
        self.editor.set_visible(False)
        self._refresh_contrast()
        self._sync()
        self._toast(f"Extracted {len(roles)} colours" +
                    (f" ({len(self.locked)} locked, kept)" if self.locked else ""))

    def _on_wallpaper_click(self, gesture, _n, x, y):
        if not (self.wallpaper_path and self.editor.get_visible()):
            return
        w = self.pic.get_width() or 1
        h = self.pic.get_height() or 1
        rgb = pixels.sample_at(self.wallpaper_path, x / w, y / h)
        self.editor.set_external(color.rgb_to_hex(rgb))

    # ---------------------------------------------------------- actions ---
    def _merge_out(self):
        """Palette to write: edited colours + preserved font_mono/others."""
        out = copy.deepcopy(self.palette)
        base_cols = self.pristine.get("colors", {})
        for k, v in base_cols.items():
            out["colors"].setdefault(k, v)
        return out

    def _stage_wallpaper(self):
        """If the user loaded an outside image, copy it into the theme dir."""
        if not self.wallpaper_path:
            return
        tgt = os.path.join(themes.theme_dir(self.theme), "wallpaper-dp1.jpg")
        if os.path.abspath(self.wallpaper_path) != os.path.abspath(tgt):
            shutil.copyfile(self.wallpaper_path, tgt)
            self.palette.setdefault("wallpaper", {})["dp1"] = "wallpaper-dp1.jpg"
            self.palette["wallpaper"].setdefault("hdmi", "wallpaper-hdmi.jpg")
            self.wallpaper_path = tgt

    def _apply(self):
        self._stage_wallpaper()
        themes.save_palette(self.theme, self._merge_out())
        if apply.apply_theme(self.theme):
            self._toast("Apply failed — see terminal")
            return
        self.pristine = copy.deepcopy(self.palette)
        self._toast(f"Applied to {self.theme}")
        self._sync()

    def _try(self):
        p = themes.theme_dir(self.theme) + "/palette.toml"
        self._backup = open(p).read()
        self._stage_wallpaper()
        themes.save_palette(self.theme, self._merge_out())
        token, errs = apply.preview(self.theme)
        if token is None:
            with open(p, "w") as f:
                f.write(self._backup)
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
        self.pristine = copy.deepcopy(self.palette)
        self._end_preview()
        self._toast("Kept")

    def _revert(self):
        if not self._previewing():
            return False
        apply.revert(self._token)
        if self._backup is not None:
            with open(themes.theme_dir(self.theme) + "/palette.toml", "w") as f:
                f.write(self._backup)
            self._backup = None
        self._end_preview()
        self._toast("Reverted")
        return False

    def _end_preview(self):
        if self._timeout_id:
            GLib.source_remove(self._timeout_id)
            self._timeout_id = 0
        self._token = None
        self.banner.set_revealed(False)
        self._sync()

    def _reset(self):
        self.palette = copy.deepcopy(self.pristine)
        self.locked = set()
        self.grid.set_palette(self._colors())
        self.editor.set_visible(False)
        self._refresh_contrast()
        self._sync()

    # ------------------------------------------------------ theme mgmt ---
    def _on_theme_changed(self, dd, _p):
        i = dd.get_selected()
        if i < 0 or i >= len(self.themes) or self.themes[i] == self.theme:
            return
        if self._previewing():
            dd.set_selected(self.themes.index(self.theme))
            return
        if self._dirty():
            d = Adw.AlertDialog(heading="Discard edits?",
                                body=f"Unsaved colour edits to {self.theme}.")
            d.add_response("cancel", "Cancel")
            d.add_response("discard", "Discard")
            d.set_response_appearance("discard", Adw.ResponseAppearance.DESTRUCTIVE)

            def done(dl, res):
                if dl.choose_finish(res) == "discard":
                    self.theme = self.themes[i]
                    self._load_theme()
                else:
                    dd.set_selected(self.themes.index(self.theme))
            d.choose(self, None, done)
            return
        self.theme = self.themes[i]
        self._load_theme()

    def _new_theme(self):
        d = Adw.AlertDialog(heading="New theme", body="Folder name in rice-themes/")
        entry = Gtk.Entry(placeholder_text="e.g. nord")
        d.set_extra_child(entry)
        d.add_response("cancel", "Cancel")
        d.add_response("create", "Create")
        d.set_response_appearance("create", Adw.ResponseAppearance.SUGGESTED)
        d.set_default_response("create")

        def done(dl, res):
            if dl.choose_finish(res) != "create":
                return
            name = "".join(c for c in entry.get_text().strip().lower()
                           if c.isalnum() or c in "-_")
            if not name or name in self.themes:
                self._toast("Bad or existing name")
                return
            themes.create_theme(name)
            seed = copy.deepcopy(self.palette)
            seed.setdefault("meta", {})["name"] = name.capitalize()
            themes.save_palette(name, seed)
            for src in ("wallpaper-dp1.jpg", "wallpaper-hdmi.jpg"):
                s = os.path.join(themes.theme_dir(self.theme), src)
                if os.path.exists(s):
                    shutil.copyfile(s, os.path.join(themes.theme_dir(name), src))
            self.themes = themes.list_themes()
            self.dd.set_model(Gtk.StringList.new(self.themes))
            self.dd.set_selected(self.themes.index(name))
            self.theme = name
            self._load_theme()
            self._toast(f"Created {name} — load a wallpaper and Extract")

        d.choose(self, None, done)
