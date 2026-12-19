# Rice theme engine — feature backlog

Ideas discussed but not yet built, roughly grouped. Not a per-theme checklist
— see `CHECKLIST.md` in this directory for "how do I build/finish a theme."
Check items off and move them to a changelog note (or just delete the line)
once done.

## Screensaver / idle dimming

- [x] Core mechanism built: a dedicated `hypridle` listener (30 min)
      fires `screensaver-start.sh` / `-stop.sh`. The old DPMS-off and
      suspend listeners were removed entirely per request (screens no
      longer power off or suspend on inactivity — only the screensaver
      fires now).
- [x] Video playback verified end-to-end, first with a synthetic clip,
      then with Frieren's real clip (`~/Downloads/frieren.mp4`, moved to
      `~/.config/rice-themes/frieren/screensaver.mp4`, 4K AV1). **Not
      using `mpvpaper`** — its own layer-shell EGL renderer hits an
      unresolved upstream NVIDIA bug (`gladLoadGLLoader` fails right after
      EGL context creation, GhostNaN/mpvpaper#65, no known fix — confirmed
      by reproducing it directly on this machine). Using plain `mpv`
      instead with `--gpu-context=waylandvk` (Vulkan doesn't have the
      bug), placed/fullscreened per monitor via two Hyprland window rules
      (`rice-screensaver-dp1`/`-hdmi` in `hyprland.lua`, matched on
      `--title`). `mpvpaper` package is unused now — can be removed
      (`yay -Rns mpvpaper`), not required.
- [x] Now dims *and* plays video together (`dim-overlay.py` layered on
      top of the video at low alpha, not either/or) — falls back to
      dim-only (higher alpha) when the active theme has no
      `screensaver.mp4`.
- [x] Unconditional kill switch: `Super+Shift+Escape` runs
      `screensaver-stop.sh` directly, independent of `hypridle`'s state or
      window focus. This exists because of a real incident — manually
      launching the screensaver script (bypassing `hypridle`) left it
      unkillable by mouse/keyboard and required a hard restart. Don't
      remove this keybind.
- [ ] **Mouse-move dismissal is unverified.** Every attempt to prove
      `hypridle`'s on-timeout → on-resume path live, through this chat,
      failed to produce a real trigger inside available test windows —
      but the first two "successful" observations were later found to be
      false positives from a `pgrep -f` self-match bug in the test script
      (Claude Code wraps commands in a shell that echoes the command text
      itself, so `pgrep -f "<the pattern I was searching for>"` matched
      its own wrapper). The corrected test (`pgrep -x mpv`) never once
      caught a real trigger in ~5 minutes of trying, but genuine
      uninterrupted idle is hard to land live in an active chat session,
      so this isn't confirmed as a real bug either. Config is structurally
      correct (`hypridle` registers the rule, `on-resume` path is right,
      inhibit locks confirmed working). Revisit by observing it trigger
      during real unattended use — if it dims/plays but doesn't clear on
      real input, that's a genuine bug to chase; `Super+Shift+Escape`
      is the guaranteed fallback either way.

## Engine robustness

- [ ] `theme-set.py validate` — check a `palette.toml` has every required
      key before applying, with a clear error instead of a mid-switch
      crash (the waybar crash-loop from the 8-digit-hex bug is exactly
      the failure mode this would catch, just from a different cause).
- [ ] Rollback — snapshot `theme-current` before applying so a bad switch
      can revert with one command.
- [ ] Confirm whether Vencord's QuickCSS actually hot-reloads on file
      change (may not need the manual restart we currently document).

## New capabilities

- [ ] Per-theme `preview.png` override for the picker (falls back to
      auto-thumbnail from `wallpaper-dp1.jpg` when absent).
- [ ] Random/"surprise me" key in the picker.
- [ ] Quick-toggle to previous theme (alt-tab style), no picker needed.
- [ ] Day/night auto-switch on a schedule, reusing `theme-set.py`.
- [ ] "Persona" themes — extend the theme-fragment mechanism beyond
      colors/decoration into waybar module layout + autostart app set
      per theme (e.g. "Work" vs "Gaming"). Bigger and riskier since it
      means killing/launching real apps on switch — scope separately.

## Bigger, separate-conversation-sized

- [ ] SDDM login screen + Plymouth boot splash theming. Lives outside the
      user session (system-level, root-owned), so wiring it into
      `theme-set.py` means writing root-owned files via sudo — different
      risk profile from everything else here.

## Known gaps carried from CHECKLIST.md

- [ ] GTK icon theme (Papirus-Dark) / KDE colorscheme (`kdeglobals`) not
      theme-aware yet — static, Arasaka-authored.
