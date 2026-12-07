// How ancient Rome got rid of its sewage (3d-119 roman-sewer-3d): Tesseract timeline: render + VO + captions + kinetic typography + labels tracked to the 3D parts + SFX.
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
  flow: { file: "drain-flow", ms: 4000, vol: 0.3 }, drip: { file: "drip", ms: 300, vol: 0.4 }, trickle: { file: "trickle", ms: 2500, vol: 0.32 },
  stonethud: { file: "stone-thud", ms: 500, vol: 0.45 }, clack: { file: "stone-clack", ms: 300, vol: 0.35 }, scrape: { file: "shovel-scrape", ms: 800, vol: 0.45 },
  dirt: { file: "dirt-thump", ms: 600, vol: 0.5 }, gush: { file: "gush", ms: 1400, vol: 0.5 }, splash: { file: "splash", ms: 700, vol: 0.45 },
  clink: { file: "ceramic-clink", ms: 400, vol: 0.45 }, splat: { file: "splat", ms: 500, vol: 0.5 }, rumble: { file: "flood-rumble", ms: 3000, vol: 0.5 },
  lap: { file: "water-lap", ms: 3000, vol: 0.35 }, creak: { file: "wood-creak", ms: 900, vol: 0.35 }, wagon: { file: "wagon-rumble", ms: 1200, vol: 0.4 },
  stick: { file: "seat-tick", ms: 150, vol: 0.4 },
});
// ambience: water running in the drain, under the seats and in the outlet; boat laps
bed("flow", 0, C.forum, 0.3, 3.9); bed("flow", C.at, C.then, 0.22, 3.9); bed("flow", C.under, C.but, 0.24, 3.9); bed("flow", C.andf, C.one, 0.22, 3.9);
bed("flow", C.one, C.would, 0.26, 3.9); bed("lap", C.one, C.would, 0.3, 2.9); bed("trickle", C.at2, C.but, 0.22, 2.4);
// mechanical events
EV.cuts.forEach(t => sound("whoosh", t - 0.12, 0.3));
sound("gush", EV.waste_join, 0.3);
sound("trickle", EV.streams[0] + 0.2, 0.32); sound("trickle", EV.streams[0] + 2.4, 0.28); [0.9, 1.7, 2.6].forEach(d => sound("drip", EV.streams[0] + d, 0.25));
[0, 0.8, 1.6].forEach(d => sound("scrape", EV.dig[0] + d, 0.42)); sound("gush", EV.drain_to_river[0] + 0.1, 0.45);
EV.bridges.forEach(t => sound("clack", t + 0.05, 0.4)); sound("dirt", EV.bridges_out, 0.25);
EV.voussoirs.forEach((t, k) => sound(k % 2 ? "clack" : "stonethud", t, k % 2 ? 0.28 : 0.34)); sound("impact", EV.keystone, 0.55);
sound("dirt", EV.fill_drop, 0.5); sound("stonethud", EV.street_drop, 0.45); EV.houses.forEach(t => sound("stonethud", t, 0.4));
sound("wagon", EV.wagon_in[0] + 0.1, 0.4);
sound("trickle", EV.aqueduct_flow + 0.2, 0.32); sound("splash", EV.basin_overflow, 0.4);
EV.seats.forEach(t => sound("stick", t, 0.35));
sound("deny", EV.dividers_fall, 0.32); [0.35, 0.6, 0.85].forEach(d => sound("clack", EV.dividers_fall + d, 0.3));
sound("gush", EV.flush[0] + 0.1, 0.42); sound("splash", EV.drop_shaft + 0.2, 0.4);
[0, 0.35, 0.7].forEach(d => sound("drip", EV.sponge_rinse + d, 0.35));
sound("deny", EV.not_connected, 0.3); sound("clink", EV.pot_tip + 0.1, 0.45); sound("splat", EV.splat, 0.5);
sound("rumble", EV.river_rise[0], 0.5); sound("gush", EV.backflow, 0.5); sound("splash", EV.street_flood, 0.45); sound("deny", EV.backflow + 0.1, 0.3);
sound("creak", EV.boat[0] + 0.6, 0.35); sound("creak", EV.boat[0] + 2.6, 0.3);
// B1 hook (claim, frame 0): inside the drain, camera already dollying back
counter(0, 2500, C.half - 0.25, C.still - 0.1, n => `${n.toLocaleString("en-US")} YEARS\nOLD`, 540, H, 980, 300, 128, WHITE, 3, 250);
sound("impact", C.thousand + 0.2, 0.6);
show(text("STILL CARRIES\nWATER", 540, H, 980, 300, 108, CYAN), C.still - 0.05, C.its - 0.1, "pop", "pop");
// B2 name + stake
show(text("CLOACA\nMAXIMA", 540, H, 980, 300, 128, GOLD), C.cloaca - 0.05, C.greatest - 0.1, "slam", "impact");
show(text("THE GREATEST\nDRAIN", 540, H, 980, 300, 112, WHITE), C.greatest - 0.05, C.without - 0.1, "pop", "pop");
show(text("WATER\n+ WASTE", 540, H, 980, 300, 128, RED), C.waterw - 0.05, C.forum - 0.1, "slam", "deny");
// B3 valley
tracked("FORUM", "forum", C.forum + 0.1, C.so - 0.1, 110, -170, GOLD, "tick");
show(text("LOW\nVALLEY", 540, H, 980, 300, 128, WHITE), C.low - 0.05, C.streams - 0.1, "pop", "pop");
tracked("HILLS", "hillA", C.hills - 0.05, C.so - 0.1, 110, -170, WHITE, null);
show(text("STREAMS RAN\nTHROUGH", 540, H, 980, 300, 112, CYAN), C.streams - 0.05, C.so - 0.1, "pop", "ping");
// B4 the channel to the Tiber
show(text("6TH CENTURY\nBC", 540, H, 980, 300, 116, WHITE), C.sixth - 0.05, C.romans - 0.1, "slam", "impact");
show(text("DUG A\nCHANNEL", 540, H, 980, 300, 128, GOLD), C.dug - 0.05, C.river - 0.1, "pop", "pop");
tracked("TIBER", "tiber", C.river - 0.05, C.at - 0.1, -110, -170, CYAN, "tick");
// B5 open channel
show(text("OPEN\nCHANNEL", 540, H, 980, 300, 128, WHITE), C.open - 0.05, C.later - 0.1, "pop", "pop");
tracked("FOOTBRIDGE", "bridge", C.bridges - 0.05, C.later - 0.1, 110, -170, GOLD, null);
// B6 covered
show(text("STONE\nVAULT", 540, H, 980, 300, 128, GOLD), C.stone - 0.05, C.built - 0.1, "slam", null);
show(text("CITY ON\nTOP", 540, H, 980, 300, 128, WHITE), C.city - 0.05, C.ancient - 0.1, "pop", "pop");
tracked("THE DRAIN", "drain", C.top - 0.05, C.ancient - 0.1, 110, 170, CYAN, null);
// B7 size proof
show(text("BIG ENOUGH\nFOR A HAY\nWAGON", 540, H + 30, 980, 380, 100, GOLD), C.big - 0.05, C.then - 0.1, "pop", "ping");
// B8 aqueducts
show(text("AQUEDUCTS", 540, TOP_Y, 980, 220, 132, WHITE), C.aqueducts - 0.05, C.never - 0.1, "pop", "pop");
tracked("FOUNTAIN", "basin", C.fresh - 0.05, C.their2 - 0.1, 110, -170, CYAN, null);
show(text("NEVER STOPPED\nFLOWING", 540, H, 980, 300, 104, CYAN), C.never - 0.05, C.their2 - 0.1, "pop", "ping");
// B9 latrine
show(text("OVERFLOW", 540, TOP_Y, 980, 220, 140, CYAN), C.overflow - 0.05, C.public - 0.1, "pop", "whoosh");
show(text("PUBLIC\nTOILETS", 540, H, 980, 300, 132, GOLD), C.public - 0.05, C.people - 0.1, "slam", "impact");
tracked("STONE BENCH", "bench", C.benches - 0.05, C.people - 0.1, 110, 170, WHITE, null);
show(text("SIDE BY\nSIDE", 540, H, 980, 300, 128, WHITE), C.side - 0.05, C.no - 0.1, "pop", null);
show(text("NO WALLS", 540, TOP_Y, 980, 220, 150, RED), C.no - 0.05, C.under - 0.1, "slam", "deny");
// B10 flush
tracked("RUNNING WATER", "runwater", C.running - 0.05, C.down - 0.1, 110, -170, CYAN, "tick");
show(text("INTO THE\nSEWER", 540, H, 980, 300, 128, CYAN), C.down - 0.05, C.at2 - 0.1, "pop", "pop");
// B11 gutter + sponge
tracked("GUTTER", "gutter", C.gutter - 0.05, C.rinsing, 110, -170, CYAN, "tick");
tracked("SPONGE ON A STICK", "sponge", C.sponge - 0.1, C.but - 0.1, 110, -170, GOLD, "tick");
// B12 not connected + chamber pots
tracked("HOMES", "insula", C.homes - 0.05, C.upstairs - 0.1, 110, -170, WHITE, null);
show(text("NOT\nCONNECTED", 540, H, 980, 300, 124, RED), C.connected - 0.05, C.upstairs - 0.1, "slam", null);
show(text("CHAMBER\nPOTS", 540, H, 980, 300, 128, WHITE), C.chamber - 0.05, C.street - 0.1, "pop", "pop");
show(text("INTO THE\nSTREET", 540, H, 980, 300, 128, RED), C.street - 0.05, C.andf - 0.1, "slam", null);
// B13 flood
tracked("OUTLET", "outlet", C.andf + 0.1, C.pushed - 0.1, -110, -170, CYAN, "tick");
show(text("TIBER\nFLOODS", 540, H, 980, 300, 128, CYAN), C.tiber2 - 0.05, C.pushed - 0.1, "pop", "pop");
show(text("THE RIVER\nPUSHED BACK", 540, H, 980, 300, 112, RED), C.pushed - 0.05, C.one - 0.1, "slam", "impact");
tracked("STREET DRAIN", "grate", C.drains - 0.05, C.one - 0.1, 110, -170, RED, null);
// B14 Agrippa's boat (no person shown)
show(text("AGRIPPA", 540, TOP_Y, 980, 220, 140, GOLD), C.agrippa - 0.05, C.rode - 0.1, "pop", "pop");
show(text("BY BOAT", 540, TOP_Y, 980, 220, 150, WHITE), C.boat - 0.05, C.would - 0.1, "slam", "impact");
// CTA
show(text("TOILET WITH\nNO WALLS?", 540, H, 980, 300, 112, WHITE), C.would - 0.05, C.tell - 0.05, "pop", "impact");
show(text("TELL ME IN\nTHE COMMENTS", 540, H, 980, 300, 100, GOLD), C.tell - 0.05, TL.duration - 0.05, "pop", "ping");
{ const nx = text("NEXT: THE TANK ON YOUR HEATER", 540, 1240, 900, 70, 40, WHITE, BODY, { stroke: 8, tracking: 10, name: "Next tease" });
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
const HL = /^(sewer|cloaca|maxima|drain|forum|tiber|vault|aqueducts|toilets|walls|sponge|gutter|connected|flooded|agrippa|boat)$/i;
const SYN = { thousand: "num", two: "num", half: "num", sixth: "num", "6th": "num", years: "year", toilets: "toilet", toilet: "toilet", walls: "walls", wall: "walls",
  drains: "drain", sewers: "sewer", flooded: "floods", floods: "floods", flowing: "flowing", streams: "streams", pots: "pots", carry: "carries", carries: "carries" };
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
const video = { type: "Video", id: 1, name: "Blender render - Rome's great drain (vaulted tunnel, Forum valley + channel to the Tiber, open channel + footbridges, vault drop, hay-wagon ghost, aqueduct + fountain, public latrine + running water + sponge stick, insula not connected + chamber pot, outlet backflow, boat)", blendMode: "normal", activeRange: R(0, DUR), sourceRange: R(0, Math.min(DUR, RENDER_MS)),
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
