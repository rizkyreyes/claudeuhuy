// timeline.json + word times -> type/data.js for index.html
import fs from "fs"; const D = new URL("..", import.meta.url); const rd = f => JSON.parse(fs.readFileSync(new URL(f, D)));
const TL = rd("timeline.json"), W = rd("assets/vo/audio_meta.json").scenes[0].words, VO = TL.vo_offset, EV = TL.events, C = TL.cues;
const words = W.map(w => ({ t: w.text, s: w.start + VO, e: w.end + VO }));
const at = (w, a = 0) => { const n = w.toLowerCase(); const x = words.find(q => q.t.toLowerCase().replace(/[^a-z']/g, "") === n && q.s >= a - 1e-3); if (!x) throw new Error("word " + w + " @" + a); return x.s; };
// x: left edge / centre by align; y: top of the block; in: entry style; *word* = gold, ~word~ = red
const X = { x: 540, y: 236, w: 900 };
const LOW = { x: 540, y: 1090, w: 900 };
const E = k => EV["b" + k] - .03;
const T = [
  { t0: 0, t1: at("six") - .08, text: "A house of fresh logs", ...X, size: 116, w: 820, in: "up" },
  { t0: at("six"), t1: E(1), text: "*Six inches* shorter", ...X, size: 128, w: 800, in: "scale" },
  { t0: at("walls"), t1: at("roof") - .08, text: "The walls sink", ...X, size: 130, w: 900, in: "up" },
  { t0: at("roof"), t1: E(2), text: "The *roof* comes down too", ...X, size: 114, w: 820, in: "left" },
  { t0: at("window"), t1: E(3), text: "Something is *hidden* here", ...X, size: 112, w: 820, in: "up" },
  { t0: at("crack"), t1: E(4), text: "The house ~cracks its own glass~", ...X, size: 106, w: 860, in: "scale" },
  { t0: E(4) + .03, t1: E(5), text: "Why?", ...X, size: 200, in: "scale" },
  { t0: at("fresh", 12), t1: E(6), text: "Full of *water*", ...X, size: 136, w: 880, in: "up" },
  { t0: at("thinner"), t1: at("same") - .08, text: "It dries and gets *thinner*", ...X, size: 112, w: 820, in: "left" },
  { t0: at("same"), t1: E(7), text: "But *not shorter*", ...X, size: 128, w: 880, in: "scale" },
  { t0: at("little"), t1: E(8), text: "Just a little", ...X, size: 134, w: 880, in: "up" },
  { t0: at("stack"), t1: E(9), text: "A whole wall *adds up*", ...X, size: 120, w: 800, in: "up" },
  { t0: at("three"), t1: E(10), text: "*3/4 inch* per foot", ...X, size: 128, w: 800, in: "scale" },
  { t0: at("eight"), t1: at("six", 26) - .08, text: "8 foot wall", ...X, size: 140, w: 880, in: "up" },
  { t0: at("six", 26), t1: E(11), text: "~6 inches~ gone", ...X, size: 132, w: 880, in: "scale" },
  { t0: at("posts"), t1: E(12), text: "The posts stand *upright*", ...X, size: 116, w: 820, in: "left" },
  { t0: at("barely"), t1: E(13), text: "They *barely shrink*", ...X, size: 124, w: 820, in: "up" },
  { t0: at("walls", 35), t1: at("posts", 35) - .08, text: "The walls go down", ...X, size: 116, w: 820, in: "up" },
  { t0: at("posts", 35), t1: at("roof", 35) - .08, text: "The posts *don't*", ...X, size: 124, w: 880, in: "left" },
  { t0: at("stuck"), t1: E(14), text: "The roof gets ~stuck~", ...X, size: 124, w: 820, in: "scale" },
  { t0: at("screw"), t1: E(15), text: "A *big screw* under the post", ...X, size: 112, w: 820, in: "up" },
  { t0: at("screw", 42), t1: E(16), text: "A *screw jack*", ...X, size: 134, w: 880, in: "scale" },
  { t0: at("couple"), t1: at("post", 44) - .08, text: "Turned every *couple of months*", ...X, size: 108, w: 840, in: "left" },
  { t0: at("post", 44), t1: E(17), text: "The post comes *down too*", ...X, size: 116, w: 820, in: "up" },
  { t0: E(17) + .03, t1: at("pipes") - .16, text: "Stairs *slide*", ...X, size: 136, w: 880, in: "up" },
  { t0: at("pipes"), t1: E(18), text: "Pipes *slide*", ...X, size: 140, w: 880, in: "scale" },
  { t0: at("hidden", 50), t1: E(19), text: "What's *hidden* here?", ...X, size: 124, w: 820, in: "up" },
  { t0: at("empty"), t1: E(20), text: "An *empty gap*", ...X, size: 136, w: 880, in: "scale" },
  { t0: at("three", 54), t1: E(21), text: "*3 inches* tall", ...X, size: 140, w: 880, in: "up" },
  { t0: at("isn't"), t1: E(22), text: "The frame is ~not nailed~", ...X, size: 116, w: 820, in: "left" },
  { t0: at("slot"), t1: E(23), text: "The wall *slides past*", ...X, size: 120, w: 820, in: "up" },
  { t0: at("without"), t1: at("wall", 62) - .08, text: "No gap?", ...X, size: 160, w: 880, in: "scale" },
  { t0: at("wall", 62), t1: E(24), text: "The wall ~lands on the window~", ...X, size: 104, w: 860, in: "up" },
  { t0: at("glass", 65), t1: at("door") - .16, text: "~Cracked glass~", ...X, size: 120, w: 880, in: "scale" },
  { t0: at("door"), t1: E(25), text: "A ~stuck door~", ...X, size: 136, w: 880, in: "left" },
  { t0: at("follow"), t1: TL.duration, text: "Follow", ...X, y: 232, size: 210, in: "scale", hold: 1 },
  { t0: at("more", 67), t1: TL.duration, text: "for more hidden engineering", ...X, y: 462, size: 58, w: 700, in: "up", hold: 1 },
];
// soft dark gradient behind the titles where the sky glows or a wall fills the top of the frame
const SC = [[0, EV.b5], [23.1, 26.092], [EV.b11, TL.duration]];   // middle pair = tape close-up, title sits on the yellow tape
const L = [];
const STOP = new Set("a an the and or so it its it's to of in on for is are be by if you your you'll they they're that that's this has them then those with from at up".split(" "));
const tok = s => s.toLowerCase().replace(/[*~]/g, "").split(/[^a-z0-9']+/).filter(q => q && !STOP.has(q));
const groups = []; let cur = [];
for (const w of words) { cur.push(w); const s = cur.map(q => q.t).join(" "); if (/[.?!,:]$/.test(w.t) || s.length > 15 || cur.length >= 3) { groups.push(cur); cur = []; } }
if (cur.length) groups.push(cur);
const caps = []; let dropped = [];
groups.forEach((g, i) => { const s = g[0].s, e = Math.min(groups[i + 1] ? groups[i + 1][0].s : TL.duration, g.at(-1).e + .3), str = g.map(q => q.t).join(" ");
  const c = tok(str), on = [...T, ...L].filter(q => q.t0 < e - .1 && q.t1 > s + .1).flatMap(q => tok(q.text + (q.counter ? "" : "")));
    if ((c.length && c.filter(q => on.includes(q)).length * 2 >= c.length) || s >= EV.b25 - .01) { dropped.push(str); return; } caps.push({ s, e, t: str.replace(/[.,:]$/, "") }); });
const anchors = Object.fromEntries(L.map(l => [l.a, TL.anchors[l.a]]));
T.forEach((q, i) => { if (!q.tag) for (const p of T.slice(i + 1)) if (!p.tag && !p.hold && p.t0 < q.t1 - .01) console.log("OVERLAP", q.text, "|", p.text); });
fs.writeFileSync(new URL("type/data.js", D), "window.DATA=" + JSON.stringify({ T, L, SC, caps, anchors, dur: TL.duration, fps: TL.fps, frames: TL.frames }));
console.log("titles", T.length, "labels", L.length, "captions", caps.length, "dropped", dropped.join(" | "));
const bad = T.filter(q => q.t1 - q.t0 < .45).map(q => q.text); if (bad.length) console.log("SHORT", bad);
