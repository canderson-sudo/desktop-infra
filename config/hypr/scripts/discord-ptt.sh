#!/usr/bin/env bash
# Discord push-to-talk bridge for Wayland.
#
# Discord's in-app PTT keybind only fires while its window is focused on
# Wayland. This runs Rush's wayland-push-to-talk-fix: it reads the physical
# key from evdev and re-injects it into the X server via libxdo/XTEST, so
# Discord (running under XWayland) picks it up through its global X key grab
# no matter what window is focused.
#
# Chain: Redragon M908 "fire" button -> KEY_F13 (set in the mouse's onboard
# memory with mouse_m908) -> this bridge -> X keysym F13 -> Discord PTT.
#
# Requires: user in the `input` group (for /dev/input access) and Discord
# launched with --ozone-platform=x11 (see ~/.local/share/applications/discord.desktop).

set -euo pipefail

export DISPLAY="${DISPLAY:-:0}"
BIN="$HOME/.local/src/wayland-push-to-talk-fix/push-to-talk"
DEV="/dev/input/by-id/usb-04d9_USB_Gaming_Mouse-if01-event-kbd"

# Wait for XWayland to be up before libxdo tries to connect.
for _ in $(seq 1 120); do
    if xdotool getdisplaygeometry >/dev/null 2>&1; then break; fi
    sleep 0.5
done

# Wait for the mouse's keyboard endpoint to exist (USB re-enumeration on login).
for _ in $(seq 1 60); do
    if [[ -e "$DEV" ]]; then break; fi
    sleep 0.5
done

exec "$BIN" -k KEY_F13 -n F13 "$DEV"
