-- Fallback host profile: single auto-configured monitor, no per-monitor
-- workspace split. boot.sh symlinks this to ~/.config/hypr/host.lua when
-- there is no hosts/<hostname>.lua for the current machine.
return {
    monitors = {
        { output = ",", mode = "preferred", position = "auto", scale = "auto" },
    },
    primary   = nil,
    secondary = nil,
    primary_workspaces   = { 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 },
    secondary_workspaces = {},
    env = {},
    screensaver = { dp1 = nil, hdmi = nil },
    hdmi_resume_kick = false,
}
