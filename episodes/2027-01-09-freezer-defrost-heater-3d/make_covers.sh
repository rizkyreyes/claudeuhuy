#!/usr/bin/env bash
# Cover heroes for freezer-defrost-heater-3d. Heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16) from PA/PB/PC; this script is only the fal.ai fallback.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (FREEZER HEATER) must be shown on a whole, recognisable fridge: the freezer back cut open with the heater glowing under the coil.
# Usage: bash episodes/2027-01-09-freezer-defrost-heater-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no faces, no animals. Keep the top third of the image dark, calm and empty."
PA="Photoreal premium CGI of a whole white top-freezer refrigerator in a dark kitchen at night, the freezer's back wall shown as a cutaway: a frosty aluminium cooling coil with a red-hot glowing heater rod under it, warm amber glow against the icy blue frost, the whole fridge fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of a whole white refrigerator with the freezer door open, cold mist spilling out, the freezer back wall see-through like an x-ray showing ice melting off a coil above a glowing orange heater, dark near-black background, warm amber rim light, the whole fridge fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI exploded view of a whole white refrigerator, its hidden freezer coil, glowing defrost heater and drain tube floating out behind it, a block of ice melting into drops, dark studio background with a warm amber glow, the whole fridge fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
