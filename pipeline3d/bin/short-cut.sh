#!/usr/bin/env bash
# YouTube + Instagram short cut (Rizky 16 Dec 2026: 35-50 s there, FB + TikTok keep the full video).
#   short-cut.sh <episode>
# Reads <episode>/short.json {"keep":[sentence numbers from short-sentences.py]} and cuts those
# sentences out of the finished <Name>.mp4 into <Name>-short.mp4 (short audio fades at each join).
# render-loop.sh runs it after every episode that has a short.json.
set -euo pipefail
. "$(dirname "$0")/env.sh"
EP="$(ep_dir "$1")"; cd "$EP"
[ -f short.json ] || { echo "no short.json in $EP" >&2; exit 1; }
SRC=$(ls [A-Z]*.mp4 2>/dev/null | grep -v -- '-short\.mp4$' | head -1)
[ -n "$SRC" ] || { echo "no finished MP4 in $EP" >&2; exit 1; }
OUT="${SRC%.mp4}-short.mp4"
FILTER=$(python -I "$REPO/pipeline3d/bin/short-sentences.py" . --json | python -I -c '
import json, sys
ss = json.load(sys.stdin); keep = json.load(open("short.json"))["keep"]
# merge neighbouring sentences into runs so a cut only happens where a sentence was dropped
runs = []
for k in sorted(keep):
    a, b = ss[k]["start"], ss[k]["end"]
    if runs and abs(runs[-1][1] - a) < 0.01: runs[-1][1] = b
    else: runs.append([max(0.0, a - 0.12) if not runs else a - 0.06, b])
runs[0][0] = 0.0                        # always keep the opening frame
for r in runs[:-1]: r[1] -= 0.15        # a cue sits a little after the word onset: stop before the dropped sentence starts
f, n = [], len(runs)
for i, (a, b) in enumerate(runs):
    d = b - a
    f.append(f"[0:v]trim={a:.3f}:{b:.3f},setpts=PTS-STARTPTS[v{i}]")
    f.append(f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.04,afade=t=out:st={max(0,d-0.06):.3f}:d=0.06[a{i}]")
f.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]")
print(";".join(f))
sys.stderr.write(f"{n} runs, {sum(b-a for a,b in runs):.1f} s\n")
')
"$FFMPEG" -v error -y -i "$SRC" -filter_complex "$FILTER" -map "[v]" -map "[a]" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart "$OUT"
echo "SHORT $EP/$OUT $(dur_ms "$OUT") ms"
