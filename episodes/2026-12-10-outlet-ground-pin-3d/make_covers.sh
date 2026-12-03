#!/usr/bin/env bash
# Cover heroes for outlet-ground-pin-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-10-outlet-ground-pin-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="a generic white North American three-prong wall outlet (duplex receptacle, two slots and a round ground hole below them) in a house wall, the wall cut open like a technical cross-section showing the wooden studs, the blue outlet box and three wires behind it: a black hot wire, a white neutral wire and a bare copper ground wire running through the studs to an open breaker panel"
PA="Photoreal premium CGI of $B, front three-quarter view, the round ground hole and the bare copper ground wire glowing bright gold all the way to the panel, a modern laundry room with soft evening light, a plain metal-cased washing machine partly visible beside the outlet. Vertical 9:16 composition, the outlet big in the middle. $N"
PB="Photoreal premium CGI close-up of $B, a three-prong plug half inserted into the outlet, its round ground pin glowing gold, the black hot wire glowing red-hot inside the cut-open wall, dramatic dark blue night lighting with sparks. Vertical 9:16 composition, the outlet and plug big in the middle. $N"
PC="Photoreal premium CGI of $B, side cutaway from slightly above, the copper ground wire glowing cyan from the outlet down through the wall to the open breaker panel, warm daylight kitchen with white tiles in the soft-focus background. Vertical 9:16 composition, the outlet, wires and panel big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
