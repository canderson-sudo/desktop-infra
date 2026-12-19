#!/usr/bin/env bash
# Corner rounding moved from palette.toml [hypr] into hypr.toml (the
# look & feel domain). hyprland.lua now reads feel.rounding; theme-hypr.lua
# must carry it. Regenerate for the current theme. Idempotent.
set -euo pipefail
cur="$(rice-theme current 2>/dev/null || true)"
[[ -n "$cur" ]] || cur="$(rice-theme list 2>/dev/null | head -1)"
[[ -n "$cur" ]] || { echo "rounding-to-hypr: no theme to regenerate" >&2; exit 1; }
if grep -q 'rounding' "$HOME/.config/hypr/theme-hypr.lua" 2>/dev/null; then
    echo "rounding-to-hypr: theme-hypr.lua already has rounding, nothing to do"
    exit 0
fi
echo "rounding-to-hypr: regenerating '$cur'"
rice-theme "$cur"
