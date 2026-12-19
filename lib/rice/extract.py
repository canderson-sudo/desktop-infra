"""Wallpaper -> palette. Pure Python: median-cut on a list of RGB tuples
(the caller loads/downscales the image; GdkPixbuf in the GUI). Then map the
dominant colours onto the palette roles with simple heuristics."""
from . import color

# palette [colors] keys the editor fills
COLOR_ROLES = (
    ["background", "foreground", "cursor", "selection_bg"]
    + [f"color{i}" for i in range(16)]
    + ["accent", "accent_deep", "dim", "muted", "chrome"]
)


# ------------------------------------------------------------ median cut --

def _cut(pixels, depth):
    if depth == 0 or len(pixels) <= 1:
        n = len(pixels) or 1
        r = sum(p[0] for p in pixels) / n
        g = sum(p[1] for p in pixels) / n
        b = sum(p[2] for p in pixels) / n
        return [(r, g, b)]
    ranges = [max(p[c] for p in pixels) - min(p[c] for p in pixels) for c in range(3)]
    axis = ranges.index(max(ranges))
    pixels.sort(key=lambda p: p[axis])
    mid = len(pixels) // 2
    return _cut(pixels[:mid], depth - 1) + _cut(pixels[mid:], depth - 1)


def dominant(pixels, k=8):
    """Return up to k representative colours (hex), most-common first-ish."""
    depth = max(1, (k - 1).bit_length())
    boxes = _cut(list(pixels), depth)
    # dedupe near-identicals, keep the k most saturated-and-distinct
    seen = []
    for c in boxes:
        hexv = color.rgb_to_hex(c)
        if all(_dist(hexv, s) > 18 for s in seen):
            seen.append(hexv)
    return seen[:k] if seen else ["#808080"]


def _dist(h1, h2):
    a, b = color.hex_to_rgb(h1), color.hex_to_rgb(h2)
    return sum(abs(x - y) for x, y in zip(a, b)) / 3


# --------------------------------------------------------- role assign ---

def _clamp(x, lo, hi):
    return max(lo, min(hi, x))


def assign_roles(dom, pixels):
    """dom: hex list from dominant(); pixels: the full RGB sample.
    Returns a full {role: hex} dict for palette [colors]."""
    by_l = sorted(dom, key=lambda h: color.hex_to_hsl(h)[2])
    darkest, lightest = by_l[0], by_l[-1]

    # accent: most vivid mid-toned colour (avoid near-black / near-white)
    def _vividness(h):
        _, s, l = color.hex_to_hsl(h)
        return s * min(l, 1 - l) * (1.0 if 0.22 < l < 0.82 else 0.15)
    pick = max(dom, key=_vividness)

    n = len(pixels) or 1
    avg_l = color.hex_to_hsl(color.rgb_to_hex(
        (sum(p[0] for p in pixels) / n, sum(p[1] for p in pixels) / n,
         sum(p[2] for p in pixels) / n)))[2]

    if avg_l < 0.5:  # dark wallpaper -> dark theme
        bg = color.with_hsl(darkest, l=_clamp(color.hex_to_hsl(darkest)[2], 0.06, 0.12))
        fg = color.with_hsl(lightest, l=_clamp(color.hex_to_hsl(lightest)[2], 0.88, 0.94))
    else:
        bg = color.with_hsl(lightest, l=_clamp(color.hex_to_hsl(lightest)[2], 0.93, 0.97))
        fg = color.with_hsl(darkest, l=_clamp(color.hex_to_hsl(darkest)[2], 0.08, 0.16))

    ah, as_, al = color.hex_to_hsl(pick)
    accent = color.hsl_to_hex(ah, _clamp(as_, 0.45, 0.8), _clamp(al, 0.45, 0.63))
    accent_deep = color.with_hsl(accent, l=_clamp(color.hex_to_hsl(accent)[2] - 0.16, 0.24, 0.45))
    dim = color.mix(bg, fg, 0.22)
    muted = color.mix(bg, fg, 0.5)
    chrome = color.mix(fg, bg, 0.25)

    ramp = color.ansi_ramp(bg, fg, accent)
    roles = {
        "background": bg, "foreground": fg,
        "cursor": accent, "selection_bg": dim,
        "accent": accent, "accent_deep": accent_deep,
        "dim": dim, "muted": muted, "chrome": chrome,
    }
    for i in range(16):
        roles[f"color{i}"] = ramp[i]
    return roles
