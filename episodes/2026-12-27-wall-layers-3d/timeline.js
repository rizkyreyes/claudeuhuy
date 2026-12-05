// What's inside your outside wall (3d-99): Tesseract timeline: render + VO + captions + kinetic typography + labels tracked to the 3D parts + layer tracker + SFX.
// Run from the episode folder after build_scene.py (it writes timeline.json). Writes editable.json + edits.json + sfx-used.json.
// Env: RENDER_ID (video asset), RENDER_MS (its duration). editable.json = the laptop's Tesseract project template (skeleton made if missing).
const fs = require("fs"), path = require("path");
const D = __dirname;
const TL = JSON.parse(fs.readFileSync(path.join(D, "timeline.json"), "utf8"));
const VOM = JSON.parse(fs.readFileSync(path.join(D, "assets/vo/audio_meta.json"), "utf8"));
const C = TL.cues, EV = TL.events, FPS = TL.fps, DUR = Math.round(TL.duration * 1000), VO = TL.vo_offset;
const VO_MS = Math.round(VOM.scenes[0].duration * 1000);
const ms = s => Math.round(s * 1000);
const A = (name, t) => TL.anchors[name][Math.max(0, Math.min(TL.frames - 1, Math.round(t * FPS)))];
const T = (pos, anchor = [0, 0], s = 100, rot = 0, op = 100) => ({ anchorPoint: anchor, position: pos, scale: [s, s], rotation: rot, opacity: op });
const R = (start, dur) => ({ start: Math.round(start), duration: Math.max(1, Math.round(dur)) });

// ---- palette + type ----
const ORANGE_ = [1, 0.55, 0.2, 1], GREEN = [0.35, 1, 0.45, 1], WHITE = [1, 1, 1, 1], GOLD = [0.98, 0.74, 0.27, 1], CYAN = [0.3, 0.92, 1, 1], RED = [1, 0.3, 0.24, 1], INK = [0, 0, 0, 1];
const WATER_ = [0.35, 0.7, 1, 1];
const DISPLAY = { fontFamily: "Poppins", fontStyle: "ExtraBold" }, BODY = { fontFamily: "Poppins", fontStyle: "ExtraBold" };
let NEXT_ID = 100; const id = () => NEXT_ID++;
const layers = [], edits = [], audio = [];
const kf = (layerId, prop, keys) => edits.push({ type: "setFxPropertyKeyframes", compositionId: "main", property: { layerId, propertyType: prop },
  keyframes: keys.map(([t, v, e], i) => ({ id: `L${layerId}-${prop}-${i}`, layerTime: Math.round(t), value: { type: "float", value: v },
    easing: e === "hold" ? { type: "hold" } : e === "lin" ? { type: "linear" } : { type: "cubicBezier", x1: 0.2, y1: 0, x2: 0.1, y2: 1 } })) });

