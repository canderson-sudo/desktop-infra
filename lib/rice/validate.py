"""Palette validation — runs before any write so a bad palette can't
half-apply (the 8-digit-hex -> waybar crash-loop class of bug)."""
import os
import re
import tomllib

from . import env

REQUIRED = {
    "meta": ["name", "subtitle"],
    "colors": (
        ["background", "foreground", "cursor", "selection_bg"]
        + [f"color{i}" for i in range(16)]
        + ["accent", "accent_deep", "dim", "muted", "chrome", "font_mono"]
    ),
    "hypr": [
        "active_border_1", "active_border_1_alpha",
        "active_border_2", "active_border_2_alpha", "active_border_angle",
        "inactive_border", "inactive_border_alpha", "shadow_color",
        "plugin_border", "plugin_border_alpha",
    ],
    "wallpaper": ["dp1", "hdmi"],
    "dunst": ["corner_radius", "icon_corner_radius", "progress_bar_corner_radius"],
    "fastfetch": ["ascii", "header", "flavor_label", "flavor_value"],
}

HEX6 = re.compile(r"^#[0-9a-fA-F]{6}$")
HEX2 = re.compile(r"^[0-9a-fA-F]{2}$")
BARE6 = re.compile(r"^[0-9a-fA-F]{6}$")
HEX8 = re.compile(r"^[0-9a-fA-F]{8}$")


def validate(name):
    """Return a list of human-readable problems with <name>'s palette.
    Empty list == valid. Never raises for a merely-bad palette."""
    errs = []
    path = f"{env.THEMES_DIR}/{name}/palette.toml"
    if not os.path.exists(path):
        return [f"{name}: no palette.toml"]
    try:
        with open(path, "rb") as f:
            p = tomllib.load(f)
    except tomllib.TOMLDecodeError as e:
        return [f"{name}: palette.toml is not valid TOML: {e}"]

    for section, keys in REQUIRED.items():
        if section not in p:
            errs.append(f"{name}: missing [{section}]")
            continue
        for k in keys:
            if k not in p[section]:
                errs.append(f"{name}: missing {section}.{k}")

    c = p.get("colors", {})
    for k, v in c.items():
        if k == "font_mono":
            continue
        if not isinstance(v, str) or not HEX6.match(v):
            errs.append(f"{name}: colors.{k} = {v!r} is not #rrggbb")

    h = p.get("hypr", {})
    for k in ("active_border_1", "active_border_2", "inactive_border", "plugin_border"):
        if k in h and not BARE6.match(str(h[k])):
            errs.append(f"{name}: hypr.{k} = {h[k]!r} must be bare rrggbb (no '#')")
    for k in ("active_border_1_alpha", "active_border_2_alpha", "inactive_border_alpha",
              "plugin_border_alpha"):
        if k in h and not HEX2.match(str(h[k])):
            errs.append(f"{name}: hypr.{k} = {h[k]!r} must be 2 hex digits")
    if "shadow_color" in h and not HEX8.match(str(h["shadow_color"])):
        errs.append(f"{name}: hypr.shadow_color = {h['shadow_color']!r} must be 8 hex digits (aarrggbb)")
    for k in ("active_border_angle", "rounding", "rounding_power"):
        if k in h and not isinstance(h[k], int):
            errs.append(f"{name}: hypr.{k} must be an integer")

    d = p.get("dunst", {})
    for k in ("corner_radius", "icon_corner_radius", "progress_bar_corner_radius"):
        if k in d and not isinstance(d[k], int):
            errs.append(f"{name}: dunst.{k} must be an integer")

    w = p.get("wallpaper", {})
    for k in ("dp1", "hdmi"):
        if k in w and not os.path.exists(f"{env.THEMES_DIR}/{name}/{w[k]}"):
            errs.append(f"{name}: wallpaper.{k} -> {w[k]} not found in theme dir")

    return errs
