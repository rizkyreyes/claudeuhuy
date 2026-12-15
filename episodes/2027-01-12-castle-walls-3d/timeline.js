// Castle walls (3d-127): Tesseract timeline: render + VO + captions + kinetic typography + labels tracked to the 3D parts + SFX.
// Adapted from sink-overflow-3d/timeline.js. Run from the episode folder after build_scene.py (it writes timeline.json). Writes editable.json + edits.json + sfx-used.json.
// Env: RENDER_ID (video asset), RENDER_MS (its duration), NEXT_TEXT (end tease). editable.json = the laptop's Tesseract project template (skeleton made if missing).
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
const FIRE_ = [1, 0.55, 0.2, 1];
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
  if (!layer.sourceText.applyStroke) Object.assign(layer.sourceText, { applyStroke: true, strokeWidth: layer.sourceText.fontSize < 80 ? 8 : 6 });   // legible over sky and pale stone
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
  const f = SFXF[name]; if (!f) throw new Error("no sfx " + name); audio.push({ name, start: Math.max(0, t - peak), vol: vol ?? f.vol, ms: f.ms });
}
const SFXF = {
  pop: { file: "ui-soft-pop", ms: 180, vol: 0.55 }, tick: { file: "ui-dry-click", ms: 65, vol: 0.5 }, ping: { file: "ui-clear-ping", ms: 480, vol: 0.45 },
  whoosh: { file: "ui-air-whoosh", ms: 500, vol: 0.5 }, impact: { file: "ui-soft-impact", ms: 450, vol: 0.75 }, riser: { file: "ui-short-riser", ms: 1100, vol: 0.4 },
  deny: { file: "deny-thud", ms: 600, vol: 0.32 },
};
// ================= TYPOGRAPHY =================
const SAFE = { top: 200, bottom: 1500, right: 950, left: 60 };
const TOP_Y = 352;            // type band centre (y 202-502 for two-line titles)
const LABELS = [];
let labelsSkipped = 0;
function tracked(label, anchorName, t0, t1, dx, dy, color = GOLD, sfx = "pop", size = 40) {
  // end the label when its 3D anchor leaves the frame (camera moves / cuts); skip it if that leaves too little time
  for (let t = t0; t < t1; t += 1 / FPS) { const p = A(anchorName, t); if (p[0] < 40 || p[0] > 1040 || p[1] < 300 || p[1] > 1400) { t1 = t; break; } }
  if (t1 - t0 < 0.6) { console.log("label skipped (anchor off screen):", label); labelsSkipped++; return null; }
  const g = { type: "Group", id: id(), name: `Label - ${label}`, blendMode: "normal", activeRange: R(ms(t0), ms(t1 - t0)), transform: T([0, 0]), layers: [] };
  const tw = Math.max(200, label.length * size * 0.82 + 70), th = Math.round(size * 1.6);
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
  const txt = text(label, o + tw / 2, dy, tw, th, size, color, BODY, { tracking: 60, name: `${label} text`, local: true });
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
  LABELS.push({ label, anchorName, t0, t1, o, dy, tw, th });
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
const bed = (name, a, b, vol, step = 2.9) => { for (let t = a; t < b - 0.4; t += step) sound(name, t, vol); };
const H = TOP_Y + 20;
// SFX for this episode (synth_sfx.js in this folder)
Object.assign(SFXF, {
  wind: { file: "wind-bed", ms: 4000, vol: 0.16 }, studio: { file: "studio-hum", ms: 4000, vol: 0.15 }, rumble: { file: "ground-rumble", ms: 3000, vol: 0.4 },
  crack: { file: "stone-crack", ms: 600, vol: 0.55 }, collapse: { file: "stone-collapse", ms: 2600, vol: 0.62 }, chain: { file: "chain-rattle", ms: 1000, vol: 0.48 },
  slam: { file: "metal-slam", ms: 900, vol: 0.62 }, rock: { file: "rock-drop", ms: 500, vol: 0.5 }, splash: { file: "splash", ms: 700, vol: 0.45 },
  hiss: { file: "sand-hiss", ms: 1200, vol: 0.4 }, firewhoosh: { file: "fire-whoosh", ms: 1200, vol: 0.55 }, crackle: { file: "fire-crackle", ms: 4000, vol: 0.32 },
  dig: { file: "dig-clink", ms: 250, vol: 0.42 }, arrow: { file: "arrow-whoosh", ms: 600, vol: 0.45 }, creak: { file: "wood-creak", ms: 1200, vol: 0.4 },
  knock: { file: "wood-knock", ms: 250, vol: 0.45 }, squelch: { file: "fat-squelch", ms: 600, vol: 0.42 }, lap: { file: "water-lap", ms: 3000, vol: 0.28 },
  gravel: { file: "gravel-pour", ms: 1200, vol: 0.45 }, scrape: { file: "stone-scrape", ms: 1000, vol: 0.4 }, clack: { file: "stone-clack", ms: 200, vol: 0.45 },
});
const B = k => EV["b" + k];
// ---- ambience: wind outdoors (castle, great tower), studio hum on the compare set ----
bed("wind", 0, B(15), 0.16, 3.9); bed("studio", B(15), B(17), 0.15, 3.9); bed("wind", B(17), TL.duration - 0.8, 0.16, 3.9);
// ---- foley on the 3D events ----
// 1 hook: fire at the base, crack, slump
bed("crackle", 0, B(2) - 0.2, 0.22, 3.8); sound("rumble", 0.05, 0.3); sound("crack", EV.crack_h, 0.55); sound("collapse", EV.slump_h, 0.6); sound("rumble", EV.slump_h + 0.4, 0.4);
// 2 orbit + outline flashes, 3 open loop, 4 the wall
sound("whoosh", B(2), 0.4); EV.flash.forEach(t => sound("tick", t, 0.5));
sound("riser", EV.qmark - 0.6, 0.35); sound("scrape", B(4) + 0.1, 0.38);
// 5 the wall splits: crack, gravel pour, tick on the thickness arrow
sound("crack", EV.split, 0.5); sound("gravel", EV.split + 0.15, 0.45); sound("tick", EV.arrow_grow, 0.5);
// 6 arrows out through the crenels, 7 fire lines along the wall
EV.arrows.forEach(t => sound("arrow", t - 0.05, 0.45));
sound("arrow", EV.fire_lines, 0.5); sound("arrow", EV.fire_lines + 0.36, 0.4); sound("deny", EV.ladder_hit, 0.35);
// 8 portcullis: chain runs out, slam in the grooves
sound("chain", EV.portcullis_drop - 0.05, 0.5); sound("slam", EV.portcullis_slam, 0.62);
// 9 murder holes: rocks, scalding water, hot sand
[0.35, 0.5, 0.62, 0.8].forEach(d => sound("rock", EV.rocks + d, 0.42)); sound("splash", EV.water + 0.3, 0.45); sound("hiss", EV.water + 0.45, 0.3); sound("hiss", EV.sand + 0.25, 0.42);
// 10 moat: water lap, wooden creak while the engines roll, thud at the edge
bed("lap", B(10), B(11), 0.26, 2.8); sound("creak", EV.roll[0] + 0.2, 0.4); sound("creak", EV.roll[0] + 1.3, 0.32); sound("deny", EV.stop, 0.3); sound("knock", EV.stop + 0.05, 0.45);
// 11 the ground drops away
sound("gravel", EV.soil_drop, 0.5); sound("rumble", EV.soil_drop, 0.35);
// 12 digging clinks along the tunnel
for (let t = EV.dig[0] + 0.1, k = 0; t < EV.dig[1]; t += 0.42, k++) sound("dig", t, k % 2 ? 0.3 : 0.4);
// 13 props knock in, fat squelch, fire catches
EV.props.filter((t, i) => i % 2 === 0).forEach(t => sound("knock", t, 0.4));
[0, 0.45, 0.9].forEach(d => sound("squelch", EV.fat[0] + d, 0.38)); sound("firewhoosh", EV.fire - 0.1, 0.55); bed("crackle", EV.fire + 0.3, B(15), 0.3, 3.8);
// 14 props burn, tunnel caves in, the corner falls
sound("crack", EV.burn, 0.4); sound("crack", EV.cave - 0.05, 0.55); sound("rumble", EV.cave, 0.45); sound("collapse", EV.collapse, 0.65);
// 15-16 compare + top-down
sound("whoosh", B(16), 0.35);
// 17 rebuilt: course by course
for (let k = 0; k < 14; k += 2) sound("clack", EV.rebuilt[0] + 0.05 + (EV.rebuilt[1] - EV.rebuilt[0]) * k / 13, 0.4);
sound("riser", EV.rebuilt[0] - 0.4, 0.3);
// ---- titles (PLAN.md beats) ----
counter(1180, 1215, C["1215"] - 0.05, C.using - 0.1, n => `${n}`, 540, TOP_Y, 980, 220, 150, GOLD, 2, 5);
counter(0, 40, C.forty - 0.05, B(2) - 0.1, n => `${n} PIGS`, 540, TOP_Y, 980, 220, 126, WHITE, 2, 5);
show(text("BUILT TO\nSTOP ARMIES", 540, H, 980, 300, 112, WHITE), C.built - 0.05, B(3) - 0.1, "slam", "impact");
show(text("THE SHAPE THAT\nBEAT THE PIGS", 540, H, 980, 300, 92, GOLD), C.shape - 0.1, B(4) - 0.1, "slam", "impact");
show(text("SOLID STONE?", 540, TOP_Y, 980, 220, 112, WHITE), C.solid - 0.05, B(5) - 0.1, "pop", "pop");
tracked("RUBBLE CORE", "x_rubble", C.rubble - 0.05, B(6) - 0.15, 120, 60, GOLD, "pop");
tracked("LIME MORTAR", "x_mortar", C.lime - 0.05, B(6) - 0.15, 120, -150, WHITE, "tick");
tracked("STONE SKIN", "x_skin", C.skins - 0.1, B(6) - 0.15, -120, 140, CYAN, "pop");
counter(0, 10, C.ten - 0.05, B(6) - 0.1, n => n === 10 ? "10+ FT" : `${n} FT`, 540, TOP_Y, 980, 220, 130, GOLD, 2, 1);
tracked("WALL-WALK", "x_walk", C.top - 0.05, C.battlements - 0.1, 120, 160, GOLD, "pop");
show(text("BATTLEMENTS", 540, TOP_Y, 980, 220, 108, WHITE), C.battlements - 0.05, B(7) - 0.1, "pop", "pop");
show(text("SHOOT ALONG\nTHE WALL", 540, H, 980, 300, 108, CYAN), C.shoot2 - 0.05, C.nobody - 0.1, "pop", "whoosh");
show(text("NO PLACE\nTO HIDE", 540, H, 980, 300, 116, RED), C.nobody - 0.05, B(8) - 0.1, "slam", "deny");
show(text("PORTCULLIS", 540, TOP_Y, 980, 220, 112, GOLD), C.portcullis - 0.05, B(9) - 0.1, "slam", "impact");
tracked("GROOVE", "x_groove", C.grooves - 0.05, B(9) - 0.15, 120, 150, CYAN, "tick");
tracked("ROCKS", "x_rocks", C.rocks - 0.05, C.murder - 0.1, 110, 80, WHITE, "tick", 34);
tracked("WATER", "x_water", C.water - 0.05, C.murder - 0.1, 110, -40, CYAN, "tick", 34);
tracked("SAND", "x_sand", C.sand - 0.05, C.murder - 0.1, 110, -150, GOLD, "tick", 34);
show(text("MURDER\nHOLES", 540, H, 980, 300, 128, RED), C.murder - 0.05, B(10) - 0.1, "slam", "deny");
show(text("THE MOAT", 540, TOP_Y, 980, 220, 124, CYAN), C.ditch - 0.05, C.keeps - 0.1, "pop", "whoosh");
show(text("KEEPS RAMS\nAWAY", 540, H, 980, 300, 112, WHITE), C.keeps - 0.05, B(11) - 0.1, "slam", "impact");
show(text("BUT THEY\nCOULD DIG", 540, H, 980, 300, 116, RED), C.but2 - 0.05, B(12) - 0.05, "slam", "riser");
show(text("ROCHESTER, 1215", 540, TOP_Y, 980, 220, 92, GOLD), C.rochester - 0.05, B(13) - 0.1, "pop", "impact");
tracked("MINE TUNNEL", "x_tunnel", C.tunneled - 0.05, B(13) - 0.15, -120, 160, GOLD, "pop");
tracked("TIMBER PROPS", "x_props", C.timber - 0.05, B(14) - 0.15, 120, -170, GOLD, "pop");
tracked("PIG FAT", "x_fat", C.fat2 - 0.05, B(14) - 0.15, -120, 170, WHITE, "pop");
show(text("SET ON FIRE", 540, TOP_Y, 980, 220, 112, FIRE_), C.set - 0.05, B(14) - 0.1, "slam", "impact");
show(text("THE CORNER\nFELL", 540, H, 980, 300, 124, RED), C.corner3 - 0.05, B(15) - 0.1, "slam", "deny");
show(text("ROUND", 540, TOP_Y, 980, 220, 176, GOLD), C.round - 0.05, B(16) - 0.1, "slam", "impact");
show(text("NO CORNER\nTO DIG", 540, H, 980, 300, 116, WHITE), C.no - 0.05, C.no2 - 0.1, "pop", "tick");
show(text("NO BLIND\nSPOT", 540, H, 980, 300, 124, CYAN), C.no2 - 0.05, B(17) - 0.1, "slam", "ping");
show(text("REBUILT\nROUND", 540, H, 980, 300, 124, GOLD), C.rebuilt - 0.05, C.still2 - 0.1, "slam", "impact");
show(text("STILL\nSTANDING", 540, H, 980, 300, 124, WHITE), C.still2 - 0.05, B(18) - 0.1, "pop", "ping");
// CTA (open loop closed + spoken FOLLOW line)
show(text("FOLLOW", 540, H - 30, 980, 200, 176, WHITE), C.follow - 0.05, TL.duration - 0.05, "pop", "ping");
show(text("HOW THE OLD WORLD WAS BUILT", 540, H + 112, 880, 90, 44, GOLD), C.follow + 0.2, TL.duration - 0.05, "rise", null);
{ const nx = text(process.env.NEXT_TEXT || "NEXT: IS YOUR WATER PIPE LEAD?", 540, 1240, 880, 70, 38, WHITE, BODY, { stroke: 8, tracking: 10, name: "Next tease" });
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
const HL = /^(1215|forty|pigs|castles|armies|rubble|mortar|lime|skins|battlements|towers|portcullis|grooves|murder|ditch|moat|rams|dig|rochester|tunneled|timber|fat|fire|corner|round|rebuilt)$/i;
const SYN = { forty: "40", ten: "10", pigs: "pig", pig: "pig", walls: "wall", towers: "tower", holes: "hole", rams: "ram", props: "prop", skins: "skin", "1215,": "1215", standing: "stands", stands: "stands" };
const STOP = ["about", "so", "it's", "isn't", "can", "can't", "that's", "the", "and", "you", "your", "its", "for", "are", "this", "they", "from", "with", "into", "that", "would", "did", "was", "one", "there's", "it", "but", "how", "yours", "every", "a", "up", "has", "here's", "or", "on", "an", "of", "in", "gets", "too", "by", "then", "be", "at", "to", "over", "more"];
const toks = str => str.toLowerCase().replace(/,/g, "").split(/[^a-z0-9']+/).filter(w => w.length > 2 || /^\d+$/.test(w))
  .map(w => SYN[w] || w).filter(w => !STOP.includes(w));
// drop when most of the caption's words are already on screen in a title or label
const dupOfTitle = (str, s, e) => { const c = toks(str); if (!c.length) return false;
  return TITLES.some(T => T.t0 < e && T.t1 > s + 0.05 && c.filter(w => toks(T.text).includes(w)).length * 2 >= c.length + (c.length > 2 ? 1 : 0)); };
let dropped = 0; const droppedList = [];
groups.forEach((g, i) => {
  const s = g[0].s, next = groups[i + 1] ? groups[i + 1][0].s : C.end, e = Math.min(next, g.at(-1).e + 0.35);
  const str = g.map(x => x.t).join(" ");
  const hl = g.some(x => HL.test(x.t.replace(/[^a-z0-9]/gi, "")));
  if (dupOfTitle(str, s, e)) { dropped++; droppedList.push(str); if (process.env.SHOW_DROPPED) console.log("drop:", str); return; }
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
const PAD_MS = 76000;                                   // the pad asset is 76 s: loop it so the bed always covers the whole video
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
const video = { type: "Video", id: 1, name: "Blender render - stone castle on a mound (curtain wall split to show the ashlar skins and rubble/lime-mortar core, battlements, flanking towers, grooved portcullis, murder-hole section, moat with a ram and a siege tower, soil section); Rochester-type great tower with a mine tunnel, timber props, pig fat, fire and a rigid-body corner collapse; square vs round compare; the corner rebuilt round", blendMode: "normal", activeRange: R(0, DUR), sourceRange: R(0, Math.min(DUR, RENDER_MS)),
  sourceIntrinsicDuration: RENDER_MS, volume: 0, transform: T([540, 960], [540, 960]), source: { assetId: RENDER_ID, fit: "contain" } };
const docPath = path.join(D, "editable.json");
const doc = fs.existsSync(docPath) ? JSON.parse(fs.readFileSync(docPath, "utf8"))
  : { width: 1080, height: 1920, fps: FPS, duration: 0, composition: { id: "main", layers: [] } };   // skeleton: copy the laptop template over it
doc.duration = DUR / 1000;
doc.composition.layers = [...layers.slice().reverse(), video, ...audioLayers];
fs.writeFileSync(docPath, JSON.stringify(doc, null, 1));
fs.writeFileSync(path.join(D, "edits.json"), JSON.stringify(edits, null, 1));
fs.writeFileSync(path.join(D, "sfx-used.json"), JSON.stringify([...used].sort(), null, 1));
// safe-area report for every text layer (titles + captions) and every label (pill extents at every frame it shows)
const off = layers.filter(l => l.type === "Text").filter(l => { const [x, y] = l.transform.position, [w, h] = l.sourceText.boxSize; return x - w / 2 < 59 || x + w / 2 > 951 || y - h / 2 < 199 || y + h / 2 > 1501; });
const offLabels = [];
for (const L of LABELS) for (let t = L.t0; t <= L.t1; t += 1 / FPS) { const p = A(L.anchorName, t);
  const x0 = p[0] + Math.min(0, L.o), x1 = p[0] + Math.max(0, L.o + L.tw), y0 = p[1] + Math.min(0, L.dy - L.th / 2) - 9, y1 = p[1] + Math.max(0, L.dy + L.th / 2) + 9;
  if (x0 < 59 || x1 > 951 || y0 < 199 || y1 > 1501) { offLabels.push(`${L.label}@${t.toFixed(2)} [${x0.toFixed(0)},${x1.toFixed(0)},${y0.toFixed(0)},${y1.toFixed(0)}]`); break; } }
console.log("captions dropped as title duplicates", dropped, droppedList.length ? "(" + droppedList.join(" | ") + ")" : "");
console.log("text layers outside the safe box", off.map(l => l.name), "| labels outside the safe box", offLabels, "| labels skipped", labelsSkipped);
console.log("type/caption layers", layers.length, "labels", LABELS.length, "captions", groups.length - dropped, "audio layers", audioLayers.length, "edits", edits.length, "duration", DUR);
