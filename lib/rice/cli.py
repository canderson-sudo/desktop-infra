"""CLI entry point. `theme-set.py` is a shim that calls main()."""
import random as _random
import sys

from . import apply as _apply
from . import env, themes
from .apply import apply_theme
from .snapshot import rollback
from .validate import validate

DOC = """Rice theme switcher.

Usage:
    theme-set.py <name>          apply a specific theme
    theme-set.py next            cycle to the next theme (alphabetical)
    theme-set.py prev            cycle to the previous theme
    theme-set.py random          apply a random theme (never the current one)
    theme-set.py validate [name] check palette(s) without applying anything
    theme-set.py rollback        restore the pre-apply snapshot
    theme-set.py preview <name>  apply live, print a token to commit/revert
    theme-set.py commit <token>  keep a previewed theme
    theme-set.py revert <token>  undo a previewed theme
    theme-set.py list            print theme names, one per line
    theme-set.py current         print the active theme name

Environment:
    RICE_THEMES_DIR   palette source dir     (default ~/.config/rice-themes)
    RICE_OUT          write root for output  (default $HOME)
    RICE_STATE        snapshot/state dir     (default ~/.local/state/rice)
    RICE_DRY_RUN=1    same as passing --dry-run
    --dry-run         write everything under RICE_OUT but run NO live reloads.
"""


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    env.configure()
    args = [a for a in argv if a != "--dry-run"]

    if not args:
        print(DOC)
        return 1

    themes_list = themes.list_themes()
    target = args[0]

    if target == "list":
        print("\n".join(themes_list))
        return 0
    if target == "current":
        print(themes.current_theme())
        return 0
    if target == "rollback":
        return rollback()
    if target == "preview":
        if len(args) < 2:
            print("preview needs a theme name")
            return 1
        token, errs = _apply.preview(args[1])
        if token is None:
            for e in errs:
                print(f"  - {e}")
            return 1
        print(token)
        return 0
    if target in ("commit", "revert"):
        if len(args) < 2:
            print(f"{target} needs a token")
            return 1
        rc = (_apply.commit if target == "commit" else _apply.revert)(args[1])
        if rc != 0:
            print(f"no preview token '{args[1]}'")
        return rc
    if target == "validate":
        names = [args[1]] if len(args) > 1 else themes_list
        allerr = []
        for n in names:
            e = validate(n)
            allerr += e
            print(f"{'OK  ' if not e else 'FAIL'} {n}")
            for line in e:
                print(f"       {line}")
        return 1 if allerr else 0

    if not themes_list:
        print(f"no themes in {env.THEMES_DIR}")
        return 1

    cur = themes.current_theme()
    if target in ("next", "prev"):
        idx = themes_list.index(cur) if cur in themes_list else -1
        step = 1 if target == "next" else -1
        target = themes_list[(idx + step) % len(themes_list)]
    elif target == "random":
        pool = [t for t in themes_list if t != cur] or themes_list
        target = _random.choice(pool)
    elif target not in themes_list:
        print(f"Unknown theme '{target}'. Available: {', '.join(themes_list)}")
        return 1

    return apply_theme(target)
