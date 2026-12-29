#!/usr/bin/env bash
# t.sh <outdir> <times> [pct] [samples] [extra args]: test stills + contact sheet
cd "$(dirname "$0")"; . ../../pipeline3d/bin/env.sh; O=$1; T=$2; P=${3:-40}; S=${4:-16}; shift 4 2>/dev/null || shift $#
mkdir -p "$O"; rm -f "$O"/still_*.png
"$BLENDER" -b -y -P build_scene.py -- --stills "$T" --pct $P --samples $S --out "$O" "$@" --cycles-device OPTIX > "$O/log.txt" 2>&1
grep -E "Traceback|Error|build_scene.py|STILL|skipped|Cycles device|DUR|built" "$O/log.txt" | cut -c1-260 | tail -40; bash sheet.sh "$O" ${COLS:-6}
