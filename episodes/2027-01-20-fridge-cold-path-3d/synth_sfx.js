// Procedural foley for fridge-cold-path-3d (48 kHz mono, deterministic). Run: node synth_sfx.js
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
const GLASS = [[1, 1, 1], [2.32, 0.6, 1.2], [4.25, 0.35, 1.6], [6.63, 0.18, 2.1]];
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
// fridge hum (loop)
{ const a = len(6), n = noise(a.length, 4001), lo = svf(n, 160, 0.5); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.45 * lo[i] + 0.10 * Math.sin(2 * Math.PI * 100 * t) + 0.05 * Math.sin(2 * Math.PI * 200 * t) * (0.8 + 0.2 * Math.sin(t * 2.1)); } write("hum.wav", fades(a, 60, 60), -21); }
// cold air through the duct (loop)
{ const a = len(4), n = noise(a.length, 4011), b = svf(n, t => 700 + 160 * Math.sin(t * 1.57), 0.3), hi = svf(n, 2600, 0.2); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = b[i] * (0.8 + 0.2 * Math.sin(t * 4.71)) + 0.25 * hi[i]; } write("air.wav", fades(a, 60, 60), -17); }
// fan (loop)
{ const a = len(3), n = noise(a.length, 4021), b = svf(n, 1100, 0.35); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = b[i] * (0.55 + 0.45 * Math.pow(Math.sin(2 * Math.PI * 9 * t), 2)) + 0.06 * Math.sin(2 * Math.PI * 180 * t); } write("fan.wav", fades(a, 40, 40), -16); }
// door seal opens
{ const a = len(0.8), n = noise(a.length, 4031), b = svf(n, t => 420 + 1500 * Math.min(1, t * 5), 0.3); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = b[i] * Math.exp(-t * 7) * Math.min(1, t * 60); } thump(a, 0.01, 105, 0.7, 18); grains(a, 16, 0.02, 0.18, 900, 0.4, 4032, 0.01); write("open.wav", fades(a, 0, 200), -5); }
// door closes, bottles rattle
{ const a = len(1.0); thump(a, 0.02, 82, 1, 14); for (let k = 0; k < 7; k++) modal(a, 0.04 + 0.05 * k, 1900 + 170 * ((k * 3) % 5), GLASS, 0.16 * Math.exp(-k * 0.3), 34); write("close.wav", fades(a, 0, 250), -4); }
// flap turns
{ const a = len(0.5); modal(a, 0.0, 880, WOOD, 0.5, 50); thump(a, 0.0, 190, 0.5, 34); modal(a, 0.22, 640, WOOD, 0.6, 44); write("flap.wav", fades(a, 0, 100), -7); }
// jug slides and lands
{ const a = len(0.9), n = noise(a.length, 4041), b = svf(n, 640, 0.4); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.5 * b[i] * (t < 0.45 ? Math.sin(Math.PI * t / 0.45) : 0); } thump(a, 0.44, 96, 1, 16); thump(a, 0.52, 140, 0.3, 14); write("slide.wav", fades(a, 0, 200), -6); }
// ice growing
{ const a = len(2.4); for (let k = 0; k < 90; k++) { const t0 = 2.1 * Math.pow(k / 90, 0.8); modal(a, t0, 2300 + 190 * ((k * 7) % 11), GLASS, 0.16 + 0.10 * ((k * 5) % 3), 60); } grains(a, 120, 0.0, 2.2, 5200, 0.5, 4052, 0.004); write("ice.wav", fades(a, 30, 300), -9); }
// bottle and can set down
{ const a = len(0.5); thump(a, 0.0, 170, 0.8, 30); modal(a, 0.0, 940, GLASS, 0.3, 40); write("bottle.wav", fades(a, 0, 100), -6); }
{ const a = len(0.4); modal(a, 0.0, 1650, METAL, 0.5, 46); thump(a, 0.0, 240, 0.5, 40); write("can.wav", fades(a, 0, 80), -7); }
