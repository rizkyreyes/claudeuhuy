#!/usr/bin/env bash
# commit-prep.sh <episode folder> "<queue row>" "<insert after id>" "<run-log line>" "<commit title>": add a prepared batch episode by name, commit and push
set -euo pipefail; cd "$(dirname "$0")/../.."; E="episodes/$1"
python - "$2" "$3" "$4" <<'P'
import sys
row,aft,log=sys.argv[1:4]; b=open('state/queue-3d.md','rb').read(); nl=b'\r\n' if b'\r\n' in b else b'\n'; L=b.split(nl)
if not any(l.startswith(row[:8].encode()) for l in L): i=next(k for k,l in enumerate(L) if l.startswith(('| '+aft).encode())); L.insert(i+1,row.encode()); open('state/queue-3d.md','wb').write(nl.join(L))
b=open('docs/run-log.md','rb').read(); nl=b'\r\n' if b.endswith(b'\r\n') else b'\n'; open('docs/run-log.md','wb').write(b.rstrip(b'\r\n')+nl+log.encode()+nl)
P
for f in PLAN.md assets/vo build_scene.py cap_pauses.py cover.md cut_vo.py finish.sh format-scan.md make_covers.sh mix.py polyhaven.txt publish.md render-notes.md script.json sfx sheet.sh sheet_type.py short.json sources.txt synth_sfx.js t.sh timeline.json type upgrade.json; do git add "$E/$f" 2>/dev/null || echo "missing $f"; done
git add pipeline3d/kit docs/run-log.md state/queue-3d.md
git commit -q -m "$5

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"; git push -q; git log --oneline -1 | cat
