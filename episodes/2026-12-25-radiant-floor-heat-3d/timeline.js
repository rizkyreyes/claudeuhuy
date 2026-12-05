// How a heated floor warms the whole room (3d-93): Tesseract timeline: render + VO + captions + kinetic typography + labels tracked to the 3D parts + SFX.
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
  studio: { file: "studio-hum", ms: 4000, vol: 0.2 }, room: { file: "room-tone", ms: 4000, vol: 0.2 }, wind: { file: "winter-wind", ms: 4000, vol: 0.22 },
  flow: { file: "water-flow", ms: 3000, vol: 0.25 }, ignite: { file: "boiler-ignite", ms: 1400, vol: 0.5 }, valve: { file: "valve-click", ms: 350, vol: 0.5 },
  swell: { file: "warm-swell", ms: 1600, vol: 0.4 }, hiss: { file: "hot-hiss", ms: 1600, vol: 0.35 }, clock: { file: "clock-fast", ms: 1500, vol: 0.4 },
  vent: { file: "vent-blow", ms: 3000, vol: 0.3 }, fire: { file: "fire-crackle", ms: 3000, vol: 0.35 }, thunk: { file: "wood-thunk", ms: 500, vol: 0.5 },
  swish: { file: "tube-swish", ms: 900, vol: 0.4 },
});
const K = EV.cuts;     // 0 R section | 1 overhead | 2 boiler | 3 overhead | 4 radiator | 5 S thermo | 6 overhead | 7 S tube | 8 R soles | 9 C rooms | 10 S clock | 11 S foam | 12 O | 13 S | 14 R CTA
const END = TL.duration - 0.8;
const SETS = [["room", 0, K[4]], ["studio", K[4], K[6]], ["room", K[6], K[7]], ["studio", K[7], K[8]], ["room", K[8], K[9]], ["studio", K[9], K[12]],
  ["room", K[12], K[13]], ["studio", K[13], K[14]], ["room", K[14], END]];
