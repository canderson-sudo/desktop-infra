#!/usr/bin/env bash
# Phase 0 moved Hyprland look&feel and the whole waybar config into
# generated files (theme-hypr.lua, waybar/config.jsonc). hyprland.lua now
# require()s theme-hypr.lua, so it must exist before the next Hyprland
# reload. Regenerate everything for the current theme if those artifacts
# are missing. Idempotent — a no-op once they're present.
set -euo pipefail

need_regen=0
[[ -f "$HOME/.config/hypr/theme-hypr.lua" ]] || need_regen=1
[[ -f "$HOME/.config/waybar/config.jsonc" ]] || need_regen=1

if [[ "$need_regen" -eq 0 ]]; then
    echo "phase0: generated artifacts already present, nothing to do"
    exit 0
fi

cur="$(rice-theme current 2>/dev/null || true)"
[[ -n "$cur" ]] || cur="$(rice-theme list 2>/dev/null | head -1)"
[[ -n "$cur" ]] || { echo "phase0: no theme to regenerate from" >&2; exit 1; }

echo "phase0: regenerating artifacts for '$cur'"
rice-theme "$cur"