function text(str, x, y, w, h, size, color, font = DISPLAY, opts = {}) {
  if (!opts.local) { const x0 = Math.max(60, x - w / 2), x1 = Math.min(950, x + w / 2); x = (x0 + x1) / 2; w = x1 - x0; }   // keep inside the platform safe area (labels use group-local coords)
  return { type: "Text", id: id(), name: opts.name || `Type - ${str.replace(/\n/g, " ")}`, blendMode: "normal",
    activeRange: R(0, 1000), transform: T([x, y], [w / 2, h / 2]),
    sourceText: { text: str, ...font, fontSize: size, fillColor: color, applyStroke: !!opts.stroke, strokeColor: INK, strokeWidth: opts.stroke || 0,
      strokeOverFill: false, justification: opts.just || "center", boxText: true, boxPosition: [0, 0], boxSize: [w, h],
      verticalAlign: "center", tracking: opts.tracking ?? (font === DISPLAY ? -10 : 20), leading: opts.leading ?? size * 1.05 } };
}
function rect(name, w, h, color, opts = {}) {
  return { type: "Rect", id: id(), name, blendMode: "normal", activeRange: R(0, 1000),
    transform: T(opts.pos || [0, 0], opts.anchor || [0, h / 2], 100, opts.rot || 0),
    rect: { size: [w, h], fillColor: color, roundness: opts.round || 0 } };
}
const TITLES = [];
function show(layer, t0, t1, style = "pop", sfx = null) {
  layer.activeRange = R(ms(t0), ms(t1 - t0));
  if (!layer.sourceText.applyStroke) Object.assign(layer.sourceText, { applyStroke: true, strokeWidth: layer.sourceText.fontSize < 80 ? 8 : 6 });   // legible over gold steel and pale chalk
  const d = ms(t1 - t0);
  if (style === "pop") { kf(layer.id, "scaleX", [[0, 72], [160, 106], [260, 100]]); kf(layer.id, "scaleY", [[0, 72], [160, 106], [260, 100]]); }
  if (style === "slam") { kf(layer.id, "scaleX", [[0, 165], [150, 96], [240, 100]]); kf(layer.id, "scaleY", [[0, 165], [150, 96], [240, 100]]); }
  if (style === "rise") { const y = layer.transform.position[1]; kf(layer.id, "positionY", [[0, y + 50], [260, y]]); }
  kf(layer.id, "opacity", [[0, 0], [110, 100], [Math.max(120, d - 180), 100], [d, 0]]);
  layers.push(layer); TITLES.push({ t0, t1, text: layer.sourceText.text });
  if (sfx) sound(sfx, t0);
  return layer;
}
// ---- SFX (ui-* = the laptop's existing UI kit; the rest come from synth_sfx.js in this folder) ----
function sound(name, t, vol = null, peak = 0) {        // peak: seconds from file start to the perceptual hit
  const f = SFXF[name]; audio.push({ name, start: Math.max(0, t - peak), vol: vol ?? f.vol, ms: f.ms });
}
const SFXF = {
  pop: { file: "ui-soft-pop", ms: 180, vol: 0.55 }, tick: { file: "ui-dry-click", ms: 65, vol: 0.5 }, ping: { file: "ui-clear-ping", ms: 480, vol: 0.45 },
  whoosh: { file: "ui-air-whoosh", ms: 500, vol: 0.5 }, impact: { file: "ui-soft-impact", ms: 450, vol: 0.75 }, riser: { file: "ui-short-riser", ms: 1100, vol: 0.4 },
  deny: { file: "deny-thud", ms: 600, vol: 0.32 }, room: { file: "room-tone", ms: 3000, vol: 0.15 },
  thunk: { file: "ceramic-thunk", ms: 700, vol: 0.55 }, squish: { file: "wax-squish", ms: 800, vol: 0.5 }, clack: { file: "ceramic-clack", ms: 350, vol: 0.45 },
  clunk: { file: "flange-clunk", ms: 450, vol: 0.5 }, zip: { file: "screw-zip", ms: 600, vol: 0.4 }, tink: { file: "bolt-tink", ms: 500, vol: 0.45 },
  ratchet: { file: "ratchet", ms: 700, vol: 0.45 }, flush: { file: "water-flush", ms: 2600, vol: 0.5 }, drip: { file: "drip", ms: 300, vol: 0.4 },
  hiss: { file: "gas-hiss", ms: 1600, vol: 0.35 }, crack: { file: "crack-stinger", ms: 700, vol: 0.55 }, creak: { file: "wood-creak", ms: 900, vol: 0.45 },
  crumble: { file: "crumble", ms: 1200, vol: 0.45 }, slide: { file: "plastic-slide", ms: 500, vol: 0.45 },
};
// ================= TYPOGRAPHY =================
const SAFE = { top: 200, bottom: 1500, right: 950, left: 60 };
const TOP_Y = 352;            // type band centre (y 202-502 for two-line titles)
function tracked(label, anchorName, t0, t1, dx, dy, color = GOLD, sfx = "pop") {
  // end the label when its 3D anchor leaves the frame (camera moves / cuts); skip it if that leaves too little time
  for (let t = t0; t < t1; t += 1 / FPS) { const p = A(anchorName, t); if (p[0] < 40 || p[0] > 1040 || p[1] < 300 || p[1] > 1400) { t1 = t; break; } }
  if (t1 - t0 < 0.6) { console.log("label skipped (anchor off screen):", label); return null; }
  const g = { type: "Group", id: id(), name: `Label - ${label}`, blendMode: "normal", activeRange: R(ms(t0), ms(t1 - t0)), transform: T([0, 0]), layers: [] };
  const tw = Math.max(220, label.length * 33 + 70), th = 64;
  let minX = 1e9, maxX = -1e9, minY = 1e9, maxY = -1e9;
  for (let t = t0; t <= t1; t += 0.2) { const p = A(anchorName, t); minX = Math.min(minX, p[0]); maxX = Math.max(maxX, p[0]); minY = Math.min(minY, p[1]); maxY = Math.max(maxY, p[1]); }
  if (dx > 0 && maxX + dx + tw > SAFE.right) dx = -dx; else if (dx < 0 && minX + dx - tw < SAFE.left) dx = -dx;
  if (dy < 0 && minY + dy - th < 520) dy = -dy; else if (dy > 0 && maxY + dy + th > 1300) dy = -dy;
  // left edge of the label relative to the anchor, kept inside the safe box for the whole time the anchor moves
  const lo = SAFE.left + 10 - minX, hi = SAFE.right - 10 - tw - maxX;
  let o = dx < 0 ? dx - tw : dx;
  o = lo <= hi ? Math.max(lo, Math.min(hi, o)) : (lo + hi) / 2;
  const ex = Math.max(o, Math.min(o + tw, 0)) === 0 ? 0 : (o > 0 ? o : o + tw);    // leader ends on the near edge of the pill
  const len = Math.max(1, Math.hypot(ex, dy)), rot = Math.atan2(dy, ex) * 180 / Math.PI;
  const dot = rect(`${label} dot`, 18, 18, color, { anchor: [9, 9], round: 9 });
  const line = rect(`${label} leader`, len, 4, color, { anchor: [0, 2], rot });
  const txt = text(label, o + tw / 2, dy, tw, th, 40, color, BODY, { tracking: 60, name: `${label} text`, local: true });
  const pill = rect(`${label} backing`, tw, th, [0, 0, 0, 0.55], { pos: [o, dy], anchor: [0, th / 2], round: 14 });
  for (const l of [txt, pill, line, dot]) { l.activeRange = R(0, ms(t1 - t0)); g.layers.push(l); }
  const d = ms(t1 - t0);
  kf(dot.id, "scaleX", [[0, 0], [160, 100]]); kf(dot.id, "scaleY", [[0, 0], [160, 100]]);
  kf(line.id, "scaleX", [[60, 0], [300, 100]]);
  for (const l of [txt, pill]) kf(l.id, "opacity", [[180, 0], [330, 100]]);
  kf(g.id, "opacity", [[0, 100], [Math.max(10, d - 200), 100], [d, 0]]);
  const px = [], py = [];
  for (let t = t0; t <= t1 + 1e-6; t += 2 / FPS) { const p = A(anchorName, t); px.push([ms(t - t0), p[0], "lin"]); py.push([ms(t - t0), p[1], "lin"]); }
  kf(g.id, "positionX", px); kf(g.id, "positionY", py);
  layers.push(g); TITLES.push({ t0, t1, text: label }); if (sfx) sound(sfx, t0 + 0.05);
  return g;
}
// counter: a spoken number counting up on its word (one text layer per step)
function counter(n0, n1, t0, t1, fmt, x, y, w, h, size, color, sfxEvery = 2, step = 1) {
  const steps = Math.round((n1 - n0) / step), cd = Math.min(0.5, (t1 - t0) * 0.3);
  for (let k = 0; k <= steps; k++) {
    const a = t0 + cd * k / (steps + 1), b = k === steps ? t1 : t0 + cd * (k + 1) / (steps + 1);
    const l = text(fmt(k === steps ? n1 : n0 + k * step), x, y, w, h, size, color);
    l.activeRange = R(ms(a), ms(b - a));
    Object.assign(l.sourceText, { applyStroke: true, strokeWidth: 6 });
    if (k === steps) { kf(l.id, "scaleX", [[0, 118], [160, 100]]); kf(l.id, "scaleY", [[0, 118], [160, 100]]); kf(l.id, "opacity", [[Math.max(10, ms(b - a) - 180), 100], [ms(b - a), 0]]); }
    layers.push(l);
    if (k < steps && k % sfxEvery === 0) sound("tick", a, 0.35);
  }
  TITLES.push({ t0, t1, text: fmt(n1) }); sound("ping", t0 + cd, 0.4);
}
// ambience per set: room tone + hum indoors, wind outdoors, line buzz near the wires
const bed = (name, a, b, vol, step = 2.9) => { for (let t = a; t < b - 0.4; t += step) sound(name, t, vol); };
const H = TOP_Y + 20;
const small = (str, t0, t1, color = WHITE) => { const l = text(str, 540, 1240, 880, 70, 40, color, BODY, { stroke: 8, tracking: 20, name: "Note - " + str });
  l.activeRange = R(ms(t0), ms(t1 - t0)); kf(l.id, "opacity", [[0, 0], [150, 100], [Math.max(160, ms(t1 - t0) - 150), 100], [ms(t1 - t0), 0]]); layers.push(l); TITLES.push({ t0, t1, text: str }); };
