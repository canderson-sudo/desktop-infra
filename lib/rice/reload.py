"""Live-reload helpers. Every call is a no-op-safe subprocess; callers guard
on env.DRY_RUN where the old script did."""
import glob
import subprocess

from . import env


def _run(*args):
    subprocess.run(list(args), capture_output=True)


def kitty_push(conf_path):
    for sock in glob.glob("/tmp/kitty-*"):
        _run("kitty", "@", "--to", f"unix:{sock}", "set-colors", "--all", "-c", conf_path)


def waybar_restart():
    _run("systemctl", "--user", "restart", "waybar")


def dunst_reload():
    _run("dunstctl", "reload")


def hypr_reload():
    _run("hyprctl", "reload")


def hyprpaper(dst_dp1, dst_hdmi):
    _run("hyprctl", "hyprpaper", "preload", dst_dp1)
    _run("hyprctl", "hyprpaper", "preload", dst_hdmi)
    _run("hyprctl", "hyprpaper", "wallpaper", f"DP-1,{dst_dp1}")
    _run("hyprctl", "hyprpaper", "wallpaper", f"HDMI-A-1,{dst_hdmi}")


def hud_reload():
    """Nudge system-hud.py to re-read its spec now instead of on its 5s
    tick. Best-effort: no HUD running -> pkill exits non-zero, ignored."""
    _run("pkill", "-USR1", "-f", "hypr/scripts/system-hud.py")


def notify(msg):
    _run("notify-send", "-a", "Theme", msg)


def reload_all():
    if env.DRY_RUN:
        return
    waybar_restart()
    dunst_reload()
    hypr_reload()
