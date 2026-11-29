// Gas meter + regulator Tesseract timeline: render + VO + captions + kinetic typography + labels tracked to the 3D parts + SFX.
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
const WHITE = [1, 1, 1, 1], GOLD = [0.98, 0.74, 0.27, 1], CYAN = [0.3, 0.92, 1, 1], RED = [1, 0.3, 0.24, 1], INK = [0, 0, 0, 1];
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
  deny: { file: "deny-thud", ms: 600, vol: 0.32 }, room: { file: "room-tone", ms: 3000, vol: 0.25 },
  hiss: { file: "gas-hiss", ms: 1600, vol: 0.35 }, clunk: { file: "valve-clunk", ms: 500, vol: 0.6 }, creak: { file: "spring-creak", ms: 800, vol: 0.4 },
  bellows: { file: "bellows-tick", ms: 300, vol: 0.4 }, mtick: { file: "meter-tick", ms: 120, vol: 0.35 }, breath: { file: "vent-breath", ms: 800, vol: 0.35 },
  wind: { file: "wind-outside", ms: 3000, vol: 0.25 }, thud: { file: "snow-thud", ms: 400, vol: 0.5 }, sweep: { file: "broom-sweep", ms: 600, vol: 0.5 },
  burner: { file: "burner-whoosh", ms: 1500, vol: 0.5 }, drip: { file: "drip-plink", ms: 400, vol: 0.5 }, boom: { file: "rumble-boom", ms: 1600, vol: 0.5 },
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
// ---- ambience: wind on the exterior shots, room tone in the studio cutaways ----
const CUTS = [0, ...EV.cuts, TL.duration];
const EXT = [[0, C.in], [C.only, C.stove], [C.bell, C.inside], [C.winter, TL.duration - 0.8]];
for (const [a, b] of EXT) bed("wind", a, b, a >= C.winter ? 0.32 : 0.2);
for (const [a, b] of [[C.in, C.only], [C.stove, C.bell], [C.inside, C.winter]]) bed("room", a, b, 0.2);
// ---- mechanical events ----
sound("hiss", EV.leak[0], 0.3); sound("deny", EV.danger, 0.4);
sound("boom", EV.blew, 0.45);
sound("drip", EV.drip, 0.5); sound("drip", EV.drip + 0.5, 0.4);
sound("riser", EV.gauge_fill[0], 0.35); sound("ping", EV.smell_ring, 0.5); sound("deny", EV.burn_ring, 0.35);
sound("burner", EV.flame_on, 0.45);
sound("creak", EV.arrow_down, 0.35); sound("creak", EV.valve_open - 0.1, 0.4); sound("clunk", EV.valve_open + 0.3, 0.45);
sound("creak", C.climbs, 0.3); sound("clunk", EV.valve_shut, 0.65);
EV.strokes.forEach((t, i) => { sound("bellows", t, 0.35); if (i % 2) sound("mtick", t + 0.2, 0.3); });
for (const t of EV.breaths) sound("breath", t, 0.3);
sound("deny", EV.ice + 0.3, 0.3); sound("hiss", EV.spike, 0.35); sound("deny", EV.spike, 0.4);
sound("sweep", EV.sweep[0], 0.5); sound("sweep", EV.sweep[0] + 0.65, 0.45); sound("sweep", EV.sweep[0] + 1.2, 0.4);
[0.35, 0.5, 0.62, 0.8].forEach(d => sound("thud", EV.chunks_fall + d, 0.4));
// B1 hook: the claim on screen from frame 0
show(text("NO SMELL\nAT ALL", 540, H, 980, 300, 128, WHITE), 0.0, C.that - 0.1, "slam", "impact");
tracked("GAS LINE", "riser", C.gas + 0.3, C.that - 0.1, 80, -120, CYAN, null);
// B2 the smell is added on purpose
show(text("ROTTEN EGG\nSMELL", 540, H, 980, 300, 116, GOLD), C.that - 0.05, C.added - 0.1, "slam", "pop");
show(text("ADDED ON\nPURPOSE", 540, H, 980, 300, 116, GOLD), C.added - 0.05, C.so - 0.1, "pop", "pop");
show(text("CATCH A LEAK\nBEFORE IT EXPLODES", 540, H, 980, 300, 92, RED), C.so - 0.05, C.in - 0.1, "slam", "deny");
// B3 1937
show(text("1937", 540, TOP_Y, 980, 200, 150, WHITE), C.in - 0.05, C.leak2 - 0.1, "slam", "impact");
show(text("A LEAK NOBODY\nCOULD SMELL", 540, H, 980, 300, 100, WHITE), C.leak2 - 0.05, C.almost - 0.1, "pop", "whoosh");
small("NEW LONDON, TEXAS", C.texas - 0.05, C.now - 0.1, WHITE);
show(text("ALMOST 300\nPEOPLE DIED", 540, H, 980, 300, 110, RED), C.almost - 0.05, C.now - 0.1, "pop", null);
// B4 mercaptan
tracked("ODORANT", "tank", C.now + 0.3, C.sulfur - 0.05, 90, -140, GOLD, "pop");
show(text("A SULFUR\nCOMPOUND", 540, H, 980, 300, 108, GOLD), C.sulfur - 0.05, C.mercaptan - 0.1, "pop", "pop");
show(text("MERCAPTAN", 540, TOP_Y, 980, 200, 124, GOLD), C.mercaptan - 0.05, C.smell2 - 0.1, "slam", "impact");
// B5 the gauge: you smell it long before it can burn
show(text("LONG BEFORE\nIT CAN BURN", 540, H, 980, 300, 104, WHITE), C.long - 0.05, C.only - 0.1, "pop", null);
tracked("YOU SMELL IT", "smellring", C.smell2, C.only - 0.1, 90, 120, GOLD, null);
tracked("IT CAN BURN", "burnring", C.burn - 0.15, C.only - 0.1, 90, -80, RED, null);
// B6 only half the system: the street main
show(text("ONLY HALF\nTHE SYSTEM", 540, H, 980, 300, 112, WHITE), C.only - 0.05, C.main - 0.1, "pop", "whoosh");
tracked("SERVICE LINE", "service", C.only + 0.3, C.main - 0.1, 60, -140, GOLD, null);
tracked("GAS MAIN", "main", C.main + 0.1, C.stove - 0.1, 90, -160, RED, "pop");
counter(0, 60, C.sixty - 0.05, C.stove - 0.1, n => `UP TO ${n} PSI`, 540, TOP_Y, 980, 200, 120, RED, 2, 10);
// B7 the stove needs a quarter psi
show(text("YOUR STOVE", 540, TOP_Y, 980, 200, 124, WHITE), C.stove - 0.05, C.quarter - 0.1, "pop", "pop");
show(text("1/4 PSI", 540, TOP_Y, 980, 200, 160, CYAN), C.quarter - 0.05, C.bell - 0.1, "slam", "impact");
small("ABOUT 7 INCHES OF WATER COLUMN", C.quarter + 0.3, C.bell - 0.1, WHITE);
// B8 the regulator
show(text("THE REGULATOR", 540, TOP_Y, 980, 200, 112, GOLD), C.bell - 0.05, C.inside - 0.1, "slam", "impact");
tracked("METER", "meter", C.meter - 0.05, C.inside - 0.1, -80, -120, WHITE, "pop");
// B9 inside: diaphragm vs spring
tracked("FROM THE STREET", "inlet_b", C.inside + 0.2, C.house - 0.1, 40, 170, RED, null);
tracked("TO THE HOUSE", "outlet_b", C.inside + 0.4, C.house - 0.1, -40, 170, CYAN, null);
tracked("DIAPHRAGM", "diaphragm", C.diaphragm - 0.05, C.house - 0.1, 80, 150, GOLD, "pop");
tracked("SPRING", "spring", C.spring - 0.05, C.house - 0.1, 90, -120, GOLD, "pop");
show(text("GAS PUSHES UP", 540, TOP_Y, 980, 200, 108, CYAN), C.house - 0.05, C.spring2 - 0.1, "rise", "whoosh");
show(text("SPRING PUSHES\nDOWN", 540, H, 980, 300, 108, GOLD), C.spring2 - 0.05, C.turn - 0.1, "slam", "impact");
// B10 furnace on: pressure dips, valve opens
show(text("FURNACE ON", 540, TOP_Y, 980, 200, 124, WHITE), C.turn - 0.05, C.dips - 0.1, "pop", "pop");
show(text("PRESSURE DIPS", 540, TOP_Y, 980, 200, 112, CYAN), C.dips - 0.05, C.valve - 0.1, "rise", null);
show(text("VALVE OPENS", 540, TOP_Y, 980, 200, 120, GOLD), C.valve - 0.05, C.turn2 - 0.1, "slam", null);
tracked("VALVE", "valve", C.valve - 0.05, C.no - 0.1, 90, 150, GOLD, null);
// B11 furnace off: pressure climbs, valve shuts
show(text("FURNACE OFF", 540, TOP_Y, 980, 200, 124, WHITE), C.turn2 - 0.05, C.climbs - 0.1, "pop", "pop");
show(text("PRESSURE CLIMBS", 540, TOP_Y, 980, 200, 104, RED), C.climbs - 0.05, C.shuts - 0.1, "rise", null);
show(text("VALVE SHUTS", 540, TOP_Y, 980, 200, 120, GOLD), C.shuts - 0.05, C.no - 0.1, "slam", null);
show(text("NO POWER\nNEEDED", 540, H, 980, 300, 116, WHITE), C.no - 0.05, C.then - 0.1, "pop", "ping");
// B12 the meter counts
show(text("THE METER\nCOUNTS", 540, H, 980, 300, 116, WHITE), C.then - 0.05, C.bellows - 0.1, "pop", "whoosh");
tracked("BELLOWS", "bellows", C.bellows - 0.05, C.stroke - 0.1, 90, 150, CYAN, "pop");
tracked("DIALS", "dials", C.stroke - 0.05, C.above - 0.1, 90, -130, GOLD, "pop");
show(text("CUBIC FEET", 540, TOP_Y, 980, 200, 124, GOLD), C.cubic - 0.05, C.above - 0.1, "slam", "impact");
// B13 the vent
show(text("A TINY VENT", 540, TOP_Y, 980, 200, 124, CYAN), C.spring3 - 0.05, C.winter - 0.1, "pop", "pop");
// B14 winter: snow + ice block it
show(text("WINTER", 540, TOP_Y, 980, 200, 140, WHITE), C.winter - 0.05, C.snow - 0.1, "pop", "whoosh");
show(text("SNOW + ICE\nBLOCK IT", 540, H, 980, 300, 112, RED), C.snow - 0.05, C.pressure - 0.1, "slam", "deny");
tracked("VENT", "vent_a", C.block - 0.05, C.so - 0.1, 90, 130, RED, null);
show(text("PRESSURE\nSPIKES", 540, H, 980, 300, 116, RED), C.spike - 0.05, C.drop - 0.1, "slam", null);
show(text("OR DROPS\nTO NOTHING", 540, H, 980, 300, 112, WHITE), C.drop - 0.05, C.so - 0.1, "pop", "pop");
// B15 clear it: hands / soft broom, never a shovel
show(text("CLEAR IT\nBY HAND", 540, H, 980, 300, 116, GOLD), C.clear - 0.05, C.broom - 0.1, "pop", "pop");
show(text("OR A\nSOFT BROOM", 540, H, 980, 300, 116, GOLD), C.broom - 0.05, C.never - 0.1, "pop", "pop");
show(text("NEVER A\nSHOVEL", 540, H, 980, 300, 124, RED), C.never - 0.05, C.is - 0.1, "slam", "deny");
// CTA: spoken question as the closing title, NEXT small over the last 2 s, fade out
show(text("IS YOUR GAS METER OUTSIDE,\nOR IN THE BASEMENT?", 540, H, 980, 300, 72, WHITE), C.is - 0.05, TL.duration, "slam", "impact");
show(text("TELL ME IN THE COMMENTS", 540, H + 230, 980, 110, 56, GOLD, BODY, { tracking: 10 }), C.tell - 0.05, TL.duration, "pop", "ping");
{ const nx = text("NEXT: THE HOLE IN A POT LID", 540, 1240, 880, 70, 40, WHITE, BODY, { stroke: 8, tracking: 20, name: "Next tease" });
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
const HL = /^(smell|rotten|egg|explode|1937|mercaptan|sulfur|burn|main|sixty|quarter|regulator|diaphragm|spring|valve|bellows|cubic|vent|snow|ice|spike|broom|shovel)/i;
const SYN = { "sixty": "60", "quarter": "1/4", "1937,": "1937", "hundred": "300", "three": "300", "spikes": "spike", "spike,": "spike", "drops": "drop", "explodes": "explode", "climbs": "climbs" };
const STOP = ["about", "so", "it's", "isn't", "can", "that's", "the", "and", "you", "your", "its", "for", "are", "this", "they", "from", "with", "into", "that", "would", "did", "was", "one", "there's", "it", "but", "how", "yours"];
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
audioLayers.push({ type: "Audio", id: aid++, name: "Bed - ambient pad", windowMs: 76000, activeRange: R(0, Math.min(DUR, 76000)), sourceRange: R(0, Math.min(DUR, 76000)),
  sourceIntrinsicDuration: 76000, source: { assetId: "sfx-pad-bed" }, volume: 0.40, captionsEnabled: false });
const used = new Set();
for (const a of audio.sort((x, y) => x.start - y.start)) {
  const f = SFXF[a.name]; used.add(f.file);
  const start = ms(a.start), dur = Math.min(f.ms, DUR - start); if (dur <= 0) continue;
  audioLayers.push({ type: "Audio", id: aid++, name: `SFX - ${a.name} @${a.start.toFixed(2)}`, windowMs: f.ms, activeRange: R(start, dur),
    sourceRange: R(0, dur), sourceIntrinsicDuration: f.ms, source: { assetId: "sfx-" + f.file }, volume: +(a.vol * (+process.env.SFX_GAIN || 1)).toFixed(3), captionsEnabled: false });
}
const video = { type: "Video", id: 1, name: "Blender render - gas meter + regulator cutaway", blendMode: "normal", activeRange: R(0, DUR), sourceRange: R(0, Math.min(DUR, RENDER_MS)),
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
