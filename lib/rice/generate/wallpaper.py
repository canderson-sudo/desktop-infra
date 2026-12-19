import os
import shutil

from .. import reload


def apply(ctx):
    w = ctx.wallpaper
    src_dp1 = f"{ctx.themes_dir}/{ctx.name}/{w['dp1']}"
    src_hdmi = f"{ctx.themes_dir}/{ctx.name}/{w['hdmi']}"
    dst_dp1 = f"{ctx.out}/Pictures/wallpapers/current-dp1.jpg"
    dst_hdmi = f"{ctx.out}/Pictures/wallpapers/current-hdmi.jpg"
    os.makedirs(os.path.dirname(dst_dp1), exist_ok=True)
    shutil.copyfile(src_dp1, dst_dp1)
    shutil.copyfile(src_hdmi, dst_hdmi)
    if not ctx.dry_run:
        reload.hyprpaper(dst_dp1, dst_hdmi)
