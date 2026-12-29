// timeline.json + word times -> type/data.js for index.html
import fs from "fs"; const D = new URL("..", import.meta.url); const rd = f => JSON.parse(fs.readFileSync(new URL(f, D)));
const TL = rd("timeline.json"), W = rd("assets/vo/audio_meta.json").scenes[0].words, VO = TL.vo_offset, EV = TL.events, C = TL.cues;
const words = W.map(w => ({ t: w.text, s: w.start + VO, e: w.end + VO }));
const at = (w, a = 0) => { const n = w.toLowerCase(); const x = words.find(q => q.t.toLowerCase().replace(/[^a-z']/g, "") === n && q.s >= a - 1e-3); if (!x) throw new Error("word " + w + " @" + a); return x.s; };
// x: left edge / centre by align; y: top of the block; in: entry style; *word* = gold, ~word~ = red
const T = [
  { t0: at("your"), t1: EV.b2 + 1.2, text: "Your house *shrinks*", x: 540, y: 236, size: 118, w: 900, in: "scale" },
  { t0: at("pop"), t1: EV.b4 - .03, text: "Wood slipping past a *nail*", x: 540, y: 236, size: 96, w: 780, in: "left", at: [at("wood"), at("slipping"), at("past"), at("past") + .1, at("nail")] },
  { t0: at("one", 8.5), t1: EV.b5 - .03, text: "The one sound to ~never~ ignore", x: 540, y: 236, size: 90, w: 760, in: "up" },
  { t0: at("heats"), t1: EV.b6 - .03, text: "By day it *swells*", x: 540, y: 236, size: 108, w: 900, in: "scale" },
  { t0: at("goes"), t1: EV.b7 - 1.95, text: "By night it shrinks", x: 540, y: 236, size: 100, w: 900, in: "right" },
  { t0: at("can't"), t1: EV.b7 - .03, text: "But not smoothly", x: 540, y: 236, size: 108, w: 900, in: "up" },
  { t0: at("thousands"), t1: EV.b8 - .03, text: "Thousands of *nails* hold on", x: 80, y: 1120, size: 92, w: 700, in: "left", align: "left" },
  { t0: at("stress"), t1: at("until") - .04, text: "Stress ~builds~", x: 540, y: 250, size: 124, w: 900, in: "chars" },
  { t0: EV.slip - .02, t1: EV.pop2 - .04, text: "It slips", x: 540, y: 250, size: 140, w: 900, in: "right" },
  { t0: EV.pop2, t1: EV.b9 - .02, text: "*Pop*", x: 540, y: 224, size: 220, w: 900, in: "scale" },
  { t0: at("ducts"), t1: at("shuts") - .04, text: "The ducts do it too", x: 540, y: 236, size: 96, w: 900, in: "up" },
  { t0: at("shuts"), t1: EV.cool - .13, text: "Furnace off", x: 540, y: 236, size: 116, w: 900, in: "left" },
  { t0: at("cools"), t1: EV.boom - .04, text: "One side snaps in", x: 540, y: 1150, size: 84, w: 900, in: "up", at: [at("one", 32), at("one", 32) + .1, at("snaps"), at("snaps") + .12] },
  { t0: EV.boom, t1: EV.b10 - .02, text: "*Boom*", x: 540, y: 1110, size: 210, w: 900, in: "scale" },
  { t0: at("ticking"), t1: EV.pipe - .25, text: "Ticking in the wall", x: 540, y: 236, size: 98, w: 900, in: "chars" },
  { t0: at("hot", 36), t1: at("fifty") - .04, text: "A *hot water* pipe", x: 540, y: 236, size: 106, w: 900, in: "left" },
  { t0: at("fifty"), t1: at("about", 39) - .04, text: "50 feet of copper", x: 540, y: 236, size: 100, w: 900, in: "up" },
  { t0: at("about", 39), t1: EV.rub - .28, text: "grows about *1/3 inch*", x: 540, y: 236, size: 104, w: 700, in: "scale" },
  { t0: at("rubs"), t1: EV.b11 - .03, text: "It rubs on the wood", x: 540, y: 236, size: 98, w: 900, in: "right" },
  { t0: at("loud"), t1: EV.fridge - .5, text: "Why so loud at night?", x: 540, y: 236, size: 94, w: 900, in: "up" },
  { t0: at("fridge"), t1: at("street") - .04, text: "Fridge quiet", x: 540, y: 236, size: 118, w: 900, in: "left" },
  { t0: at("street"), t1: EV.quiet - .2, text: "Street quiet", x: 540, y: 236, size: 118, w: 900, in: "right" },
  { t0: at("quiet") - .5, t1: EV.b12 - .03, text: "You too", x: 540, y: 236, size: 140, w: 900, in: "up" },
  { t0: at("almost"), t1: at("which") - .3, text: "Almost all of it is *harmless*", x: 540, y: 232, size: 98, w: 760, in: "up" },
  { t0: at("which"), t1: EV.b13 - .03, text: "Which sound ~isn't~?", x: 540, y: 236, size: 104, w: 920, in: "scale" },
  { t0: at("much"), t1: at("or", 55) - .04, text: "~Much louder~ than the rest", x: 540, y: 236, size: 92, w: 760, in: "left" },
  { t0: at("keeps"), t1: EV.b14 - .03, text: "Or always the ~same spot~", x: 540, y: 236, size: 92, w: 700, in: "up" },
  { t0: at("new"), t1: at("or", 59.7) - .03, text: "New cracks", x: 540, y: 1150, size: 130, w: 900, in: "chars" },
  { t0: at("door"), t1: EV.b15 - .03, text: "A door that suddenly ~sticks~", x: 540, y: 1130, size: 96, w: 800, in: "right" },
  { t0: at("roof", 62), t1: at("get") - .04, text: "Creaks under heavy snow", x: 540, y: 232, size: 92, w: 760, in: "left" },
  { t0: at("get"), t1: EV.b16 - .03, text: "Get it *checked*", x: 540, y: 250, size: 122, w: 920, in: "scale" },
  { t0: at("just"), t1: EV.b17 - .03, text: "Just your house *cooling down*", x: 540, y: 232, size: 96, w: 780, in: "up" },
  { t0: at("follow"), t1: TL.duration, text: "Follow", x: 540, y: 232, size: 210, w: 900, in: "scale", hold: 1 },
  { t0: at("more", 67), t1: TL.duration, text: "for more hidden parts of your home", x: 540, y: 462, size: 58, w: 700, in: "up", hold: 1 },
  ...[[EV.shr + .3, EV.b2 + 1.2], [at("slipping"), EV.b4 - .05], [EV.shr2 + .2, EV.b7 - .05], [EV.slip, EV.b9 - .05], [EV.grow + .3, EV.rub - .3]].map(([a, b]) => ({ t0: a, t1: b, text: "Movement exaggerated", x: 540, y: 1448, size: 42, w: 700, in: "up", tag: 1 })),
];
const L = [
  { a: "duct", text: "Sheet metal duct", t0: at("metal") + .05, t1: EV.snap - .1, dx: -230, dy: 330 },
  { a: "pipe", text: "Copper", t0: at("copper"), t1: at("grows") - .02, dx: 0, dy: 0 },
].slice(0, 1);
const STOP = new Set("a an the and or so it its it's to of in on for is are be by if you your you'll they they're that that's this has them then those with from at up".split(" "));
const tok = s => s.toLowerCase().replace(/[*~]/g, "").split(/[^a-z0-9']+/).filter(q => q && !STOP.has(q));
const groups = []; let cur = [];
for (const w of words) { cur.push(w); const s = cur.map(q => q.t).join(" "); if (/[.?!,:]$/.test(w.t) || s.length > 15 || cur.length >= 3) { groups.push(cur); cur = []; } }
if (cur.length) groups.push(cur);
const caps = []; let dropped = [];
groups.forEach((g, i) => { const s = g[0].s, e = Math.min(groups[i + 1] ? groups[i + 1][0].s : TL.duration, g.at(-1).e + .3), str = g.map(q => q.t).join(" ");
  const c = tok(str), on = [...T, ...L].filter(q => q.t0 < e - .1 && q.t1 > s + .1).flatMap(q => tok(q.text + (q.counter ? "" : "")));
  if ((c.length && c.filter(q => on.includes(q)).length * 2 >= c.length) || s >= EV.b19 - .01) { dropped.push(str); return; } caps.push({ s, e, t: str.replace(/[.,:]$/, "") }); });
const anchors = Object.fromEntries(L.map(l => [l.a, TL.anchors[l.a]]));
T.forEach((q, i) => { if (!q.tag) for (const p of T.slice(i + 1)) if (!p.tag && !p.hold && p.t0 < q.t1 - .01) console.log("OVERLAP", q.text, "|", p.text); });
fs.writeFileSync(new URL("type/data.js", D), "window.DATA=" + JSON.stringify({ T, L, caps, anchors, dur: TL.duration, fps: TL.fps, frames: TL.frames }));
console.log("titles", T.length, "labels", L.length, "captions", caps.length, "dropped", dropped.join(" | "));
const bad = T.filter(q => q.t1 - q.t0 < .45).map(q => q.text); if (bad.length) console.log("SHORT", bad);
