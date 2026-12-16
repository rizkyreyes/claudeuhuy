"""Sentences of an episode's VO with their times in the final video.
   python short-sentences.py <episode-dir> [--json]
Used to choose the 35-50 s YouTube/Instagram short cut (short.json, see short-cut.sh).
A sentence runs from its first word's cue to the next sentence's first cue (pause included)."""
import json, re, sys
from pathlib import Path

def sentences(ep):
    ep = Path(ep)
    text = " ".join(s["text"] for s in json.loads((ep / "script.json").read_text(encoding="utf-8"))["scenes"])
    tl = json.loads((ep / "timeline.json").read_text(encoding="utf-8"))
    # cue keys are the spoken words (repeats get a digit suffix); dict order = spoken order.
    # Align the script's words to them; words cut from the take find no cue and are marked.
    norm = lambda w: re.sub(r"[^a-z]", "", w.lower())
    cues = [(norm(re.sub(r"\d+$", "", k)) or k, t) for k, t in tl["cues"].items()]
    sents = [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]
    out, ci, matched = [], 0, 0
    for s in sents:
        times, cut = [], []
        for w in s.split():
            for part in re.split(r"[-–—]", w):
                nw = norm(part)
                if not nw:
                    continue
                hit = next((j for j in range(ci, min(ci + 4, len(cues))) if cues[j][0] == nw), None)
                if hit is None:
                    cut.append(part)
                else:
                    times.append(cues[hit][1]); ci = hit + 1; matched += 1
        if times:
            out.append({"text": s, "start": times[0], "cut": len(cut)})
    for k, s in enumerate(out):
        s["end"] = out[k + 1]["start"] if k + 1 < len(out) else tl["duration"]
    return out, tl["duration"], matched, len(cues)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ss, dur, nw, nc = sentences(sys.argv[1])
    if "--json" in sys.argv:
        print(json.dumps(ss)); sys.exit()
    if nw != nc:
        print(f"WARN {nc - nw} of {nc} cues not matched to the script: check those times against the video")
    for k, s in enumerate(ss):
        mark = f" [{s['cut']} words not spoken]" if s["cut"] else ""
        print(f"{k:2d} {s['start']:6.2f}-{s['end']:6.2f} ({s['end']-s['start']:4.1f}s) {s['text']}{mark}")
    print(f"video {dur:.2f} s")
