#!/usr/bin/env python3
"""System-status HUD as a real wlr-layer-shell surface (layer=BOTTOM).

Layout is now data-driven: it renders the row list from
rice-themes/_base/hud.toml deep-merged with the active theme's hud.toml
(rice-config edits the rows, rice-theme-edit edits the header text). A
`theme-set.py` switch is picked up on the next 5s tick; SIGUSR1 forces an
immediate spec + redraw so the GUI apps get live preview
(`kill -USR1 $(pgrep -f system-hud)`). GLib's unix signal source rejects
realtime signals, hence SIGUSR1 rather than SIGRTMIN.

The surface sits at BOTTOM: guaranteed above the wallpaper (BACKGROUND) and
below every normal window, no z-order fighting, wallpaper file never touched.
"""
import os
import signal
import socket
import subprocess
import sys
import time
import tomllib

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gtk, GLib, GtkLayerShell, Gdk  # noqa: E402
import cairo  # noqa: E402

HOME = os.path.expanduser("~")
STATE = "/tmp/wallpaper-hud-net.state"
THEME_CURRENT = f"{HOME}/.config/hypr/theme-current"
THEMES_DIR = os.environ.get("RICE_THEMES_DIR", f"{HOME}/.config/rice-themes")

DEFAULT_W = 340


# --------------------------------------------------------------- helpers ---

def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout.strip()


def _deep_merge(base, over):
    if not isinstance(base, dict) or not isinstance(over, dict):
        return over
    out = dict(base)
    for k, v in over.items():
        out[k] = _deep_merge(out[k], v) if k in out and isinstance(out[k], dict) else v
    return out


def current_theme():
    if os.path.exists(THEME_CURRENT):
        with open(THEME_CURRENT) as f:
            return f.read().strip() or "arasaka"
    return "arasaka"


def load_theme_and_spec():
    name = current_theme()
    with open(f"{THEMES_DIR}/{name}/palette.toml", "rb") as f:
        pal = tomllib.load(f)
    c = pal["colors"]
    meta = pal.get("meta", {})

    def _toml(path):
        if not os.path.exists(path):
            return {}
        with open(path, "rb") as f:
            return tomllib.load(f)

    spec = _deep_merge(_toml(f"{THEMES_DIR}/_base/hud.toml"),
                       _toml(f"{THEMES_DIR}/{name}/hud.toml"))

    font = c.get("font_mono", "Hack Nerd Font Mono")
    theme = {
        "NAME": (spec.get("header") or meta.get("name", name)).upper(),
        "SUBTITLE": spec.get("subtitle") or meta.get("subtitle", "SYSTEM STATUS"),
        "ACCENT": hex_to_rgb(c["accent"]),
        "ACCENT_DEEP": hex_to_rgb(c["accent_deep"]),
        "CHROME": hex_to_rgb(c["chrome"]),
        "TEXT": hex_to_rgb(c["foreground"]),
        "DIM": hex_to_rgb(c["dim"]),
        "MUTED": hex_to_rgb(c["muted"]),
        "PANEL": hex_to_rgb(c["color0"]) + (0.72,),
        "FONT_REG": font,
        "FONT_BOLD": f"{font} Bold",
    }
    rows = spec.get("row", [])
    width = int(spec.get("width", DEFAULT_W))
    corner = spec.get("corner", "top-right")
    return theme, rows, width, corner


# ----------------------------------------------------------- stat sources --

def cpu_percent():
    def read():
        with open("/proc/stat") as f:
            parts = f.readline().split()[1:8]
        vals = list(map(int, parts))
        idle = vals[3] + vals[4]
        return idle, sum(vals)

    i1, t1 = read()
    time.sleep(0.15)
    i2, t2 = read()
    dt, di = t2 - t1, i2 - i1
    return 0 if dt <= 0 else round(100 * (dt - di) / dt)


def mem_stats():
    info = {}
    with open("/proc/meminfo") as f:
        for line in f:
            k, v = line.split(":")
            info[k] = int(v.strip().split()[0])
    total, avail = info["MemTotal"], info["MemAvailable"]
    used = total - avail
    return round(100 * used / total), used / 1048576, total / 1048576


def disk_stats():
    st = os.statvfs("/")
    total = st.f_blocks * st.f_frsize
    free = st.f_bavail * st.f_frsize
    used = total - free
    return round(100 * used / total), used / (1024 ** 3), total / (1024 ** 3)


def iface():
    toks = sh("ip route get 1.1.1.1").split()
    for tok, nxt in zip(toks, toks[1:]):
        if tok == "dev":
            return nxt
    return "eth0"


