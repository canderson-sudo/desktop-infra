#!/usr/bin/env bash
# boot.sh — provision this machine from the rice repo. Idempotent: safe to
# run repeatedly. Nothing here is destructive without a timestamped backup.
#
#   ./boot.sh              full run (links + files + packages + services + theme)
#   ./boot.sh --dry-run    print actions, change nothing
#   ./boot.sh links        config/ dir symlinks + bin + host profile + files + theme
#   ./boot.sh files        only the loose per-file symlinks (config/_files)
#   ./boot.sh theme        regenerate the theme's build artifacts
#   ./boot.sh packages     only install packages from packages/*.txt
#   ./boot.sh services     only install + enable the systemd user units
#   ./boot.sh system       only install the /etc + /usr/local files (needs sudo)
#
# Deploy model: each dir under config/ (except _*) is symlinked to
# ~/.config/<name>; config/_files/ mirrors the $HOME layout for individual
# themed files that don't get a whole dir. Files theme-set.py generates
# (kitty.conf, waybar/style.css, dunstrc, *.css, kdeglobals, hyprlock.conf,
# theme-current*, retinted wlogout icons) are gitignored build artifacts —
# switching themes never touches git. do_theme regenerates them for the
# current selection; on a fresh checkout it seeds RICE_DEFAULT_THEME (else
# the first palette alphabetically).
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HOST="$(hostname)"
DRY=""
BACKUP="$HOME/rice-backups/boot-$(date +%Y%m%d-%H%M%S)"

[[ "${1:-}" == "--dry-run" ]] && { DRY=1; shift; }
STEP="${1:-all}"

say()  { printf '\033[36m::\033[0m %s\n' "$*"; }
run()  { if [[ $DRY -eq 1 ]]; then echo "  + $*"; else eval "$*"; fi; }

link() {  # link <repo-relative-src> <abs-dest>
    local src="$REPO/$1" dest="$2"
    if [[ -L "$dest" && "$(readlink -f "$dest")" == "$(readlink -f "$src")" ]]; then
        echo "  = $dest"
        return
    fi
    if [[ -e "$dest" || -L "$dest" ]]; then
        run "mkdir -p '$BACKUP$(dirname "$dest")'"
        run "mv '$dest' '$BACKUP$dest'"
        echo "  ~ backed up existing $dest -> $BACKUP$dest"
    fi
    run "mkdir -p '$(dirname "$dest")'"
    run "ln -s '$src' '$dest'"
    echo "  + $dest -> $src"
}

do_links() {
    say "config symlinks"
    for d in "$REPO"/config/*/; do
        name="$(basename "$d")"
        [[ "$name" == _* ]] && continue   # _files/ handled by do_files
        link "config/$name" "$HOME/.config/$name"
    done

    say "bin on PATH (~/.local/bin)"
    run "mkdir -p '$HOME/.local/bin'"
    for f in "$REPO"/bin/*; do
        link "bin/$(basename "$f")" "$HOME/.local/bin/$(basename "$f")"
    done

    say "host profile ($HOST)"
    if [[ -f "$REPO/hosts/$HOST.lua" ]]; then
        link "hosts/$HOST.lua" "$HOME/.config/hypr/host.lua"
    else
        echo "  ! no hosts/$HOST.lua — hyprland.lua will fall back to hosts/_default.lua"
        link "hosts/_default.lua" "$HOME/.config/hypr/host.lua"
    fi
}

do_files() {
    # Individual themed files that live loose under ~ (not whole dirs we can
    # symlink). config/_files/ mirrors the $HOME layout; each file is
    # symlinked to its counterpart so the engine's writes land in the repo.
    # *.base / .gitkeep are engine inputs / placeholders, not symlink targets.
    say "loose file symlinks (config/_files)"
    [[ -d "$REPO/config/_files" ]] || { echo "  (none)"; return; }
    while IFS= read -r -d '' f; do
        rel="${f#"$REPO"/config/_files/}"
        case "$rel" in *.base|*/.gitkeep|.gitkeep) continue ;; esac
        link "config/_files/$rel" "$HOME/$rel"
    done < <(find "$REPO/config/_files" -type f -print0)
}

