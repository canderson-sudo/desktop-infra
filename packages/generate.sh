#!/usr/bin/env bash
# Refresh the package manifests from what's installed right now.
# Commit the result so a rebuild is `boot.sh packages`.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
pacman -Qqen > "$here/pacman-explicit.txt"   # native, explicitly installed
pacman -Qqem > "$here/pacman-aur.txt"        # foreign (AUR / hand-built)
echo "wrote:"
wc -l "$here"/pacman-*.txt
git -C "$here" diff --stat -- . || true
