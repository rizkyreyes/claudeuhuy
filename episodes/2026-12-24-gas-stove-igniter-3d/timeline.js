// Why your gas stove clicks (3d-110): Tesseract timeline: render + VO + captions + kinetic typography + labels tracked to the 3D parts + SFX.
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
// SFX for this episode (synth_sfx.js)
Object.assign(SFXF, {
  studio: { file: "studio-hum", ms: 4000, vol: 0.2 }, room: { file: "room-tone", ms: 4000, vol: 0.2 }, mains: { file: "mains-hum", ms: 3000, vol: 0.2 },
  snap: { file: "spark-snap", ms: 180, vol: 0.5 }, hiss: { file: "gas-hiss", ms: 1600, vol: 0.35 }, whump: { file: "flame-whump", ms: 800, vol: 0.55 },
  roar: { file: "burner-roar", ms: 2000, vol: 0.25 }, detent: { file: "knob-detent", ms: 300, vol: 0.5 }, contact: { file: "contact-tick", ms: 150, vol: 0.45 },
  clatter: { file: "grate-clatter", ms: 1000, vol: 0.55 }, lift: { file: "plate-lift", ms: 800, vol: 0.45 }, whine: { file: "charge-whine", ms: 320, vol: 0.2 },
  glowhum: { file: "glow-hum", ms: 4000, vol: 0.35 }, clunk: { file: "valve-clunk", ms: 500, vol: 0.55 }, drip: { file: "water-drip", ms: 300, vol: 0.4 },
});
const K = EV.cuts;     // 0 R oven | 1 R stake | 2 S switch | 3 R reveal | 4 S module | 5 M spark | 6 M wide | 7 R top | 8 M wet | 9 R oven | 10 O wide | 11 O bar | 12 O valve | 13 O wide | 14 O weak | 15 R CTA
const SETS = [["room", 0, K[2]], ["studio", K[2], K[3]], ["room", K[3], K[4]], ["studio", K[4], K[7]], ["room", K[7], K[8]], ["studio", K[8], K[9]], ["room", K[9], K[10]],
              ["studio", K[10], K[15]], ["room", K[15], TL.duration - 0.8]];
