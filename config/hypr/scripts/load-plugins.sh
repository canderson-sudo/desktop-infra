#!/bin/bash
# hyprpm's "enable" only loads a plugin into the currently-running Hyprland
# session — it doesn't persist across restarts. This re-attaches enabled
# plugins on every startup, then reloads the config so the plugin.* blocks
# in hyprland.lua (which parse before this hook fires) stop erroring.
hyprpm reload
hyprctl reload