def net_rates(dev):
    now = time.time()
    try:
        with open(f"/sys/class/net/{dev}/statistics/rx_bytes") as f:
            rx = int(f.read())
        with open(f"/sys/class/net/{dev}/statistics/tx_bytes") as f:
            tx = int(f.read())
    except FileNotFoundError:
        return 0, 0
    prev_rx, prev_tx, prev_t = rx, tx, now
    if os.path.exists(STATE):
        try:
            with open(STATE) as f:
                prev_rx, prev_tx, prev_t = map(float, f.read().split())
        except Exception:
            pass
    with open(STATE, "w") as f:
        f.write(f"{rx} {tx} {now}")
    dt = max(now - prev_t, 0.1)
    return max((rx - prev_rx) / dt, 0), max((tx - prev_tx) / dt, 0)


def human_rate(bps):
    if bps > 1024 * 1024:
        return f"{bps / 1024 / 1024:.1f} MB/s"
    return f"{bps / 1024:.0f} KB/s"


def uptime_str():
    with open("/proc/uptime") as f:
        secs = int(float(f.read().split()[0]))
    d, rem = divmod(secs, 86400)
    h, rem = divmod(rem, 3600)
    m, _ = divmod(rem, 60)
    return f"{d}d {h}h {m}m" if d else f"{h}h {m}m"


def gpu_percent():
    out = sh("nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits")
    try:
        return int(out.splitlines()[0])
    except (ValueError, IndexError):
        return None


def temp_c():
    for base in ("/sys/class/hwmon",):
        try:
            for d in sorted(os.listdir(base)):
                p = f"{base}/{d}/temp1_input"
                if os.path.exists(p):
                    with open(p) as f:
                        return round(int(f.read()) / 1000)
        except FileNotFoundError:
            pass
    return None


def now_playing():
    return sh("playerctl metadata --format '{{artist}} - {{title}}' 2>/dev/null")


# ------------------------------------------------------------------ HUD ----

