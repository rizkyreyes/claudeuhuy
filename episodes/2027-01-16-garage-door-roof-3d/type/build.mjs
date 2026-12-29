// timeline.json + word times -> type/data.js for index.html
import fs from "fs"; const D = new URL("..", import.meta.url); const rd = f => JSON.parse(fs.readFileSync(new URL(f, D)));
const TL = rd("timeline.json"), W = rd("assets/vo/audio_meta.json").scenes[0].words, VO = TL.vo_offset, EV = TL.events, C = TL.cues;
const words = W.map(w => ({ t: w.text, s: w.start + VO, e: w.end + VO }));
const at = (w, a = 0) => { const n = w.toLowerCase(); const x = words.find(q => q.t.toLowerCase().replace(/[^a-z']/g, "") === n && q.s >= a - 1e-3); if (!x) throw new Error("word " + w + " @" + a); return x.s; };
// x: left edge / centre by align; y: top of the block; in: entry style; *word* = gold, ~word~ = red
const X = { x: 540, y: 236, w: 900 };
const LOW = { x: 540, y: 1090, w: 900 };
const T = [
  { t0: .12, t1: EV.roof - .5, text: "This door", ...X, size: 150, in: "scale" },
  { t0: EV.roof - .42, t1: EV.b1 - .03, text: "Can take your ~roof off~", ...X, size: 112, w: 780, in: "up" },
  { t0: at("not"), t1: EV.b2 - .03, text: "Not the wind on top", ...X, size: 108, w: 760, in: "left" },
  { t0: at("gets"), t1: EV.b3 - .03, text: "The wind that gets ~inside~", ...X, size: 106, w: 800, in: "scale" },
  { t0: at("small"), t1: EV.dec - .05, text: "One small piece of *metal*", ...X, size: 106, w: 780, in: "up" },
  { t0: EV.dec, t1: EV.b4 - .03, text: "Decides if the roof stays", ...X, size: 102, w: 780, in: "right" },
  { t0: at("how", 10), t1: EV.b5 - .03, text: "How to check *yours*", ...X, size: 116, w: 780, in: "scale" },
  { t0: EV.two, t1: at("same", 14) - .05, text: "Two houses", ...X, size: 136, in: "up" },
  { t0: at("same", 14), t1: EV.b6 - .03, text: "Same storm", ...X, size: 136, in: "right" },
  { t0: at("speeds"), t1: EV.pulls - .05, text: "Wind speeds up over the roof", ...X, size: 100, w: 800, in: "left" },
  { t0: EV.pulls, t1: EV.b7 - .03, text: "Pulls it ~upward~", ...X, size: 122, in: "up" },
  { t0: EV.gar - .1, t1: EV.b8 - .03, text: "The garage door", ...X, size: 116, in: "scale" },
  { t0: EV.big - .1, t1: at("covered") - .05, text: "The biggest opening", ...X, size: 110, w: 780, in: "left" },
  { t0: at("covered"), t1: EV.b9 - .03, text: "Covered by ~thin panels~", ...X, size: 110, w: 760, in: "up" },
  { t0: EV.push, t1: EV.roll - .1, text: "The panels ~bend~", ...LOW, size: 120, in: "left" },
  { t0: EV.roll, t1: EV.b10 - .03, text: "The rollers ~pop out~", ...LOW, size: 114, w: 800, in: "scale" },
  { t0: EV.inw - .1, t1: EV.nowh - .05, text: "The wind is ~inside~", ...X, size: 116, w: 780, in: "up" },
  { t0: EV.nowh, t1: EV.b11 - .03, text: "Nowhere to go", ...X, size: 126, in: "scale" },
  { t0: EV.outw - .1, t1: EV.up - .35, text: "Out on the walls", ...X, size: 116, in: "right" },
  { t0: EV.up - .28, t1: EV.b12 - .03, text: "~Up~ on the roof", ...X, size: 124, in: "up" },
  { t0: EV.nailed - .35, t1: EV.b13 - .03, text: "Only ~nailed~", ...X, size: 146, in: "scale" },
  { t0: EV.slide - .35, t1: EV.whole - .15, text: "The nails ~slide out~", ...X, size: 114, w: 780, in: "up" },
  { t0: EV.whole, t1: EV.b14 - .03, text: "The ~whole roof~ lifts off", ...X, size: 108, w: 780, in: "scale" },
  { t0: EV.six - .1, t1: EV.dmg - 1.0, text: "~6 in 10~ broken doors", ...X, size: 114, w: 800, in: "scale" },
  { t0: EV.dmg - .92, t1: EV.b15 - .03, text: "Also had ~roof damage~", ...X, size: 110, w: 800, in: "up" },
  { t0: EV.stand - .3, t1: EV.one - .3, text: "Door still *standing*?", ...X, size: 112, w: 800, in: "left" },
  { t0: EV.one - .22, t1: EV.b16 - .03, text: "Only *1 in 10*", ...X, size: 142, in: "scale" },
  { t0: at("second"), t1: EV.b17 - .03, text: "Why does this one *keep its roof?*", ...X, size: 98, w: 820, in: "up" },
  { t0: EV.brace - .3, t1: EV.stays - .3, text: "*Steel braces*", ...LOW, size: 132, in: "left" },
  { t0: EV.stays - .22, t1: EV.b18 - .03, text: "The wind stays *out*", ...LOW, size: 112, w: 780, in: "scale" },
  { t0: EV.strap - .5, t1: EV.every - .12, text: "A *metal strap*", ...X, size: 130, in: "up" },
  { t0: EV.every - .05, t1: EV.b19 - .03, text: "Every rafter tied to the wall", ...X, size: 100, w: 800, in: "right" },
  { t0: EV.lift - .1, t1: EV.walls - .75, text: "To lift the roof", ...X, size: 124, in: "up" },
  { t0: EV.walls - .68, t1: EV.b20 - .03, text: "It has to lift *the walls* too", ...X, size: 102, w: 800, in: "scale" },
  { t0: EV.yours - .1, t1: EV.b21 - .03, text: "Check *yours*", ...X, size: 146, in: "scale" },
  { t0: at("inside", 62), t1: EV.rate - .7, text: "Inside your garage door", ...LOW, size: 100, w: 780, in: "left" },
  { t0: EV.rate - .3, t1: EV.b22 - .03, text: "A *wind rating* label", ...LOW, y: 1180, size: 112, w: 780, in: "scale" },
  { t0: EV.flash - .1, t1: EV.meets - .5, text: "Flashlight. Attic", ...X, size: 122, in: "up" },
  { t0: EV.meets - .42, t1: EV.b23 - .03, text: "Where roof meets *wall*", ...X, size: 108, w: 780, in: "right" },
  { t0: EV.see, t1: EV.good - .05, text: "Metal straps?", ...X, size: 128, in: "left" },
  { t0: EV.good, t1: EV.b25 - .02, text: "*Good*", ...X, size: 190, in: "scale" },
  { t0: EV.b25, t1: EV.ask - .03, text: "Only ~nails?~", ...X, size: 150, in: "right" },
  { t0: EV.ask, t1: EV.b27 - .02, text: "Ask *a contractor*", ...X, size: 116, w: 800, in: "up" },
  { t0: at("follow"), t1: TL.duration, text: "Follow", ...X, y: 232, size: 210, in: "scale", hold: 1 },
  { t0: at("more", 72), t1: TL.duration, text: "for more hidden parts of your home", ...X, y: 462, size: 58, w: 700, in: "up", hold: 1 },
  { t0: EV.b14 + .2, t1: EV.b16 - .1, text: "Source: FLASH, Garage Doors on the Rise", ...X, y: 1430, size: 38, w: 860, in: "up", tag: 1 },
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
  if (["In a big", "storm,", "storm.", "the house,", "the track.", "the walls.", "ten.", "attic,", "Now,"].includes(str)) { dropped.push(str); return; }
  if ((c.length && c.filter(q => on.includes(q)).length * 2 >= c.length) || s >= EV.b27 - .01) { dropped.push(str); return; } caps.push({ s, e, t: str.replace(/[.,:]$/, "") }); });
const anchors = Object.fromEntries(L.map(l => [l.a, TL.anchors[l.a]]));
T.forEach((q, i) => { if (!q.tag) for (const p of T.slice(i + 1)) if (!p.tag && !p.hold && p.t0 < q.t1 - .01) console.log("OVERLAP", q.text, "|", p.text); });
fs.writeFileSync(new URL("type/data.js", D), "window.DATA=" + JSON.stringify({ T, L, caps, anchors, dur: TL.duration, fps: TL.fps, frames: TL.frames }));
console.log("titles", T.length, "labels", L.length, "captions", caps.length, "dropped", dropped.join(" | "));
const bad = T.filter(q => q.t1 - q.t0 < .45).map(q => q.text); if (bad.length) console.log("SHORT", bad);
