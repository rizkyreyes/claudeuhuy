// timeline.json + word times -> type/data.js for index.html
import fs from "fs"; const D = new URL("..", import.meta.url); const rd = f => JSON.parse(fs.readFileSync(new URL(f, D)));
const TL = rd("timeline.json"), W = rd("assets/vo/audio_meta.json").scenes[0].words, VO = TL.vo_offset, EV = TL.events, C = TL.cues;
const words = W.map(w => ({ t: w.text, s: w.start + VO, e: w.end + VO }));
const at = (w, a = 0) => { const n = w.toLowerCase(); const x = words.find(q => q.t.toLowerCase().replace(/[^a-z']/g, "") === n && q.s >= a - 1e-3); if (!x) throw new Error("word " + w + " @" + a); return x.s; };
// x: left edge / centre by align; y: top of the block; in: entry style; *word* = gold, ~word~ = red
const X = { x: 540, y: 236, w: 900 };
const LOW = { x: 540, y: 1090, w: 900 };
const T = [
  { t0: at("wildfire"), t1: at("flames") - .08, text: "Your house can ~burn down~", ...X, size: 116, w: 800, in: "up" },
  { t0: at("flames"), t1: EV.b1 - .03, text: "Flames *never* touch it", ...X, size: 118, w: 800, in: "scale" },
  { t0: at("ember"), t1: at("burning", 4) - .08, text: "An *ember*", ...X, size: 160, in: "scale" },
  { t0: at("burning", 4), t1: EV.b2 - .03, text: "Burning wood on the wind", ...X, size: 112, w: 800, in: "left" },
  { t0: at("three"), t1: at("didn't") - .08, text: "Three neighborhoods", ...X, size: 116, w: 860, in: "up" },
  { t0: at("didn't"), t1: EV.b3 - .03, text: "Not a *single home* lost", ...X, size: 116, w: 800, in: "scale" },
  { t0: at("show"), t1: EV.b4 - .03, text: "What was different?", ...X, size: 116, w: 800, in: "up" },
  { t0: at("two"), t1: EV.b5 - .03, text: "Two houses, one street", ...X, size: 116, w: 800, in: "left" },
  { t0: at("fire", 15.5), t1: at("embers", 15.5) - .25, text: "The fire is *a mile away*", ...X, size: 114, w: 800, in: "up" },
  { t0: at("embers", 15.5) - .17, t1: EV.b6 - .03, text: "The embers are ~here~", ...X, size: 118, w: 800, in: "scale" },
  { t0: at("pile"), t1: EV.b7 - .03, text: "They fill *the gutter*", ...X, size: 118, w: 800, in: "up" },
  { t0: at("blow"), t1: EV.b8 - .03, text: "They hide in *wood chips*", ...X, size: 114, w: 800, in: "left" },
  { t0: at("hit"), t1: EV.b9 - .03, text: "They hit ~the vent~", ...X, size: 128, w: 820, in: "scale" },
  { t0: at("vent", 25.8), t1: EV.b10 - .03, text: "It lets your attic *breathe*", ...X, size: 110, w: 800, in: "up" },
  { t0: at("holes", 27.7), t1: at("embers", 28) - .1, text: "The holes are *1/4 inch*", ...X, size: 116, w: 800, in: "up" },
  { t0: at("embers", 28), t1: EV.b11 - .03, text: "Embers fly ~straight through~", ...X, size: 110, w: 860, in: "scale" },
  { t0: at("land"), t1: EV.b12 - .03, text: "Onto boxes and old papers", ...X, size: 110, w: 800, in: "left" },
  { t0: at("house", 35.4), t1: EV.b13 - .03, text: "It burns ~from the inside~", ...X, size: 114, w: 800, in: "scale" },
  { t0: at("look"), t1: EV.b14 - .03, text: "The house *next door*", ...X, size: 122, w: 800, in: "right" },
  { t0: at("same", 39), t1: EV.b15 - .03, text: "Same wind, same embers", ...X, size: 114, w: 800, in: "up" },
  { t0: at("holes", 40.9), t1: EV.b16 - .03, text: "Holes *half that size*", ...X, size: 120, w: 800, in: "scale" },
  { t0: at("gutter", 43.2), t1: EV.b17 - .03, text: "A *clean* gutter", ...X, size: 130, w: 860, in: "left" },
  { t0: at("first", 44.4), t1: at("gravel") - .08, text: "The first *5 feet*", ...X, size: 132, w: 820, in: "up" },
  { t0: at("gravel"), t1: at("nothing") - .08, text: "Just gravel", ...X, size: 146, in: "scale" },
  { t0: at("nothing"), t1: EV.b18 - .03, text: "Nothing to *light*", ...X, size: 126, w: 820, in: "up" },
  { t0: at("even"), t1: EV.b19 - .03, text: "Even *the fence*", ...X, size: 130, w: 860, in: "left" },
  { t0: at("wood", 49.6), t1: at("leads") - .08, text: "Wood works ~like a wick~", ...X, size: 114, w: 800, in: "up" },
  { t0: at("leads"), t1: EV.b20 - .03, text: "Right to ~your wall~", ...X, size: 124, w: 800, in: "right" },
  { t0: at("last"), t1: EV.b21 - .03, text: "The last 5 feet is *metal*", ...X, size: 114, w: 800, in: "scale" },
  { t0: at("does"), t1: EV.b22 - .03, text: "Does it work?", ...X, size: 140, in: "scale" },
  { t0: at("built"), t1: at("closed") - .08, text: "Built for fire", ...X, size: 136, w: 880, in: "up" },
  { t0: at("closed"), t1: at("cleared") - .08, text: "Closed *eaves*", ...X, size: 136, w: 880, in: "left" },
  { t0: at("cleared"), t1: EV.b23 - .03, text: "Cleared *yards*", ...X, size: 136, w: 880, in: "up" },
  { t0: at("four"), t1: at("not", 61) - .08, text: "*487* homes", ...X, size: 160, in: "scale" },
  { t0: at("not", 61), t1: EV.b24 - .03, text: "Not one burned", ...X, size: 132, w: 880, in: "up" },
  { t0: at("three", 64.4), t1: at("lost", 64.4) - .08, text: "Three ordinary ones nearby", ...X, size: 110, w: 800, in: "left" },
  { t0: at("lost", 64.4), t1: EV.b25 - .03, text: "~165 homes~ gone", ...X, size: 126, w: 860, in: "scale" },
  { t0: at("look", 67.9), t1: EV.b26 - .03, text: "Look at *your vents*", ...X, size: 124, w: 800, in: "up" },
  { t0: at("holes", 69.3), t1: at("embers", 70) - .1, text: "Wider than *1/8 inch?*", ...X, size: 120, w: 800, in: "scale" },
  { t0: at("embers", 70), t1: EV.b27 - .03, text: "~Embers~ can get in", ...X, size: 122, w: 800, in: "left" },
  { t0: at("follow"), t1: TL.duration, text: "Follow", ...X, y: 232, size: 210, in: "scale", hold: 1 },
  { t0: at("more", 72), t1: TL.duration, text: "for more hidden parts of your home", ...X, y: 462, size: 58, w: 700, in: "up", hold: 1 },
  { t0: at("four"), t1: EV.b25 - .03, text: "Source: IBHS, 2007 Witch Creek fire", ...X, y: 1470, size: 40, w: 900, in: "up", tag: 1 },
];
// soft dark gradient behind the titles where the sky glows or a wall fills the top of the frame
const SC = [[EV.b1, EV.b4], [EV.b6, EV.b9], [EV.b10, EV.b12], [EV.b15, EV.b18], [EV.b21, EV.b22], [EV.b23, EV.b27]];
const L = [];
const STOP = new Set("a an the and or so it its it's to of in on for is are be by if you your you'll they they're that that's this has them then those with from at up".split(" "));
const tok = s => s.toLowerCase().replace(/[*~]/g, "").split(/[^a-z0-9']+/).filter(q => q && !STOP.has(q));
const groups = []; let cur = [];
for (const w of words) { cur.push(w); const s = cur.map(q => q.t).join(" "); if (/[.?!,:]$/.test(w.t) || s.length > 15 || cur.length >= 3) { groups.push(cur); cur = []; } }
if (cur.length) groups.push(cur);
const caps = []; let dropped = [];
groups.forEach((g, i) => { const s = g[0].s, e = Math.min(groups[i + 1] ? groups[i + 1][0].s : TL.duration, g.at(-1).e + .3), str = g.map(q => q.t).join(" ");
  const c = tok(str), on = [...T, ...L].filter(q => q.t0 < e - .1 && q.t1 > s + .1).flatMap(q => tok(q.text + (q.counter ? "" : "")));
  if (["touching it.", "What gets in is", "rides the wind."].includes(str)) { dropped.push(str); return; }
  if ((c.length && c.filter(q => on.includes(q)).length * 2 >= c.length) || s >= EV.b27 - .01) { dropped.push(str); return; } caps.push({ s, e, t: str.replace(/[.,:]$/, "") }); });
const anchors = Object.fromEntries(L.map(l => [l.a, TL.anchors[l.a]]));
T.forEach((q, i) => { if (!q.tag) for (const p of T.slice(i + 1)) if (!p.tag && !p.hold && p.t0 < q.t1 - .01) console.log("OVERLAP", q.text, "|", p.text); });
fs.writeFileSync(new URL("type/data.js", D), "window.DATA=" + JSON.stringify({ T, L, SC, caps, anchors, dur: TL.duration, fps: TL.fps, frames: TL.frames }));
console.log("titles", T.length, "labels", L.length, "captions", caps.length, "dropped", dropped.join(" | "));
const bad = T.filter(q => q.t1 - q.t0 < .45).map(q => q.text); if (bad.length) console.log("SHORT", bad);
