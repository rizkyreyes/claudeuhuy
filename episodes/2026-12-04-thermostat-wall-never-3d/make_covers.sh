#!/usr/bin/env bash
# Cover heroes for thermostat-wall-never-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-04-thermostat-wall-never-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="a generic white rectangular digital wall thermostat with a dark screen and a small glowing ring"
PA="Photoreal premium CGI cutaway of a cozy American living room, front wall removed like a dollhouse, a hard beam of late-afternoon sunlight streaming through a window and landing on $B mounted on the wall, the thermostat glowing hot red inside the beam, the rest of the room tinted cold blue with faint frost on the window, dramatic contrast between warm beam and cold room. Vertical 9:16 composition, the thermostat clearly visible in the middle. $N"
PB="Photoreal premium CGI split image of two walls: on the left $B on a sunny outside wall next to a window, glowing red with a bold red X shape made of light behind it; on the right the same thermostat on a calm interior hallway wall glowing green with a soft green check-ring of light, clean evening light, high-tech look. Vertical 9:16 composition, both thermostats big. $N"
PC="Photoreal premium CGI macro cross-section of a house wall cut open, $B cut in half showing its circuit board and a tiny glowing sensor chip, an unsealed hole behind it where a cable comes out of the wall cavity, streams of glowing cyan cold air rising up the cavity between wooden studs and pink insulation and blowing through the hole onto the sensor, dark moody studio light. Vertical 9:16 composition, the sensor and hole big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
