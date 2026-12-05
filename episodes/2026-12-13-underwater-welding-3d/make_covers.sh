#!/usr/bin/env bash
# Cover heroes for underwater-welding-3d (playbook Cover section): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option
# (falsync.mjs falls back to Nano Banana when the fal balance is out; the same prompts can be pasted into Google Flow, docs/refs/underwater-welding/REF.md).
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty for the title.
# The named thing (UNDERWATER WELDING) must read at a glance: a whole diver + the pipe + the bright arc in its bubble.
# Usage: bash episodes/2026-12-13-underwater-welding-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
mkdir -p cover
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names. The diver is generic: closed yellow commercial diving helmet with a dark opaque visor, no face visible; no other people, no animals. Keep the top third of the image dark, calm and empty."
B="a commercial diver in a black drysuit and a closed yellow diving helmet kneeling on a sandy seabed beside a large rusty steel subsea pipeline, welding its joint with a stick electrode in an orange electrode holder, the electric arc burning white-hot inside a clear gas bubble, a stream of silver bubbles rising toward the surface, sparks, the whole diver and a long section of the pipe visible"
PA="Photoreal premium CGI of $B, dark near-black deep-blue water, the arc casting a warm amber glow over the pipe, the diver and the sand, faint light shafts from far above, subject in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI cutaway of $B, the steel pipe and the welding rod shown in a clean cross-section revealing the glowing molten weld pool and the gas bubble around the arc, dark teal water, warm amber glow from the weld, subject in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI of a yellow steel dry welding habitat box sealed around a subsea pipeline on the seabed, the front wall cut away showing a welder inside in air welding the pipe joint with a bright arc and warm amber light, dark deep-blue water outside with rising bubbles, the whole habitat and pipe visible in the lower two thirds. Vertical 9:16 composition. No text, no letters, no numbers, no logos, no brand names; the welder wears a closed welding helmet, no face visible; no other people. Keep the top third of the image dark and empty."
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
