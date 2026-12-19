# migrations/

Ordered, run-once scripts for changes that can't be expressed as "the file
is different now" — enabling a service, moving a path, re-tinting an asset,
seeding state.

## Rules

- Filename: `<unix-ts>-<slug>.sh` (e.g. `1756901234-move-wallpaper-dir.sh`).
  Scaffold with `rice-dev-add-migration <slug>`.
- Runs in filename order. `rice-migrate` records each in
  `~/.local/state/rice/migrations-applied` on success and never re-runs it.
- Must be safe to run once on a machine that may be in a partially-migrated
  state — guard every step (`[[ -L x ]] ||`, `grep -q ... ||`, etc.).
- Keep them small and independent. A migration that needs the repo path has
  it in `$RICE_REPO` (exported by `rice-migrate`).
- Never edit or delete a migration that has shipped — add a new one.

## Flow

`rice-update` runs `git pull` then `rice-migrate` then re-applies the theme.
`rice-migrate --list` shows applied/pending; `--dry-run` shows what would run.