// SFX for this episode (synth_sfx.js) replace the older sets
for (const k of ["thunk", "squish", "clunk", "zip", "tink", "ratchet", "flush", "hiss", "crack", "creak", "crumble", "slide", "room", "clack", "drip"]) delete SFXF[k];
Object.assign(SFXF, {
  yard: { file: "yard-air", ms: 4000, vol: 0.2 }, studio: { file: "studio-hum", ms: 4000, vol: 0.2 }, room: { file: "room-tone", ms: 4000, vol: 0.2 },
  rain: { file: "rain-patter", ms: 3000, vol: 0.3 }, clunk: { file: "stud-clunk", ms: 500, vol: 0.5 }, nail: { file: "nail-thwack", ms: 350, vol: 0.45 },
  slap: { file: "panel-slap", ms: 700, vol: 0.55 }, unroll: { file: "wrap-unroll", ms: 1200, vol: 0.45 }, gust: { file: "wind-gust", ms: 2000, vol: 0.4 },
  creak: { file: "frame-creak", ms: 900, vol: 0.45 }, click: { file: "siding-click", ms: 250, vol: 0.35 }, whump: { file: "batt-whump", ms: 500, vol: 0.45 },
  crinkle: { file: "film-crinkle", ms: 1200, vol: 0.4 }, shower: { file: "shower-hiss", ms: 3000, vol: 0.3 }, trickle: { file: "water-trickle", ms: 2000, vol: 0.35 },
  fire: { file: "fire-crackle", ms: 3000, vol: 0.4 }, steam: { file: "steam-hiss", ms: 2000, vol: 0.4 }, tinkle: { file: "crystal-tinkle", ms: 1200, vol: 0.4 },
  crumble: { file: "crumble", ms: 1200, vol: 0.45 }, drip: { file: "water-drip", ms: 300, vol: 0.4 },
});
const PINK = [1, 0.62, 0.62, 1], BLUE = [0.3, 0.68, 1, 1];
// ---- ambience per set ----
const OUTSIDE = [[0, C.get], [C.it3, C.now], [C.have, TL.duration - 0.8]];
const MACRO = [[C.those, C.in2], [C.its, C.in3]];
const inW = (t, W) => W.some(([a, b]) => t >= a && t < b);
for (let t = 0; t < TL.duration - 0.8; t += 3.9) sound(inW(t, MACRO) ? "studio" : inW(t, OUTSIDE) ? "yard" : "room", t, 0.17);
for (const [a, b] of [[0, C.get], [EV.water[0] - 0.4, EV.water[1]], [C.sheds - 0.5, C.now], [C.have - 0.5, TL.duration - 0.8]]) bed("rain", a, b, 0.28, 2.9);
// ---- foley on the build events ----
sound("clunk", EV.plate, 0.5); EV.studs.forEach((t, i) => sound("clunk", t + 0.4, 0.32 + 0.03 * (i % 2))); sound("clunk", EV.top + 0.4, 0.45); sound("clunk", EV.top + 0.55, 0.4);
EV.sheets.forEach(t => sound("slap", t + 0.42, 0.55));
for (let k = 0; k < 6; k++) sound("nail", EV.nails + 0.09 * k, 0.32);
sound("creak", EV.rack[0] + 0.1, 0.5); sound("gust", EV.rack[0] - 0.1, 0.35); sound("gust", EV.wind[0] - 0.1, 0.4);
sound("unroll", EV.wrap[0], 0.45);
bed("trickle", EV.water[0] + 0.2, EV.water[1], 0.3, 1.9); sound("drip", C.bottom, 0.45); sound("drip", C.bottom + 0.4, 0.35);
EV.courses.forEach((t, k) => { if (k % 2 === 0) sound("click", t + 0.22, 0.3); });
EV.batts.forEach(t => sound("whump", t + 0.3, 0.42));
sound("crinkle", EV.film[0], 0.4);
bed("shower", EV.moist - 0.6, EV.condense + 0.3, 0.28, 2.9);
bed("trickle", EV.condense + 0.1, C.last - 0.3, 0.28, 1.9);
sound("crumble", EV.chips, 0.5);
EV.drywall.forEach(t => sound("slap", t + 0.38, 0.5));
sound("tinkle", C.water4, 0.45);
bed("fire", EV.fire[0], EV.fire[1] - 0.2, 0.42, 2.9); sound("steam", EV.steam, 0.42);
// ---- layer tracker (pattern from the format scan): 7 dots that fill as each layer lands ----
const LAYER_T = [EV.plate, EV.sheets[0], EV.wrap[0], EV.courses[0], EV.batts[0], EV.film[0], EV.drywall[0]];
const TRK_Y = 560, TRK_T0 = C.it3, TRK_T1 = C.have;
for (let k = 0; k < 7; k++) {
  const x = 540 + (k - 3) * 46;
  const g = rect(`Tracker dot ${k + 1} (empty)`, 24, 24, [1, 1, 1, 0.35], { pos: [x, TRK_Y], anchor: [12, 12], round: 12 });
  g.activeRange = R(ms(TRK_T0), ms(TRK_T1 - TRK_T0)); kf(g.id, "opacity", [[0, 0], [200, 100], [ms(TRK_T1 - TRK_T0) - 200, 100], [ms(TRK_T1 - TRK_T0), 0]]); layers.push(g);
  const f = rect(`Tracker dot ${k + 1} (filled)`, 24, 24, GOLD, { pos: [x, TRK_Y], anchor: [12, 12], round: 12 });
  const a = Math.max(TRK_T0, LAYER_T[k]); f.activeRange = R(ms(a), ms(TRK_T1 - a));
  kf(f.id, "scaleX", [[0, 0], [160, 130], [260, 100]]); kf(f.id, "scaleY", [[0, 0], [160, 130], [260, 100]]);
  const c = EV.count[k] - a; kf(f.id, "opacity", [[0, 100], [ms(TRK_T1 - a) - 200, 100], [ms(TRK_T1 - a), 0]]);
  if (c > 0) { kf(f.id, "scaleX", [[0, 0], [160, 130], [260, 100], [ms(c), 100], [ms(c) + 120, 150], [ms(c) + 260, 100]]); kf(f.id, "scaleY", [[0, 0], [160, 130], [260, 100], [ms(c), 100], [ms(c) + 120, 150], [ms(c) + 260, 100]]); }
  layers.push(f); if (LAYER_T[k] > TRK_T0) sound("tick", LAYER_T[k], 0.35);
}
// B1 hook (claim on frame 0)
show(text("SIDING IS MADE\nTO LEAK", 540, H, 980, 300, 120, WHITE), 0.0, C.rain - 0.1, "slam", "impact");
show(text("RAIN GETS\nBEHIND IT", 540, H, 980, 300, 128, BLUE), C.rain - 0.05, C.so - 0.1, "pop", "whoosh");
tracked("WATER", "wrap", C.gets, C.so - 0.1, 110, 150, CYAN, "tick");
show(text("BUILT IN\nLAYERS", 540, H, 980, 300, 132, GOLD), C.so - 0.05, C.get - 0.1, "slam", "pop");
// B2 the stake
show(text("GET ONE WRONG", 540, TOP_Y, 980, 220, 120, RED), C.get - 0.05, C.the2 - 0.1, "slam", "deny");
show(text("IT ROTS WHERE\nYOU CAN'T SEE", 540, H, 980, 300, 108, RED), C.the2 - 0.05, C.it3 - 0.1, "pop", "deny");
tracked("ROT", "rot", C.rot, C.it3 - 0.1, 110, -150, RED, "tick");
// B3 frame
show(text("THE FRAME", 540, TOP_Y, 980, 220, 132, WHITE), C.it3 - 0.05, C.wood2 - 0.1, "pop", "whoosh");
tracked("STUDS", "stud", C.studs, C.sixteen - 0.1, 110, -150, GOLD, "tick");
counter(0, 16, C.sixteen - 0.05, C.then - 0.1, n => `${n} IN.`, 540, TOP_Y, 980, 220, 170, CYAN, 4, 2);
small("APART, CENTER TO CENTER", C.apart - 0.05, C.then - 0.1, WHITE);
// B4 sheathing
show(text("SHEATHING", 540, TOP_Y, 980, 220, 132, GOLD), C.then - 0.05, C.brace - 0.1, "slam", "whoosh");
tracked("WOOD PANELS", "sheathing", C.wood3, C.brace - 0.1, -110, 150, GOLD, "tick");
show(text("BRACES\nTHE FRAME", 540, H, 980, 300, 128, GOLD), C.brace - 0.05, C.so2 - 0.1, "pop", "pop");
tracked("NO PANELS", "kframe", C.brace + 0.15, C.so2 - 0.1, -110, -150, RED, null);
show(text("WIND CAN'T\nPUSH IT SIDEWAYS", 540, H, 980, 300, 104, WHITE), C.so2 - 0.05, C.then2 - 0.1, "pop", "whoosh");
tracked("WIND", "wallwind", C.wind, C.then2 - 0.1, 110, -150, CYAN, null);
// B5 house wrap
show(text("HOUSE WRAP", 540, TOP_Y, 980, 220, 128, WHITE), C.then2 - 0.05, C.this - 0.1, "pop", "whoosh");
show(text("THE REAL\nRAIN LAYER", 540, H, 980, 300, 128, CYAN), C.this - 0.05, C.water - 0.1, "slam", "impact");
tracked("WRAP", "wrap", C.real, C.water - 0.1, 110, 150, CYAN, "tick");
show(text("WATER SNEAKS\nPAST THE SIDING", 540, H, 980, 300, 104, BLUE), C.water - 0.05, C.runs - 0.1, "pop", "whoosh");
show(text("RUNS DOWN\n+ OUT", 540, H, 980, 300, 128, CYAN), C.runs - 0.05, C.but - 0.1, "pop", "pop");
show(text("LETS VAPOR\nTHROUGH", 540, H, 980, 300, 128, WHITE), C.but - 0.05, C.so3 - 0.1, "pop", "whoosh");
tracked("VAPOR OUT", "wrapedge", C.vapor, C.so3 - 0.1, -110, 150, WHITE, "tick");
show(text("A DAMP WALL\nCAN DRY OUT", 540, H, 980, 300, 120, GREEN), C.so3 - 0.05, C.then3 - 0.1, "pop", "ping");
// B6 siding
show(text("SIDING", 540, TOP_Y, 980, 220, 140, WHITE), C.then3 - 0.05, C.sheds - 0.1, "pop", "whoosh");
show(text("SHEDS MOST\nOF THE RAIN", 540, H, 980, 300, 120, CYAN), C.sheds - 0.05, C.now - 0.1, "pop", "pop");
tracked("SIDING", "siding", C.sheds, C.now - 0.1, 110, 150, WHITE, null);
// B7 insulation
show(text("NOW THE INSIDE", 540, TOP_Y, 980, 220, 120, WHITE), C.now - 0.05, C.insulation - 0.1, "pop", "whoosh");
show(text("INSULATION", 540, TOP_Y, 980, 220, 128, PINK), C.insulation - 0.05, C.those - 0.1, "slam", "pop");
tracked("BATT", "insulation", C.insulation + 0.3, C.those - 0.1, 110, -150, PINK, "tick");
show(text("MOSTLY\nTRAPPED AIR", 540, H, 980, 300, 128, CYAN), C.those - 0.05, C.and3 - 0.1, "pop", "whoosh");
tracked("GLASS FIBERS", "fiber", C.fibers, C.and3 - 0.1, 110, 150, WHITE, null);
tracked("AIR", "air", C.trapped, C.and3 - 0.1, -110, 150, CYAN, "tick");
show(text("STILL AIR\nSLOWS HEAT", 540, H, 980, 300, 128, ORANGE_), C.and3 - 0.05, C.in2 - 0.1, "pop", "pop");
tracked("HEAT", "heat", C.still2, C.in2 - 0.1, 110, -150, ORANGE_, null);
// B8 vapor retarder + the failure
small("IN COLD CLIMATES", C.in2 - 0.05, C.a3 - 0.1, WHITE);
show(text("VAPOR\nRETARDER", 540, H, 980, 300, 132, BLUE), C.a3 - 0.05, C.on - 0.1, "slam", "whoosh");
show(text("ON THE\nWARM SIDE", 540, H, 980, 300, 128, ORANGE_), C.on - 0.05, C.without - 0.1, "pop", "pop");
tracked("FILM", "film", C.vapor2 + 0.3, C.without - 0.1, 110, -150, BLUE, "tick");
show(text("WITHOUT IT", 540, TOP_Y, 980, 220, 132, RED), C.without - 0.05, C.moist - 0.1, "slam", "deny");
show(text("MOIST AIR FROM\nYOUR SHOWER", 540, H, 980, 300, 108, WHITE), C.moist - 0.05, C.hits - 0.1, "pop", "whoosh");
tracked("SHOWER", "shower", C.shower, C.hits - 0.1, -110, -150, WHITE, null);
show(text("HITS THE COLD\nSHEATHING", 540, H, 980, 300, 112, CYAN), C.hits - 0.05, C.turns - 0.1, "pop", "pop");
tracked("COLD", "cold", C.cold2, C.turns - 0.1, 110, -150, CYAN, "tick");
show(text("TURNS BACK\nINTO WATER", 540, H, 980, 300, 120, BLUE), C.turns - 0.05, C.thats - 0.1, "pop", "pop");
tracked("WATER", "drops", C.water3, C.thats - 0.1, 110, 150, BLUE, null);
show(text("THAT'S HOW\nWALLS ROT", 540, H, 980, 300, 132, RED), C.thats - 0.05, C.last - 0.1, "slam", "deny");
tracked("ROT", "rot", C.rot2, C.last - 0.1, 110, -150, RED, "tick");
// B9 drywall
show(text("DRYWALL", 540, TOP_Y, 980, 220, 140, WHITE), C.last - 0.05, C.its - 0.1, "pop", "whoosh");
show(text("GYPSUM", 540, TOP_Y, 980, 220, 140, WHITE), C.its - 0.05, C.about - 0.1, "pop", "pop");
show(text("ABOUT 1/5 OF ITS\nWEIGHT IS WATER", 540, H, 980, 300, 100, CYAN), C.about - 0.05, C.locked - 0.1, "slam", "impact");
small("LOCKED INSIDE THE CRYSTALS", C.locked - 0.05, C.in3 - 0.1, CYAN);
tracked("CRYSTALS", "crystals", C.water4, C.in3 - 0.1, 110, -150, CYAN, null);
show(text("IN A FIRE", 540, TOP_Y, 980, 220, 132, RED), C.in3 - 0.05, C.boils - 0.1, "slam", "deny");
show(text("IT BOILS OFF\nAS STEAM", 540, H, 980, 300, 124, WHITE), C.boils - 0.05, C.keeps - 0.1, "pop", "whoosh");
tracked("FIRE SIDE", "flames", C.boils, C.keeps - 0.1, 110, -150, RED, null);
show(text("KEEPS THE OTHER\nSIDE COOL", 540, H, 980, 300, 108, CYAN), C.keeps - 0.05, C.seven - 0.1, "pop", "ping");
tracked("HOT", "hot", C.keeps + 0.1, C.seven - 0.1, 110, -150, RED, null);
tracked("COOL", "cool", C.other, C.seven - 0.1, -110, 150, CYAN, "tick");
// B10 payoff: seven layers, each lights on its word
counter(0, 7, C.seven - 0.05, C.each - 0.1, n => `${n} LAYERS`, 540, TOP_Y, 980, 220, 140, GOLD, 2, 1);
show(text("EACH STOPS\nSOMETHING", 540, H, 980, 300, 128, WHITE), C.each - 0.05, C.wind2 - 0.1, "pop", "whoosh");
show(text("WIND", 540, TOP_Y, 980, 220, 150, GOLD), C.wind2 - 0.05, C.rain4 - 0.05, "slam", "pop");
tracked("SHEATHING", "sheathing", C.wind2, C.have - 0.1, 110, 150, GOLD, null);
show(text("RAIN", 540, TOP_Y, 980, 220, 150, CYAN), C.rain4 - 0.05, C.heat2 - 0.05, "slam", "pop");
tracked("WRAP + SIDING", "wrap", C.rain4, C.have - 0.1, 110, -150, CYAN, null);
show(text("HEAT", 540, TOP_Y, 980, 220, 150, ORANGE_), C.heat2 - 0.05, C.moisture - 0.05, "slam", "pop");
tracked("INSULATION", "insulation", C.heat2, C.have - 0.1, -110, 150, ORANGE_, null);
show(text("MOISTURE", 540, TOP_Y, 980, 220, 140, BLUE), C.moisture - 0.05, C.fire2 - 0.05, "slam", "pop");
tracked("VAPOR RETARDER", "film", C.moisture, C.have - 0.1, -110, -150, BLUE, null);
show(text("FIRE", 540, TOP_Y, 980, 220, 150, RED), C.fire2 - 0.05, C.have - 0.1, "slam", "pop");
tracked("DRYWALL", "drywall", C.fire2, C.have - 0.1, -110, -200, RED, null);
// CTA
show(text("EVER OPENED\nUP A WALL?", 540, H, 980, 300, 124, WHITE), C.have - 0.05, C.what - 0.1, "pop", "impact");
show(text("WHAT DID\nYOU FIND?", 540, H, 980, 300, 124, GOLD), C.what - 0.05, C.tell - 0.1, "pop", "pop");
show(text("TELL ME IN\nTHE COMMENTS", 540, H, 980, 300, 100, GOLD), C.tell - 0.05, TL.duration - 0.05, "pop", "ping");
{ const nx = text("NEXT: LIFTING A SINKING HOUSE", 540, 1240, 900, 70, 40, WHITE, BODY, { stroke: 8, tracking: 10, name: "Next tease" });
  const t0 = TL.duration - 2.0; nx.activeRange = R(ms(t0), DUR - ms(t0)); kf(nx.id, "opacity", [[0, 0], [150, 100]]); layers.push(nx); TITLES.push({ t0, t1: TL.duration, text: nx.sourceText.text }); }
{ const fo = rect("Fade out", 1080, 1920, [0, 0, 0, 1], { pos: [540, 960], anchor: [540, 960] }); const t0 = TL.duration - 0.8;
  fo.activeRange = R(ms(t0), DUR - ms(t0)); kf(fo.id, "opacity", [[0, 0], [ms(0.8), 100]]); layers.push(fo); }
