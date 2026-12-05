// What the capped pipe in your yard is (3d-97): Tesseract timeline: render + VO + captions + kinetic typography + labels tracked to the 3D parts + SFX.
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
  yard: { file: "yard-air", ms: 4000, vol: 0.2 }, studio: { file: "studio-hum", ms: 4000, vol: 0.2 }, base: { file: "basement-hum", ms: 4000, vol: 0.2 },
  rain: { file: "rain-patter", ms: 3000, vol: 0.3 }, flow: { file: "pipe-flow", ms: 3000, vol: 0.28 }, gurgle: { file: "sewage-gurgle", ms: 1600, vol: 0.5 },
  unscrew: { file: "cap-unscrew", ms: 700, vol: 0.5 }, cappop: { file: "cap-pop", ms: 900, vol: 0.6 }, snake: { file: "snake-rattle", ms: 2400, vol: 0.4 },
  splash: { file: "sewage-splash", ms: 1400, vol: 0.5 }, crack: { file: "plastic-crack", ms: 600, vol: 0.55 }, clatter: { file: "shard-clatter", ms: 900, vol: 0.45 },
  hiss: { file: "gas-hiss", ms: 1600, vol: 0.35 }, dirt: { file: "dirt-patter", ms: 900, vol: 0.4 }, drip: { file: "water-drip", ms: 300, vol: 0.35 },
  crumble: { file: "crumble", ms: 1200, vol: 0.4 },
});
// ambience: yard outside, basement hum in the house shots, dark hum in the POV close-ups
const SETS = [["yard", 0, C.every], ["base", C.every, C.where], ["yard", C.where, C.heres], ["yard", C.heres, TL.duration - 0.8]];
for (const [n, a, b] of SETS) bed(n, a, b, 0.17, 3.9);
for (const [a, b] of EV.flows) if (b - a > 1) bed("flow", a, Math.min(b, TL.duration - 0.8), 0.22, 2.9);
bed("rain", EV.rain[0], EV.rain[1], 0.3, 2.8);
for (const [a] of EV.fills) sound("gurgle", a + 0.1, 0.45);
sound("gurgle", C.sewage + 0.1, 0.4); sound("splash", C.sewage + 0.3, 0.3);
sound("unscrew", EV.cap_lift - 0.1, 0.45); sound("pop", EV.cap_down, 0.3);
bed("snake", EV.snake_a[0], EV.snake_a[1], 0.35, 2.3); bed("snake", EV.snake_b[0], EV.snake_b[1], 0.35, 2.3);
sound("unscrew", EV.pov_cap_off - 0.1, 0.5); [0, 0.5].forEach(d => sound("drip", C.standing + 0.1 + d, 0.3));
sound("cappop", EV.cap_pop, 0.65); sound("splash", EV.spill + 0.3, 0.5); sound("splash", EV.spill + 1.5, 0.35); sound("clatter", EV.cap_land, 0.3);
sound("crack", EV.crack, 0.6); sound("clatter", EV.crack + 0.25, 0.45); sound("dirt", EV.dirt, 0.4); sound("hiss", EV.gas, 0.35);
// B1 hook (claim on frame 0)
show(text("A DOOR INTO\nYOUR SEWER", 540, H, 980, 300, 128, WHITE), 0.0, C.its - 0.1, "slam", "impact");
tracked("CAP", "cap", 0.4, C.its - 0.1, 110, -150, GOLD, "tick");
tracked("TO THE SEWER LINE", "riser", C.sewer, C.its - 0.1, 110, 150, CYAN, "tick");
// B2 what it is + the stake
show(text("SEWER\nCLEANOUT", 540, H, 980, 300, 132, GOLD), C.its - 0.05, C.the - 0.1, "slam", "whoosh");
show(text("MAIN LINE\nCLOGS", 540, H, 980, 300, 128, RED), C.the - 0.05, C.its2 - 0.1, "pop", "deny");
show(text("THE WAY IN", 540, TOP_Y, 980, 220, 132, CYAN), C.its2 - 0.05, C.before - 0.1, "pop", "pop");
show(text("SEWAGE UP YOUR\nBASEMENT DRAIN", 540, H, 980, 300, 100, RED), C.before - 0.05, C.every - 0.1, "slam", "deny");
tracked("CLEANOUT", "cap", C.cleanout, C.the - 0.1, -110, -150, GOLD, null);
tracked("CLOG", "clog", C.clogs, C.before - 0.1, 110, 150, RED, "tick");
tracked("FLOOR DRAIN", "floordrain", C.sewage, C.every - 0.1, -110, 150, RED, null);
// B3 every drain joins one pipe
show(text("EVERY DRAIN", 540, TOP_Y, 980, 220, 132, WHITE), C.every - 0.05, C.joins - 0.1, "pop", "whoosh");
show(text("ONE PIPE UNDER\nTHE FLOOR", 540, H, 980, 300, 108, CYAN), C.joins - 0.05, C.where - 0.1, "pop", "ping");
tracked("BUILDING DRAIN", "drain", C.one, C.where - 0.1, -110, 150, CYAN, null);
// B4 the lateral
small("WHERE IT LEAVES THE FOUNDATION", C.where - 0.05, C.sewer3 - 0.15, WHITE);
show(text("SEWER\nLATERAL", 540, H, 980, 300, 132, GOLD), C.sewer3 - 0.05, C.city - 0.1, "slam", "whoosh");
show(text("TO THE CITY\nSEWER MAIN", 540, H, 980, 300, 112, CYAN), C.city - 0.05, C.in4 - 0.1, "pop", "pop");
tracked("LATERAL", "lateral", C.lateral, C.in4 - 0.1, 110, -150, GOLD, "tick");
tracked("CITY MAIN", "main", C.city, C.in4 - 0.1, 110, -150, CYAN, null);
// B5 you own it
small("IN MANY CITIES", C.in4 - 0.05, C.you - 0.1, WHITE);
show(text("YOU OWN\nALL OF IT", 540, H, 980, 300, 132, GOLD), C.you - 0.05, C.even - 0.1, "slam", "impact");
show(text("EVEN UNDER\nTHE STREET", 540, H, 980, 300, 120, GOLD), C.even - 0.05, C.so - 0.1, "pop", "ping");
tracked("PROPERTY LINE", "property", C.own, C.so - 0.1, 110, -150, CYAN, null);
tracked("STREET", "street", C.street, C.so - 0.1, 110, -150, WHITE, null);
// B6 codes require it near the house
show(text("CODES REQUIRE\nA CLEANOUT", 540, H, 980, 300, 108, WHITE), C.codes - 0.05, C.near - 0.1, "pop", "whoosh");
show(text("NEAR THE\nHOUSE", 540, H, 980, 300, 128, GOLD), C.near - 0.05, C.under3 - 0.1, "pop", "pop");
tracked("CLEANOUT", "cap", C.cleanout2, C.under3 - 0.1, -110, -150, GOLD, "tick");
// B7 under the cap
show(text("UNDER\nTHE CAP", 540, H, 980, 300, 128, WHITE), C.under3 - 0.05, C.riser - 0.1, "pop", null);
show(text("RISER", 540, TOP_Y, 980, 220, 150, GOLD), C.riser - 0.05, C.y - 0.1, "slam", "impact");
show(text("Y FITTING", 540, TOP_Y, 980, 220, 140, GOLD), C.y - 0.05, C.angled - 0.1, "slam", null);
show(text("ANGLED TOWARD\nTHE STREET", 540, H, 980, 300, 108, CYAN), C.angled - 0.05, C.that2 - 0.1, "pop", "whoosh");
tracked("CAP", "cap", C.under3 + 0.1, C.riser - 0.05, 110, -150, GOLD, null);
tracked("RISER", "riser", C.riser, C.angled - 0.1, -110, 140, GOLD, null);
tracked("Y FITTING", "yfit", C.y, C.that2 - 0.1, 110, -140, GOLD, "tick");
// B8 the snake only goes one way
show(text("THAT ANGLE\nMATTERS", 540, H, 980, 300, 124, WHITE), C.that2 - 0.05, C.a6 - 0.1, "pop", "impact");
small("A SNAKE OR CAMERA", C.snake - 0.05, C.only - 0.15, WHITE);
show(text("ONLY ONE WAY", 540, TOP_Y, 980, 220, 124, RED), C.only - 0.05, C.downstream - 0.1, "slam", "deny");
show(text("DOWNSTREAM", 540, TOP_Y, 980, 220, 132, CYAN), C.downstream - 0.05, C.a7 - 0.1, "slam", "whoosh");
tracked("SNAKE", "snake", C.fed + 0.7, C.downstream + 0.6, 110, -150, ORANGE_, "tick");
// B9 two-way cleanout
show(text("TWO-WAY\nCLEANOUT", 540, H, 980, 300, 128, GOLD), C.twoway - 0.05, C.branch - 0.1, "slam", "impact");
show(text("A BRANCH FACING\nTHE HOUSE", 540, H, 980, 300, 104, CYAN), C.branch - 0.05, C.so2 - 0.1, "pop", "pop");
show(text("REACHED\nBOTH WAYS", 540, H, 980, 300, 124, GOLD), C.so2 - 0.05, C.say - 0.1, "pop", "ping");
tracked("TWO-WAY BRANCH", "branch", C.branch, C.say - 0.1, -110, 140, GOLD, null);
// B10 a clog
show(text("SOMETHING\nCATCHES", 540, H, 980, 300, 124, RED), C.something - 0.05, C.water - 0.1, "slam", "deny");
show(text("WATER STACKS UP\nBEHIND IT", 540, H, 980, 300, 100, RED), C.water - 0.05, C.heres - 0.1, "pop", null);
tracked("CLOG", "clog", C.catches, C.heres - 0.1, -110, 150, RED, "tick");
// B11 the trick (POV)
show(text("HERE'S\nTHE TRICK", 540, H, 980, 300, 128, WHITE), C.heres - 0.05, C.open - 0.1, "slam", "impact");
show(text("OPEN THE CAP\nAND LOOK", 540, H, 980, 300, 112, GOLD), C.open - 0.05, C.if - 0.1, "pop", null);
// B12 water standing = clog toward the street
show(text("WATER\nSTANDING?", 540, H, 980, 300, 128, CYAN), C.if - 0.05, C.the18 - 0.1, "pop", "pop");
show(text("CLOG IS TOWARD\nTHE STREET", 540, H, 980, 300, 104, GOLD), C.the18 - 0.05, C.if2 - 0.1, "slam", "whoosh");
tracked("CLOG", "clog", C.clog, C.if2 - 0.1, -110, 150, RED, "tick");
tracked("WATER", "pov", C.standing, C.the18 - 0.1, 110, 150, CYAN, null);
// B13 dry = back in the house
show(text("DRY?", 540, TOP_Y, 980, 220, 160, WHITE), C.if2 - 0.05, C.its4 - 0.1, "slam", "pop");
show(text("CLOG IS IN\nTHE HOUSE", 540, H, 980, 300, 120, RED), C.its4 - 0.05, C.some - 0.1, "slam", "deny");
tracked("CLOG", "clog_up", C.back, C.some - 0.1, 110, 150, RED, null);
// B14 relief cap
small("SOME CITIES REQUIRE", C.some - 0.05, C.relief - 0.1, WHITE);
show(text("RELIEF CAP", 540, TOP_Y, 980, 220, 132, GOLD), C.relief - 0.05, C.pops - 0.1, "slam", "whoosh");
show(text("POPS OFF\nBY ITSELF", 540, H, 980, 300, 124, GOLD), C.pops - 0.05, C.when - 0.1, "pop", null);
show(text("SPILLS IN\nTHE YARD", 540, H, 980, 300, 124, GOLD), C.sewage2 - 0.05, C.not - 0.1, "pop", null);
show(text("NOT INSIDE", 540, TOP_Y, 980, 220, 136, GREEN), C.not - 0.05, C.a10 - 0.1, "slam", "ping");
tracked("RELIEF CAP", "relief", C.relief + 0.1, C.pops - 0.1, 110, -150, GOLD, "tick");
tracked("FLOOR DRAIN: DRY", "floordrain", C.not, C.a10 - 0.1, -110, 150, GREEN, null);
// B15 a broken cap
show(text("BROKEN CAP", 540, TOP_Y, 980, 220, 132, RED), C.broken - 0.05, C.mowers - 0.1, "slam", "deny");
show(text("MOWERS\nCRACK THEM", 540, H, 980, 300, 124, RED), C.mowers - 0.05, C.lets - 0.1, "pop", null);
show(text("RAIN + DIRT IN", 540, TOP_Y, 980, 220, 120, CYAN), C.lets - 0.05, C.and6 - 0.1, "pop", "whoosh");
show(text("SEWER GAS OUT", 540, TOP_Y, 980, 220, 120, GREEN), C.and6 - 0.05, C.do - 0.1, "pop", null);
// CTA
show(text("WHERE'S YOUR\nSEWER CLEANOUT?", 540, H, 980, 300, 100, WHITE), C.do - 0.05, C.tell - 0.05, "pop", "impact");
show(text("TELL ME IN\nTHE COMMENTS", 540, H, 980, 300, 100, GOLD), C.tell - 0.05, TL.duration - 0.05, "pop", "ping");
tracked("CLEANOUT", "cap", C.cleanout5 - 0.2, C.tell - 0.1, 110, -150, GOLD, null);
{ const nx = text("NEXT: WHY GARAGE DOORS REVERSE", 540, 1240, 900, 70, 40, WHITE, BODY, { stroke: 8, tracking: 10, name: "Next tease" });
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
const HL = /^(cleanout|cap|riser|lateral|clog|clogs|sewer|sewage|snake|downstream|relief|gas)$/i;
const SYN = { clogs: "clog", caps: "cap", drains: "drain", ways: "way", cities: "city", mowers: "mower", cracks: "crack", pops: "pop", spills: "spill", catches: "catch", stacks: "stack", "two-way": "twoway", reached: "reach" };
const STOP = ["about", "so", "it's", "isn't", "can", "can't", "that's", "the", "and", "you", "your", "its", "for", "are", "this", "they", "from", "with", "into", "that", "would", "did", "was", "one", "there's", "it", "but", "how", "yours", "every", "a", "up", "has", "here's", "or", "on", "an", "of", "in", "gets", "too", "by", "then", "be"];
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
const video = { type: "Video", id: 1, name: "Blender render - house + yard + street section: building drain, sewer lateral to the city main, cleanout cap + riser + Y toward the street, snake downstream, two-way branch, clog downstream (water standing) vs in the house (dry), relief cap pops and spills in the yard, broken cap shards, rain + dirt in, gas out; POV riser from above", blendMode: "normal", activeRange: R(0, DUR), sourceRange: R(0, Math.min(DUR, RENDER_MS)),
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
