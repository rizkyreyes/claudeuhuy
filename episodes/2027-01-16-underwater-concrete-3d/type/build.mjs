// timeline.json + word times -> type/data.js for index.html
import fs from "fs"; const D = new URL("..", import.meta.url); const rd = f => JSON.parse(fs.readFileSync(new URL(f, D)));
const TL = rd("timeline.json"), W = rd("assets/vo/audio_meta.json").scenes[0].words, VO = TL.vo_offset, EV = TL.events, C = TL.cues;
const words = W.map(w => ({ t: w.text, s: w.start + VO, e: w.end + VO }));
const at = (w, a = 0) => { const n = w.toLowerCase(); const x = words.find(q => q.t.toLowerCase().replace(/[^a-z']/g, "") === n && q.s >= a - 1e-3); if (!x) throw new Error("word " + w + " @" + a); return x.s; };
// x: left edge / centre by align; y: top of the block; in: entry style; *word* = gold, ~word~ = red
const X = { x: 540, y: 236, w: 900 };
const LOW = { x: 540, y: 1090, w: 900 };
const T = [
  { t0: at("wet"), t1: at("falls") - .08, text: "Wet concrete in a river", ...X, size: 112, w: 780, in: "up" },
  { t0: at("falls"), t1: EV.b1 - .03, text: "It ~falls apart~", ...X, size: 140, in: "scale" },
  { t0: at("cement"), t1: at("left") - .08, text: "The cement ~washes away~", ...X, size: 108, w: 800, in: "left" },
  { t0: at("left"), t1: EV.b2 - .03, text: "Only loose stones", ...X, size: 116, w: 800, in: "up" },
  { t0: at("biggest"), t1: at("concrete", 8) - .08, text: "The biggest bridges", ...X, size: 116, w: 800, in: "scale" },
  { t0: at("concrete", 8), t1: EV.b3 - .03, text: "Poured *underwater*", ...X, size: 124, w: 800, in: "up" },
  { t0: at("trick"), t1: at("one", 12) - .08, text: "The trick is *a pipe*", ...X, size: 120, w: 800, in: "left" },
  { t0: at("one", 12), t1: EV.b4 - .03, text: "And *one rule*", ...X, size: 134, in: "scale" },
  { t0: at("tried"), t1: at("went") - .08, text: "With a *basketball?*", ...X, size: 124, w: 800, in: "up" },
  { t0: at("went"), t1: EV.b6 - .03, text: "That went ~wrong~", ...X, size: 120, w: 820, in: "right" },
  { t0: at("build"), t1: at("spot") - .1, text: "A steel wall in the river", ...X, size: 112, w: 780, in: "left" },
  { t0: at("spot"), t1: EV.b7 - .03, text: "Where the pier will stand", ...X, size: 106, w: 780, in: "up" },
  { t0: at("long"), t1: at("plate") - .08, text: "A long steel pipe", ...X, size: 116, w: 800, in: "up" },
  { t0: at("plate"), t1: EV.b8 - .03, text: "A ~plate~ seals the end", ...X, size: 112, w: 800, in: "scale" },
  { t0: at("fill"), t1: at("lift") - .08, text: "Fill it with wet concrete", ...X, size: 108, w: 780, in: "left" },
  { t0: at("lift"), t1: EV.b9 - .03, text: "Lift it *a few inches*", ...X, size: 114, w: 800, in: "up" },
  { t0: at("plate", 30), t1: at("concrete", 31) - .06, text: "The plate comes off", ...X, size: 112, w: 780, in: "right" },
  { t0: at("concrete", 31), t1: EV.b10 - .03, text: "It spreads into *a mound*", ...X, size: 110, w: 800, in: "up" },
  { t0: at("rule", 33) - .3, t1: at("end", 34) - .08, text: "The rule", ...X, size: 160, in: "scale" },
  { t0: at("end", 34), t1: EV.b12 - .03, text: "The end stays *buried*", ...X, size: 120, w: 800, in: "up" },
  { t0: at("concrete", 37), t1: at("barely") - .3, text: "New concrete, *from inside*", ...X, size: 108, w: 800, in: "left" },
  { t0: at("barely") - .22, t1: EV.b13 - .03, text: "Barely touches the water", ...X, size: 110, w: 800, in: "scale" },
  { t0: at("mound", 41), t1: EV.b14 - .03, text: "Both go up *together*", ...X, size: 114, w: 800, in: "up" },
  { t0: at("lift", 44), t1: at("water", 45) - .08, text: "Lift it ~too high~", ...X, size: 126, w: 820, in: "scale" },
  { t0: at("water", 45), t1: EV.b15 - .03, text: "~Water~ rushes in", ...X, size: 122, w: 820, in: "left" },
  { t0: at("falls", 47), t1: at("that", 48) - .08, text: "It falls through water", ...X, size: 108, w: 800, in: "up" },
  { t0: at("that", 48), t1: EV.b16 - .03, text: "That part is ~ruined~", ...X, size: 116, w: 800, in: "scale" },
  { t0: at("columbia"), t1: at("seventytwo") - .08, text: "Columbia River", ...X, size: 128, w: 880, in: "up" },
  { t0: at("seventytwo"), t1: at("day") - .06, text: "*72 hours* of pouring", ...X, size: 128, w: 800, in: "scale" },
  { t0: at("day"), t1: at("through", 54) - .05, text: "Day and night", ...X, size: 134, in: "right" },
  { t0: at("pipes"), t1: EV.b17 - .03, text: "Only *10 inches* wide", ...X, size: 120, w: 800, in: "up" },
  { t0: at("hardens"), t1: at("concrete", 58) - .1, text: "It hardens underwater", ...X, size: 110, w: 800, in: "left" },
  { t0: at("concrete", 58), t1: EV.b18 - .03, text: "It doesn't need to *dry*", ...X, size: 112, w: 800, in: "up" },
  { t0: at("cement", 60), t1: EV.b19 - .03, text: "Cement *reacts* with water", ...X, size: 110, w: 800, in: "scale" },
  { t0: at("pump"), t1: at("build", 63) - .08, text: "Pump the river out", ...X, size: 114, w: 800, in: "up" },
  { t0: at("build", 63), t1: EV.b20 - .03, text: "Build on a *dry floor*", ...X, size: 116, w: 800, in: "left" },
  { t0: at("basketball", 65) - .15, t1: EV.b21 - .03, text: "The basketball?", ...X, size: 118, w: 880, in: "scale" },
  { t0: at("went", 67), t1: at("keep") - .1, text: "Down the pipe *first*", ...X, size: 114, w: 800, in: "up" },
  { t0: at("keep"), t1: EV.b22 - .03, text: "To keep them *apart*", ...X, size: 116, w: 800, in: "right" },
  { t0: at("deep", 70.8), t1: at("crushed") - .06, text: "The deep water", ...X, size: 118, w: 880, in: "up" },
  { t0: at("crushed"), t1: EV.b23 - .03, text: "~Crushed~ it", ...X, size: 156, in: "scale" },
  { t0: at("follow"), t1: TL.duration, text: "Follow", ...X, y: 232, size: 210, in: "scale", hold: 1 },
  { t0: at("more", 72), t1: TL.duration, text: "for more hidden engineering", ...X, y: 462, size: 58, w: 700, in: "up", hold: 1 },
];
// soft dark gradient behind the titles while the pale pipe runs through the top of the frame
const TC = EV.cuts.find(c => c > EV.b16 + 1), SC = [[EV.b3, EV.b6], [EV.b7, EV.b19], [EV.b20, EV.b23]];
const L = [];
const STOP = new Set("a an the and or so it its it's to of in on for is are be by if you your you'll they they're that that's this has them then those with from at up".split(" "));
const tok = s => s.toLowerCase().replace(/[*~]/g, "").split(/[^a-z0-9']+/).filter(q => q && !STOP.has(q));
const groups = []; let cur = [];
for (const w of words) { cur.push(w); const s = cur.map(q => q.t).join(" "); if (/[.?!,:]$/.test(w.t) || s.length > 15 || cur.length >= 3) { groups.push(cur); cur = []; } }
if (cur.length) groups.push(cur);
const caps = []; let dropped = [];
groups.forEach((g, i) => { const s = g[0].s, e = Math.min(groups[i + 1] ? groups[i + 1][0].s : TL.duration, g.at(-1).e + .3), str = g.map(q => q.t).join(" ");
  const c = tok(str), on = [...T, ...L].filter(q => q.t0 < e - .1 && q.t1 > s + .1).flatMap(q => tok(q.text + (q.counter ? "" : "")));
  if (["Drop wet", "it.", "in.", "to it.", "in from the", "water and the", "bottom,", "First,"].includes(str)) { dropped.push(str); return; }
  if ((c.length && c.filter(q => on.includes(q)).length * 2 >= c.length) || s >= EV.b23 - .01) { dropped.push(str); return; } caps.push({ s, e, t: str.replace(/[.,:]$/, "") }); });
const anchors = Object.fromEntries(L.map(l => [l.a, TL.anchors[l.a]]));
T.forEach((q, i) => { if (!q.tag) for (const p of T.slice(i + 1)) if (!p.tag && !p.hold && p.t0 < q.t1 - .01) console.log("OVERLAP", q.text, "|", p.text); });
fs.writeFileSync(new URL("type/data.js", D), "window.DATA=" + JSON.stringify({ T, L, SC, caps, anchors, dur: TL.duration, fps: TL.fps, frames: TL.frames }));
console.log("titles", T.length, "labels", L.length, "captions", caps.length, "dropped", dropped.join(" | "));
const bad = T.filter(q => q.t1 - q.t0 < .45).map(q => q.text); if (bad.length) console.log("SHORT", bad);