do_theme() {
    # Generated configs (kitty.conf, waybar/style.css, kdeglobals, …) are
    # gitignored build artifacts — regenerate them for whatever theme is
    # currently selected. On a fresh checkout there's no selection yet, so
    # seed one: $RICE_DEFAULT_THEME, else the first palette alphabetically.
    say "theme artifacts"
    local tc="$HOME/.config/hypr/theme-current"
    local cur=""
    [[ -s "$tc" ]] && cur="$(<"$tc")"
    if [[ -z "$cur" || ! -f "$REPO/config/rice-themes/$cur/palette.toml" ]]; then
        cur="${RICE_DEFAULT_THEME:-$(cd "$REPO/config/rice-themes" && \
             for d in */palette.toml; do echo "${d%/palette.toml}"; done | sort | head -1)}"
        echo "  no valid selection — seeding: $cur"
    fi
    if [[ $DRY -eq 1 ]]; then
        echo "  + rice-theme $cur"
    else
        rice-theme "$cur" || echo "  ! rice-theme $cur failed"
    fi
}

do_packages() {
    say "packages"
    command -v pacman >/dev/null || { echo "  ! not an Arch box, skipping"; return; }
    local repo_list="$REPO/packages/pacman-explicit.txt"
    local aur_list="$REPO/packages/pacman-aur.txt"
    if [[ -f "$repo_list" ]]; then
        mapfile -t want < <(grep -vE '^\s*(#|$)' "$repo_list")
        local missing=()
        for p in "${want[@]}"; do pacman -Qq "$p" &>/dev/null || missing+=("$p"); done
        if [[ ${#missing[@]} -gt 0 ]]; then
            run "sudo pacman -S --needed ${missing[*]}"
        else echo "  = all repo packages present"; fi
    fi
    if [[ -f "$aur_list" ]] && command -v yay >/dev/null; then
        mapfile -t awant < <(grep -vE '^\s*(#|$)' "$aur_list")
        local amiss=()
        for p in "${awant[@]}"; do pacman -Qq "$p" &>/dev/null || amiss+=("$p"); done
        [[ ${#amiss[@]} -gt 0 ]] && run "yay -S --needed ${amiss[*]}" || echo "  = all AUR packages present"
    fi
}

do_services() {
    say "systemd user units"
    local ud="$HOME/.config/systemd/user"
    run "mkdir -p '$ud'"
    # drop-in overrides we ship
    for dir in "$REPO"/systemd/*/; do
        name="$(basename "$dir")"
        run "mkdir -p '$ud/$name'"
        for conf in "$dir"*.conf; do
            [[ -e "$conf" ]] && link "systemd/$name/$(basename "$conf")" "$ud/$name/$(basename "$conf")"
        done
    done
    # standalone unit files
    for unit in "$REPO"/systemd/*.service; do
        [[ -e "$unit" ]] && link "systemd/$(basename "$unit")" "$ud/$(basename "$unit")"
    done
    run "systemctl --user daemon-reload"
    for s in waybar dunst hypridle hyprpaper hyprpolkitagent cliphist cliphist-images; do
        run "systemctl --user enable $s.service 2>/dev/null || true"
    done
}

do_system() {
    # System files that live outside $HOME (/etc, /usr/local). Needs root, so
    # it's kept out of do_links; installed with `sudo install`. See system/README.md.
    say "system files (/etc, /usr/local — needs sudo)"
    command -v pacman >/dev/null || { echo "  ! not an Arch box, skipping"; return; }
    [[ -d "$REPO/system" ]] || { echo "  (none)"; return; }
    if [[ -f "$REPO/system/bin/hyprpm-rebuild" ]]; then
        run "sudo install -Dm755 '$REPO/system/bin/hyprpm-rebuild' /usr/local/bin/hyprpm-rebuild"
        echo "  + /usr/local/bin/hyprpm-rebuild"
    fi
    for h in "$REPO"/system/pacman-hooks/*.hook; do
        [[ -e "$h" ]] || continue
        run "sudo install -Dm644 '$h' '/etc/pacman.d/hooks/$(basename "$h")'"
        echo "  + /etc/pacman.d/hooks/$(basename "$h")"
    done
}

case "$STEP" in
    all)      do_links; do_files; do_packages; do_services; do_system; do_theme ;;
    links)    do_links; do_files; do_theme ;;
    files)    do_files ;;
    theme)    do_theme ;;
    packages) do_packages ;;
    services) do_services ;;
    system)   do_system ;;
    *) echo "unknown step: $STEP"; exit 1 ;;
esac

say "done${DRY:+ (dry-run)}"
[[ -d "$BACKUP" ]] && say "backups: $BACKUP"
echo "next: rice-theme validate && rice-doctor"