// ================= CAPTIONS (word groups, bottom zone) =================
const W = VOM.scenes[0].words.map(w => ({ t: w.text, s: w.start + VO, e: w.end + VO }));
const groups = []; let cur = [];
for (const w of W) {
  cur.push(w);
  const endSentence = /[.?!,]$/.test(w.t), long = cur.map(x => x.t).join(" ").length > 16;
  if (endSentence || long || cur.length >= 3) { groups.push(cur); cur = []; }
}
if (cur.length) groups.push(cur);
const HL = /^(siding|wrap|sheathing|insulation|vapor|retarder|drywall|gypsum|studs?|layers?|rot)$/i;
const SYN = { studs: "stud", panels: "panel", layers: "layer", fibers: "fiber", walls: "wall", crystals: "crystal", inches: "in", sixteen: "16", seven: "7", braces: "brace", sheds: "shed", rots: "rot", boils: "boil", keeps: "keep", runs: "run", sneaks: "sneak", lets: "let", stops: "stop", hits: "hit", turns: "turn", slows: "slow", "1/5": "fifth" };
const STOP = ["about", "so", "it's", "isn't", "can", "can't", "that's", "the", "and", "you", "your", "its", "for", "are", "this", "they", "from", "with", "into", "that", "would", "did", "was", "one", "there's", "it", "but", "how", "yours", "every", "a", "up", "has", "here's", "or", "on", "an", "of", "in", "gets", "too", "by", "then", "be", "now", "which", "most", "still", "goes", "back", "you'd", "what", "ever", "each"];
const toks = str => str.toLowerCase().replace(/,/g, "").split(/[^a-z0-9']+/).filter(w => w.length > 2 || /^\d+$/.test(w))
  .map(w => SYN[w] || w).filter(w => !STOP.includes(w));
// drop when most of the caption's words are already on screen in a title or label
const dupOfTitle = (str, s, e) => { const c = toks(str); if (!c.length) return false;
  return TITLES.some(T => T.t0 < e && T.t1 > s + 0.05 && c.filter(w => toks(T.text).includes(w)).length * 2 >= c.length + (c.length > 2 ? 1 : 0)); };
let dropped = 0;
groups.forEach((g, i) => {
  const s = g[0].s, next = groups[i + 1] ? groups[i + 1][0].s : C.end, e = Math.min(next, g.at(-1).e + 0.35);
  const str = g.map(x => x.t).join(" ");
  const hl = g.some(x => HL.test(x.t.replace(/[^a-z]/gi, "")));
  if (dupOfTitle(str, s, e)) { dropped++; if (process.env.SHOW_DROPPED) console.log("drop:", str); return; }
  const cap = text(str, 510, 1395, 880, 150, 62, hl ? GOLD : WHITE, BODY, { stroke: 10, tracking: 0, name: `Caption - ${str}` });
  cap.activeRange = R(ms(s), ms(e - s));
  kf(cap.id, "scaleX", [[0, 88], [110, 100]]); kf(cap.id, "scaleY", [[0, 88], [110, 100]]); kf(cap.id, "opacity", [[0, 0], [60, 100]]);
  layers.push(cap);
});

// ================= DOCUMENT =================
const RENDER_ID = process.env.RENDER_ID || "proxy", RENDER_MS = +(process.env.RENDER_MS || DUR);
const audioLayers = [];
let aid = 2000;
audioLayers.push({ type: "Audio", id: aid++, name: "VO - Liam (Eleven v4 Turbo)", windowMs: VO_MS,
  activeRange: R(ms(VO), Math.min(DUR - ms(VO), VO_MS)), sourceRange: R(0, Math.min(DUR - ms(VO), VO_MS)),
  sourceIntrinsicDuration: VO_MS, source: { assetId: "vo" }, volume: 0.85, captionsEnabled: false });
const PAD_MS = 76000;                                   // the pad asset is 76 s: loop it so the bed always covers the whole video (radon's was 1 s short)
for (let p0 = 0; p0 < DUR; p0 += PAD_MS - 1000) { const d = Math.min(PAD_MS, DUR - p0);
  audioLayers.push({ type: "Audio", id: aid++, name: "Bed - ambient pad" + (p0 ? " (loop)" : ""), windowMs: PAD_MS, activeRange: R(p0, d), sourceRange: R(0, d),
    sourceIntrinsicDuration: PAD_MS, source: { assetId: "sfx-pad-bed" }, volume: 0.40, captionsEnabled: false }); }
const used = new Set();
for (const a of audio.sort((x, y) => x.start - y.start)) {
  const f = SFXF[a.name]; used.add(f.file);
  const start = ms(a.start), dur = Math.min(f.ms, DUR - start); if (dur <= 0) continue;
  audioLayers.push({ type: "Audio", id: aid++, name: `SFX - ${a.name} @${a.start.toFixed(2)}`, windowMs: f.ms, activeRange: R(start, dur),
    sourceRange: R(0, dur), sourceIntrinsicDuration: f.ms, source: { assetId: "sfx-" + f.file }, volume: +(a.vol * (+process.env.SFX_GAIN || 1)).toFixed(3), captionsEnabled: false });
}
const video = { type: "Video", id: 1, name: "Blender render - house corner wall section built layer by layer: stud frame, OSB sheathing (bare twin racks in the wind), house wrap with water running down it and vapor passing out, lap siding, insulation batts + glass-fiber macro, vapor retarder film, shower vapor condensing on cold sheathing + rot, drywall + gypsum crystal macro, fire with steam, exploded seven-layer payoff", blendMode: "normal", activeRange: R(0, DUR), sourceRange: R(0, Math.min(DUR, RENDER_MS)),
  sourceIntrinsicDuration: RENDER_MS, volume: 0, transform: T([540, 960], [540, 960]), source: { assetId: RENDER_ID, fit: "contain" } };
const docPath = path.join(D, "editable.json");
const doc = fs.existsSync(docPath) ? JSON.parse(fs.readFileSync(docPath, "utf8"))
  : { width: 1080, height: 1920, fps: FPS, duration: 0, composition: { id: "main", layers: [] } };   // skeleton: copy the laptop template over it
doc.duration = DUR / 1000;
doc.composition.layers = [...layers.slice().reverse(), video, ...audioLayers];
fs.writeFileSync(docPath, JSON.stringify(doc, null, 1));
fs.writeFileSync(path.join(D, "edits.json"), JSON.stringify(edits, null, 1));
fs.writeFileSync(path.join(D, "sfx-used.json"), JSON.stringify([...used].sort(), null, 1));
// safe-area report for every text layer
const off = layers.filter(l => l.type === "Text").filter(l => { const [x, y] = l.transform.position, [w, h] = l.sourceText.boxSize; return x - w / 2 < 59 || x + w / 2 > 951 || y - h / 2 < 199 || y + h / 2 > 1501; });
console.log("captions dropped as title duplicates", dropped, "| text layers outside the safe box", off.map(l => l.name));
console.log("type/caption layers", layers.length, "captions", groups.length, "audio layers", audioLayers.length, "edits", edits.length, "duration", DUR);
