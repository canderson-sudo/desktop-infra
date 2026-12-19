import os
import re

from ..util import write, rgba


def _apply_icons(ctx):
    """Retint each icon SVG's root fill="#..." to the theme's 'chrome' shade.
    Reads pristine SVGs from icons-src/ (tracked) and writes the retinted
    copies to icons/ (a generated build artifact, gitignored). Falls back to
    retinting icons/ in place if there's no icons-src/."""
    c = ctx.c
    src_dir = f"{ctx.out}/.config/wlogout/icons-src"
    dst_dir = f"{ctx.out}/.config/wlogout/icons"
    if not os.path.isdir(src_dir):
        src_dir = dst_dir
    if not os.path.isdir(src_dir):
        return
    for fname in os.listdir(src_dir):
        if not fname.endswith(".svg"):
            continue
        with open(f"{src_dir}/{fname}") as f:
            svg = f.read()
        svg = re.sub(r'fill="#[0-9a-fA-F]{3,6}"', f'fill="{c["chrome"]}"', svg, count=1)
        write(f"{dst_dir}/{fname}", svg)


def apply(ctx):
    c = ctx.c
    out = ctx.out
    content = f"""* {{
    background-image: none;
    box-shadow: none;
    font-family: "Rajdhani", "JetBrains Mono", sans-serif;
}}

window {{
    background-color: {rgba(c['color0'], 0.92)};
}}

button {{
    border-radius: 0;
    border-color: {c['dim']};
    text-decoration-color: {c['foreground']};
    color: {c['chrome']};
    background-color: {c['background']};
    border-style: solid;
    border-width: 1px;
    background-repeat: no-repeat;
    background-position: center;
    background-size: 22%;
    font-size: 14px;
    letter-spacing: 0.05em;
}}

button:focus, button:active, button:hover {{
    background-color: {c['dim']};
    border-color: {c['accent']};
    color: {c['foreground']};
    outline-style: none;
}}

#lock {{
    background-image: image(url("{out}/.config/wlogout/icons/lock.svg"));
}}

#logout {{
    background-image: image(url("{out}/.config/wlogout/icons/logout.svg"));
}}

#suspend {{
    background-image: image(url("{out}/.config/wlogout/icons/suspend.svg"));
}}

#hibernate {{
    background-image: image(url("{out}/.config/wlogout/icons/hibernate.svg"));
}}

#shutdown {{
    background-image: image(url("{out}/.config/wlogout/icons/shutdown.svg"));
}}

#reboot {{
    background-image: image(url("{out}/.config/wlogout/icons/reboot.svg"));
}}
"""
    write(f"{out}/.config/wlogout/style.css", content)
    _apply_icons(ctx)
