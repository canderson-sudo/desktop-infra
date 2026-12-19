"""Data passed to the generators.

Phase 0a: a thin wrapper around the loaded palette.toml dict, so every
generator has one argument. Phase 0b grows this with merged hypr/waybar/hud
settings (`base ⊕ theme`).
"""
from dataclasses import dataclass, field


@dataclass
class Ctx:
    name: str
    palette: dict          # full parsed palette.toml
    out: str               # write root (env.OUT)
    themes_dir: str        # env.THEMES_DIR
    dry_run: bool
    # _base/<kind>.toml deep-merged with the theme's override (may be {}).
    # Populated by apply._ctx(); consumed by the hyprland/waybar/hud
    # generators from phase 0c/0d/0e onward.
    hypr_settings: dict = field(default_factory=dict)
    waybar_settings: dict = field(default_factory=dict)
    hud_spec: dict = field(default_factory=dict)

    # convenience views onto the palette
    @property
    def c(self):
        return self.palette["colors"]

    @property
    def hypr(self):
        return self.palette["hypr"]

    @property
    def dunst(self):
        return self.palette["dunst"]

    @property
    def wallpaper(self):
        return self.palette["wallpaper"]

    @property
    def fastfetch(self):
        return self.palette["fastfetch"]

    @property
    def hyprlock(self):
        return self.palette.get("hyprlock", {})

    @property
    def meta(self):
        return self.palette["meta"]
