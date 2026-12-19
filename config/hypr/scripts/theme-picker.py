#!/usr/bin/env python3
"""Visual theme picker — a horizontal filmstrip of theme previews.

Left/Right (or scroll/click) to browse, Enter or click a card to apply,
Escape to cancel. Previews are thumbnails generated from each theme's
wallpaper-dp1.jpg, cached under ~/.cache/rice-theme-previews/.
"""

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GtkLayerShell, GLib

import os
import subprocess
import tomllib
import cairo

HOME = os.path.expanduser("~")
THEMES_DIR = f"{HOME}/.config/rice-themes"
CURRENT_FILE = f"{HOME}/.config/hypr/theme-current"
CACHE_DIR = f"{HOME}/.cache/rice-theme-previews"

CARD_W, CARD_H = 220, 124
GAP = 40
WIN_W, WIN_H = 900, 260

os.makedirs(CACHE_DIR, exist_ok=True)


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def load_themes():
    themes = []
    for name in sorted(os.listdir(THEMES_DIR)):
        palette_path = f"{THEMES_DIR}/{name}/palette.toml"
        if not os.path.exists(palette_path):
            continue
        with open(palette_path, "rb") as f:
            data = tomllib.load(f)
        themes.append({
            "id": name,
            "name": data["meta"]["name"],
            "accent": hex_to_rgb(data["colors"]["accent"]),
            "background": hex_to_rgb(data["colors"]["background"]),
            "foreground": hex_to_rgb(data["colors"]["foreground"]),
            "wallpaper": f"{THEMES_DIR}/{name}/{data['wallpaper']['dp1']}",
        })
    return themes


def get_thumbnail(theme):
    cache_path = f"{CACHE_DIR}/{theme['id']}.png"
    src = theme["wallpaper"]
    if os.path.exists(cache_path) and os.path.getmtime(cache_path) >= os.path.getmtime(src):
        return GdkPixbuf.Pixbuf.new_from_file(cache_path)
    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(src, CARD_W, CARD_H, False)
    pixbuf.savev(cache_path, "png", [], [])
    return pixbuf


