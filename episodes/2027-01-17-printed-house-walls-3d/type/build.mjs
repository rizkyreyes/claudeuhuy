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
  { t0: at("walls"), t1: at("hollow") - .08, text: "A 3D printed house", ...X, size: 120, w: 820, in: "up" },
  { t0: at("hollow"), t1: E(1), text: "The walls are *hollow*", ...X, size: 124, w: 800, in: "scale" },
  { t0: at("robot"), t1: at("one") - .08, text: "A robot draws them", ...X, size: 118, w: 800, in: "left" },
  { t0: at("one"), t1: E(2), text: "*One thin line* at a time", ...X, size: 116, w: 800, in: "up" },
  { t0: at("two"), t1: E(3), text: "The *two hour* rule", ...X, size: 122, w: 820, in: "scale" },
  { t0: at("break"), t1: E(4), text: "~Break it~ and the wall needs glue", ...X, size: 104, w: 860, in: "up" },
  { t0: at("show"), t1: E(5), text: "Why?", ...X, size: 200, in: "scale" },
  { t0: at("printer"), t1: at("squeezes") - .08, text: "Over *45 feet* wide", ...X, size: 126, w: 820, in: "left" },
  { t0: at("squeezes"), t1: E(6), text: "Concrete like *toothpaste*", ...X, size: 112, w: 860, in: "up" },
  { t0: at("only"), t1: E(7), text: "Each line: *3/4 inch*", ...X, size: 120, w: 800, in: "scale" },
  { t0: at("foot"), t1: at("sixteen") - .08, text: "One foot of wall", ...X, size: 120, w: 800, in: "up" },
  { t0: at("sixteen"), t1: E(8), text: "*16* layers", ...X, size: 160, in: "scale" },
  { t0: at("look"), t1: E(9), text: "Look inside", ...X, size: 140, w: 880, in: "up" },
  { t0: at("two", 23), t1: at("gap") - .1, text: "It's really *two walls*", ...X, size: 120, w: 800, in: "left" },
  { t0: at("gap"), t1: E(10), text: "With a *gap*", ...X, size: 146, w: 900, in: "scale" },
  { t0: at("robot", 25), t1: E(11), text: "Workers add *steel*", ...X, size: 122, w: 800, in: "up" },
  { t0: at("bars"), t1: at("wire") - .08, text: "Long bars *between* the layers", ...X, size: 108, w: 840, in: "left" },
  { t0: at("wire"), t1: E(12), text: "*Wire ties* hold both sides", ...X, size: 112, w: 820, in: "up" },
  { t0: at("robot", 32), t1: E(13), text: "A *tower* inside the wall", ...X, size: 116, w: 820, in: "scale" },
  { t0: at("steel", 36), t1: at("tower", 38) - .1, text: "A steel bar down the middle", ...X, size: 108, w: 820, in: "up" },
  { t0: at("tower", 38), t1: E(14), text: "Then *concrete*", ...X, size: 140, w: 880, in: "scale" },
  { t0: at("gap", 40), t1: E(15), text: "The gap gets *insulation*", ...X, size: 114, w: 840, in: "left" },
  { t0: at("wet", 42), t1: at("so", 44) - .08, text: "It ~can't hang~ over a window", ...X, size: 110, w: 820, in: "up" },
  { t0: at("so", 44), t1: E(16), text: "So a *wooden beam* goes across", ...X, size: 108, w: 840, in: "scale" },
  { t0: at("roof"), t1: E(17), text: "The roof is *wood* too", ...X, size: 120, w: 800, in: "up" },
  { t0: at("bolted"), t1: E(18), text: "*Bolted* to the steel below", ...X, size: 114, w: 820, in: "scale" },
  { t0: at("texas"), t1: at("one", 53) - .08, text: "A real place in *Texas*", ...X, size: 116, w: 820, in: "left" },
  { t0: at("one", 53), t1: E(19), text: "*100* homes", ...X, size: 164, in: "scale" },
  { t0: at("walls", 54), t1: at("wifi") - .08, text: "Walls this thick", ...X, size: 128, w: 880, in: "up" },
  { t0: at("wifi"), t1: E(20), text: "It even ~weakens Wi-Fi~", ...X, size: 124, w: 820, in: "scale" },
  { t0: at("two", 59), t1: E(21), text: "The *two hour* rule?", ...X, size: 122, w: 820, in: "up" },
  { t0: at("layer", 60), t1: E(22), text: "Each layer must *stick*", ...X, size: 118, w: 800, in: "left" },
  { t0: at("robot", 62), t1: at("old") - .08, text: "Over two hours", ...X, size: 122, w: 880, in: "up" },
  { t0: at("old"), t1: E(23), text: "~Too hard~ to stick", ...X, size: 128, w: 820, in: "scale" },
  { t0: at("workers", 66), t1: E(24), text: "Now it needs *glue*", ...X, size: 124, w: 800, in: "up" },
  { t0: at("skip"), t1: at("weak") - .08, text: "Skip the glue", ...X, size: 136, w: 880, in: "left" },
  { t0: at("weak"), t1: E(25), text: "A ~weak line~ right through", ...X, size: 114, w: 820, in: "scale" },
  { t0: at("follow"), t1: TL.duration, text: "Follow", ...X, y: 232, size: 210, in: "scale", hold: 1 },
  { t0: at("more", 73), t1: TL.duration, text: "for more hidden engineering", ...X, y: 462, size: 58, w: 700, in: "up", hold: 1 },
  { t0: at("texas"), t1: E(20), text: "Source: Reuters, 2024", ...X, y: 1470, size: 40, w: 900, in: "up", tag: 1 },
];
// soft dark gradient behind the titles where the sky glows or a wall fills the top of the frame
const SC = [[0, EV.b2], [EV.b4, EV.b6], [EV.b15, EV.b19], [EV.b25, TL.duration]];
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
