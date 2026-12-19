# hosts/

One file per machine, `<hostname>.lua`, `require()`d by
`config/hypr/hyprland.lua` (the host-split version) as `require("host")` —
`boot.sh` symlinks the right one to `~/.config/hypr/host.lua`.

Put here everything that differs between machines so `hyprland.lua` itself
never has to:

- `monitors` — list of `hl.monitor` tables
- `primary` / `secondary` output names, `primary_workspaces` /
  `secondary_workspaces` — the per-monitor workspace split
- `env` — extra `hl.env` pairs (e.g. this box's flatpak `XDG_DATA_DIRS`)
- `screensaver.dp1` / `.hdmi` — outputs the screensaver windows pin to

`_default.lua` is the fallback (single auto monitor, no split) used when
there's no file for the current hostname.

## Not yet templated

`hypr/hypridle.conf`'s `after_sleep_cmd` still hardcodes the HDMI-A-1
disable→enable resume kick (NVIDIA black-screen workaround). `renlys.lua`
carries `hdmi_resume_kick = true` as a marker; wiring hypridle.conf to read
it is a later step.