for (const [n, a, b] of SETS) bed(n, a, b, 0.17, 3.9);
bed("wind", 0, K[0], 0.18, 3.9); bed("wind", K[14], END, 0.16, 3.9);
bed("flow", EV.boiler_on + 0.3, K[4], 0.22, 2.9); bed("flow", K[7], K[8], 0.18, 2.9); bed("flow", K[13], K[14], 0.18, 2.9);
bed("vent", EV.vent_on - 0.2, C.in2 - 0.1, 0.28, 2.9); bed("fire", K[12], K[13], 0.32, 2.9);
// foley on the simulation events
sound("whoosh", EV.lid_off, 0.45); sound("whoosh", EV.lid_on, 0.4); sound("impact", EV.lid_on + 0.9, 0.35);
[0, 1.1, 2.2].forEach(d => sound("swish", EV.draw[0] + d, 0.35));
sound("ignite", EV.boiler_on - 0.05, 0.5);
EV.valves.forEach(t => sound("valve", t, 0.5));
EV.loops_on.forEach((t, i) => sound("ping", t, 0.25 + 0.05 * i));
sound("hiss", EV.rad_hot - 0.6, 0.35);
sound("swell", C.hands - 0.1, 0.4); sound("swell", C.radiates - 0.2, 0.4); sound("swell", C.furniture - 0.1, 0.3);
sound("deny", C.toes, 0.3);
EV.sensors.forEach((t, i) => sound("ping", t, i === 2 ? 0.5 : 0.35));
sound("clock", EV.clock[0], 0.4); sound("clock", EV.clock[2], 0.35);
EV.arrows_stop.forEach(t => sound("deny", t, 0.22)); sound("ping", EV.foam_flash + 0.1, 0.4);
[0.35, 0.5, 0.62].forEach(d => sound("thunk", EV.logs + d, 0.45)); sound("whoosh", EV.fire_up - 0.1, 0.4);
// B1 hook
show(text("A FLOOR THAT\nHEATS THE HOUSE", 540, H, 980, 300, 104, WHITE), 0.0, C.eightyfive - 0.1, "slam", "impact");
counter(70, 85, C.eightyfive, C.hidden - 0.1, n => `UNDER ${n}°F`, 540, TOP_Y, 980, 220, 112, GOLD, 2, 1);
// B2 the layers + PEX
show(text("HIDDEN IN\nTHE CONCRETE", 540, H, 980, 300, 108, WHITE), C.hidden - 0.05, C.loops - 0.1, "pop", "whoosh");
tracked("TILE", "r_tile", K[0] + 0.15, K[1] - 0.1, 110, -170, WHITE, "tick");
tracked("CONCRETE SLAB", "r_slab", K[0] + 0.45, K[1] - 0.1, 110, 170, GOLD, "tick");
tracked("FOAM", "r_foam", K[0] + 0.75, K[1] - 0.1, -110, 170, CYAN, "tick");
show(text("PEX TUBING", 540, TOP_Y, 980, 220, 120, GOLD), C.loops - 0.05, C.laid - 0.1, "slam", "impact");
tracked("PEX LOOP", "r_pex", C.plastic, K[2] - 0.1, 110, 170, GOLD, null);
show(text("BACK +\nFORTH", 540, H, 980, 300, 120, WHITE), C.laid - 0.05, K[2] - 0.05, "pop", "pop");
// B3 boiler + manifold
tracked("BOILER", "r_boiler", C.boiler, C.manifold - 0.2, 110, 170, GOLD, "tick");
show(text("HEATS THE\nWATER", 540, H, 980, 300, 116, GOLD), C.warms - 0.1, C.manifold - 0.1, "pop", "pop");
tracked("MANIFOLD", "r_manifold", C.manifold, K[3] - 0.1, 110, 170, WHITE, "tick");
show(text("A ROW OF\nVALVES", 540, H, 980, 300, 116, WHITE), C.a5 - 0.05, C.sends - 0.1, "pop", "whoosh");
show(text("INTO EACH\nLOOP", 540, H, 980, 300, 120, GOLD), C.sends - 0.05, K[4] - 0.05, "slam", "impact");
// B4 cooler water
show(text("MUCH HOTTER\nWATER", 540, H, 980, 300, 116, RED), C.oldstyle - 0.05, C.these - 0.1, "slam", "impact");
tracked("OLD RADIATOR", "rad", K[4] + 0.2, K[5] - 0.1, 110, 170, RED, "tick");
counter(85, 125, C.eightyfive2, C.because - 0.1, n => n === 85 ? "85°F" : `85-${n}°F`, 540, TOP_Y, 980, 220, 120, GOLD, 2, 5);
show(text("THE FLOOR IS\nTHE RADIATOR", 540, H, 980, 300, 108, GOLD), C.whole2 - 0.1, K[7] - 0.05, "pop", "impact");
// B5 soak + radiate
show(text("HANDS ITS HEAT\nTO THE SLAB", 540, H, 980, 300, 100, WHITE), C.hands - 0.1, C.soaks - 0.1, "pop", "pop");
tracked("PEX", "s_tube", K[7] + 0.15, C.soaks - 0.1, 110, 170, GOLD, "tick");
show(text("IT SOAKS\nIT UP", 540, H, 980, 300, 120, GOLD), C.soaks - 0.05, C.radiates - 0.1, "pop", "pop");
show(text("RADIATES IT\nBACK OUT", 540, H, 980, 300, 116, GOLD), C.radiates - 0.05, K[8] - 0.05, "slam", "impact");
tracked("YOUR FEET", "r_feet", C.feet2 - 0.25, C.furniture - 0.1, 110, -170, GOLD, "tick");
tracked("FURNITURE", "r_sofa", C.furniture, K[9] - 0.1, -110, -170, GOLD, "tick");
// B6 vents vs floor
show(text("HOT AIR RACES\nTO THE CEILING", 540, H, 980, 300, 100, RED), C.vents - 0.05, C.while - 0.1, "slam", "whoosh");
show(text("COLD TOES", 540, TOP_Y, 980, 220, 124, CYAN), C.toes - 0.1, C.in2 - 0.1, "slam", null);
show(text("ONE UNIVERSITY\nTEST", 540, H, 980, 300, 108, WHITE), C.in2 - 0.05, C.two - 0.1, "pop", "pop");
tracked("2 FT", "c_low", C.two, C.stayed - 0.1, -110, -170, GOLD, null);
tracked("18 FT", "c_high", C.eighteen, C.stayed - 0.1, -110, 170, GOLD, null);
show(text("WITHIN ABOUT\n1 DEGREE", 540, H, 980, 300, 112, GOLD), C.within - 0.05, K[10] - 0.05, "slam", "impact");
// B7 slow
show(text("CONCRETE\nIS SLOW", 540, H, 980, 300, 120, WHITE), C.catch - 0.05, C.a7 - 0.1, "pop", "whoosh");
show(text("HOURS TO\nWARM UP", 540, H, 980, 300, 120, CYAN), C.many - 0.1, C.but - 0.1, "pop", "pop");
show(text("HOLDS HEAT\nFOR HOURS", 540, H, 980, 300, 116, GOLD), C.holds - 0.1, K[11] - 0.05, "slam", "impact");
// B8 insulation
tracked("FOAM INSULATION", "s_foam", C.layer - 0.1, K[12] - 0.1, 110, 170, CYAN, "tick");
show(text("STOPS HEAT\nSINKING", 540, H, 980, 300, 116, CYAN), C.stops - 0.05, K[12] - 0.05, "slam", null);
// B9 ondol
small("KOREA, FOR CENTURIES", C.korean, C.smoke - 0.1, WHITE);
show(text("SMOKE UNDER\nSTONE", 540, H, 980, 300, 120, GOLD), C.smoke - 0.1, K[13] - 0.05, "slam", "impact");
tracked("FIREBOX", "o_fire", C.kitchen - 0.2, C.centuries, 110, 170, GOLD, "tick");
tracked("SMOKE FLUE", "o_flue", C.centuries + 0.15, K[13] - 0.1, -110, 170, WHITE, "tick");
show(text("SAME JOB:\nHOT WATER", 540, H, 980, 300, 116, GOLD), C.today - 0.05, K[14] - 0.05, "pop", "pop");
// CTA
show(text("VENTS OR A\nWARM FLOOR?", 540, H, 980, 300, 108, WHITE), C.would - 0.05, C.tell - 0.05, "pop", "impact");
show(text("TELL ME IN\nTHE COMMENTS", 540, H, 980, 300, 100, GOLD), C.tell - 0.05, TL.duration - 0.05, "pop", "ping");
{ const nx = text("NEXT: ONE HANDLE, HOT + COLD", 540, 1240, 900, 70, 40, WHITE, BODY, { stroke: 8, tracking: 10, name: "Next tease" });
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
const HL = /^(pex|slab|manifold|boiler|valves|radiator|radiators|concrete|insulation|smoke|stone|floor|loops|degrees|hours)$/i;
const SYN = { loops: "loop", radiators: "radiator", radiates: "radiate", floors: "floor", heats: "heat", heated: "heat", warms: "warm", warming: "warm", degrees: "degree", feet: "feet", soaks: "soak", holds: "hold", hours: "hour", stays: "stay", stops: "stop", sinking: "sink", vents: "vent", races: "race" };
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
const video = { type: "Video", id: 1, name: "Blender render - living room slab section, PEX loops reveal, boiler + manifold, 3x slab heat section, radiator, two tall test rooms, stone-floor flues", blendMode: "normal", activeRange: R(0, DUR), sourceRange: R(0, Math.min(DUR, RENDER_MS)),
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
