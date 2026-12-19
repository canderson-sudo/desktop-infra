"""Recursive dict merge for `_base ⊕ theme` settings.

A theme's hypr.toml / waybar.toml / hud.toml only carries the keys it wants
to change; everything else comes from config/rice-themes/_base/. Lists are
replaced wholesale (a theme that sets `modules_right` means exactly that
list), scalars are replaced, nested tables merge key by key.
"""


def deep_merge(base, over):
    if not isinstance(base, dict) or not isinstance(over, dict):
        return _copy(over)
    out = {k: _copy(v) for k, v in base.items()}
    for k, v in over.items():
        if k in out and isinstance(out[k], dict) and isinstance(v, dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = _copy(v)
    return out


def _copy(v):
    if isinstance(v, dict):
        return {k: _copy(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_copy(x) for x in v]
    return v


def diff(base, eff):
    """The minimal override that, deep-merged onto `base`, yields `eff`.
    Used when saving a theme's <kind>.toml so it only carries real changes.
    Nested tables recurse; lists compare whole."""
    out = {}
    for k, v in eff.items():
        bv = base.get(k) if isinstance(base, dict) else None
        if isinstance(v, dict) and isinstance(bv, dict):
            d = diff(bv, v)
            if d:
                out[k] = d
        elif v != bv:
            out[k] = _copy(v)
    return out
