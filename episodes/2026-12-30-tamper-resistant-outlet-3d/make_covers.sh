#!/usr/bin/env bash
# Cover heroes for tamper-resistant-outlet-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (TR OUTLET) must read at a glance: one whole white US duplex wall outlet with its shutter visible.
# Usage: bash episodes/2026-12-30-tamper-resistant-outlet-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no hands, no faces, no children, no animals. Keep the top third of the image dark, calm and empty."
B="a whole white American duplex wall outlet (two receptacles on one cover plate, each with two vertical flat slots and a round ground hole below)"
PA="Photoreal premium CGI cutaway of $B floating in a dark near-black studio: the front face semi-transparent like glass so a small gold spring-loaded plastic shutter and brass metal contacts behind the slots glow with a warm amber light, a black two-prong plug approaching the upper receptacle from below at a slight angle, crisp highlights on the white plastic, the whole outlet large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI exploded view of $B in a dark studio: the cover plate, the front face, a gold plastic shutter with two slanted ramps and a tiny coil spring, the brass contact strips and the body, stacked front to back with even gaps along one diagonal, every part lit with a warm amber rim glow, the whole assembly fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI cutaway of $B low on a painted living-room wall just above a wooden baseboard at night, warm lamp light: the face cut away so the closed gold shutter behind the slots glows amber, a thin metal hairpin pushed into one slot and stopped against the shutter with a red glow at the tip, soft out-of-focus wooden toy blocks on the rug in the foreground, the outlet large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
