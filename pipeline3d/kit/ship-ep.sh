#!/usr/bin/env bash
# ship-ep.sh <episode folder> <Video.mp4> <media slug> <plan id> <phone copy path>: encode to media/, phone copy, queue row, run-log, commit, push
set -euo pipefail; cd "$(dirname "$0")/../.."; . pipeline3d/bin/env.sh; E="episodes/$1"; V="${2%.mp4}"; X=(-c:v libx264 -preset slow -crf 20 -maxrate 5400k -bufsize 10800k -pix_fmt yuv420p -c:a copy -movflags +faststart)
"$FFMPEG" -v error -y -i "$E/$V.mp4" "${X[@]}" "media/$3-3d.mp4" & "$FFMPEG" -v error -y -i "$E/$V-short.mp4" "${X[@]}" "media/$3-short-3d.mp4" & "$FFMPEG" -v error -y -i "$E/$V.mp4" -vf scale=720:-2 -c:v libx264 -preset fast -crf 24 -c:a copy -movflags +faststart "$5" & wait
python - "$4" "$3" <<'P'
import sys
i,s=sys.argv[1:]; b=open('state/queue-3d.md','rb').read(); nl=b'\r\n' if b'\r\n' in b else b'\n'; L=b.split(nl)
for k,l in enumerate(L):
    if l.startswith(('| '+i).encode()): L[k]=l.replace(b'| prepped |',b'| rendered |')
open('state/queue-3d.md','wb').write(nl.join(L)); b=open('docs/run-log.md','rb').read(); nl=b'\r\n' if b.endswith(b'\r\n') else b'\n'; open('docs/run-log.md','ab').write(f'- {s}-3d ({i}) rendered and finished on the laptop; full and short in media/.'.encode()+nl)
P
git add "media/$3-3d.mp4" "media/$3-short-3d.mp4" "$E/finish.sh" "$E/mix.py" "$E/timeline.json" pipeline3d/kit state/queue-3d.md docs/run-log.md; git commit -q -m "$3 ($4) rendered: full and short video

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"; git push -q; git log --oneline -1 | cat; ls -la "media/$3-3d.mp4" "media/$3-short-3d.mp4" "$5"
