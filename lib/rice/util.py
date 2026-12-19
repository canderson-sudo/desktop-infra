"""Pure helpers — no environment, no side effects beyond the filesystem write."""
import os


def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(content)


def rgba(hex_color, alpha):
    """GTK CSS (waybar) doesn't accept 8-digit #rrggbbaa hex, only rgba()."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r}, {g}, {b}, {alpha})"


def rgb_triple(hex_color):
    """'12,7,8' — the format kdeglobals wants."""
    h = hex_color.lstrip("#")
    return f"{int(h[0:2],16)},{int(h[2:4],16)},{int(h[4:6],16)}"
