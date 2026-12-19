#!/usr/bin/env bash
# First migration: establish the rice state dir and record the baseline.
# No-op on a machine that already has it — exists mainly to prove the
# migration runner end-to-end.
set -euo pipefail

state="${RICE_STATE:-$HOME/.local/state/rice}"
mkdir -p "$state"

if [[ ! -f "$state/baseline" ]]; then
    {
        echo "recorded: $(date -Iseconds)"
        echo "host: $(hostname)"
        echo "repo: ${RICE_REPO:-unknown}"
    } > "$state/baseline"
    echo "wrote $state/baseline"
else
    echo "baseline already present, nothing to do"
fi
