// Procedural foley for truss-uplift-3d (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// adapted from lead-service-line-3d synth_sfx.js (helpers, deny-thud kept). New: winter-wind, snow-night bed, summer-birds bed, room-tone,
// wood-creak, truss-groan, truss-thunk, drywall-tear, paper-rip, caulk-squeeze, caulk-snap, screw-tick, screw-pop, clip-slide, clip-clink,
// insulation-fluff, warm-hum, drip-tick, crumble, low-rumble.
const fs = require("fs"), path = require("path");
const SR = 48000, OUT = path.join(__dirname, "sfx");
fs.mkdirSync(OUT, { recursive: true });
const rng = s => () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296) * 2 - 1;
const db = x => Math.pow(10, x / 20);
function write(name, a, peakDb) {
  let pk = 0; for (const v of a) pk = Math.max(pk, Math.abs(v));
  const g = pk ? db(peakDb) / pk : 1, b = Buffer.alloc(44 + a.length * 2);
  b.write("RIFF", 0); b.writeUInt32LE(36 + a.length * 2, 4); b.write("WAVEfmt ", 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20);
  b.writeUInt16LE(1, 22); b.writeUInt32LE(SR, 24); b.writeUInt32LE(SR * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34);
  b.write("data", 36); b.writeUInt32LE(a.length * 2, 40);
  a.forEach((v, i) => b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, v * g)) * 32767), 44 + i * 2));
  fs.writeFileSync(path.join(OUT, name), b); console.log(name, (a.length / SR).toFixed(2) + "s");
}
function svf(x, fc, q, mode = "band") {
  let lo = 0, bd = 0; const y = new Float32Array(x.length);
  for (let i = 0; i < x.length; i++) {
    const f = 2 * Math.sin(Math.PI * Math.min(typeof fc === "function" ? fc(i / SR) : fc, SR / 6) / SR);
    const hi = x[i] - lo - q * bd; bd += f * hi; lo += f * bd; y[i] = mode === "low" ? lo : mode === "high" ? hi : bd;
  }
  return y;
}
const noise = (n, s) => { const r = rng(s), a = new Float32Array(Math.round(n)); for (let i = 0; i < a.length; i++) a[i] = r(); return a; };
const len = s => new Float32Array(Math.round(SR * s));
const fades = (a, inMs, outMs) => { const ni = SR * inMs / 1000, no = SR * outMs / 1000;
  for (let i = 0; i < ni; i++) a[i] *= i / ni; for (let i = 0; i < no; i++) a[a.length - 1 - i] *= i / no; return a; };
function modal(a, t0, f0, partials, amp, decay) {
  const i0 = Math.round(t0 * SR);
  for (let i = i0; i < a.length; i++) {
    const t = (i - i0) / SR; let v = 0;
    for (const [ratio, g, d] of partials) v += g * Math.sin(2 * Math.PI * f0 * ratio * t) * Math.exp(-t * decay * d);
    a[i] += amp * v; if (t > 6 / decay) break;
  }
}
function thump(a, t0, f0, amp, decay) {          // pitched-down sine hit (body of a heavy impact)
  const i0 = Math.round(t0 * SR);
  for (let i = i0; i < a.length; i++) { const t = (i - i0) / SR; a[i] += amp * Math.sin(2 * Math.PI * f0 * (1 + 1.5 * Math.exp(-t * 30)) * t) * Math.exp(-t * decay); }
}
const add = (a, b, g = 1, off = 0) => { const o = Math.round(off * SR); for (let i = 0; i < b.length && i + o < a.length; i++) a[i + o] += g * b[i]; return a; };
const env = (a, fn) => { for (let i = 0; i < a.length; i++) a[i] *= fn(i / SR); return a; };
const METAL = [[1, 1, 1], [2.76, 0.5, 1.6], [5.4, 0.3, 2.4], [8.9, 0.15, 3.2]];
const WOOD = [[1, 1, 1], [2.3, 0.45, 1.8], [3.9, 0.25, 2.6], [6.1, 0.1, 3.5]];
const STONE = [[1, 1, 1], [1.9, 0.6, 1.5], [3.3, 0.35, 2.2], [5.2, 0.2, 3.0]];
function blips(a, n, t0, t1, f0, f1, amp, seed, decay = 28) {
  const r = rng(seed);
  for (let k = 0; k < n; k++) {
    const ts = t0 + (t1 - t0) * Math.abs(r()), f = f0 + (f1 - f0) * Math.abs(r()), i0 = Math.round(ts * SR);
    for (let i = i0; i < a.length && i < i0 + SR * 0.12; i++) { const t = (i - i0) / SR; a[i] += amp * Math.sin(2 * Math.PI * f * (1 + 2.2 * t) * t) * Math.exp(-t * decay); }
  }
}
// grains: n short filtered noise ticks (gravel, crackle, debris)
function grains(a, n, t0, t1, fc, amp, seed, dur = 0.012, shape = t => 1) {
  const r = rng(seed); const g = svf(noise(SR * dur, seed + 1), fc, 0.5);
  for (let k = 0; k < n; k++) { const ts = t0 + (t1 - t0) * Math.abs(r()); add(a, g, amp * (0.4 + 0.6 * Math.abs(r())) * shape(ts), ts); }
}
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// winter-wind: gusty cold wind (moving band noise + a low howl), 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 5101), t => 520 + 380 * Math.sin(2 * Math.PI * t / 4) ** 2, 0.25), lo = svf(noise(a.length, 5102), 140, 0.5, "low");
  let p = 0; for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (310 + 40 * Math.sin(2 * Math.PI * t / 4)) / SR;
    a[i] = (0.7 * n[i] + 0.5 * lo[i]) * (0.55 + 0.45 * Math.sin(Math.PI * t / 4) ** 2) + 0.015 * Math.sin(p) * Math.sin(Math.PI * t / 4); }
  write("winter-wind.wav", fades(a, 400, 400), -20); }
