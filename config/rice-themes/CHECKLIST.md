# Rice theme build checklist

Run through this in order whenever building a new theme, or picking one back
up. Reference implementations: `arasaka` (fully done, the original build) and
`frieren` (in progress — see Status below).

Engine lives in `~/.config/hypr/scripts/theme-set.py`
(`~/.config/hypr/scripts/theme-picker.py` for the visual switcher,
`~/.config/hypr/scripts/system-hud.py` for the wallpaper-corner stats panel).

## 1. Palette file

Create `~/.config/rice-themes/<name>/palette.toml`. Every section is
required — `theme-set.py` will KeyError on a missing field rather than
silently falling back, which is deliberate (a half-applied theme is worse
than a loud failure).

- [ ] `[meta]` — `name`, `subtitle` (used by the HUD header/subtitle)
- [ ] `[colors]` — `background`, `foreground`, `cursor`, `selection_bg`,
      `color0`..`color15` (kitty's 16-color ANSI ramp), `accent`,
      `accent_deep`, `dim`, `muted`, `chrome`, `font_mono`
- [ ] `[hypr]` — `active_border_1`/`_1_alpha`, `active_border_2`/`_2_alpha`,
      `active_border_angle`, `inactive_border`/`_alpha`, `rounding`,
      `rounding_power`, `shadow_color`, `plugin_border`/`_alpha`
- [ ] `[wallpaper]` — `dp1`, `hdmi` (filenames, relative to the theme folder)
- [ ] `[dunst]` — `corner_radius`, `icon_corner_radius`,
      `progress_bar_corner_radius`
- [ ] `[fastfetch]` — `ascii` (use `\n` for line breaks), `header`,
      `flavor_label`, `flavor_value`

## 2. Wallpaper images

- [ ] `wallpaper-dp1.jpg` — 1920x1080. Plain cover-crop is fine
      (`magick src -resize 1920x1080^ -gravity center -extent 1920x1080 out`)
      unless the source is a wildly different aspect ratio.
- [ ] `wallpaper-hdmi.jpg` — 3440x1440. If the source is narrower than 21:9
      (most wallpapers are), do **not** hard-crop or tile a texture — both
      looked bad in earlier attempts. Scale to full height uncropped, then
      extend the sides by mirroring + heavily blurring a strip sampled from
      each edge of the scaled image. See the Frieren build in this
      conversation's history for the exact `magick` incantation.

## 3. Generate + apply everything else

```
python3 ~/.config/hypr/scripts/theme-set.py <name>
```

This regenerates and reloads, in order: kitty (+ live push via remote
control), waybar (+ service restart), dunst (+ `dunstctl reload`), fastfetch,
the Hyprland border/rounding/shadow fragment (+ `hyprctl reload`), hyprpaper
wallpaper (both monitors), Discord/Vesktop `quickCss.css`, wlogout
(`style.css` + icon SVG retint), Firefox `userChrome.css`.

## 4. Verify

- [ ] `hyprctl configerrors` — empty
- [ ] `systemctl --user is-active waybar dunst` — both `active`
- [ ] `hyprctl getoption general:col.active_border` /
      `decoration:rounding` — match the palette
- [ ] Screenshot DP-1 and HDMI-A-1, eyeball both wallpapers (no seams, no
      unintended crop)
- [ ] Open a **new** kitty window, run `fastfetch` — correct ascii/header/
      colors (existing panes keep whatever printed before the switch, that's
      expected, not a bug)
- [ ] `Super+Space` — picker shows a correct preview thumbnail + name for
      the new theme
- [ ] `Print` — slurp's selection colors match the theme
- [ ] Fully quit + reopen Discord/Vesktop (closing the window isn't enough,
      it minimizes to tray) — quickCss applied
- [ ] Fully restart Firefox — userChrome applied
- [ ] Switch to a different theme and back — regression check that the new
      theme didn't break the existing ones

## Known gaps — apply equally to every theme for now

- GTK icon theme (Papirus-Dark) and the KDE colorscheme (`kdeglobals`) are
  static, Arasaka-authored, and not regenerated per theme.
- No lock screen. Deliberately parked in favor of an `hypridle`
  screensaver + monitor-dim approach instead of `hyprlock` — not yet built
  for any theme. Separate to-do item.
- No `preview.png` override — the picker always auto-thumbnails from
  `wallpaper-dp1.jpg`. Fine for now; would only matter if a theme's raw
  wallpaper crops into a bad preview.

## Status

| Theme     | Palette | Wallpapers | Applied + verified | Outstanding |
|-----------|---------|------------|---------------------|-------------|
| arasaka   | done    | done       | done                | none |
| frieren   | done    | done       | done (engine-side)  | you haven't confirmed Discord/Vesktop + Firefox look right after a real restart yet |
