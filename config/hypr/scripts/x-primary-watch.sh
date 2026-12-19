#!/bin/bash
# XWayland lists HDMI-A-1 first, so Wine games think the 1440p is primary.
# A monitor power-cycle resets the primary flag without sending a hotplug
# event Hyprland can hook, so check every few seconds and re-apply.
export DISPLAY=:0
while true; do
    if ! xrandr 2>/dev/null | grep -q '^DP-1 connected primary'; then
        xrandr --output DP-1 --primary 2>/dev/null
    fi
    sleep 3
done
