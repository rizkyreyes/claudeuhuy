// Procedural foley for parking-pawl-3d (48 kHz mono, deterministic). Run: node synth_sfx.js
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
// quiet street at night (loop)
{ const a = len(6), n = noise(a.length, 3001), lo = svf(n, 190, 0.5), hi = svf(n, t => 1500 + 200 * Math.sin(t), 0.3); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.7 * lo[i] + 0.06 * hi[i] * (0.6 + 0.4 * Math.sin(t * 0.8)); } write("street.wav", fades(a, 60, 60), -22); }
// tyre rolling slowly on grit (loop)
{ const a = len(3), n = noise(a.length, 3011), lo = svf(n, 340, 0.6); for (let i = 0; i < a.length; i++) a[i] = 0.5 * lo[i]; grains(a, 260, 0.0, 2.95, 1900, 0.5, 3012, 0.006); write("roll.wav", fades(a, 60, 60), -12); }
// the arm catches the gear: deep steel thud
{ const a = len(1.0); thump(a, 0.0, 74, 1, 13); thump(a, 0.004, 150, 0.6, 26); modal(a, 0.003, 430, METAL, 0.55, 26); modal(a, 0.02, 890, METAL, 0.25, 40); write("catch.wav", fades(a, 0, 200), -3); }
// arm drops into the notch: lighter clack
{ const a = len(0.7); thump(a, 0.0, 140, 0.8, 26); modal(a, 0.0, 720, METAL, 0.7, 34); modal(a, 0.045, 1080, METAL, 0.35, 46); write("drop.wav", fades(a, 0, 150), -4); }
// letting go under load: clunk with driveline ring
{ const a = len(1.4); thump(a, 0.0, 62, 1.1, 9); thump(a, 0.07, 88, 0.7, 14); modal(a, 0.0, 300, METAL, 0.7, 14); modal(a, 0.012, 640, METAL, 0.5, 22); modal(a, 0.09, 470, METAL, 0.35, 18); grains(a, 24, 0.0, 0.09, 2600, 0.6, 3021, 0.006); write("clunk.wav", fades(a, 0, 300), -2); }
// gears turning (loop)
{ const a = len(3), n = noise(a.length, 3031), b = svf(n, 900, 0.3); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.35 * b[i] * (0.6 + 0.4 * Math.sin(2 * Math.PI * 14 * t)) + 0.05 * Math.sin(2 * Math.PI * 220 * t + 0.6 * Math.sin(2 * Math.PI * 14 * t)); } for (let k = 0; k < 42; k++) modal(a, 0.07 * k, 1500 + 60 * (k % 3), METAL, 0.10, 90); write("gears.wav", fades(a, 40, 40), -17); }
// shift lever: two detents
{ const a = len(0.5); modal(a, 0.0, 980, WOOD, 0.4, 60); thump(a, 0.0, 210, 0.4, 40); modal(a, 0.16, 760, WOOD, 0.7, 46); thump(a, 0.16, 170, 0.8, 34); write("lever.wav", fades(a, 0, 100), -6); }
// pedal and pads
{ const a = len(0.6); thump(a, 0.05, 120, 0.9, 22); const n = noise(a.length, 3041), b = svf(n, 520, 0.4); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] += 0.5 * b[i] * Math.exp(-t * 11) * Math.min(1, t * 40); } write("pedal.wav", fades(a, 0, 120), -6); }
// steel under strain
{ const a = len(1.6); for (let i = 0; i < a.length; i++) { const t = i / SR, f = 92 + 16 * t + 3 * Math.sin(t * 39); a[i] = (Math.sin(2 * Math.PI * f * t) + 0.5 * Math.sin(2 * Math.PI * f * 2.7 * t) + 0.3 * Math.sin(2 * Math.PI * f * 5.1 * t)) * Math.pow(Math.min(1, t / 1.1), 1.5) * (0.7 + 0.3 * Math.sin(t * 57)); } write("strain.wav", fades(a, 60, 300), -9); }
