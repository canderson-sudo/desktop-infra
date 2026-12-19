"""Runtime configuration for the rice engine.

Values are resolved from the environment (and `--dry-run` in argv) at import
time, exactly as the old theme-set.py script did. `configure(**overrides)`
re-resolves and applies overrides — the CLI calls it once at startup; tests
and the GUI apps call it with explicit paths.
"""
import os
import sys

HOME = os.path.expanduser("~")

DRY_RUN = False
THEMES_DIR = f"{HOME}/.config/rice-themes"
OUT = HOME
STATE = f"{HOME}/.local/state/rice"


def _resolve(argv=None, environ=None):
    argv = sys.argv if argv is None else argv
    environ = os.environ if environ is None else environ
    dry = "--dry-run" in argv or environ.get("RICE_DRY_RUN") == "1"
    themes_dir = environ.get("RICE_THEMES_DIR") or f"{HOME}/.config/rice-themes"
    if environ.get("RICE_OUT"):
        out = os.path.abspath(environ["RICE_OUT"])
    elif dry:
        # write next to wherever the command ran (README: cd into the repo)
        out = os.path.abspath(".sandbox-out")
    else:
        out = HOME
    state = environ.get("RICE_STATE") or f"{HOME}/.local/state/rice"
    return {"dry_run": dry, "themes_dir": themes_dir, "out": out, "state": state}


def configure(**over):
    global DRY_RUN, THEMES_DIR, OUT, STATE
    r = _resolve()
    r.update(over)
    DRY_RUN = r["dry_run"]
    THEMES_DIR = r["themes_dir"]
    OUT = os.path.abspath(r["out"])
    STATE = r["state"]
    return r


configure()