// snow-night: very quiet winter night air + faint soft snow hiss, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 5201), 5200, 0.6, "high"), lo = svf(noise(a.length, 5202), 260, 0.6, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.25 * n[i] + 0.6 * lo[i];
  write("snow-night.wav", fades(a, 400, 400), -27); }
// summer-birds: soft day air + a few chirps, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 5301), 600, 0.5); for (let i = 0; i < a.length; i++) a[i] = 0.5 * n[i];
  const r = rng(5302);
  for (let k = 0; k < 9; k++) { const t0 = 0.2 + 3.5 * Math.abs(r()), f0 = 2800 + 1800 * Math.abs(r()), d = 0.05 + 0.06 * Math.abs(r()), i0 = Math.round(t0 * SR);
    for (let i = i0; i < Math.min(a.length, i0 + SR * d); i++) { const t = (i - i0) / SR; a[i] += 0.09 * Math.sin(2 * Math.PI * f0 * (1 + 0.5 * Math.sin(Math.PI * t / d)) * t) * Math.sin(Math.PI * t / d); } }
  write("summer-birds.wav", fades(a, 400, 400), -22); }
// room-tone: warm room (low hush + faint furnace hum), 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 5401), 200, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 60 / SR; a[i] = 0.75 * n[i] + 0.04 * Math.sin(p) + 0.02 * Math.sin(3 * p); }
  write("room-tone.wav", fades(a, 400, 400), -27); }
// wood-creak: a dry timber creak (stick-slip pulses through a wooden resonance), 1.1 s
function creak(seed, dur, rate0, rate1, f0) {
  const a = len(dur), r = rng(seed); let t = 0.03;
  while (t < dur - 0.08) { const i0 = Math.round(t * SR), amp = 0.5 + 0.5 * Math.abs(r());
    for (let i = i0; i < Math.min(a.length, i0 + 300); i++) a[i] += amp * Math.exp(-(i - i0) / 40) * (r() * 0.3 + 1);
    const p = t / dur; t += 1 / (rate0 + (rate1 - rate0) * Math.sin(Math.PI * p)) * (0.8 + 0.4 * Math.abs(r())); }
  const b = svf(a, f0, 0.08), c = svf(a, f0 * 2.3, 0.12), o = len(dur);
  for (let i = 0; i < o.length; i++) o[i] = b[i] + 0.5 * c[i];
  return env(o, x => Math.sin(Math.PI * Math.min(1, x / dur)) ** 0.6);
}
write("wood-creak.wav", fades(creak(5501, 1.1, 30, 90, 420), 10, 150), -6);
// truss-groan: long low creak + rumble as the whole truss bends, 2.4 s
{ const a = creak(5601, 2.4, 14, 55, 190); add(a, svf(noise(a.length, 5602), 70, 0.4, "low"), 0.5); thump(a, 0.0, 45, 0.25, 2.5);
  write("truss-groan.wav", fades(a, 30, 400), -5); }
// truss-thunk: a 2x4 truss landing on a wall plate (wood knock + body), 0.6 s
{ const a = len(0.6); thump(a, 0, 85, 1, 14); modal(a, 0, 260, WOOD, 0.6, 22); add(a, svf(noise(SR * 0.02, 5701), 1500, 0.5), 0.4); write("truss-thunk.wav", fades(a, 0, 120), -4); }
// drywall-tear: paper tape tearing + gypsum crunch, 0.9 s
{ const a = len(0.9), n = svf(noise(a.length, 5801), t => 2600 - 1200 * t, 0.3);
  env(add(a, n, 0.7), t => Math.min(1, t / 0.02) * Math.exp(-t * 2.6) * (0.6 + 0.4 * Math.abs(Math.sin(2 * Math.PI * 23 * t))));
  grains(a, 90, 0.0, 0.5, 3200, 0.35, 5802, 0.004, t => Math.exp(-t * 5)); modal(a, 0, 900, STONE, 0.2, 40); write("drywall-tear.wav", fades(a, 0, 150), -4); }
