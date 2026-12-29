// timeline.json + word times -> type/data.js for index.html
import fs from "fs"; const D = new URL("..", import.meta.url); const rd = f => JSON.parse(fs.readFileSync(new URL(f, D)));
const TL = rd("timeline.json"), W = rd("assets/vo/audio_meta.json").scenes[0].words, VO = TL.vo_offset, EV = TL.events, C = TL.cues;
const words = W.map(w => ({ t: w.text, s: w.start + VO, e: w.end + VO }));
const at = (w, a = 0) => { const n = w.toLowerCase(); const x = words.find(q => q.t.toLowerCase().replace(/[^a-z']/g, "") === n && q.s >= a - 1e-3); if (!x) throw new Error("word " + w + " @" + a); return x.s; };
// x: left edge / centre by align; y: top of the block; in: entry style; *word* = gold, ~word~ = red
const T = [
  { t0: .3, t1: 3.9, text: "These flames aren't burning wood", x: 540, y: 232, size: 92, w: 860, in: "up", at: [at("top"), null, at("aren't"), at("burning"), at("wood", 3)] },
  { t0: at("they're"), t1: EV.b2 - .03, text: "They're burning *smoke*", x: 540, y: 220, size: 124, w: 880, in: "scale" },
  { t0: at("tell"), t1: EV.b3 - .03, text: "You can tell from outside", x: 80, y: 1010, size: 84, w: 620, in: "left", align: "left" },
  { t0: at("lets"), t1: EV.b4 - .03, text: "Gas comes out *before* it burns", x: 540, y: 250, size: 88, w: 820, in: "up" },
  { t0: at("fuel"), t1: EV.b5 - .03, text: "Fuel that never caught fire", x: 80, y: 236, size: 84, w: 470, in: "right", align: "left" },
  { t0: at("old"), t1: at("takes") - .05, text: "Old stove", x: 80, y: 420, size: 112, w: 480, in: "left", align: "left" },
  { t0: at("takes"), t1: EV.b6 - .03, text: "Your *heat* leaves too", x: 80, y: 420, size: 96, w: 420, in: "up", align: "left" },
  { t0: at("creosote"), t1: at("can", 22.9) - .04, text: "Creosote", x: 540, y: 250, size: 150, w: 880, in: "chars" },
  { t0: at("can", 22.9), t1: EV.b7 - .03, text: "It can catch ~fire~", x: 540, y: 262, size: 116, w: 880, in: "scale" },
  { t0: at("modern", 24), t1: EV.b8 - .03, text: "A modern stove sets a *trap*", x: 540, y: 236, size: 90, w: 720, in: "up" },
  { t0: at("so", 28.9), t1: EV.b9 - .03, text: "Smoke has to roll forward", x: 80, y: 226, size: 82, w: 540, in: "right", align: "left" },
  { t0: at("bounces"), t1: EV.b10 - .03, text: "Bounces the *heat* back in", x: 80, y: 226, size: 82, w: 520, in: "left", align: "left" },
  { t0: at("real"), t1: at("steel") - .05, text: "The real trick", x: 80, y: 262, size: 98, w: 560, in: "up", align: "left" },
  { t0: at("full"), t1: EV.b11 - .03, text: "Full of tiny *holes*", x: 540, y: 1120, size: 110, w: 880, in: "chars" },
  { t0: at("already"), t1: EV.b12 - .03, text: "Already *heated*", x: 80, y: 262, size: 92, w: 460, in: "right", align: "left" },
  { t0: at("oxygen"), t1: at("above", 46) - .04, text: "Fresh oxygen hits hot smoke", x: 80, y: 224, size: 80, w: 560, in: "up", align: "left" },
  { t0: at("about", 46), t1: EV.light - .55, text: "", counter: [600, 1100, at("about", 46), at("hundred")], x: 80, y: 236, size: 138, w: 620, in: "scale", align: "left" },
  { t0: at("smoke", 48.5), t1: EV.b13 - .03, text: "The smoke itself *lights up*", x: 80, y: 220, size: 90, w: 580, in: "up", align: "left" },
  { t0: at("float"), t1: at("touching") - .05, text: "They float above the logs", x: 540, y: 262, size: 86, w: 760, in: "left" },
  { t0: at("touching"), t1: EV.b14 - .03, text: "Touching *nothing*", x: 540, y: 262, size: 112, w: 880, in: "chars" },
  { t0: at("up", 55), t1: EV.pipe2 - .03, text: "Up to *1/3* less wood", x: 540, y: 290, size: 118, w: 800, in: "scale" },
  { t0: at("less", 57), t1: EV.b15 - .03, text: "Less creosote", x: 540, y: 262, size: 120, w: 880, in: "up" },
  { t0: at("is", 59), t1: EV.out - .03, text: "Is yours working?", x: 540, y: 250, size: 108, w: 880, in: "right" },
  { t0: at("step"), t1: at("thick", 60) - .04, text: "Look up", x: 540, y: 1080, size: 150, w: 880, in: "up" },
  { t0: at("means"), t1: EV.b17 - .03, text: "~Fuel~ is escaping", x: 540, y: 1130, size: 112, w: 880, in: "left" },
  { t0: at("wood", 65.9), t1: EV.lever - .03, text: "Wet wood", x: 540, y: 330, size: 140, w: 880, in: "chars" },
  { t0: at("air", 66.8), t1: EV.b18 - .03, text: "Or not enough air", x: 540, y: 250, size: 106, w: 880, in: "right" },
  { t0: at("almost"), t1: EV.eat - .03, text: "Almost no smoke?", x: 540, y: 1130, size: 100, w: 880, in: "up" },
  { t0: EV.eat, t1: EV.b19 - .03, text: "Your stove is *eating* it", x: 540, y: 224, size: 100, w: 760, in: "scale" },
  { t0: at("follow"), t1: TL.duration, text: "Follow", x: 540, y: 232, size: 210, w: 900, in: "scale", hold: 1 },
  { t0: at("more", 71.8), t1: TL.duration, text: "for more hidden parts of your home", x: 540, y: 462, size: 58, w: 700, in: "up", hold: 1 },
];
const L = [
  { a: "baffle", text: "Baffle", t0: at("baffle"), t1: at("so", 28.9) - .1, dx: 60, dy: 130 },
  { a: "brick", text: "Firebrick", t0: at("firebrick"), t1: EV.b10 - .05, dx: -120, dy: 250 },
  { a: "tube", text: "Steel tubes", t0: at("steel") + .1, t1: EV.holes - .03, dx: -90, dy: 150 },
  { a: "duct", text: "Room air", t0: at("room") + .1, t1: at("shoots") - .1, dx: -210, dy: 250 },
];
const STOP = new Set("a an the and or so it its it's to of in on for is are be by if you your you'll they they're that that's this has them then those with from at up".split(" "));
const tok = s => s.toLowerCase().replace(/[*~]/g, "").split(/[^a-z0-9']+/).filter(q => q && !STOP.has(q));
const groups = []; let cur = [];
for (const w of words) { cur.push(w); const s = cur.map(q => q.t).join(" "); if (/[.?!,:]$/.test(w.t) || s.length > 15 || cur.length >= 3) { groups.push(cur); cur = []; } }
if (cur.length) groups.push(cur);
const caps = []; let dropped = [];
groups.forEach((g, i) => { const s = g[0].s, e = Math.min(groups[i + 1] ? groups[i + 1][0].s : TL.duration, g.at(-1).e + .3), str = g.map(q => q.t).join(" ");
  const c = tok(str), on = [...T, ...L].filter(q => q.t0 < e - .1 && q.t1 > s + .1).flatMap(q => tok(q.text + (q.counter ? " eleven hundred degrees" : "")));
  if ((c.length && c.filter(q => on.includes(q)).length * 2 >= c.length) || s >= EV.b19 - .01) { dropped.push(str); return; } caps.push({ s, e, t: str.replace(/[.,:]$/, "") }); });
const anchors = Object.fromEntries(L.map(l => [l.a, TL.anchors[l.a]]));
fs.writeFileSync(new URL("type/data.js", D), "window.DATA=" + JSON.stringify({ T, L, caps, anchors, dur: TL.duration, fps: TL.fps, frames: TL.frames }));
console.log("titles", T.length, "labels", L.length, "captions", caps.length, "dropped", dropped.join(" | "));
const bad = T.filter(q => q.t1 - q.t0 < .45).map(q => q.text); if (bad.length) console.log("SHORT", bad);
