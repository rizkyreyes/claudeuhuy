// Why a pipe bursts where it is NOT frozen: Tesseract timeline: render + VO + captions + kinetic typography + labels tracked to the 3D parts + SFX.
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
  deny: { file: "deny-thud", ms: 600, vol: 0.32 }, room: { file: "room-tone", ms: 3000, vol: 0.25 }, wind: { file: "wind-outside", ms: 3000, vol: 0.2 },
  trickle: { file: "water-trickle", ms: 2000, vol: 0.35 }, splash: { file: "splash", ms: 2000, vol: 0.35 }, ice: { file: "ice-creak", ms: 1200, vol: 0.45 },
  groan: { file: "pipe-groan", ms: 1600, vol: 0.5 }, split: { file: "pipe-split", ms: 900, vol: 0.7 }, spray: { file: "spray-hiss", ms: 2000, vol: 0.4 },
  drip: { file: "drip-plink", ms: 500, vol: 0.3 }, door: { file: "cabinet-door", ms: 1000, vol: 0.5 }, flop: { file: "wet-flop", ms: 600, vol: 0.5 },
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
// ambience + mechanical events
bed("room", 0, TL.duration - 0.8, 0.2); bed("wind", 0, EV.snow[1], 0.13);
bed("spray", EV.hook_spray[0], EV.hook_spray[1], 0.35, 1.9);
for (const t of EV.drywall_in) sound("whoosh", t, 0.35);
sound("whoosh", C.air - 0.15, 0.3); bed("wind", C.cold2 - 0.3, C.ice2, 0.22);
sound("ice", EV.ice_grow[0], 0.45); sound("ice", EV.cork - 0.3, 0.55); sound("ice", EV.ice_more[0], 0.45); sound("ice", EV.ice_more[0] + 2.0, 0.45);
sound("groan", EV.pressure[0], 0.45); sound("groan", EV.pressure[0] + 1.7, 0.5); sound("groan", C.thousands, 0.6); sound("groan", C.weakest - 0.2, 0.55);
sound("split", EV.split, 0.7); sound("ice", EV.sliver, 0.35);
bed("trickle", EV.back_to_main[0], EV.back_to_main[1], 0.25, 1.9);
bed("trickle", EV.melt[0], EV.melt[1] + 0.6, 0.3, 1.9); bed("spray", EV.spray[0], EV.spray[1], 0.45, 1.9); sound("flop", EV.clumps + 0.45, 0.5);
sound("splash", EV.spray[0] + 0.4, 0.3);
for (let n = 0; n < 200; n++) for (let i = 0; i < 3; i++) { const t = 1.1 * (n - i / 3); if (t > C.dripping && t < TL.duration - 0.5 && i === 0) sound("drip", t, 0.28); }
sound("door", EV.door[0], 0.5); sound("whoosh", EV.warm_air[0] + 0.2, 0.25);
// B1 hook: the claim on screen from frame 0
show(text("IT BURSTS WHERE\nTHERE'S NO ICE", 540, H, 980, 300, 100, WHITE), 0.0, C.and - 0.1, "slam", "impact");
tracked("ICE", "ice", 0.4, C.and - 0.1, -110, 160, CYAN, null);
tracked("BURST", "weak", 0.6, C.and - 0.1, 110, -160, RED, null);
// B2 hidden until it thaws
show(text("HIDDEN IN YOUR WALL\nUNTIL IT THAWS", 540, H, 980, 300, 86, GOLD), C.and - 0.05, C.heres - 0.1, "pop", "deny");
// B3 the pipe, cold outside wall, closed faucet
show(text("COLD OUTSIDE WALL", 540, TOP_Y, 980, 200, 92, CYAN), C.cold - 0.05, C.closed - 0.1, "pop", "pop");
tracked("WATER PIPE", "pipe", C.pipe2, C.closed - 0.1, 110, 170, GOLD, "pop");
show(text("CLOSED FAUCET", 540, TOP_Y, 980, 200, 104, GOLD), C.closed - 0.05, C.on - 0.1, "slam", "tick");
// B4 night ~20 F, cold air leak, freezes first
show(text("AROUND 20°F", 540, TOP_Y, 980, 200, 120, CYAN), C.twenty - 0.05, C.spot - 0.1, "slam", "impact");
show(text("COLD AIR LEAKS IN", 540, TOP_Y, 980, 200, 92, CYAN), C.cold2 - 0.05, C.freezes2 - 0.1, "pop", "pop");
tracked("AIR LEAK", "leak", C.air, C.ice2 - 0.1, -110, -160, CYAN, null);
show(text("FREEZES FIRST", 540, TOP_Y, 980, 200, 108, WHITE), C.freezes2 - 0.05, C.ice2 - 0.1, "slam", "impact");
// B5 ice grows in -> cork
show(text("ICE GROWS IN", 540, TOP_Y, 980, 200, 112, CYAN), C.ice2 - 0.05, C.seals - 0.1, "pop", "pop");
show(text("SEALED SHUT\nLIKE A CORK", 540, H, 980, 300, 104, WHITE), C.seals - 0.05, C.now - 0.1, "slam", "impact");
tracked("ICE PLUG", "plug", C.cork, C.now - 0.1, 110, 170, CYAN, null);
// B6 trapped
show(text("WATER TRAPPED", 540, TOP_Y, 980, 200, 104, GOLD), C.water - 0.05, C.as - 0.1, "slam", "deny");
tracked("TRAPPED", "trapped", C.trapped, C.as - 0.1, 110, -170, GOLD, null);
// B7 more ice, +9 %, nowhere to go
show(text("MORE ICE", 540, TOP_Y, 980, 200, 120, CYAN), C.as - 0.05, C.nine - 0.1, "pop", "pop");
counter(0, 9, C.nine, C.left - 0.1, n => `+${n}%`, 540, TOP_Y, 980, 200, 132, CYAN, 2, 1);
show(text("MORE ROOM", 540, TOP_Y + 150, 980, 120, 72, WHITE), C.room - 0.05, C.left - 0.1, "rise", null);
show(text("NOWHERE TO GO", 540, TOP_Y, 980, 200, 104, RED), C.left - 0.05, C.so - 0.1, "slam", "deny");
// B8 pressure climbs to thousands of psi
show(text("PRESSURE CLIMBS", 540, TOP_Y, 980, 200, 96, RED), C.pressure - 0.05, C.thousands - 0.1, "pop", "riser");
show(text("THOUSANDS\nOF PSI", 540, H, 980, 300, 120, RED), C.thousands - 0.05, C.the - 0.1, "slam", "impact");
// B9 not the ice
show(text("THE ICE ISN'T\nWHAT TEARS IT", 540, H, 980, 300, 100, WHITE), C.the - 0.05, C.trapped2 - 0.1, "pop", "deny");
// B10 weakest spot, feet away, split
show(text("THE WEAKEST SPOT", 540, TOP_Y, 980, 200, 92, RED), C.weakest - 0.05, C.feet - 0.1, "pop", "pop");
tracked("WEAK SPOT", "weak", C.weakest + 0.1, C.feet - 0.1, 110, -170, RED, null);
show(text("FEET AWAY\nFROM THE ICE", 540, H, 980, 300, 104, GOLD), C.feet - 0.05, C.splits - 0.1, "pop", "whoosh");
show(text("SPLIT OPEN", 540, TOP_Y, 980, 200, 124, RED), C.splits - 0.05, C.other - 0.1, "slam", null);
// B11 other side: back to the main, safe
show(text("PUSHES BACK\nTO THE MAIN", 540, H, 980, 300, 104, GREEN), C.pushes - 0.05, C.safe - 0.1, "pop", "pop");
tracked("TO THE MAIN", "main", C.back, C.nothing - 0.1, 110, 160, GREEN, null);
show(text("SAFE", 540, TOP_Y, 980, 200, 132, GREEN), C.safe - 0.05, C.nothing - 0.1, "slam", "ping");
// B12 no leak yet
show(text("NO LEAK YET", 540, TOP_Y, 980, 200, 112, WHITE), C.nothing - 0.05, C.sealed - 0.1, "pop", "pop");
show(text("SEALED WITH ICE", 540, TOP_Y, 980, 200, 96, CYAN), C.sealed - 0.05, C.then - 0.1, "pop", "pop");
// B13 thaw: melts, sprays, soaked
show(text("IT WARMS UP", 540, TOP_Y, 980, 200, 108, GOLD), C.then - 0.05, C.melts - 0.1, "pop", "whoosh");
show(text("THE PLUG MELTS", 540, TOP_Y, 980, 200, 100, CYAN), C.melts - 0.05, C.sprays - 0.1, "pop", null);
show(text("SPRAYS INTO\nTHE WALL", 540, H, 980, 300, 112, RED), C.sprays - 0.05, C.soaking - 0.1, "slam", "impact");
show(text("INSULATION\n+ DRYWALL SOAKED", 540, H, 980, 300, 88, CYAN), C.soaking - 0.05, C.thats - 0.1, "pop", "deny");
// B14 the drip
show(text("DRIP THE FAUCET", 540, TOP_Y, 980, 200, 100, GREEN), C.dripping - 0.05, C.even - 0.1, "slam", "ping");
show(text("A SLOW TRICKLE", 540, TOP_Y, 980, 200, 100, CYAN), C.trickle - 0.05, C.keeps - 0.1, "pop", "pop");
show(text("KEEPS IT OPEN", 540, TOP_Y, 980, 200, 104, GREEN), C.keeps - 0.05, C.way - 0.1, "pop", "pop");
show(text("PRESSURE HAS\nA WAY OUT", 540, H, 980, 300, 100, GREEN), C.way - 0.05, C.opening - 0.1, "slam", "ping");
// B15 open the cabinet
show(text("OPEN THE CABINET", 540, TOP_Y, 980, 200, 92, GOLD), C.opening - 0.05, C.warm - 0.1, "pop", "pop");
show(text("WARM AIR IN", 540, TOP_Y, 980, 200, 112, GOLD), C.warm - 0.05, C.do - 0.1, "pop", "whoosh");
// CTA: spoken question as the closing title, NEXT small over the last 2 s, fade out
show(text("DO YOU DRIP YOUR\nFAUCETS ON\nFREEZING NIGHTS?", 540, H + 40, 980, 380, 78, WHITE), C.do - 0.05, C.tell - 0.05, "pop", "impact");
show(text("TELL ME IN\nTHE COMMENTS", 540, H, 980, 300, 100, GOLD), C.tell - 0.05, TL.duration - 0.05, "pop", "ping");
{ const nx = text("NEXT: A HOLE THAT HEATS YOUR HOUSE", 540, 1240, 880, 70, 40, WHITE, BODY, { stroke: 8, tracking: 20, name: "Next tease" });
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
const HL = /^(pipe|pipes|ice|plug|trapped|pressure|faucet|faucets|dripping|drip|trickle|thaws|melts|crack|sealed|weakest|main|cork|freezes|cabinet)/i;
const SYN = { "nine": "+9%", "percent": "+9%", "twenty": "20", "degrees": "20" };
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
const video = { type: "Video", id: 1, name: "Blender render - frozen pipe wall section", blendMode: "normal", activeRange: R(0, DUR), sourceRange: R(0, Math.min(DUR, RENDER_MS)),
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