// paper-rip: short sharp rip (caulk/tape giving way), 0.45 s
{ const a = len(0.45), n = svf(noise(a.length, 5901), 3400, 0.35); env(add(a, n, 1), t => Math.min(1, t / 0.01) * Math.exp(-t * 7) * (0.5 + 0.5 * Math.abs(Math.sin(2 * Math.PI * 31 * t))));
  write("paper-rip.wav", fades(a, 0, 80), -5); }
// caulk-squeeze: the gun trigger click + a wet squeeze of the bead, 1.0 s
{ const a = len(1.0); modal(a, 0.0, 1900, METAL, 0.35, 50); const n = svf(noise(a.length, 6001), t => 380 + 120 * Math.sin(2 * Math.PI * 3 * t), 0.2);
  env(n, t => Math.max(0, Math.min(1, (t - 0.05) / 0.08)) * Math.max(0, 1 - Math.max(0, t - 0.8) / 0.2)); add(a, n, 0.8);
  blips(a, 14, 0.1, 0.9, 200, 500, 0.12, 6002, 50); write("caulk-squeeze.wav", fades(a, 0, 120), -7); }
// caulk-snap: an elastic bead stretching then snapping (rising squeak + pop), 0.7 s
{ const a = len(0.7); let p = 0;
  for (let i = 0; i < SR * 0.5; i++) { const t = i / SR; p += 2 * Math.PI * (500 + 900 * t / 0.5) / SR; a[i] += 0.25 * Math.sin(p) * Math.sin(Math.PI * t / 0.5) ** 0.5; }
  add(a, svf(noise(SR * 0.03, 6101), 2200, 0.4), 0.9, 0.5); thump(a, 0.5, 140, 0.35, 30); write("caulk-snap.wav", fades(a, 5, 100), -6); }
// screw-tick: a tiny metallic tick (x-ray screws), 0.15 s
{ const a = len(0.15); modal(a, 0, 3300, METAL, 0.6, 70); write("screw-tick.wav", fades(a, 0, 30), -9); }
// screw-pop: a screw backing out (short whirr + pop + tiny ring), 0.4 s
{ const a = len(0.4), n = svf(noise(SR * 0.12, 6201), t => 1800 + 6000 * t, 0.3); add(a, env(n, t => Math.sin(Math.PI * t / 0.12)), 0.4);
  thump(a, 0.12, 220, 0.6, 45); modal(a, 0.12, 2600, METAL, 0.25, 40); write("screw-pop.wav", fades(a, 0, 60), -6); }
// clip-slide: steel nail sliding in a steel slot (scrape), 0.5 s
{ const a = len(0.5), n = svf(noise(a.length, 6301), t => 2200 + 1400 * t, 0.15); env(add(a, n, 1), t => Math.sin(Math.PI * Math.min(1, t / 0.5)));
  modal(a, 0.45, 2100, METAL, 0.15, 40); write("clip-slide.wav", fades(a, 5, 60), -9); }
// clip-clink: light sheet-metal clink, 0.35 s
{ const a = len(0.35); modal(a, 0, 1700, METAL, 0.6, 26); add(a, svf(noise(SR * 0.005, 6401), 4000, 0.5), 0.4); write("clip-clink.wav", fades(a, 0, 60), -6); }
// insulation-fluff: soft fibrous whoosh (insulation piling up), 1.4 s
{ const a = len(1.4), n = svf(noise(a.length, 6501), t => 900 + 700 * t, 0.6); env(add(a, n, 1), t => Math.sin(Math.PI * Math.min(1, t / 1.4)) ** 1.5);
  grains(a, 160, 0.1, 1.3, 1400, 0.06, 6502, 0.01); write("insulation-fluff.wav", fades(a, 60, 300), -14); }
// warm-hum: soft warm swell (heat rising), 2.5 s
{ const a = len(2.5); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * 110 / SR; a[i] = (0.5 * Math.sin(p) + 0.25 * Math.sin(2.01 * p) + 0.12 * Math.sin(3.02 * p)) * Math.sin(Math.PI * t / 2.5) ** 1.2; }
  add(a, svf(noise(a.length, 6601), 400, 0.5), 0.15); write("warm-hum.wav", fades(a, 100, 400), -14); }
// drip-tick: a single cold droplet tick, 0.25 s
{ const a = len(0.25); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (1400 + 1800 * Math.exp(-t * 40)) / SR; a[i] = 0.6 * Math.sin(p) * Math.exp(-t * 30); }
  write("drip-tick.wav", fades(a, 0, 40), -9); }
// crumble: drywall chips/dust falling, 1.2 s
{ const a = len(1.2); grains(a, 200, 0.02, 1.0, 2600, 0.3, 6701, 0.006, t => Math.exp(-t * 2.2)); write("crumble.wav", fades(a, 0, 250), -9); }
// low-rumble: soft low swell (the whole roof moves), 2.5 s
{ const a = len(2.5), n = svf(noise(a.length, 6801), 75, 0.4, "low");
  env(add(a, n, 1.0), t => Math.sin(Math.PI * Math.min(1, t / 2.5)) ** 0.7); thump(a, 0.05, 42, 0.3, 3); write("low-rumble.wav", fades(a, 60, 400), -8); }
