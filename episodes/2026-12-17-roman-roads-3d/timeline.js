// How Roman roads lasted 2,000 years (3d-118): Tesseract timeline: render + VO + captions + kinetic typography + labels tracked to the 3D parts + SFX.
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
const GREEN = [0.35, 1, 0.45, 1], WHITE = [1, 1, 1, 1], GOLD = [0.98, 0.74, 0.27, 1], CYAN = [0.3, 0.92, 1, 1], RED = [1, 0.3, 0.24, 1], INK = [0, 0, 0, 1];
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
  wind: { file: "summer-wind", ms: 4000, vol: 0.3 }, rain: { file: "rain-hiss", ms: 3000, vol: 0.3 }, drip: { file: "drip", ms: 300, vol: 0.4 },
  trickle: { file: "trickle", ms: 2500, vol: 0.32 }, crunch: { file: "asphalt-crunch", ms: 1000, vol: 0.6 }, snap: { file: "crack-snap", ms: 600, vol: 0.5 },
  knock: { file: "wood-knock", ms: 400, vol: 0.5 }, string: { file: "string-ping", ms: 600, vol: 0.35 }, stake: { file: "stake-tick", ms: 200, vol: 0.4 },
  scrape: { file: "shovel-scrape", ms: 800, vol: 0.45 }, dirt: { file: "dirt-thump", ms: 600, vol: 0.5 }, stonethud: { file: "stone-thud", ms: 500, vol: 0.45 },
  clack: { file: "stone-clack", ms: 300, vol: 0.35 }, pour: { file: "gravel-pour", ms: 1600, vol: 0.45 }, ram: { file: "rammer-thump", ms: 450, vol: 0.6 },
  block: { file: "block-click", ms: 300, vol: 0.35 }, cart: { file: "cart-rumble", ms: 3000, vol: 0.22 }, ltick: { file: "layer-tick", ms: 150, vol: 0.45 },
});
// ambience: warm wind outside, rain on the two rain beats, distant cart on the Appian Way
bed("wind", 0, C.every + 0.2, 0.28, 3.9); bed("wind", C.first, C.on2, 0.2, 3.9); bed("wind", C.on2, TL.duration - 0.5, 0.28, 3.9);
bed("rain", EV.rain_modern[0], EV.rain_modern[1], 0.3, 2.9); bed("rain", EV.rain_roman[0], EV.rain_roman[1] + 0.5, 0.26, 2.9);
bed("cart", C.on2 + 0.3, C.would, 0.2, 2.9);
// mechanical events
sound("whoosh", EV.front_drop[0], 0.5); sound("dirt", EV.front_drop[0] + 0.5, 0.35);
EV.layer_flash.forEach((t, k) => sound("ltick", t, 0.3 + 0.05 * k));
sound("trickle", EV.seep[0] + 0.2, 0.3); [0.6, 1.3, 2.2, 3.0].forEach(d => sound("drip", EV.seep[0] + d, 0.3));
sound("snap", EV.cracks, 0.55); sound("crunch", EV.pothole, 0.65); sound("deny", EV.pothole + 0.05, 0.3);
sound("knock", EV.groma_up + 0.3, 0.5); sound("string", EV.groma_up + 0.6, 0.35); sound("whoosh", EV.sight_line[0], 0.4);
EV.stakes.forEach(t => sound("stake", t, 0.35));
[0, 0.9, 1.8, 2.7].forEach(d => sound("scrape", EV.dig[0] + d, 0.42)); sound("dirt", EV.agger_rise[0] + 0.3, 0.5); sound("dirt", EV.agger_rise[0] + 1.4, 0.4);
sound("stonethud", EV.kerbs, 0.5);
EV.stones.forEach((t, k) => sound(k % 2 ? "clack" : "stonethud", t, k % 2 ? 0.3 : 0.38));
sound("trickle", EV.drain[0] + 0.2, 0.32);
sound("pour", EV.rudus[0], 0.45); sound("pour", EV.nucleus[0], 0.4);
EV.ram.forEach(t => sound("ram", t, 0.6));
EV.blocks.forEach(t => sound("block", t, 0.32));
sound("trickle", EV.runoff[0] + 0.4, 0.32); sound("trickle", EV.runoff[0] + 2.6, 0.28);
EV.gravel_swap.filter((_, k) => k % 3 === 0).forEach(t => sound("pour", t - 0.2, 0.18));
// B1 hook (claim, frame 0): worn basalt paving, camera already dollying
counter(0, 2000, C.thousand - 0.25, C.the - 0.1, n => `${n.toLocaleString("en-US")} YEARS\nOLD`, 540, H, 980, 300, 128, WHITE, 3, 250);
sound("impact", C.thousand + 0.2, 0.6);
// B2 answer in sentence 2
show(text("THE SECRET\nIS BURIED", 540, H, 980, 300, 116, GOLD), C.secret - 0.05, C.layers - 0.1, "pop", "pop");
show(text("IT'S THE\nLAYERS", 540, H, 980, 300, 128, GOLD), C.layers - 0.05, C.every - 0.1, "slam", "impact");
// B3 stake: water
show(text("ENEMY:\nWATER", 540, H, 980, 300, 132, CYAN), C.enemy - 0.05, C.soaks - 0.1, "slam", "impact");
tracked("WATER SOAKS IN", "crack", C.soaks - 0.05, C.soft - 0.1, 110, -170, CYAN, "tick");
tracked("SOFT BASE", "base", C.soft - 0.05, C.thats - 0.1, 110, 170, RED, "tick");
show(text("SURFACE\nCRACKS", 540, H, 980, 300, 124, RED), C.cracks - 0.05, C.thats - 0.1, "pop", null);
// B4 potholes
show(text("POTHOLES", 540, TOP_Y, 980, 220, 150, RED), C.potholes - 0.05, C.first - 0.1, "slam", null);
// B5 survey
tracked("GROMA", "groma", C.groma - 0.05, C.crews - 0.1, 110, -150, GOLD, "tick");
show(text("STRAIGHT\nLINE", 540, H, 980, 300, 128, WHITE), C.straight - 0.05, C.groma - 0.1, "pop", "pop");
tracked("PLUMB WEIGHTS", "pole", C.hanging - 0.05, C.crews - 0.1, -110, 170, WHITE, null);
// B6 ditches + agger
show(text("2 DITCHES", 540, TOP_Y, 980, 220, 140, WHITE), C.two - 0.05, C.piled - 0.1, "pop", "pop");
tracked("DITCH", "ditchL", C.ditches - 0.05, C.then - 0.1, 60, -170, CYAN, "tick");
tracked("DITCH", "ditchR", C.ditches + 0.05, C.then - 0.1, -60, -170, CYAN, null);
show(text("RAISED\nBANK", 540, H, 980, 300, 128, GOLD), C.raised - 0.05, C.agger - 0.1, "pop", null);
show(text("THE AGGER", 540, TOP_Y, 980, 220, 140, GOLD), C.agger - 0.05, C.then - 0.1, "slam", "impact");
tracked("AGGER", "agger", C.agger + 0.1, C.then - 0.1, 110, 170, GOLD, null);
// B7-B11 the layers
show(text("THE\nLAYERS", 540, H, 980, 300, 132, GOLD), C.then - 0.05, C.bottom - 0.1, "pop", "whoosh");
show(text("1: BIG\nSTONES", 540, H, 980, 300, 128, WHITE), C.big - 0.05, C.water2 - 0.1, "pop", "pop");
show(text("WATER DRAINS\nTHROUGH", 540, H, 980, 300, 112, CYAN), C.water2 - 0.05, C.above - 0.1, "pop", "ping");
show(text("2: CRUSHED\nROCK + LIME", 540, H, 980, 300, 108, WHITE), C.crushed - 0.05, C.finer - 0.1, "pop", "pop");
tracked("RUDUS", "rudus", C.crushed + 0.1, C.finer - 0.1, 110, 170, GOLD, null);
show(text("3: GRAVEL\n+ SAND", 540, H, 980, 300, 124, WHITE), C.finer - 0.05, C.pounded - 0.1, "pop", "pop");
show(text("POUNDED\nHARD", 540, H, 980, 300, 128, GOLD), C.pounded - 0.05, C.on - 0.1, "slam", null);
show(text("4: VOLCANIC\nSTONE", 540, H, 980, 300, 112, WHITE), C.volcanic - 0.05, C.fitted - 0.1, "pop", "pop");
tracked("BUSIEST ROADS ONLY", "paving", C.busiest - 0.05, C.volcanic - 0.1, 110, 170, GOLD, "tick");
show(text("LIKE A\nPUZZLE", 540, H, 980, 300, 128, GOLD), C.fitted - 0.05, C.and - 0.1, "pop", "ping");
// B12 crown
show(text("NOT FLAT", 540, TOP_Y, 980, 220, 140, RED), C.flat - 0.3, C.crowned - 0.1, "pop", "deny");
show(text("CROWNED", 540, TOP_Y, 980, 220, 150, GOLD), C.crowned - 0.05, C.rain - 0.1, "slam", "impact");
show(text("RAIN RUNS\nOFF", 540, H, 980, 300, 128, CYAN), C.rain - 0.05, C.ditches2 - 0.1, "pop", "whoosh");
tracked("INTO THE DITCH", "runoffR", C.ditches2 - 0.1, C.most - 0.1, -60, -170, CYAN, "tick");
// B13 myth-bust
show(text("MOST HAD\nNO STONE", 540, H, 980, 300, 124, RED), C.most - 0.05, C.only - 0.1, "slam", "deny");
show(text("1 IN 5", 540, TOP_Y, 980, 220, 170, GOLD), C.one - 0.05, C.rest - 0.1, "slam", "impact");
tracked("STONE", "stoneT", C.paved - 0.05, C.on2 - 0.1, 110, 170, GOLD, "tick");
show(text("THE REST:\nGRAVEL", 540, H, 980, 300, 124, WHITE), C.rest - 0.05, C.on2 - 0.1, "pop", "pop");
tracked("GRAVEL", "gravelT", C.gravel2 - 0.05, C.on2 - 0.1, 110, 170, WHITE, null);
// B14 Appian Way
show(text("APPIAN\nWAY", 540, H, 980, 300, 132, GOLD), C.appian - 0.05, C.three - 0.1, "pop", "pop");
show(text("312 BC", 540, TOP_Y, 980, 220, 160, WHITE), C.three - 0.05, C.outside - 0.1, "slam", "impact");
tracked("CART-WHEEL GROOVES", "grooves", C.grooves - 0.05, C.would - 0.1, -60, 170, GOLD, "tick");
// CTA
show(text("DRIVE ON A\n2,000-YEAR-OLD\nROAD?", 540, H + 30, 980, 380, 96, WHITE), C.would - 0.05, C.tell - 0.05, "pop", "impact");
show(text("TELL ME IN\nTHE COMMENTS", 540, H, 980, 300, 100, GOLD), C.tell - 0.05, TL.duration - 0.05, "pop", "ping");
{ const nx = text("NEXT: THE SINK OUTLET", 540, 1240, 900, 70, 40, WHITE, BODY, { stroke: 8, tracking: 10, name: "Next tease" });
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
const HL = /^(water|potholes|groma|agger|ditches|layers|stones|lime|gravel|sand|volcanic|crowned|appian|grooves)$/i;
const SYN = { thousand: "num", two: "num", one: "num", five: "num", three: "num", twelve: "num", ditches: "ditch", ditch: "ditch", stones: "stone", stone: "stone",
  blocks: "block", roads: "road", years: "year", crack: "cracks", potholes: "potholes", layers: "layers", crowned: "crowned", puzzle: "puzzle", gravel: "gravel", appian: "appian", grooves: "grooves", wheels: "grooves" };
const STOP = ["about", "so", "it's", "isn't", "can", "can't", "that's", "the", "and", "you", "your", "its", "for", "are", "this", "they", "from", "with", "into", "that", "would", "did", "was", "one", "there's", "it", "but", "how", "yours", "every", "a", "up", "has", "here's", "or", "on", "an", "of", "in", "gets", "too", "by", "then", "be"];
const toks = str => str.toLowerCase().replace(/,/g, "").split(/[^a-z0-9']+/).filter(w => w.length > 2 || /^\d+$/.test(w))
  .map(w => /^\d+$/.test(w) ? "num" : (SYN[w] || w)).filter(w => !STOP.includes(w));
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
const video = { type: "Video", id: 1, name: "Blender render - Roman road cut open at golden hour (worn basalt paving with cart-wheel grooves, layers, modern street pothole, groma + sight line, ditches + agger, statumen, rudus, nucleus, rammer, basalt blocks, crown runoff, 1-in-5 gravel myth-bust, Appian Way)", blendMode: "normal", activeRange: R(0, DUR), sourceRange: R(0, Math.min(DUR, RENDER_MS)),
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
