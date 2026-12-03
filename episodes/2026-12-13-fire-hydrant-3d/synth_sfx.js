// Procedural fire-hydrant foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, drip, water-rush. New: ice-crack, iron-clank, wrench-turn, valve-thunk, water-gush, gravel-trickle, car-crash, metal-snap, winter-wind.
// gas-hiss, crack-stinger, wood-creak, crumble, plastic-slide.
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
const noise = (n, s) => { const r = rng(s), a = new Float32Array(n); for (let i = 0; i < n; i++) a[i] = r(); return a; };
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
const METAL = [[1, 1, 1], [2.76, 0.5, 1.6], [5.4, 0.3, 2.4], [8.9, 0.15, 3.2]];
// gurgle-ish bubbles: n short rising blips scattered over dur
function blips(a, n, t0, t1, f0, f1, amp, seed, decay = 28) {
  const r = rng(seed);
  for (let k = 0; k < n; k++) { const ts = t0 + (t1 - t0) * Math.abs(r()), f = f0 + (f1 - f0) * Math.abs(r()), i0 = Math.round(ts * SR);
    for (let i = i0; i < a.length && i < i0 + SR * 0.12; i++) { const t = (i - i0) / SR; a[i] += amp * Math.sin(2 * Math.PI * f * (1 + 2.2 * t) * t) * Math.exp(-t * decay); } }
}
// water-rush: water running in a pipe (band noise + low body), 2.5 s (loops)
{ const a = len(2.5), n = svf(noise(a.length, 7111), 900, 0.6), lo = svf(noise(a.length, 7112), 240, 0.5, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (0.6 * n[i] + 0.7 * lo[i]) * (0.85 + 0.15 * Math.sin(2 * Math.PI * 4.3 * t)); }
  write("water-rush.wav", fades(a, 200, 200), -12); }
// ice-crack: water freezing + iron splitting (crackles then a sharp crack + low boom), 1.2 s
{ const a = len(1.2), r = rng(6101);
  for (let k = 0; k < 22; k++) add(a, svf(noise(SR * 0.004, 6102 + k), 2500 + 1500 * Math.abs(r()), 0.4), 0.25 * (k / 22), 0.6 * k / 22);
  add(a, svf(noise(SR * 0.015, 6130), 3200, 0.4), 1.0, 0.65); thump(a, 0.66, 50, 0.8, 7); modal(a, 0.66, 900, METAL, 0.3, 10);
  write("ice-crack.wav", fades(a, 0, 200), -3); }
// iron-clank: heavy cast-iron hit (cap off / valve seating), 0.7 s
{ const a = len(0.7); thump(a, 0, 95, 0.8, 14); modal(a, 0.002, 480, METAL, 0.45, 9); add(a, svf(noise(SR * 0.01, 6141), 1500, 0.5), 0.5);
  write("iron-clank.wav", fades(a, 0, 150), -5); }
// wrench-turn: hydrant wrench turning the nut (slow metallic grinding ticks), 1.4 s
{ const a = len(1.4), r = rng(6151);
  for (let k = 0; k < 16; k++) { const ts = 0.05 + 1.25 * k / 16; modal(a, ts, 1300 + 200 * r(), [[1, 1, 1], [2.6, 0.4, 1.6]], 0.14, 50); add(a, svf(noise(SR * 0.02, 6152 + k), 900, 0.5), 0.2, ts); }
  write("wrench-turn.wav", fades(a, 30, 150), -9); }
// valve-thunk: the main valve moving off / onto its seat underground (muffled low thunk), 0.6 s
{ const a = len(0.6); thump(a, 0, 60, 1, 12); add(a, svf(noise(SR * 0.03, 6161), 300, 0.5, "low"), 0.6); write("valve-thunk.wav", fades(a, 0, 120), -5); }
// water-gush: water surging up the barrel and out of the outlet (rising noise swell), 2.2 s
{ const a = len(2.2), n = svf(noise(a.length, 6171), t => 400 + 900 * Math.min(1, t / 0.6), 0.5), lo = svf(noise(a.length, 6172), 200, 0.5, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR, env = Math.min(1, t / 0.5) * (t > 1.6 ? Math.exp(-(t - 1.6) * 3) : 1); a[i] = env * (0.8 * n[i] + 0.5 * lo[i]); }
  write("water-gush.wav", fades(a, 20, 200), -5); }
// gravel-trickle: water draining into gravel (soft trickle + small blips), 2.0 s
{ const a = len(2.0), n = svf(noise(a.length, 6181), 1800, 0.7);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.4 * n[i] * Math.sin(Math.PI * t / 2.0); }
  blips(a, 18, 0.1, 1.8, 700, 1400, 0.25, 6182, 45); write("gravel-trickle.wav", fades(a, 50, 200), -11); }
// car-crash: bumper hitting the hydrant (body thud + metal crunch + debris), 1.4 s
{ const a = len(1.4), r = rng(6191); thump(a, 0, 55, 1, 6); add(a, svf(noise(SR * 0.25, 6192), 1200, 0.6), 0.8);
  for (let k = 0; k < 12; k++) modal(a, 0.05 + 0.9 * Math.abs(r()), 700 + 1800 * Math.abs(r()), METAL, 0.12, 14);
  write("car-crash.wav", fades(a, 0, 250), -2); }
// metal-snap: the breakaway flange / coupling snapping (sharp crack + ring), 0.6 s
{ const a = len(0.6); add(a, svf(noise(SR * 0.006, 6201), 4200, 0.4), 1.0); modal(a, 0.002, 1600, METAL, 0.45, 12); write("metal-snap.wav", fades(a, 0, 120), -4); }
// drip: one drop landing, 0.3 s
{ const a = len(0.3); blips(a, 1, 0.0, 0.001, 900, 900, 0.8, 8181, 40); add(a, svf(noise(SR * 0.002, 8182), 2500, 0.5), 0.3); write("drip.wav", fades(a, 0, 80), -10); }
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// winter-wind: cold street air (slow filtered wind), 3 s (loops)
{ const a = len(3), w = svf(noise(a.length, 6211), t => 500 + 250 * Math.sin(2 * Math.PI * t / 3), 0.8);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = w[i] * (0.7 + 0.3 * Math.sin(2 * Math.PI * t / 3)); }
  write("winter-wind.wav", fades(a, 300, 300), -20); }
