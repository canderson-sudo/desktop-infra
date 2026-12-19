#!/bin/bash
# Fired by hypridle on-resume for the screensaver listener — any input
# (mouse/key) triggers this via the compositor's idle protocol, regardless
# of which window (if any) has focus, so no input handling is needed here.
pkill -f "title=rice-screensaver-dp1" 2>/dev/null
pkill -f "title=rice-screensaver-hdmi" 2>/dev/null
pkill -f "dim-overlay.py" 2>/dev/null
exit 0