class Picker(Gtk.Window):
    def __init__(self):
        super().__init__()
        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.EXCLUSIVE)

        display = Gdk.Display.get_default()
        for i in range(display.get_n_monitors()):
            mon = display.get_monitor(i)
            if "lenovo" in (mon.get_manufacturer() or "").lower():
                GtkLayerShell.set_monitor(self, mon)
                break

        self.set_decorated(False)
        self.set_default_size(WIN_W, WIN_H)

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual:
            self.set_visual(visual)
        css = Gtk.CssProvider()
        css.load_from_data(b"window { background-color: rgba(0,0,0,0); }")
        Gtk.StyleContext.add_provider_for_screen(screen, css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        self.themes = load_themes()
        self.thumbs = {t["id"]: get_thumbnail(t) for t in self.themes}

        current = ""
        if os.path.exists(CURRENT_FILE):
            with open(CURRENT_FILE) as f:
                current = f.read().strip()
        ids = [t["id"] for t in self.themes]
        self.selected = ids.index(current) if current in ids else 0
        self.scroll_x = float(self.selected)
        self.target_x = float(self.selected)

        self.da = Gtk.DrawingArea()
        self.da.set_size_request(WIN_W, WIN_H)
        self.da.connect("draw", self.on_draw)
        self.add(self.da)

        self.set_events(self.get_events() | Gdk.EventMask.BUTTON_PRESS_MASK
                         | Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.KEY_PRESS_MASK)
        self.connect("key-press-event", self.on_key)
        self.connect("button-press-event", self.on_click)
        self.connect("scroll-event", self.on_scroll)

        GLib.timeout_add(16, self.animate)

    def move_selection(self, delta):
        self.selected = max(0, min(len(self.themes) - 1, self.selected + delta))
        self.target_x = float(self.selected)

    def apply_and_quit(self, idx):
        theme_id = self.themes[idx]["id"]
        subprocess.Popen(["python3", f"{HOME}/.config/hypr/scripts/theme-set.py", theme_id])
        Gtk.main_quit()

    def on_key(self, widget, event):
        if event.keyval == Gdk.KEY_Escape:
            Gtk.main_quit()
        elif event.keyval in (Gdk.KEY_Left, Gdk.KEY_h):
            self.move_selection(-1)
        elif event.keyval in (Gdk.KEY_Right, Gdk.KEY_l):
            self.move_selection(1)
        elif event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            self.apply_and_quit(self.selected)
        return True

    def on_scroll(self, widget, event):
        if event.direction == Gdk.ScrollDirection.UP:
            self.move_selection(-1)
        elif event.direction == Gdk.ScrollDirection.DOWN:
            self.move_selection(1)
        self.da.queue_draw()
        return True

    def on_click(self, widget, event):
        pitch = CARD_W + GAP
        center_x = WIN_W / 2
        for i, _t in enumerate(self.themes):
            card_x = center_x + (i - self.scroll_x) * pitch - CARD_W / 2
            if card_x <= event.x <= card_x + CARD_W and 40 <= event.y <= 40 + CARD_H:
                if i == self.selected:
                    self.apply_and_quit(i)
                else:
                    self.selected = i
                    self.target_x = float(i)
                break
        return True

    def animate(self):
        diff = self.target_x - self.scroll_x
        if abs(diff) > 0.001:
            self.scroll_x += diff * 0.25
            self.da.queue_draw()
        else:
            self.scroll_x = self.target_x
        return True

    def on_draw(self, widget, cr):
        cr.set_operator(cairo.OPERATOR_CLEAR)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)

        cr.set_source_rgba(0.02, 0.02, 0.02, 0.85)
        cr.rectangle(0, 0, WIN_W, WIN_H)
        cr.fill()

        pitch = CARD_W + GAP
        center_x = WIN_W / 2

        for i, t in enumerate(self.themes):
            card_x = center_x + (i - self.scroll_x) * pitch - CARD_W / 2
            if card_x + CARD_W < -20 or card_x > WIN_W + 20:
                continue

            selected = i == self.selected
            scale = 1.08 if selected else 1.0
            w, h = CARD_W * scale, CARD_H * scale
            x = card_x - (w - CARD_W) / 2
            y = 40 - (h - CARD_H) / 2

            cr.save()
            cr.translate(x, y)
            cr.rectangle(0, 0, w, h)
            cr.clip()
            cr.scale(w / self.thumbs[t["id"]].get_width(), h / self.thumbs[t["id"]].get_height())
            Gdk.cairo_set_source_pixbuf(cr, self.thumbs[t["id"]], 0, 0)
            cr.paint()
            cr.restore()

            cr.set_line_width(3 if selected else 1)
            cr.set_source_rgb(*(t["accent"] if selected else (0.3, 0.3, 0.3)))
            cr.rectangle(x, y, w, h)
            cr.stroke()

            cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL,
                                 cairo.FONT_WEIGHT_BOLD if selected else cairo.FONT_WEIGHT_NORMAL)
            cr.set_font_size(16 if selected else 13)
            extents = cr.text_extents(t["name"])
            cr.set_source_rgb(*(t["accent"] if selected else (0.6, 0.6, 0.6)))
            cr.move_to(card_x + CARD_W / 2 - extents.width / 2, 40 + CARD_H + 30)
            cr.show_text(t["name"])

        dot_y = WIN_H - 18
        total_w = len(self.themes) * 16
        dot_x0 = WIN_W / 2 - total_w / 2
        for i, t in enumerate(self.themes):
            cr.arc(dot_x0 + i * 16 + 8, dot_y, 3 if i == self.selected else 2, 0, 6.283)
            cr.set_source_rgb(*(t["accent"] if i == self.selected else (0.4, 0.4, 0.4)))
            cr.fill()

        return False


if __name__ == "__main__":
    win = Picker()
    win.show_all()
    Gtk.main()
