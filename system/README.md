# system/

System-level files that live outside `$HOME` (`/etc`, `/usr/local`). `boot.sh`
does not touch these by default because they need root; run `./boot.sh system`
(or install by hand, below) to deploy them.

## pacman-hooks/95-hyprpm-rebuild.hook + bin/hyprpm-rebuild

Rebuilds the `hyprpm` plugins whenever `hyprland`, `aquamarine`, `hyprutils`,
`hyprgraphics`, `hyprlang`, or `hyprcursor` is upgraded.

Without this, an ABI bump in any of those (e.g. `aquamarine 0.14 -> 0.15` on
2026-09-08) makes Hyprland silently drop every plugin, so the `plugin:*`
blocks in `hyprland.lua` become "unknown config key" errors splashed across
the desktop on the next login. The fix each time was
`sudo hyprpm update -f` + `hyprpm reload`; this hook does it automatically.

The helper assumes the desktop user is `renlys` (override with `RICE_USER=`
in the environment). hyprpm refuses to run as root, so the helper drops to
the user with `runuser`. hyprpm's plugin store on this host is
`/var/cache/hyprpm/<user>/` and ships **root-owned**; the helper `chown`s it
to the user on first run so hyprpm never needs to escalate (no password
prompt — works unattended inside the pacman transaction). After that you can
also just run `hyprpm update` yourself, no `sudo`.

### Install

```sh
./boot.sh system
# or, by hand:
sudo install -Dm755 system/bin/hyprpm-rebuild            /usr/local/bin/hyprpm-rebuild
sudo install -Dm644 system/pacman-hooks/95-hyprpm-rebuild.hook /etc/pacman.d/hooks/95-hyprpm-rebuild.hook
```

### Test without waiting for an upgrade

```sh
sudo /usr/local/bin/hyprpm-rebuild
```

### Requirements

`base-devel` + `git` + `cmake`/`meson` (needed to compile the plugins) and
network access at upgrade time to clone the Hyprland sources.
