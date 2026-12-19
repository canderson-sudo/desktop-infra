"""Orchestration: validate -> snapshot -> generate all -> reload.

apply_theme() is the one-shot path. preview()/commit()/revert() layer a
per-token restore point on top for the GUI apps' "Try / Keep / Revert".
"""
import os
import shutil
import time

from . import env, reload, snapshot as _snap, themes
from .generate import run_all
from .model import Ctx
from .util import write
from .validate import validate


def _ctx(name):
    return Ctx(
        name=name,
        palette=themes.load_palette(name),
        out=env.OUT,
        themes_dir=env.THEMES_DIR,
        dry_run=env.DRY_RUN,
        hypr_settings=themes.load_settings(name, "hypr"),
        waybar_settings=themes.load_settings(name, "waybar"),
        hud_spec=themes.load_settings(name, "hud"),
    )


def _generate(name, *, write_current=True):
    """Run every generator for `name`. Caller owns the snapshot."""
    ctx = _ctx(name)
    run_all(ctx)
    if write_current:
        write(themes.current_file(), name)
    return ctx


def _post_reload(ctx):
    if env.DRY_RUN:
        return
    reload.hypr_reload()
    reload.hud_reload()
    reload.notify(f"Theme set: {ctx.meta['name']}")


def apply_theme(name, *, snapshot_dir=None, write_current=True):
    errs = validate(name)
    if errs:
        print(f"refusing to apply '{name}' — palette has {len(errs)} problem(s):")
        for e in errs:
            print(f"  - {e}")
        return 1

    _snap.snapshot(snapshot_dir)
    try:
        ctx = _generate(name, write_current=write_current)
    except Exception as e:
        print(f"apply failed ({e!r}) — rolling back")
        _snap.rollback(snapshot_dir)
        return 1

    _post_reload(ctx)
    print(f"applied '{name}'{' (dry-run -> ' + env.OUT + ')' if env.DRY_RUN else ''}")
    return 0


# ---------------------------------------------------------- preview flow ---

def _preview_dir(token):
    return f"{env.STATE}/preview/{token}"


def preview(name):
    """Apply `name` live but keep a restore point. Returns a token; the
    caller then calls commit(token) to keep it or revert(token) to undo."""
    errs = validate(name)
    if errs:
        return None, errs
    token = f"{int(time.time())}-{name}"
    _snap.snapshot(_preview_dir(token))
    try:
        ctx = _generate(name)
    except Exception as e:
        _snap.rollback(_preview_dir(token))
        shutil.rmtree(_preview_dir(token), ignore_errors=True)
        return None, [repr(e)]
    _post_reload(ctx)
    return token, []


def commit(token):
    """Keep a previewed theme — just drop its restore point."""
    d = _preview_dir(token)
    if not os.path.isdir(d):
        return 1
    shutil.rmtree(d, ignore_errors=True)
    return 0


def revert(token):
    """Undo a preview, restoring the pre-preview state."""
    d = _preview_dir(token)
    rc = _snap.rollback(d, quiet=True)
    if rc == 0 and not env.DRY_RUN:
        reload.hud_reload()
    shutil.rmtree(d, ignore_errors=True)
    return rc
