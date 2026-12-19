"""Look & Feel page — edits the theme's effective hypr.toml settings.

Reads/writes a plain dict (`settings`); the window owns loading it via
rice.themes.load_settings(theme, "hypr") and saving via
rice.themes.save_settings(theme, "hypr", settings).
"""
import gi

gi.require_version("Adw", "1")
from gi.repository import Adw  # noqa: E402

from ..fields import Fields

LAYOUTS = ["dwindle", "master", "scrolling"]
ANIM_PRESETS = ["snappy", "smooth", "instant", "custom"]

KIND = "hypr"
TITLE = "Look & Feel"
ICON = "preferences-desktop-display-symbolic"


def build(settings, on_change):
    """Return an Adw.PreferencesPage whose rows mutate `settings` in place
    and call on_change(). The Fields instance stays alive via the row
    signal closures."""
    page = Adw.PreferencesPage(title=TITLE, icon_name=ICON)
    f = Fields(settings, on_change)

    g = Adw.PreferencesGroup(title="Windows")
    g.add(f.spin("Inner gap", ["gaps_in"], 0, 40, 1))
    g.add(f.spin("Outer gap", ["gaps_out"], 0, 40, 1))
    g.add(f.spin("Border width", ["border_size"], 0, 12, 1))
    g.add(f.combo("Tiling layout", ["layout"], LAYOUTS))
    g.add(f.switch("Resize windows by dragging the border", ["resize_on_border"]))
    g.add(f.switch("Allow screen tearing", ["allow_tearing"],
                   subtitle="For games — off unless you know you want it"))
    page.add(g)

    g = Adw.PreferencesGroup(title="Corners")
    g.add(f.spin("Corner radius", ["rounding"], 0, 30, 1, subtitle="0 = square"))
    g.add(f.spin("Roundness curve", ["rounding_power"], 1, 10, 1,
                 subtitle="2 = a circle, higher = squircle"))
    page.add(g)

    g = Adw.PreferencesGroup(title="Opacity")
    g.add(f.spin("Focused window", ["active_opacity"], 0.0, 1.0, 0.05, digits=2))
    g.add(f.spin("Unfocused window", ["inactive_opacity"], 0.0, 1.0, 0.05, digits=2))
    page.add(g)

    g = Adw.PreferencesGroup(title="Blur")
    g.add(f.switch("Enabled", ["blur", "enabled"]))
    g.add(f.spin("Size", ["blur", "size"], 0, 20, 1))
    g.add(f.spin("Passes", ["blur", "passes"], 1, 5, 1))
    g.add(f.spin("Vibrancy", ["blur", "vibrancy"], 0.0, 1.0, 0.01, digits=4))
    page.add(g)

    g = Adw.PreferencesGroup(title="Shadow")
    g.add(f.switch("Enabled", ["shadow", "enabled"]))
    g.add(f.spin("Range", ["shadow", "range"], 0, 40, 1))
    g.add(f.spin("Render power", ["shadow", "render_power"], 1, 5, 1))
    page.add(g)

    g = Adw.PreferencesGroup(
        title="Animations",
        description="Preset is saved now; the generator honours it in a later step.")
    g.add(f.combo("Preset", ["animations", "preset"], ANIM_PRESETS))
    page.add(g)

    return page
