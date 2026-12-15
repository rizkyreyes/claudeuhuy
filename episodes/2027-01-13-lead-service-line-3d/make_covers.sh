#!/usr/bin/env bash
# Cover heroes for lead-service-line-3d. Heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16) from PA/PB/PC; this script is only the fal.ai fallback.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# Usage: bash episodes/2027-01-13-lead-service-line-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no faces, no hands, no animals. Keep the top third of the image dark, calm and empty."
# The named object (LEAD PIPE) must be whole and recognisable: the dull grey lead service line running from the street to the house.
PA="Photoreal premium CGI cutaway of an older American two-story house and its front yard at dusk, the ground cut away in cross-section showing the water main under the street, a curb shutoff valve, and a dull grey lead water pipe running under the lawn into the basement, the lead pipe glowing with a faint warning-red rim light, warm amber light in the house windows, dark near-black sky, the whole house and the whole pipe run fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI cross-section of a dull grey lead water pipe passing through a basement foundation wall, the pipe cut open lengthwise to show a thin mineral crust lining its inside wall and clear water flowing through it, warm amber glow inside the pipe, the basement wall and the water meter visible, dark near-black background, the whole pipe fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI of an old house basement corner: a dull grey lead water pipe coming up through the concrete floor and foundation wall to a shutoff valve and water meter, one bright shiny silver scratch mark on the grey pipe, warm amber work light, dark near-black background, the whole pipe run and the meter fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
