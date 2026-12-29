// timeline.json + word times -> type/data.js for index.html
import fs from "fs"; const D = new URL("..", import.meta.url); const rd = f => JSON.parse(fs.readFileSync(new URL(f, D)));
const TL = rd("timeline.json"), W = rd("assets/vo/audio_meta.json").scenes[0].words, VO = TL.vo_offset, EV = TL.events, C = TL.cues;
const words = W.map(w => ({ t: w.text, s: w.start + VO, e: w.end + VO }));
const at = (w, a = 0) => { const n = w.toLowerCase(); const x = words.find(q => q.t.toLowerCase().replace(/[^a-z']/g, "") === n && q.s >= a - 1e-3); if (!x) throw new Error("word " + w + " @" + a); return x.s; };
// x: left edge / centre by align; y: top of the block; in: entry style; *word* = gold, ~word~ = red
const X = { x: 540, y: 236, w: 900 };
const LOW = { x: 540, y: 1090, w: 900 };
const T = [
  { t0: .12, t1: EV.hold - .04, text: "One wall in your house", ...X, size: 104, w: 760, in: "scale" },
  { t0: EV.hold, t1: EV.b1 - .03, text: "Holds up *the bedroom*", ...X, size: 106, w: 760, in: "up" },
  { t0: EV.out - .1, t1: EV.sink - .05, text: "Take it out", ...X, size: 128, in: "right" },
  { t0: EV.sink, t1: EV.b2 - .03, text: "The floor ~starts sinking~", ...X, size: 108, w: 780, in: "up" },
  { t0: at("scary"), t1: EV.b3 - .03, text: "The ~scary~ part?", ...X, size: 118, in: "scale" },
  { t0: EV.exact, t1: EV.b4 - .03, text: "It looks like every *other* wall", ...X, size: 100, w: 800, in: "left" },
  { t0: at("spot", 10), t1: EV.b5 - .03, text: "Spot it from *your basement*", ...LOW, size: 96, w: 800, in: "up" },
  { t0: at("upstairs", 12), t1: EV.joi - .05, text: "Under your bedroom floor", ...X, size: 100, w: 780, in: "left" },
  { t0: EV.joi, t1: EV.b6 - .03, text: "*Joists*", ...X, size: 170, in: "scale" },
  { t0: at("can't"), t1: EV.b7 - .03, text: "Most ~can't reach~ across", ...X, size: 104, w: 780, in: "right" },
  { t0: EV.meet, t1: EV.top - .04, text: "They meet in the middle", ...X, size: 102, w: 760, in: "up" },
  { t0: EV.top, t1: EV.b8 - .03, text: "On top of *one wall*", ...X, size: 116, w: 760, in: "scale" },
  { t0: at("carry"), t1: EV.b9 - .03, text: "It can carry *half the floor*", ...X, size: 104, w: 780, in: "left" },
  { t0: EV.bed, t1: EV.tub - .08, text: "The bed", ...X, size: 150, in: "scale" },
  { t0: EV.tub - .05, t1: EV.eve - .05, text: "A full bathtub", ...X, size: 126, in: "scale" },
  { t0: EV.eve, t1: EV.b10 - .03, text: "Everyone in the room", ...X, size: 108, w: 760, in: "scale" },
  { t0: EV.b10 + .2, t1: EV.beam - .05, text: "All that weight", ...X, size: 120, in: "up" },
  { t0: EV.beam, t1: EV.post - .5, text: "A *beam*", ...X, size: 150, in: "up" },
  { t0: at("steel"), t1: EV.conc - .5, text: "A *steel* post", ...X, size: 128, in: "up" },
  { t0: at("block"), t1: EV.b11 - .03, text: "A block of concrete", ...X, size: 112, w: 760, in: "up" },
  { t0: at("next"), t1: EV.b12 - .03, text: "The wall next to it?", ...X, size: 116, w: 760, in: "left" },
  { t0: EV.its, t1: EV.b13 - .03, text: "Only holds *itself*", ...X, size: 116, w: 780, in: "scale" },
  { t0: EV.noth, t1: EV.b14 - .03, text: "Nothing moves", ...X, size: 124, in: "scale" },
  { t0: at("other", 35), t1: EV.b15 - .03, text: "Now the ~other one~", ...X, size: 100, in: "right" },
  { t0: at("may"), t1: EV.b16 - .03, text: "It may not fall right away", ...X, size: 100, w: 760, in: "up" },
  { t0: EV.crack - .1, t1: EV.b17 - .03, text: "First, a ~crack~", ...LOW, y: 1130, size: 128, in: "left" },
  { t0: EV.door, t1: EV.b18 - .03, text: "A door ~stops closing~", ...X, size: 108, w: 760, in: "right" },
  { t0: EV.keep, t1: at("sometimes") - .05, text: "It keeps ~sagging~", ...X, size: 116, in: "up" },
  { t0: at("sometimes"), t1: EV.b19 - .03, text: "Sometimes for months", ...X, size: 108, w: 760, in: "left" },
  { t0: at("worst"), t1: EV.comes - .1, text: "Worst case", ...X, size: 132, in: "scale" },
  { t0: EV.comes, t1: EV.b20 - .02, text: "It ~comes down~", ...X, size: 136, in: "up" },
  { t0: EV.big - .2, t1: EV.b21 - .03, text: "So how are *open kitchens* built?", ...X, size: 98, w: 820, in: "left" },
  { t0: EV.temp, t1: EV.both - .5, text: "*Temporary* walls", ...X, size: 112, in: "up" },
  { t0: EV.both - .42, t1: EV.b22 - .03, text: "Hold both sides", ...X, size: 118, in: "scale" },
  { t0: EV.thick, t1: EV.b23 - .03, text: "One *thick beam* takes over", ...X, size: 104, w: 780, in: "right" },
  { t0: EV.post2, t1: EV.carr - .05, text: "A post at *each end*", ...X, size: 116, w: 780, in: "scale" },
  { t0: EV.carr, t1: EV.b24 - .03, text: "All the way to the concrete", ...X, size: 100, w: 760, in: "up" },
  { t0: at("spot", 59), t1: EV.b25 - .03, text: "How to spot *yours*", ...LOW, size: 118, w: 780, in: "scale" },
  { t0: at("basement", 61), t1: EV.b26 - .03, text: "Basement. Look up", ...LOW, size: 118, in: "up" },
  { t0: at("joists", 63), t1: EV.prob - .9, text: "Joists run *across* the wall?", ...LOW, size: 102, w: 780, in: "left" },
  { t0: EV.prob - .8, t1: EV.b27 - .03, text: "It's *probably* holding something", ...LOW, size: 96, w: 800, in: "up" },
  { t0: EV.beam3, t1: EV.cert - .5, text: "A *beam* right under it?", ...LOW, size: 106, w: 780, in: "right" },
  { t0: EV.cert - .42, t1: EV.b28 - .03, text: "*Almost certainly*", ...LOW, size: 122, in: "scale" },
  { t0: at("before"), t1: EV.call - .08, text: "Before you swing", ...X, size: 108, in: "left" },
  { t0: EV.call, t1: EV.b29 - .02, text: "Call *an engineer*", ...X, size: 118, w: 780, in: "scale" },
  { t0: at("follow"), t1: TL.duration, text: "Follow", ...X, y: 232, size: 210, in: "scale", hold: 1 },
  { t0: at("more", 71), t1: TL.duration, text: "for more hidden parts of your home", ...X, y: 462, size: 58, w: 700, in: "up", hold: 1 },
  { t0: EV.sink + .1, t1: EV.b2 - .05, text: "Movement exaggerated", ...X, y: 1448, size: 42, w: 700, in: "up", tag: 1 },
  { t0: EV.b18 + .1, t1: EV.comes - .1, text: "Movement exaggerated", ...X, y: 1448, size: 42, w: 700, in: "up", tag: 1 },
];
const L = [];
const STOP = new Set("a an the and or so it its it's to of in on for is are be by if you your you'll they they're that that's this has them then those with from at up".split(" "));
const tok = s => s.toLowerCase().replace(/[*~]/g, "").split(/[^a-z0-9']+/).filter(q => q && !STOP.has(q));
const groups = []; let cur = [];
for (const w of words) { cur.push(w); const s = cur.map(q => q.t).join(" "); if (/[.?!,:]$/.test(w.t) || s.length > 15 || cur.length >= 3) { groups.push(cur); cur = []; } }
if (cur.length) groups.push(cur);
const caps = []; let dropped = [];
groups.forEach((g, i) => { const s = g[0].s, e = Math.min(groups[i + 1] ? groups[i + 1][0].s : TL.duration, g.at(-1).e + .3), str = g.map(q => q.t).join(" ");
  const c = tok(str), on = [...T, ...L].filter(q => q.t0 < e - .1 && q.t1 > s + .1).flatMap(q => tok(q.text + (q.counter ? "" : "")));
  if (["it.", "it,", "it", "up.", "to it?", "to it,"].includes(str)) { dropped.push(str); return; }
  if ((c.length && c.filter(q => on.includes(q)).length * 2 >= c.length) || s >= EV.b29 - .01) { dropped.push(str); return; } caps.push({ s, e, t: str.replace(/[.,:]$/, "") }); });
const anchors = Object.fromEntries(L.map(l => [l.a, TL.anchors[l.a]]));
T.forEach((q, i) => { if (!q.tag) for (const p of T.slice(i + 1)) if (!p.tag && !p.hold && p.t0 < q.t1 - .01) console.log("OVERLAP", q.text, "|", p.text); });
fs.writeFileSync(new URL("type/data.js", D), "window.DATA=" + JSON.stringify({ T, L, caps, anchors, dur: TL.duration, fps: TL.fps, frames: TL.frames }));
console.log("titles", T.length, "labels", L.length, "captions", caps.length, "dropped", dropped.join(" | "));
const bad = T.filter(q => q.t1 - q.t0 < .45).map(q => q.text); if (bad.length) console.log("SHORT", bad);
