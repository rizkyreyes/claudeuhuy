// timeline.json + word times -> type/data.js for index.html
import fs from "fs"; const D = new URL("..", import.meta.url); const rd = f => JSON.parse(fs.readFileSync(new URL(f, D)));
const TL = rd("timeline.json"), W = rd("assets/vo/audio_meta.json").scenes[0].words, VO = TL.vo_offset, EV = TL.events, C = TL.cues;
const words = W.map(w => ({ t: w.text, s: w.start + VO, e: w.end + VO }));
const at = (w, a = 0) => { const n = w.toLowerCase(); const x = words.find(q => q.t.toLowerCase().replace(/[^a-z']/g, "") === n && q.s >= a - 1e-3); if (!x) throw new Error("word " + w + " @" + a); return x.s; };
// x: left edge / centre by align; y: top of the block; in: entry style; *word* = gold, ~word~ = red
const X = { x: 540, y: 236, w: 900 };
const T = [
  { t0: .12, t1: EV.b2 - .03, text: "One hard kick ~opens it~", ...X, size: 112, w: 760, in: "scale" },
  { t0: at("without"), t1: EV.b3 - .03, text: "The lock never breaks", ...X, size: 104, w: 760, in: "up" },
  { t0: at("weak"), t1: EV.b4 - .03, text: "The ~weak part~ is in the frame", ...X, size: 96, w: 780, in: "left" },
  { t0: at("check"), t1: EV.b5 - .03, text: "Check it with one *screwdriver*", ...X, size: 96, w: 800, in: "up" },
  { t0: at("first"), t1: at("behind") - .04, text: "First, the lock", ...X, size: 122, in: "chars" },
  { t0: at("metal"), t1: EV.plug - .04, text: "A metal cylinder", ...X, size: 104, in: "right" },
  { t0: EV.plug, t1: EV.b7 - .02, text: "*The plug*", ...X, size: 150, in: "scale" },
  { t0: EV.turn, t1: EV.b8 - .03, text: "Turn it and it unlocks", ...X, size: 100, w: 760, in: "up" },
  { t0: at("five"), t1: EV.b9 - .03, text: "Five stacks of *pins* hold it", ...X, size: 98, w: 780, in: "left" },
  { t0: at("cut"), t1: EV.springs - .04, text: "Each one is cut in two", ...X, size: 100, w: 760, in: "up" },
  { t0: EV.springs, t1: at("so", 22) - .04, text: "Springs push it down", ...X, size: 102, w: 760, in: "right" },
  { t0: at("so", 22), t1: EV.b10 - .03, text: "So it ~can't turn~", ...X, size: 116, in: "scale" },
  { t0: at("right"), t1: EV.exact - .04, text: "The *right* key", ...X, size: 122, in: "left" },
  { t0: EV.exact, t1: EV.b11 - .03, text: "Exactly the right height", ...X, size: 100, w: 760, in: "up" },
  { t0: at("all"), t1: EV.spin - .22, text: "All the cuts line up", ...X, size: 104, w: 760, in: "scale" },
  { t0: at("spins") - .15, t1: EV.b12 - .03, text: "It spins *free*", ...X, size: 128, in: "right" },
  { t0: at("wrong"), t1: EV.high - .3, text: "The ~wrong~ key", ...X, size: 122, in: "up" },
  { t0: at("too"), t1: at("or", 32) - .03, text: "One pin ~too high~", ...X, size: 110, in: "left" },
  { t0: at("too", 32.5), t1: at("and", 33) - .03, text: "One ~too low~", ...X, size: 122, in: "right" },
  { t0: EV.noth, t1: EV.b13 - .03, text: "Nothing moves", ...X, size: 122, in: "scale" },
  { t0: at("solid"), t1: EV.reach - .04, text: "Solid deadbolt", ...X, size: 122, in: "up" },
  { t0: EV.reach, t1: EV.b14 - .03, text: "About *1 inch* into the frame", ...X, size: 100, w: 760, in: "left" },
  { t0: at("springy"), t1: at("you", 40) - .04, text: "The latch gives way", ...X, size: 98, in: "right" },
  { t0: at("you", 40), t1: EV.b15 - .03, text: "The deadbolt ~doesn't~", ...X, size: 104, w: 760, in: "scale" },
  { t0: at("lock", 42), t1: at("it's", 43.5) - .04, text: "The lock isn't the problem", ...X, size: 98, w: 760, in: "up" },
  { t0: EV.bolt2, t1: EV.b16 - .03, text: "What is it ~holding on to~?", ...X, size: 98, w: 800, in: "left" },
  { t0: at("little", 45), t1: EV.b17 - .03, text: "This little plate", ...X, size: 112, in: "scale" },
  { t0: at("screws"), t1: EV.grab - .1, text: "Screws this ~short~", ...X, size: 108, in: "up" },
  { t0: EV.grab, t1: EV.b18 - .03, text: "Only grab a ~thin board~", ...X, size: 102, w: 760, in: "left" },
  { t0: at("behind", 50), t1: EV.b19 - .03, text: "Behind it: usually a ~gap~", ...X, size: 100, w: 780, in: "right" },
  { t0: EV.kk, t1: EV.rip - .3, text: "The lock holds", ...X, size: 122, in: "scale" },
  { t0: EV.rip - .04, t1: EV.b20 - .03, text: "The wood ~rips out~", ...X, size: 108, in: "right" },
  { t0: at("police"), t1: EV.three - .05, text: "The fix police recommend", ...X, size: 96, w: 760, in: "up" },
  { t0: EV.three, t1: EV.b21 - .03, text: "*3 inch* screws", ...X, size: 140, in: "scale" },
  { t0: EV.thru, t1: EV.acr - .04, text: "Through the board", ...X, size: 108, in: "left" },
  { t0: EV.acr, t1: EV.deep - .04, text: "Across the gap", ...X, size: 116, in: "left" },
  { t0: EV.deep, t1: EV.b22 - .03, text: "Deep into the *studs*", ...X, size: 108, w: 760, in: "left" },
  { t0: at("kick", 65), t1: EV.b23 - .03, text: "Now it fights the *whole wall*", ...X, size: 98, w: 800, in: "scale" },
  { t0: at("open", 67), t1: EV.out - .06, text: "Open your door", ...X, size: 116, in: "up" },
  { t0: EV.out, t1: EV.b24 - .03, text: "Take out *one screw*", ...X, size: 108, w: 760, in: "right" },
  { t0: at("shorter"), t1: EV.swap - .05, text: "~Shorter~ than your finger?", ...X, size: 100, w: 780, in: "up" },
  { t0: EV.swap, t1: EV.b25 - .02, text: "*Swap it*", ...X, size: 160, in: "scale" },
  { t0: at("follow"), t1: TL.duration, text: "Follow", ...X, y: 232, size: 210, in: "scale", hold: 1 },
  { t0: at("more", 71), t1: TL.duration, text: "for more hidden parts of your home", ...X, y: 462, size: 58, w: 700, in: "up", hold: 1 },
  { t0: EV.b19 + .1, t1: EV.b20 - .05, text: "Slowed down", ...X, y: 1448, size: 42, w: 700, in: "up", tag: 1 },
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
  if (["it back.", "frame?", "it."].includes(str)) { dropped.push(str); return; }
  if ((c.length && c.filter(q => on.includes(q)).length * 2 >= c.length) || s >= EV.b25 - .01) { dropped.push(str); return; } caps.push({ s, e, t: str.replace(/[.,:]$/, "") }); });
const anchors = Object.fromEntries(L.map(l => [l.a, TL.anchors[l.a]]));
T.forEach((q, i) => { if (!q.tag) for (const p of T.slice(i + 1)) if (!p.tag && !p.hold && p.t0 < q.t1 - .01) console.log("OVERLAP", q.text, "|", p.text); });
fs.writeFileSync(new URL("type/data.js", D), "window.DATA=" + JSON.stringify({ T, L, caps, anchors, dur: TL.duration, fps: TL.fps, frames: TL.frames }));
console.log("titles", T.length, "labels", L.length, "captions", caps.length, "dropped", dropped.join(" | "));
const bad = T.filter(q => q.t1 - q.t0 < .45).map(q => q.text); if (bad.length) console.log("SHORT", bad);
