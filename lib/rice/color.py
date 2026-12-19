"""Colour maths — hex/RGB/HSL, WCAG contrast, and a 16-colour ANSI ramp.
Pure stdlib. RGB tuples are 0-255 ints; HSL is (h 0-360, s 0-1, l 0-1)."""
import colorsys


def hex_to_rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def rgb_to_hex(rgb):
    r, g, b = (max(0, min(255, int(round(x)))) for x in rgb)
    return f"#{r:02x}{g:02x}{b:02x}"


def rgb_to_hsl(rgb):
    r, g, b = (x / 255 for x in rgb)
    h, l, s = colorsys.rgb_to_hls(r, g, b)   # note: hls order
    return (h * 360, s, l)


def hsl_to_rgb(h, s, l):
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360, l, s)
    return (round(r * 255), round(g * 255), round(b * 255))


def hex_to_hsl(h):
    return rgb_to_hsl(hex_to_rgb(h))


def hsl_to_hex(h, s, l):
    return rgb_to_hex(hsl_to_rgb(h, s, l))


def with_hsl(hex_color, *, h=None, s=None, l=None):
    ch, cs, cl = hex_to_hsl(hex_color)
    return hsl_to_hex(ch if h is None else h,
                      cs if s is None else s,
                      cl if l is None else l)


def mix(a, b, t):
    """Blend two hex colours, t in [0,1] toward b."""
    ra, ga, ba = hex_to_rgb(a)
    rb, gb, bb = hex_to_rgb(b)
    return rgb_to_hex((ra + (rb - ra) * t, ga + (gb - ga) * t, ba + (bb - ba) * t))


# ------------------------------------------------------------- contrast ---

def _lin(c):
    c /= 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def rel_luminance(rgb):
    r, g, b = (_lin(x) for x in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(hex1, hex2):
    l1 = rel_luminance(hex_to_rgb(hex1))
    l2 = rel_luminance(hex_to_rgb(hex2))
    lo, hi = sorted((l1, l2))
    return round((hi + 0.05) / (lo + 0.05), 2)


def wcag_level(ratio, *, large=False):
    if large:
        return "AAA" if ratio >= 4.5 else "AA" if ratio >= 3 else "fail"
    return "AAA" if ratio >= 7 else "AA" if ratio >= 4.5 else "fail"


# ----------------------------------------------------------- ANSI ramp ---

# hue anchors for colours 1..6: red green yellow blue magenta cyan
_ANSI_HUES = [8, 128, 44, 214, 306, 176]


def ansi_ramp(bg, fg, accent):
    """A plausible color0..color15 seeded from bg / fg / accent. A starting
    point — the editor lets every slot be nudged afterward."""
    _, a_s, a_l = hex_to_hsl(accent)
    norm_s = max(0.35, min(0.7, a_s))
    norm_l = 0.58
    bright_l = 0.72

    out = [""] * 16
    out[0] = with_hsl(bg, l=min(0.16, hex_to_hsl(bg)[2] + 0.05))
    out[8] = mix(bg, fg, 0.38)
    out[7] = mix(fg, bg, 0.14)
    out[15] = fg
    for i, hue in enumerate(_ANSI_HUES, start=1):
        out[i] = hsl_to_hex(hue, norm_s, norm_l)
        out[i + 8] = hsl_to_hex(hue, min(0.8, norm_s + 0.1), bright_l)
    return out
