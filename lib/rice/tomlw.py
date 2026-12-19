"""Tiny TOML writer — enough for the theme override files the GUI writes
(scalars, nested tables, string/number/bool arrays, arrays-of-tables).
No stdlib writer exists and we'd rather not add a dep for this shape."""
import re

_BARE = re.compile(r"[A-Za-z0-9_-]+")


def _key(k):
    return k if _BARE.fullmatch(k) else '"' + k.replace('"', '\\"') + '"'


def _val(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return repr(v)
    if isinstance(v, str):
        s = v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
        return f'"{s}"'
    if isinstance(v, list):
        return "[" + ", ".join(_val(x) for x in v) + "]"
    if isinstance(v, dict):  # inline table
        return "{ " + ", ".join(f"{_key(k)} = {_val(x)}" for k, x in v.items()) + " }"
    raise TypeError(f"tomlw: unhandled {type(v)}")


def _is_aot(v):
    return isinstance(v, list) and v and all(isinstance(x, dict) for x in v)


def _emit(d, path, lines):
    scalars = {k: v for k, v in d.items() if not isinstance(v, dict) and not _is_aot(v)}
    tables = {k: v for k, v in d.items() if isinstance(v, dict)}
    aots = {k: v for k, v in d.items() if _is_aot(v)}

    if path and (scalars or not (tables or aots)):
        lines.append(f"[{'.'.join(path)}]")
    for k, v in scalars.items():
        lines.append(f"{_key(k)} = {_val(v)}")
    for k, v in tables.items():
        lines.append("")
        _emit(v, path + [k], lines)
    for k, arr in aots.items():
        for item in arr:
            lines.append("")
            lines.append(f"[[{'.'.join(path + [k])}]]")
            for ik, iv in item.items():
                lines.append(f"{_key(ik)} = {_val(iv)}")


def dumps(data):
    lines = []
    _emit(data, [], lines)
    return "\n".join(lines) + ("\n" if lines else "")
