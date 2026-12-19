# desktop-infra

A version-controlled desktop environment: one git repo, an idempotent installer, a theme engine that validates and rolls back, run-once migrations, and per-host profiles. Every dotfile, theme, and service on the machine is either source or a reproducible build artifact of source — nothing is hand-maintained in `~/.config` anymore.

## Why this exists

Dotfiles repos are usually just a pile of copies. `rice` is the infrastructure layer around them: an Omarchy-style setup for a Hyprland/NVIDIA desktop where a fresh machine can be provisioned from a single `./boot.sh`, themes are data (one `palette.toml` per theme) rather than hand-edited configs, and every apply is validated before it can break the session.

## Layout

```
boot.sh                idempotent provisioner: symlinks, packages, services, theme
bin/                   control menu, theme front-end, updater, migrator, doctor
config/                -> ~/.config/<name>, one symlink per app dir
  hypr/scripts/theme-set.py   the theme engine
  hypr/hyprland.lua           host-split config (require("host"))
hosts/<hostname>.lua  host-specific monitors / workspaces / env
migrations/            ordered run-once upgrade scripts
packages/              pacman package lists (official + AUR)
systemd/               managed user-unit drop-ins
```

## Design decisions worth pointing at

- **Source vs. generated is explicit.** Everything `theme-set.py` writes (kitty.conf, waybar style, GTK CSS, hyprlock config…) is a gitignored build artifact regenerated from a palette. Switching themes never produces a git diff — config-as-data, not config-as-source.
- **Validate before write.** `theme-set.py validate` checks every required palette key and colour format before any file is touched, catching a whole class of crash-loop bugs (e.g. 8-digit hex colors breaking waybar) at the data layer.
- **Snapshot + rollback.** Every apply snapshots managed files first; a failed apply (or `rice-theme rollback`) restores the previous state automatically.
- **Sandboxed development.** `RICE_OUT`/`--dry-run` renders the entire engine to `.sandbox-out/` so themes can be tested without touching the live session; promotion is per-piece and only after testing.
- **Idempotent by contract.** `boot.sh` can be run repeatedly; every step is safe to re-run, with timestamped backups before anything system-level changes.
- **Host profiles.** Monitors/workspaces/env split per machine via `hosts/<hostname>.lua`, so one repo serves multiple hosts.

## Skills demonstrated

- Shell/systems engineering: idempotent provisioning, symlinked config topology, systemd user units
- Python config generation with validation, snapshotting, and rollback
- Treating a desktop like infrastructure: migrations, dry-runs, promotion gates, verification (`rice-doctor`)

## Running it

```
./boot.sh --dry-run          # preview every action
./boot.sh                    # full provision of a fresh machine
rice-theme <name>            # apply a theme (validated, rollback-able)
rice-theme validate           # check all palettes without writing
rice-doctor                  # automated post-apply verification
```
