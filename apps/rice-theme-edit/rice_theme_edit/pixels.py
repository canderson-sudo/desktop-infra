"""Image -> RGB, via GdkPixbuf (no Pillow needed)."""
import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf  # noqa: E402


def load_rgb(path, max_dim=160):
    """Downscaled [(r,g,b), ...] plus (w, h) for extraction."""
    pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, max_dim, max_dim, True)
    data = pb.get_pixels()
    ch, rs = pb.get_n_channels(), pb.get_rowstride()
    w, h = pb.get_width(), pb.get_height()
    out = []
    for y in range(h):
        base = y * rs
        for x in range(w):
            o = base + x * ch
            out.append((data[o], data[o + 1], data[o + 2]))
    return out, (w, h)


def sample_at(path, fx, fy):
    """fx, fy in [0,1] -> the nearest full-res pixel as (r,g,b)."""
    pb = GdkPixbuf.Pixbuf.new_from_file(path)
    w, h = pb.get_width(), pb.get_height()
    x = min(w - 1, max(0, int(fx * w)))
    y = min(h - 1, max(0, int(fy * h)))
    data = pb.get_pixels()
    ch, rs = pb.get_n_channels(), pb.get_rowstride()
    o = y * rs + x * ch
    return (data[o], data[o + 1], data[o + 2])
