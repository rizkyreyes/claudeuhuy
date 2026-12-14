#!/usr/bin/env bash
# Cover heroes for roman-concrete-3d. Heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16) from PA/PB/PC; this script is only the fal.ai fallback.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (ROMAN CONCRETE) must be whole and recognisable: a whole block or pier of rough ancient concrete with volcanic aggregate and white lime specks.
# Usage: bash episodes/2026-12-29-roman-concrete-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no faces, no animals. Keep the top third of the image dark, calm and empty."
PA="Photoreal premium CGI of a whole block of ancient Roman concrete on a dark stone plinth, rough grey-beige surface with reddish volcanic rock pieces and small bright white lime lumps, one jagged crack down the front filled with sparkling white calcite crystals that glow softly, warm amber rim light, dark near-black studio background, the whole block fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI cross-section of an ancient Roman harbor pier made of rough concrete standing in a calm sea at sunset, the sea cut open like an aquarium showing the whole pier underwater down to the sandy seabed, tiny glowing crystals in its pores, warm amber sky low on the horizon, the whole pier fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI of two concrete blocks side by side on a dark background: the left an ancient rough Roman concrete block, intact, with white lime specks; the right a modern concrete block cut open with orange rusted, swollen steel bars inside and glowing red cracks splitting it, warm amber rim light, both blocks whole and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
