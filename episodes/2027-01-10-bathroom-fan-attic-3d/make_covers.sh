#!/usr/bin/env bash
# Cover heroes for bathroom-fan-attic-3d. Heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16) from PA/PB/PC; this script is only the fal.ai fallback.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (BATHROOM FAN) must be whole and recognisable: the ceiling fan housing + grille, with its duct running up into a cutaway attic.
# Usage: bash episodes/2027-01-10-bathroom-fan-attic-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no faces, no animals. Keep the top third of the image dark, calm and empty."
PA="Photoreal premium CGI cross-section of a small house at night: a steamy bathroom below with a white ceiling exhaust fan, the ceiling cut away to show the fan's metal box and a silver flex duct running up through a dark attic and dumping glowing white steam onto pink insulation, frost and dark mold on the wooden roof boards above, warm amber glow from the bathroom, the whole fan and duct clearly visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of a white bathroom ceiling exhaust fan seen from below, the ceiling around it cut away like an x-ray revealing the metal fan housing, the spinning blower wheel and a silver duct rising into a dark attic, wisps of steam being pulled up, dark near-black background with a warm amber rim light, the whole fan fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI exploded view of a bathroom exhaust fan: grille, metal housing, blower wheel and motor floating apart, a silver duct leading up to a black roof vent cap with its flap open and steam escaping into a cold winter night sky, dark studio background with a warm amber glow, the whole fan fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
