#!/bin/bash
# no_focus keeps conky from stealing keyboard focus, but doesn't affect
# stacking order — this drops it behind whatever else is open.
sleep 1
hyprctl eval "return hl.dsp.window.alter_zorder({ mode = 'bottom', window = 'class:^conky-arasaka$' })"
