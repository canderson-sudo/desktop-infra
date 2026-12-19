#!/usr/bin/env python3
"""One-shot: build config/rice-themes/_base/waybar.toml from the current
config/waybar/config.jsonc, so the base captures today's bar exactly
(nerd-font glyphs and all). Re-run if the hand-authored bar ever changes
before phase 0d flips generation on.

    python3 lib/rice/scripts/gen_base_waybar.py
"""
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SRC = os.path.join(REPO, "config/waybar/config.jsonc")
DST = os.path.join(REPO, "config/rice-themes/_base/waybar.toml")

HEADER = """\
# Base Waybar config — GENERATED from config/waybar/config.jsonc by
# lib/rice/scripts/gen_base_waybar.py. A theme's waybar.toml overrides any
# subset; phase 0d merges base + theme and emits ~/.config/waybar/config.jsonc.
# Bar-level keys sit at the top; every module config goes under [modules."<name>"].

"""


def toml_str(s):
    out = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
    return f'"{out}"'


def toml_val(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, str):
        return toml_str(v)
    if isinstance(v, list):
        return "[" + ", ".join(toml_val(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{toml_key(k)} = {toml_val(x)}" for k, x in v.items()) + " }"
    raise TypeError(type(v))


def toml_key(k):
    return k if re.fullmatch(r"[A-Za-z0-9_-]+", k) else f'"{k}"'


def main():
    raw = re.sub(r"^\s*//.*$", "", open(SRC).read(), flags=re.M)
    cfg = json.loads(raw)

    bar = {k: v for k, v in cfg.items() if not isinstance(v, dict)}
    modules = {k: v for k, v in cfg.items() if isinstance(v, dict)}

    lines = [HEADER.rstrip("\n"), ""]
    for k, v in bar.items():
        lines.append(f"{toml_key(k)} = {toml_val(v)}")
    for name, mcfg in modules.items():
        lines.append("")
        lines.append(f'[modules."{name}"]')
        for k, v in mcfg.items():
            lines.append(f"{toml_key(k)} = {toml_val(v)}")
    out = "\n".join(lines) + "\n"
    open(DST, "w").write(out)
    print(f"wrote {DST} ({len(modules)} modules, {len(bar)} bar keys)")


if __name__ == "__main__":
    sys.exit(main())
