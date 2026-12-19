-- Host profile: renlys (desktop — RTX 3080 Ti, Hyprland Lua build)
-- Consumed by config/hypr/hyprland.lua via require("host").
-- Everything machine-specific lives here so the same hyprland.lua works
-- unchanged on another box that ships its own hosts/<hostname>.lua.
return {
    monitors = {
        { output = "DP-1",     mode = "1920x1080@144", position = "0x0", scale = "auto" },
        { output = "HDMI-A-1", mode = "preferred", position = "1920x0", scale = "auto" },
    },

    -- workspaces 1-5 on the primary, 6-10 on the secondary; first of each
    -- group is that monitor's default.
    primary   = "DP-1",
    secondary = "HDMI-A-1",
    primary_workspaces   = { 1, 2, 3, 4, 5 },
    secondary_workspaces = { 6, 7, 8, 9, 10 },

    -- extra env this box needs (flatpak XDG_DATA_DIRS override lived inline
    -- in hyprland.lua before the split).
    env = {
        { "XDG_DATA_DIRS",
          "/var/lib/flatpak/exports/share:/home/renlys/.local/share/flatpak/exports/share:/usr/local/share:/usr/share" },
    },

    -- monitor outputs the per-monitor screensaver windows are pinned to.
    screensaver = { dp1 = "DP-1", hdmi = "HDMI-A-1" },

    -- NVIDIA + Acer HDMI-A-1 stays black after DPMS-on; only a full
    -- disable->enable cycle fixes it. hypridle.conf's after_sleep_cmd does
    -- this today. Kept here as documentation of the host quirk; if
    -- hypridle.conf ever becomes templated, read it from this.
    hdmi_resume_kick = true,
}