class Hud(Gtk.Window):
    PAD = 20

    def __init__(self):
        super().__init__()
        self.theme, self.rows, self.width, self.corner = load_theme_and_spec()
        self.stats = {}
        self.height = 300

        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.BOTTOM)
        GtkLayerShell.set_exclusive_zone(self, -1)
        self._anchor()

        display = Gdk.Display.get_default()
        for i in range(display.get_n_monitors()):
            mon = display.get_monitor(i)
            if "lenovo" in (mon.get_manufacturer() or "").lower():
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

        # Drawing goes on a child DrawingArea, never via set_app_paintable on
        # the layer-shell window itself — this Hyprland build reports
        # app_paintable alpha=0 windows as never composited.
        self.da = Gtk.DrawingArea()
        self.da.connect("draw", self.on_draw)
        self.add(self.da)
        self.connect("realize", self.on_realize)

        self.refresh_stats()
        self._resize()
        GLib.timeout_add_seconds(5, self.tick)
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGUSR1, self.on_reload)

    # -- layer-shell placement --
    def _anchor(self):
        vert, horiz = (self.corner.split("-") + ["top", "right"])[:2]
        E = GtkLayerShell.Edge
        for edge, on in ((E.TOP, vert == "top"), (E.BOTTOM, vert == "bottom"),
                         (E.LEFT, horiz == "left"), (E.RIGHT, horiz == "right")):
            GtkLayerShell.set_anchor(self, edge, on)
        GtkLayerShell.set_margin(self, E.TOP if vert == "top" else E.BOTTOM, 28)
        GtkLayerShell.set_margin(self, E.RIGHT if horiz == "right" else E.LEFT, 20)

    def on_realize(self, *_):
        self.get_window().input_shape_combine_region(cairo.Region(), 0, 0)

    # -- lifecycle --
    def refresh_stats(self):
        s = dict(host=socket.gethostname(), uptime=uptime_str())
        kinds = {r.get("kind") for r in self.rows}
        if "cpu" in kinds:
            s["cpu"] = cpu_percent()
        if "mem" in kinds:
            s["mem_pct"], s["mem_used"], s["mem_total"] = mem_stats()
        if "disk" in kinds:
            s["disk_pct"], s["disk_used"], s["disk_total"] = disk_stats()
        if "net" in kinds:
            down, up = net_rates(iface())
            s["down"], s["up"] = human_rate(down), human_rate(up)
        if "gpu" in kinds:
            s["gpu"] = gpu_percent()
        if "temp" in kinds:
            s["temp"] = temp_c()
        if "now_playing" in kinds:
            s["now_playing"] = now_playing()
        self.stats = s

    def tick(self):
        self.refresh_stats()
        self.da.queue_draw()
        return True

    def on_reload(self):
        self.theme, self.rows, self.width, self.corner = load_theme_and_spec()
        self._anchor()
        self.refresh_stats()
        self._resize()
        self.da.queue_draw()
        return True

    def _resize(self):
        self.height = max(self._measure(), 120)
        self.da.set_size_request(self.width, self.height)

    # -- drawing --
    def _measure(self):
        y = self._draw(None, measure=True)
        return int(y + self.PAD)

    def text(self, cr, x, y, s, color, font, size):
        if cr is None:
            return
        cr.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(size)
        cr.set_source_rgb(*color)
        cr.move_to(x, y)
        cr.show_text(s)

    def bar(self, cr, x, y, w, h, pct, color, dim):
        if cr is None:
            return
        cr.set_source_rgb(*dim)
        cr.rectangle(x, y, w, h)
        cr.fill()
        cr.set_source_rgb(*color)
        cr.rectangle(x, y, w * max(0, min(pct, 100)) / 100, h)
        cr.fill()

    def hline(self, cr, x, y, w, dim):
        if cr is None:
            return
        cr.set_source_rgb(*dim)
        cr.rectangle(x, y, w, 1)
        cr.fill()

    def on_draw(self, _widget, cr):
        cr.set_operator(cairo.OPERATOR_CLEAR)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        t = self.theme
        cr.set_source_rgba(*t["PANEL"])
        cr.rectangle(0, 0, self.width, self.height)
        cr.fill()
        self._draw(cr)
        return False

    def _draw(self, cr, measure=False):
        """Walk the row list, advancing y. Returns the final y. With cr=None
        (measure pass) nothing paints — used to size the surface."""
        t, s = self.theme, self.stats
        x0 = self.PAD
        pw = self.width - 2 * self.PAD
        valx = x0 + 96
        y = 34

        self.text(cr, x0, y, t["NAME"], t["ACCENT"], t["FONT_BOLD"], 20)
        y += 18
        self.text(cr, x0, y, t["SUBTITLE"], t["MUTED"], t["FONT_REG"], 11)
        y += 12
        self.hline(cr, x0, y, pw, t["DIM"])
        y += 22

        for row in self.rows:
            kind = row.get("kind")
            label = row.get("label", kind.upper() if kind else "")
            if kind == "rule":
                y += 6
                self.hline(cr, x0, y, pw, t["DIM"])
                y += 18
            elif kind in ("host", "uptime", "clock", "text", "cmd", "now_playing"):
                if kind == "clock":
                    val = time.strftime(row.get("format", "%H:%M"))
                elif kind == "text":
                    val = str(row.get("value", ""))
                elif kind == "cmd":
                    val = sh(row.get("cmd", "true"))
                else:
                    val = str(s.get(kind, ""))
                self.text(cr, x0, y, label, t["CHROME"], t["FONT_REG"], 12)
                self.text(cr, valx, y, val, t["TEXT"], t["FONT_REG"], 12)
                y += 20
            elif kind in ("cpu", "mem", "disk", "gpu", "temp"):
                color = t["ACCENT_DEEP"] if kind == "disk" else t["ACCENT"]
                if kind == "temp":
                    v = s.get("temp")
                    self.text(cr, x0, y, label, t["CHROME"], t["FONT_REG"], 12)
                    self.text(cr, valx, y, f"{v}°C" if v is not None else "n/a",
                              color, t["FONT_REG"], 12)
                    y += 20
                    continue
                pct = s.get("gpu") if kind == "gpu" else s.get(f"{kind}_pct" if kind in ("mem", "disk") else kind)
                pct = 0 if pct is None else pct
                self.text(cr, x0, y, label, t["CHROME"], t["FONT_REG"], 12)
                self.text(cr, x0 + pw - 34, y, f"{pct}%", color, t["FONT_REG"], 12)
                y += 8
                self.bar(cr, x0, y, pw, 7, pct, color, t["DIM"])
                y += 20
                if kind in ("mem", "disk"):
                    u, tot = s.get(f"{kind}_used", 0), s.get(f"{kind}_total", 0)
                    fmt = "{:.1f} / {:.1f} GiB" if kind == "mem" else "{:.0f} / {:.0f} GiB"
                    self.text(cr, x0, y, fmt.format(u, tot), t["MUTED"], t["FONT_REG"], 10)
                    y += 16
            elif kind == "net":
                self.text(cr, x0, y, f"{label} ↓", t["CHROME"], t["FONT_REG"], 12)
                self.text(cr, valx + 34, y, s.get("down", ""), t["TEXT"], t["FONT_REG"], 12)
                y += 18
                self.text(cr, x0, y, f"{label} ↑", t["CHROME"], t["FONT_REG"], 12)
                self.text(cr, valx + 34, y, s.get("up", ""), t["TEXT"], t["FONT_REG"], 12)
                y += 20
        return y


if __name__ == "__main__":
    try:
        win = Hud()
    except Exception as e:  # noqa: BLE001
        sys.stderr.write(f"system-hud: {e!r}\n")
        raise
    win.show_all()
    Gtk.main()