for (const [n, a, b] of SETS) bed(n, a, b, 0.17, 3.9);
bed("mains", K[4], K[5], 0.15, 2.9);
// foley on the simulation events
EV.sparks_hook.forEach(t => sound("snap", t, 0.5));
EV.sparks_m.forEach(t => sound("snap", t, 0.5));
EV.sparks_all.forEach(t => sound("snap", t, 0.65));
EV.sparks_wet.forEach(t => sound("snap", t, 0.45));
sound("detent", 0.05, 0.5); sound("detent", EV.knob_turn, 0.5); sound("contact", EV.switch_close, 0.5);
sound("hiss", 0.5, 0.25); sound("whump", EV.flame_hook, 0.55); bed("roar", EV.flame_hook + 0.3, K[0], 0.22, 1.9);
sound("glowhum", C.something - 0.1, 0.3); sound("whump", EV.oven_flame, 0.5);
bed("hiss", EV.ghost, C.turn - 0.2, 0.35, 1.5);
sound("lift", EV.plate_lift, 0.45); sound("clatter", EV.grates_fall + 0.15, 0.55); sound("clatter", EV.grates_fall + 0.4, 0.4);
EV.pulses.forEach(t => { sound("whine", t - 0.3, 0.18); sound("contact", t, 0.3); });
bed("hiss", C.gas4 - 0.1, EV.flame_m, 0.3, 1.5); sound("whump", EV.flame_m, 0.55); bed("roar", EV.flame_m + 0.3, K[7], 0.22, 1.9);
sound("hiss", C.gas5 - 0.1, 0.3); sound("whump", EV.flame_one, 0.5);
sound("drip", C.and5, 0.4); sound("drip", C.wet + 0.2, 0.35); sound("drip", C.cleaning + 0.4, 0.3);
sound("glowhum", EV.bar_heat, 0.35); sound("glowhum", EV.bar_heat + 3.9, 0.4);
sound("clunk", EV.valve_open - 0.05, 0.6); sound("hiss", EV.valve_open, 0.3); sound("whump", EV.tube_flames, 0.55);
sound("glowhum", EV.weak + 0.2, 0.2); sound("deny", EV.never, 0.32);
sound("detent", EV.cta - 0.1, 0.4); sound("whump", EV.cta + 0.05, 0.4); bed("roar", EV.cta + 0.3, TL.duration - 0.8, 0.18, 1.9);
// R1 hook + oven + stake
show(text("THOUSANDS\nOF VOLTS", 540, H, 980, 300, 124, WHITE), 0.0, C.and - 0.1, "slam", "impact");
show(text("NO GAS UNTIL\nIT GLOWS", 540, H, 980, 300, 112, GOLD), C.oven - 0.05, C.without - 0.1, "pop", "pop");
show(text("NOTHING TO\nLIGHT IT", 540, H, 980, 300, 120, RED), C.nothing - 0.05, C.turn - 0.1, "slam", "deny");
// S switch, R module, S module
tracked("IGNITION SWITCH", "s_switch", C.switch, C.that - 0.2, 110, -170, GOLD, "tick");
tracked("SPARK MODULE", "r_module", C.module, C.it4 - 0.2, 110, -170, GOLD, "tick");
tracked("CAPACITOR", "s_cap", C.charges, C.stepup - 0.1, -110, -170, GOLD, "tick");
tracked("TRANSFORMER", "s_xfmr", C.transformer - 0.1, C.each - 0.2, 110, -170, CYAN, "tick");
show(text("A FEW TIMES\nA SECOND", 540, H, 980, 300, 112, WHITE), C.few - 0.05, C.each - 0.1, "pop", "pop");
// M spark
tracked("ELECTRODE", "m_elec", C.electrode, C.click2 - 0.2, 110, 170, GOLD, "tick");
show(text("A FEW\nMILLIMETERS", 540, H, 980, 300, 116, CYAN), C.few2 - 0.05, C.click2 - 0.1, "pop", null);
show(text("CLICK.", 540, TOP_Y, 980, 220, 150, WHITE), C.click2 - 0.02, C.click3 - 0.05, "slam", null);
show(text("CLICK.", 540, TOP_Y, 980, 220, 150, WHITE), C.click3 - 0.02, C.click4 - 0.05, "slam", null);
show(text("CLICK.", 540, TOP_Y, 980, 220, 150, WHITE), C.click4 - 0.02, C.meanwhile - 0.1, "slam", null);
show(text("GAS + AIR", 540, TOP_Y, 980, 220, 128, CYAN), C.gas4 - 0.05, C.lights - 0.1, "pop", "pop");
tracked("BURNER PORTS", "m_ports", C.burner2, C.heres - 0.2, -110, -170, GOLD, "tick");
show(text("LIT", 540, TOP_Y, 980, 220, 150, GOLD), C.lights - 0.05, C.heres - 0.1, "slam", null);
// R weird part
show(text("ONE MODULE", 540, TOP_Y, 980, 220, 124, GOLD), C.one - 0.05, C.so - 0.1, "pop", "pop");
show(text("ALL FOUR\nSPARK", 540, H, 980, 300, 124, WHITE), C.all - 0.05, C.even - 0.1, "slam", "impact");
show(text("GAS TO\nONLY ONE", 540, H, 980, 300, 124, CYAN), C.only - 0.05, C.and5 - 0.1, "pop", "pop");
// M wet
show(text("KEEPS\nCLICKING", 540, H, 980, 300, 124, RED), C.clicking - 0.05, C.the6 - 0.1, "slam", "deny");
// R oven + O valve
show(text("NO SPARK", 540, TOP_Y, 980, 220, 128, WHITE), C.no - 0.05, C.it7 - 0.1, "slam", "impact");
tracked("GLOW BAR", "r_glowbar", C.glow, C.cold - 0.2, 110, -170, GOLD, "tick");
tracked("GAS VALVE", "r_valve", C.valve, C.cold - 0.2, -110, -170, GOLD, "tick");
show(text("COLD = LITTLE\nCURRENT", 540, H, 980, 300, 104, CYAN), C.cold - 0.05, C.as - 0.1, "pop", "pop");
show(text("CURRENT\nCLIMBS", 540, H, 980, 300, 124, GOLD), C.current2 - 0.05, C.and7 - 0.1, "rise", "whoosh");
tracked("METAL STRIP", "o_strip", C.metal2, C.only2 - 0.2, 110, -170, GOLD, "tick");
counter(0, 1800, C.eighteen - 0.05, C.does - 0.1, n => `${n.toLocaleString("en-US")}°F`, 540, TOP_Y, 980, 220, 140, GOLD, 2, 200);
show(text("VALVE\nOPENS", 540, H, 980, 300, 124, GOLD), C.bend - 0.05, C.thats - 0.1, "slam", "impact");
show(text("WEAK\nIGNITER", 540, H, 980, 300, 124, RED), C.weak - 0.05, C.never - 0.1, "pop", "pop");
show(text("NEVER\nLIGHTS", 540, H, 980, 300, 124, RED), C.never - 0.05, C.did - 0.1, "slam", null);
// CTA
show(text("DID YOURS\nCLICK TODAY?", 540, H, 980, 300, 108, WHITE), C.did - 0.05, C.tell - 0.05, "pop", "impact");
show(text("TELL ME IN\nTHE COMMENTS", 540, H, 980, 300, 100, GOLD), C.tell - 0.05, TL.duration - 0.05, "pop", "ping");
{ const nx = text("NEXT: THE NO-SCALD SHOWER", 540, 1240, 900, 70, 40, WHITE, BODY, { stroke: 8, tracking: 10, name: "Next tease" });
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
const HL = /^(spark|sparks|module|transformer|electrode|burner|burners|gas|valve|igniter|glow|bar|strip|current|switch|volts|oven)$/i;
const SYN = { eighteen: "num", "1,800°f": "num", sparks: "spark", burners: "burner", stoves: "stove", clicks: "click", clicking: "click", glowing: "glow", lights: "light", lit: "light" };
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
const video = { type: "Video", id: 1, name: "Blender render - gas range in a kitchen (cooktop lifts, grates fall, switches, one spark module, HV leads, electrodes, flames), switch + module macro, burner macro (spark, gas + air, flame, wet drops), oven glow bar + bimetal safety valve loop", blendMode: "normal", activeRange: R(0, DUR), sourceRange: R(0, Math.min(DUR, RENDER_MS)),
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
