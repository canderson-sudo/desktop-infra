"""Pre-apply snapshot + rollback. Every file the engine may overwrite is
copied to STATE/snapshot/ so a failed or unwanted apply reverts with one
command."""
import datetime
import os
import shutil

from . import env, reload

# Paths relative to env.OUT.
MANAGED_FILES = [
    ".config/kitty/kitty.conf",
    ".config/waybar/config.jsonc",
    ".config/waybar/style.css",
    ".config/dunst/dunstrc",
    ".config/fastfetch/config.jsonc",
    ".config/hypr/theme-current.lua",
    ".config/hypr/theme-hypr.lua",
    ".config/hypr/theme-current",
    ".config/hypr/hyprlock.conf",
    ".config/vesktop/settings/quickCss.css",
    ".config/wlogout/style.css",
    ".config/kdeglobals",
    ".config/gtk-3.0/gtk.css",
    ".config/gtk-4.0/gtk.css",
    ".config/mozilla/firefox/rpkoe2dn.default-release/chrome/userChrome.css",
    "Pictures/wallpapers/current-dp1.jpg",
    "Pictures/wallpapers/current-hdmi.jpg",
]


def _snap_dir(dest=None):
    return dest or f"{env.STATE}/snapshot"


def snapshot(dest=None):
    """Copy every existing managed file into `dest` (default STATE/snapshot).
    A named dest is how preview() keeps a per-token restore point."""
    snap = _snap_dir(dest)
    if os.path.isdir(snap):
        shutil.rmtree(snap)
    os.makedirs(snap, exist_ok=True)
    manifest = []
    for rel in MANAGED_FILES:
        src = f"{env.OUT}/{rel}"
        if os.path.exists(src):
            dst = f"{snap}/{rel}"
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            manifest.append(rel)
    with open(f"{snap}/.manifest", "w") as f:
        f.write("\n".join(manifest) + "\n")
    with open(f"{snap}/.taken", "w") as f:
        f.write(datetime.datetime.now().isoformat() + "\n")


def rollback(src=None, do_reload=True, quiet=False):
    snap = _snap_dir(src)
    man = f"{snap}/.manifest"
    if not os.path.exists(man):
        if not quiet:
            print("no snapshot to roll back to")
        return 1
    with open(man) as f:
        rels = [l.strip() for l in f if l.strip()]
    for rel in rels:
        s, dst = f"{snap}/{rel}", f"{env.OUT}/{rel}"
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(s, dst)
    if not quiet:
        print(f"restored {len(rels)} file(s) from snapshot taken "
              f"{open(f'{snap}/.taken').read().strip()}")
    if do_reload and not env.DRY_RUN:
        reload.reload_all()
    return 0
