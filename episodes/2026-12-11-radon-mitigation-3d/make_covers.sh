#!/usr/bin/env bash
# Cover heroes for radon-mitigation-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-11-radon-mitigation-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="a generic suburban house shown as a technical cross-section cutaway: the basement on a concrete floor slab over a layer of gravel and brown soil, a white PVC radon vent pipe rising from a small suction pit under the slab straight up through the basement, the living floor and the attic, an inline radon fan on the pipe in the attic, and the pipe exhausting a little above the roof; glowing red particles of radon gas rising from the soil and being pulled into the pipe and out above the roof"
PA="Photoreal premium CGI of $B, straight front cross-section view of the whole house from roof to deep soil, warm golden sunset sky behind the roof, dark trees on the horizon, the glowing red gas trail up the white pipe as the one bright focus. Vertical 9:16 composition, the house big in the middle. $N"
PB="Photoreal premium CGI close-up of $B, low angle at the basement floor: the suction pit and the pipe base big in the foreground, a small U-tube manometer on the pipe with bright orange liquid at uneven levels, red radon particles streaming through cyan-lit gravel into the pipe, dramatic dark blue night lighting. Vertical 9:16 composition, the pipe and manometer big in the middle. $N"
PC="Photoreal premium CGI of $B, three-quarter view from slightly above, a snowy winter evening with soft snow on the roof and the ground, warm lit windows, the red glowing gas plume leaving the pipe above the roof, cool blue sky. Vertical 9:16 composition, the house section big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
