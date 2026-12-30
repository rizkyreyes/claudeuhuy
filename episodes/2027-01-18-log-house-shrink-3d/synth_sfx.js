// Procedural foley for log-house-shrink-3d (48 kHz mono, deterministic). Run: node synth_sfx.js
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
// forest at dusk: soft wind and a few crickets (loop)
{ const a = len(8), n = noise(a.length, 1001); const lo = svf(n, t => 260 + 110 * Math.sin(t * 0.8) + 40 * Math.sin(t * 2.1), 0.5), hi = svf(n, t => 1500 + 500 * Math.sin(t * 0.6 + 1), 0.4); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = lo[i] * (0.7 + 0.3 * Math.sin(t * 1.1)) + 0.20 * hi[i] * (0.5 + 0.5 * Math.sin(t * 1.7 + 2)); const c = (t % 1.6); if (c < 0.42) a[i] += 0.05 * Math.sin(2 * Math.PI * 4300 * t) * Math.pow(Math.max(0, Math.sin(2 * Math.PI * 24 * c)), 2) * Math.sin(Math.PI * c / 0.42); } write("forest.wav", a, -12); }
// old timber under load: slow creak
{ const a = len(2.2), r = rng(1011); let t = 0.03; while (t < 2.0) { modal(a, t, 150 + 60 * Math.sin(t * 2.3) + 20 * r(), WOOD, 0.55 * Math.sin(Math.PI * t / 2.1), 60); t += 0.018 + 0.016 * Math.abs(r()) + 0.02 * Math.abs(Math.sin(t * 3)); } add(a, svf(noise(a.length, 1013), t => 420 + 160 * Math.sin(t * 5), 0.25), 0.18); write("creak.wav", fades(a, 60, 300), -6); }
// ten logs dropped on top of each other
{ const a = len(1.9); for (let k = 0; k < 10; k++) { const t = 0.04 + 0.135 * k; thump(a, t, 92 + 5 * k, 0.8, 18); modal(a, t, 205 + 14 * k, WOOD, 0.5, 26); } write("stack.wav", fades(a, 0, 200), -4); }
// water drops off the log
{ const a = len(2.0); blips(a, 26, 0.02, 1.8, 620, 1500, 0.5, 1021, 34); write("drops.wav", fades(a, 0, 200), -10); }
// glass cracks in two steps, small pieces fall
{ const a = len(1.6); for (const t of [0.02, 0.10, 0.16]) { modal(a, t, 2350 + 900 * t, [[1, 1, 1], [1.62, 0.7, 1.2], [2.41, 0.5, 1.5], [3.7, 0.3, 2]], 0.6, 22); grains(a, 30, t, t + 0.12, 5200, 0.8, 1031 + Math.round(t * 100), 0.006); } blips(a, 34, 0.25, 1.4, 2600, 5200, 0.16, 1037, 40); write("glass.wav", fades(a, 0, 250), -5); }
// stairs roll, pipe slides
{ const a = len(1.3), n = noise(a.length, 1041); const b = svf(n, t => 520 + 260 * t, 0.3); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = b[i] * Math.sin(Math.PI * Math.min(1, t / 1.25)) * (0.8 + 0.2 * Math.sin(t * 60)); } write("slide.wav", fades(a, 40, 200), -11); }
// board pulled off with two nails
{ const a = len(0.9); modal(a, 0.02, 320, WOOD, 0.6, 30); modal(a, 0.11, 270, WOOD, 0.7, 24); const r = rng(1051); for (let k = 0; k < 16; k++) modal(a, 0.02 + 0.012 * k, 900 + 40 * k, METAL, 0.10, 60); thump(a, 0.52, 95, 0.6, 16); write("pry.wav", fades(a, 0, 150), -6); }
// door rattles in a tight frame
{ const a = len(1.4); for (const t of [0.03, 0.42, 0.80]) { thump(a, t, 88, 0.9, 20); modal(a, t, 176, WOOD, 0.6, 24); modal(a, t + 0.03, 1250, METAL, 0.18, 40); } write("door.wav", fades(a, 0, 200), -5); }
{ const a = len(1.1); for (let k = 0; k < 13; k++) modal(a, 0.02 + 0.045 * k, 1500 + 60 * (k % 2), METAL, 0.3, 70); modal(a, 0.66, 420, METAL, 0.7, 14); thump(a, 0.66, 120, 0.6, 22); write("ratchet.wav", fades(a, 0, 200), -6); }
// heavy timber dropped into place
{ const a = len(1.1); thump(a, 0.02, 74, 1, 11); modal(a, 0.02, 190, WOOD, 0.7, 18); modal(a, 0.09, 236, WOOD, 0.25, 24); grains(a, 40, 0.02, 0.3, 1500, 0.3, 941, 0.010); write("timber.wav", fades(a, 0, 200), -4); }
