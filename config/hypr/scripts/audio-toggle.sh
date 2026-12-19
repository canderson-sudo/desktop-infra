#!/bin/bash
# Toggle default audio device between the Razer Barracuda X headset and the Scarlett 18i20 (outs/ins 1-2)

BARRACUDA_SINK="alsa_output.usb-1532_Razer_Barracuda_X_2.4_O001000007-00.analog-stereo"
BARRACUDA_SOURCE="alsa_input.usb-1532_Razer_Barracuda_X_2.4_O001000007-00.mono-fallback"
SCARLETT_SINK="alsa_output.usb-Focusrite_Scarlett_18i20_USB_P9PDG909501688-00.HiFi__Direct1__sink"
SCARLETT_SOURCE="alsa_input.usb-Focusrite_Scarlett_18i20_USB_P9PDG909501688-00.HiFi__Direct2__source"

current_sink="$(pactl get-default-sink)"

if [ "$current_sink" = "$BARRACUDA_SINK" ]; then
    new_sink="$SCARLETT_SINK"
    new_source="$SCARLETT_SOURCE"
    label="Scarlett 18i20 (outs 1-2)"
else
    new_sink="$BARRACUDA_SINK"
    new_source="$BARRACUDA_SOURCE"
    label="Razer Barracuda X"
fi

pactl set-default-sink "$new_sink"
pactl set-default-source "$new_source"

pactl list short sink-inputs | cut -f1 | while read -r id; do
    pactl move-sink-input "$id" "$new_sink" 2>/dev/null
done

pactl list short source-outputs | cut -f1 | while read -r id; do
    pactl move-source-output "$id" "$new_source" 2>/dev/null
done

dunstify -a "audio-toggle" -r 9981 "Audio switched" "$label" 2>/dev/null
