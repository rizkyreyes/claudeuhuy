// How a fire sprinkler knows there's a fire (3d-103): Tesseract timeline: render + VO + captions + kinetic typography + labels tracked to the 3D parts + SFX.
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
  room: { file: "room-tone", ms: 4000, vol: 0.2 }, studio: { file: "studio-hum", ms: 4000, vol: 0.2 }, drip: { file: "water-drip", ms: 300, vol: 0.35 },
  creak: { file: "house-creak", ms: 1200, vol: 0.4 }, crackle: { file: "fire-crackle", ms: 3000, vol: 0.35 }, whoomp: { file: "fire-whoomp", ms: 1000, vol: 0.5 },
  smokeair: { file: "smoke-air", ms: 1600, vol: 0.35 }, groan: { file: "pipe-groan", ms: 1400, vol: 0.45 }, squeeze: { file: "bubble-squeeze", ms: 700, vol: 0.4 },
  whine: { file: "pressure-whine", ms: 1500, vol: 0.45 }, burst: { file: "glass-burst", ms: 900, vol: 0.7 }, tinkle: { file: "shard-tinkle", ms: 1000, vol: 0.4 },
  clank: { file: "plug-clank", ms: 600, vol: 0.5 }, jet: { file: "jet-blast", ms: 1400, vol: 0.6 }, spray: { file: "spray-hiss", ms: 4000, vol: 0.3 },
  douse: { file: "fire-douse", ms: 1800, vol: 0.45 }, swell: { file: "ghost-swell", ms: 1200, vol: 0.45 },
});
// ---- beds: room tone in the rooms, studio hum at the macro stations (H: the head at 10x, B: five bulbs) ----
const T_MAC = [[C.tiny - 0.15, C.and - 0.2], [C.only - 0.2, C.water - 0.2], [C.pushing - 0.2, C.when - 0.15], [C.the12 - 0.15, C.umbrella - 0.2]];
let tb = 0;
for (const [a, b] of T_MAC) { bed("room", tb, a, 0.17, 3.9); bed("studio", a, b, 0.17, 3.9); tb = b; }
bed("room", tb, TL.duration - 0.8, 0.17, 3.9);
bed("crackle", EV.fire_prev, C.behind - 0.2, 0.3, 2.9); bed("crackle", C.fire2, C.the12 - 0.2, 0.32, 2.9); bed("crackle", C.umbrella - 0.2, EV.fire_out + 1.0, 0.22, 2.9);
bed("spray", EV.spray_prev, C.behind - 0.2, 0.28, 3.9); bed("spray", EV.slam + 0.4, C.umbrella - 0.2, 0.24, 3.9); bed("spray", C.umbrella - 0.2, C.in3 - 0.2, 0.28, 3.9);
// ---- foley on the events ----
sound("smokeair", EV.smoke + 0.3, 0.35); sound("whoomp", EV.fire_prev, 0.35); sound("jet", EV.spray_prev, 0.35); sound("douse", EV.spray_prev + 0.5, 0.3);
sound("whoosh", C.behind - 0.15, 0.3); sound("groan", C.pushing, 0.45); sound("groan", C.all - 0.2, 0.3);
sound("whoomp", EV.fire, 0.55); sound("smokeair", C.hot - 0.1, 0.35); sound("whoosh", C.spreads, 0.3);
EV.bubble.forEach((t, i) => sound("squeeze", t, 0.35 + 0.05 * i));
sound("whine", EV.shatter - 1.5, 0.45); sound("burst", EV.shatter, 0.7); sound("tinkle", EV.shatter + 0.18, 0.4);
sound("clank", EV.plug_drop + 0.25, 0.5); sound("jet", EV.jet, 0.6); sound("impact", EV.slam, 0.5); sound("douse", EV.fire_out, 0.45);
sound("drip", C.umbrella + 0.8, 0.25); sound("drip", C.but + 0.5, 0.25);
sound("swell", EV.ghost[0] - 1.0, 0.45); sound("deny", C.wrong, 0.32);
// B1 hook (claim on frame 0)
show(text("HELD SHUT BY\nA GLASS BULB", 540, H, 980, 300, 108, WHITE), 0.0, C.and - 0.1, "slam", "impact");
tracked("GLASS BULB", "h_bulb", C.tiny, C.and - 0.15, 110, 150, GOLD, "tick");
show(text("SMOKE WON'T\nSET IT OFF", 540, H, 980, 300, 116, RED), C.smoke - 0.05, C.only - 0.1, "pop", "deny");
tracked("SPRINKLER", "r_h1", C.and + 0.2, C.only - 0.15, 110, 150, WHITE, null);
show(text("ONLY HEAT", 540, TOP_Y, 980, 220, 144, GOLD), C.only - 0.05, C.and2 - 0.1, "slam", "impact");
show(text("WATER RIGHT OVER\nTHE FLAMES", 540, H, 980, 300, 104, CYAN), C.then - 0.05, C.behind - 0.1, "pop", null);
// B2 the pipe, the plug, the bulb
show(text("BEHIND THE\nCEILING", 540, H, 980, 300, 124, WHITE), C.behind - 0.05, C.full - 0.1, "pop", null);
tracked("WATER PIPE", "r_pipe", C.pipe, C.pushing - 0.15, 110, 150, CYAN, "tick");
show(text("FULL OF\nWATER", 540, H, 980, 300, 136, CYAN), C.full - 0.05, C.pushing - 0.1, "slam", "ping");
show(text("PUSHING\nALL DAY", 540, H, 980, 300, 128, CYAN), C.pushing - 0.05, C.the5 - 0.1, "pop", null);
tracked("WATER", "h_water", C.pushing + 0.2, C.the5 - 0.1, 110, -140, CYAN, null);
show(text("ONE SMALL\nPLUG", 540, H, 980, 300, 132, GOLD), C.the5 - 0.05, C.and3 - 0.1, "pop", "whoosh");
tracked("PLUG", "h_plug", C.plug - 0.1, C.inside - 0.15, 110, 140, GOLD, "tick");
show(text("HELD BY\nTHE BULB", 540, H, 980, 300, 132, GOLD), C.and3 - 0.05, C.inside - 0.1, "pop", null);
tracked("BULB", "h_bulb", C.bulb2, C.inside - 0.15, -110, 150, GOLD, "tick");
// B3 inside the glass
show(text("COLORED\nLIQUID", 540, H, 980, 300, 136, RED), C.inside - 0.05, C.with - 0.1, "pop", "whoosh");
show(text("+ A BUBBLE\nOF AIR", 540, H, 980, 300, 128, WHITE), C.with - 0.05, C.red - 0.1, "pop", null);
tracked("AIR BUBBLE", "h_bubble", C.bubble, C.red - 0.15, 110, -150, WHITE, "tick");
show(text("RED = MOST\nCOMMON", 540, H, 980, 300, 128, RED), C.red - 0.05, C.one - 0.1, "slam", "impact");
counter(0, 155, C.one, C.when - 0.1, n => `${n}°F`, 540, TOP_Y, 980, 220, 150, RED, 2, 5);
// B4 a fire starts, hot air spreads across the ceiling
show(text("A FIRE\nSTARTS", 540, H, 980, 300, 140, RED), C.when - 0.05, C.hot - 0.1, "slam", null);
tracked("FIRE", "r_fire", C.fire2, C.spreads - 0.1, 110, -150, RED, "tick");
show(text("HOT AIR\nRISES", 540, H, 980, 300, 136, RED), C.hot - 0.05, C.spreads - 0.1, "rise", null);
show(text("ACROSS THE\nCEILING", 540, H, 980, 300, 124, RED), C.spreads - 0.05, C.the12 - 0.1, "pop", null);
tracked("SPRINKLER", "r_h1", C.spreads + 0.2, C.the12 - 0.15, 110, 150, WHITE, null);
// B5 the liquid expands, the bubble shrinks
show(text("LIQUID\nEXPANDS", 540, H, 980, 300, 136, GOLD), C.the12 - 0.05, C.the13 - 0.1, "pop", "whoosh");
show(text("BUBBLE\nSHRINKS", 540, H, 980, 300, 136, CYAN), C.the13 - 0.05, C.until - 0.1, "pop", null);
show(text("UNTIL\nIT'S GONE", 540, H, 980, 300, 136, RED), C.until - 0.05, C.now - 0.1, "slam", "impact");
// B6 pressure, shatter
show(text("NOWHERE\nTO GO", 540, H, 980, 300, 136, RED), C.now - 0.05, C.the15 - 0.1, "pop", null);
show(text("PRESSURE\nSPIKES", 540, H, 980, 300, 136, RED), C.the15 - 0.05, C.and7 - 0.1, "slam", null);
show(text("SHATTERS", 540, TOP_Y, 980, 220, 150, WHITE), C.shatters - 0.05, C.the17 - 0.1, "slam", null);
// B7 plug out, water on the deflector, umbrella of spray
show(text("PLUG\nDROPS OUT", 540, H, 980, 300, 132, GOLD), C.the17 - 0.05, C.and8 - 0.1, "pop", null);
show(text("WATER\nSLAMS IN", 540, H, 980, 300, 136, CYAN), C.and8 - 0.05, C.toothed - 0.1, "slam", null);
show(text("A TOOTHED\nPLATE", 540, H, 980, 300, 132, GOLD), C.toothed - 0.05, C.deflector - 0.1, "pop", null);
show(text("DEFLECTOR", 540, TOP_Y, 980, 220, 140, GOLD), C.deflector - 0.05, C.it4 - 0.1, "slam", "ping");
tracked("DEFLECTOR", "h_deflector", C.toothed + 0.1, C.it4 - 0.15, 110, 150, GOLD, null);
show(text("UMBRELLA\nOF SPRAY", 540, H, 980, 300, 132, CYAN), C.umbrella - 0.05, C.but - 0.1, "pop", "whoosh");
// B8 the movie myth
show(text("MOVIES GET\nTHIS WRONG", 540, H, 980, 300, 124, RED), C.but - 0.05, C.the23 - 0.1, "slam", "impact");
show(text("THE OTHERS\nDON'T GO OFF", 540, H, 980, 300, 112, CYAN), C.the23 - 0.05, C.each - 0.1, "pop", null);
show(text("EACH HEAD,\nITS OWN BULB", 540, H, 980, 300, 112, GOLD), C.each - 0.05, C.and9 - 0.1, "pop", "whoosh");
show(text("ONLY HOT ONES\nBREAK", 540, H, 980, 300, 116, RED), C.and9 - 0.05, C.in2 - 0.1, "slam", null);
tracked("NEAR THE FIRE", "r_h1", C.each, C.in2 - 0.15, 110, 160, GOLD, "tick");
tracked("STAYS SHUT", "r_h2", C.dont, C.in2 - 0.15, 110, 160, CYAN, "tick");
// B9 one head does the job, one room away stays cold
show(text("IN MOST FIRES", 540, TOP_Y, 980, 220, 120, WHITE), C.in2 - 0.05, C.just - 0.1, "pop", null);
show(text("JUST ONE\nHEAD", 540, H, 980, 300, 144, GOLD), C.just - 0.05, C.one3 - 0.1, "slam", "impact");
show(text("ONE ROOM\nAWAY", 540, H, 980, 300, 136, WHITE), C.one3 - 0.05, C.the26 - 0.1, "pop", "whoosh");
show(text("BULBS STAY\nCOLD", 540, H, 980, 300, 132, CYAN), C.the26 - 0.05, C.in3 - 0.1, "pop", "ping");
tracked("STILL SHUT", "r_h3", C.bulbs, C.in3 - 0.15, -110, 160, CYAN, null);
// B10 the payoff number
show(text("HOMES WITH\nSPRINKLERS", 540, H, 980, 300, 124, WHITE), C.in3 - 0.05, C.almost - 0.1, "pop", null);
counter(0, 90, C.ninety, C.is8 - 0.1, n => n === 90 ? "ALMOST 90%\nLOWER" : `${n}%`, 540, H, 980, 300, 130, GOLD, 2, 10);
small("FIRE DEATH RATE (NFPA)", C.death, C.is8 - 0.1, WHITE);
// CTA
show(text("A SPRINKLER\nABOVE YOU?", 540, H, 980, 300, 116, WHITE), C.is8 - 0.05, C.tell - 0.05, "pop", "impact");
show(text("TELL ME IN\nTHE COMMENTS", 540, H, 980, 300, 100, GOLD), C.tell - 0.05, TL.duration - 0.05, "pop", "ping");
{ const nx = text("NEXT: WHY HOT WATER TAKES SO LONG", 540, 1240, 900, 70, 40, WHITE, BODY, { stroke: 8, tracking: 10, name: "Next tease" });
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
const HL = /^(bulb|glass|heat|plug|liquid|bubble|pressure|shatters|deflector|spray|umbrella|smoke|fire|sprinkler|sprinklers|head)$/i;
const SYN = { sprinklers: "sprinkler", heads: "head", bulbs: "bulb", fires: "fire", flames: "flame", shrinks: "shrink", expands: "expand", spikes: "spike", shatters: "shatter", drops: "drop", slams: "slam", ones: "one", hundred: "155°f", fiftyfive: "155°f", "fifty-five": "155°f", degrees: "155°f", fahrenheit: "155°f", ninety: "90%", percent: "90%", rises: "rise", spreads: "spread", homes: "home" };
const STOP = ["about", "so", "it's", "isn't", "can", "can't", "that's", "the", "and", "you", "your", "its", "for", "are", "this", "they", "from", "with", "into", "that", "would", "did", "was", "there's", "it", "but", "how", "yours", "every", "a", "up", "has", "here's", "or", "on", "an", "of", "in", "gets", "too", "by", "then", "be"];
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
const video = { type: "Video", id: 1, name: "Blender render - fire sprinkler: living room ceiling with a pendent head, (H) the head at 10x cut in half: water-filled fitting pushing on the plug, glass bulb with red liquid + air bubble braced on the frame screw, smoke drifting past while nothing happens, ceiling x-ray to the water-filled CPVC line, (B) five bulb colours with red stepping forward, a wastebasket fire, hot air plume + hot layer spreading under the ceiling, bubble shrinking to nothing, pressure arrows, bulb shatters (rigid shards), plug drops, water jet slams the toothed deflector, umbrella of spray over the fire, ghost 'movie' sprays on every head, only H1 open, the next room's head stays cold, whole cutaway home, looking up at a head", blendMode: "normal", activeRange: R(0, DUR), sourceRange: R(0, Math.min(DUR, RENDER_MS)),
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
