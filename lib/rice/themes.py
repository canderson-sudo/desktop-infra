"""Theme discovery and loading."""
import os
import tomllib

from . import env, tomlw
from .merge import deep_merge, diff

# hypr.toml / waybar.toml / hud.toml — look & feel that a theme may override.
SETTINGS_KINDS = ("hypr", "waybar", "hud")


def list_themes():
    return sorted(
        n for n in os.listdir(env.THEMES_DIR)
        if os.path.exists(f"{env.THEMES_DIR}/{n}/palette.toml")
    )


def _load_toml(path):
    if not os.path.exists(path):
        return {}
    with open(path, "rb") as f:
        return tomllib.load(f)


def theme_dir(name):
    return f"{env.THEMES_DIR}/{name}"


def load_palette(name):
    with open(f"{theme_dir(name)}/palette.toml", "rb") as f:
        return tomllib.load(f)


def save_palette(name, palette):
    """Write <name>/palette.toml from a full palette dict (the theme editor
    owns the whole file). Section order is normalised; unknown sections are
    kept after the known ones."""
    os.makedirs(theme_dir(name), exist_ok=True)
    order = ["meta", "colors", "hypr", "wallpaper", "dunst", "fastfetch", "hyprlock"]
    ordered = {k: palette[k] for k in order if k in palette}
    for k in palette:
        if k not in ordered:
            ordered[k] = palette[k]
    header = f"# {name}/palette.toml — written by rice-theme-edit.\n\n"
    with open(f"{theme_dir(name)}/palette.toml", "w") as f:
        f.write(header + tomlw.dumps(ordered))


def create_theme(name):
    """Make rice-themes/<name>/ if absent; return its path."""
    d = theme_dir(name)
    os.makedirs(d, exist_ok=True)
    return d


def base_settings(kind):
    return _load_toml(f"{env.THEMES_DIR}/_base/{kind}.toml")


def settings_path(name, kind):
    return f"{env.THEMES_DIR}/{name}/{kind}.toml"


def load_settings(name, kind, *, merged=True):
    """`_base/<kind>.toml` deep-merged with `<name>/<kind>.toml` (optional).
    With merged=False, return just the theme's override file (may be {})."""
    if kind not in SETTINGS_KINDS:
        raise ValueError(f"unknown settings kind: {kind}")
    theme = _load_toml(settings_path(name, kind))
    if not merged:
        return theme
    return deep_merge(base_settings(kind), theme)


def save_settings(name, kind, effective):
    """Write <name>/<kind>.toml as the minimal override that reproduces
    `effective` on top of _base/<kind>.toml. An empty diff removes the file."""
    if kind not in SETTINGS_KINDS:
        raise ValueError(f"unknown settings kind: {kind}")
    override = diff(base_settings(kind), effective)
    path = settings_path(name, kind)
    if not override:
        if os.path.exists(path):
            os.remove(path)
        return path
    header = f"# {name}/{kind}.toml — overrides on _base/{kind}.toml. Written by rice-config.\n"
    with open(path, "w") as f:
        f.write(header + tomlw.dumps(override))
    return path


def current_file():
    return f"{env.OUT}/.config/hypr/theme-current"


def current_theme():
    p = current_file()
    if os.path.exists(p):
        with open(p) as f:
            return f.read().strip()
    return ""
