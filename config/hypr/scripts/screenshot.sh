#!/bin/bash
mkdir -p ~/Pictures/Screenshots
FILE=~/Pictures/Screenshots/screenshot-$(date +%Y%m%d-%H%M%S).png

# Pull the selection colors from whichever rice theme is currently active
# instead of hardcoding one theme's palette here.
read -r ACCENT DIM <<< "$(python3 -c "
import tomllib, os
home = os.path.expanduser('~')
name = 'arasaka'
cur = f'{home}/.config/hypr/theme-current'
if os.path.exists(cur):
    with open(cur) as f:
        name = f.read().strip() or name
with open(f'{home}/.config/rice-themes/{name}/palette.toml', 'rb') as f:
    c = tomllib.load(f)['colors']
print(c['accent'], c['dim'])
")"

# Solid theme-accent border, fully transparent selection fill (no color
# wash over what you're capturing), dimmed backdrop outside the drag.
REGION=$(slurp -c "${ACCENT}ff" -s "${ACCENT}00" -b "${DIM}aa" -w 2)
[ -z "$REGION" ] && exit 0
if grim -g "$REGION" "$FILE" && wl-copy < "$FILE"; then
    notify-send -a "Screenshot" "Captured" "Saved to ${FILE/#$HOME/\~} — copied to clipboard" -i "$FILE"
else
    notify-send -a "Screenshot" -u critical "Capture failed" "grim or wl-copy returned an error"
fi
