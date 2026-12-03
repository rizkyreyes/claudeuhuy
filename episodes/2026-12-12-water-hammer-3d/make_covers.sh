#!/usr/bin/env bash
# Cover heroes for water-hammer-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-12-water-hammer-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no gauges with numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="a house wall shown as a technical cutaway: the drywall is cut away between two wooden studs, revealing a copper water pipe rising from the floor to a brass washing-machine valve with a blue handle, the copper pipe itself sliced open lengthwise so the water inside is visible, and a bright red-orange glowing shock wave pulse inside the water near the valve, the copper pipe slightly bent and knocking against the wooden stud"
PA="Photoreal premium CGI of $B, a clean modern laundry room in soft daylight, a white front-load washing machine partly visible at the side, crisp cut faces of drywall and studs. Vertical 9:16 composition, the copper pipe and the glowing red pulse big in the middle. $N"
PB="Photoreal premium CGI close-up of $B, low dramatic camera along the pipe, small wood dust bursting where the copper pipe hits the stud, the red shock glow racing down the cut-open pipe, dark studio background with a deep teal rim light and sharp highlights on the copper. Vertical 9:16 composition, the pipe big in the middle. $N"
PC="Photoreal premium CGI of $B, plus a cut-open stainless steel water hammer arrestor cylinder standing on a tee above the pipe, showing a grey piston with red O-rings, glowing pale air above it and blue water below, warm evening lamp light in a basement laundry corner with a small window showing dusk. Vertical 9:16 composition, the pipe and the arrestor big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
