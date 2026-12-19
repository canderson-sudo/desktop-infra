"""The generators, in the exact order the old apply_theme() ran them."""
from . import (
    kitty, waybar_config, waybar, dunst, fastfetch, hyprland, theme_hypr,
    wallpaper, hyprlock, discord, wlogout, kdeglobals, gtk, firefox,
)

# waybar_config (config.jsonc) before waybar (style.css) so the single
# `systemctl restart waybar` in waybar.py picks up both.
STEPS = [
    kitty, waybar_config, waybar, dunst, fastfetch, hyprland, theme_hypr,
    wallpaper, hyprlock, discord, wlogout, kdeglobals, gtk, firefox,
]


def run_all(ctx):
    for step in STEPS:
        step.apply(ctx)
