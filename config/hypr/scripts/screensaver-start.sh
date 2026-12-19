#!/bin/bash
# Fired by hypridle on the idle timeout. Always dims both monitors
# (dim-overlay.py, OVERLAY layer, above everything). If the active theme
# has a screensaver.mp4 and mpv is installed, also plays it fullscreen
# underneath the dim -- so idle always visibly dims, video is a bonus.

CUR=$(cat ~/.config/hypr/theme-current 2>/dev/null)
CUR=${CUR:-arasaka}
CLIP=~/.config/rice-themes/$CUR/screensaver.mp4

if [ -f "$CLIP" ] && command -v mpv >/dev/null 2>&1; then
    # Plain mpv, not mpvpaper -- mpvpaper's own layer-shell EGL renderer
    # hits an unresolved upstream NVIDIA bug (gladLoadGLLoader fails right
    # after EGL context creation, GhostNaN/mpvpaper#65, no known fix).
    # mpv's own Vulkan context doesn't have that problem. Placement and
    # fullscreen are handled by the rice-screensaver-dp1/-hdmi window
    # rules in hyprland.lua, matched on --title.
    mpv --gpu-context=waylandvk --fullscreen --loop-playlist=inf --no-audio \
        --no-osc --osd-level=0 --cursor-autohide=1 \
        --title="rice-screensaver-dp1" "$CLIP" &
    mpv --gpu-context=waylandvk --fullscreen --loop-playlist=inf --no-audio \
        --no-osc --osd-level=0 --cursor-autohide=1 \
        --title="rice-screensaver-hdmi" "$CLIP" &
    # Lighter dim on top of video -- enough to read as "dimmed", not so
    # much the clip is unwatchable.
    python3 ~/.config/hypr/scripts/dim-overlay.py lenovo 0.4 &
    python3 ~/.config/hypr/scripts/dim-overlay.py acer 0.4 &
else
    python3 ~/.config/hypr/scripts/dim-overlay.py lenovo &
    python3 ~/.config/hypr/scripts/dim-overlay.py acer &
fi
