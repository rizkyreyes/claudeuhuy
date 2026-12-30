// Procedural foley for gas-nozzle-hole-3d (48 kHz mono, deterministic). Run: node synth_sfx.js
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
// fuel running through metal (loop)
{ const a = len(5), n = noise(a.length, 2001), lo = svf(n, t => 420 + 90 * Math.sin(t * 3.1), 0.5), hi = svf(n, t => 1900 + 500 * Math.sin(t * 5.3), 0.35); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.8 * lo[i] + 0.35 * hi[i] * (0.8 + 0.2 * Math.sin(t * 17)); } write("fuel.wav", fades(a, 60, 60), -13); }
// night at the station: far hum (loop)
{ const a = len(6), n = noise(a.length, 2011), lo = svf(n, 210, 0.5); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.7 * lo[i] + 0.05 * Math.sin(2 * Math.PI * 120 * t) + 0.02 * Math.sin(2 * Math.PI * 240 * t); } write("hum.wav", fades(a, 60, 60), -20); }
// nozzle shuts off: heavy metal clack
{ const a = len(0.8); thump(a, 0.0, 130, 1, 24); modal(a, 0.002, 690, METAL, 0.8, 34); modal(a, 0.03, 1240, METAL, 0.4, 46); modal(a, 0.055, 410, METAL, 0.5, 30); grains(a, 14, 0.0, 0.04, 3000, 0.6, 2021, 0.005); write("clack.wav", fades(a, 0, 150), -3); }
// air drawn through a small hole (loop)
{ const a = len(3), n = noise(a.length, 2031), b = svf(n, t => 2600 + 500 * Math.sin(t * 6.3), 0.15); for (let i = 0; i < a.length; i++) a[i] = b[i] * (0.75 + 0.25 * Math.sin(i / SR * 27)); write("air.wav", fades(a, 60, 60), -19); }
// suction rising until the disc snaps
{ const a = len(1.1), n = noise(a.length, 2041), b = svf(n, t => 700 + 2600 * t * t, 0.12); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = b[i] * Math.pow(Math.min(1, t / 0.9), 2) * (t > 0.92 ? Math.exp(-(t - 0.92) * 60) : 1); } thump(a, 0.92, 190, 0.5, 30); write("suck.wav", fades(a, 20, 60), -8); }
// splash and drops
{ const a = len(1.2), n = noise(a.length, 2051), b = svf(n, t => 1500 - 700 * t, 0.4); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = b[i] * Math.exp(-t * 9) * Math.min(1, t * 60); } blips(a, 16, 0.08, 0.9, 520, 1300, 0.35, 2052, 30); write("splash.wav", fades(a, 0, 200), -6); }
{ const a = len(0.4); blips(a, 1, 0.01, 0.01, 780, 780, 0.9, 2061, 24); write("drop.wav", fades(a, 0, 100), -10); }
// charcoal crackles
{ const a = len(1.6); grains(a, 90, 0.0, 1.4, 2200, 0.7, 2071, 0.007); for (let k = 0; k < 12; k++) modal(a, 0.1 * k + 0.02, 620 + 70 * (k % 4), STONE, 0.18, 70); write("coal.wav", fades(a, 20, 300), -11); }
// warning lamp: two soft beeps
{ const a = len(0.9); for (const t0 of [0.0, 0.36]) for (let i = Math.round(t0 * SR); i < Math.round((t0 + 0.2) * SR); i++) { const t = i / SR - t0; a[i] += (Math.sin(2 * Math.PI * 988 * t) + 0.3 * Math.sin(2 * Math.PI * 1976 * t)) * Math.sin(Math.PI * t / 0.2); } write("beep.wav", fades(a, 0, 100), -10); }
// nozzle hung on the hook
{ const a = len(0.9); thump(a, 0.01, 110, 1, 18); modal(a, 0.01, 520, METAL, 0.6, 22); modal(a, 0.12, 760, METAL, 0.3, 30); write("hang.wav", fades(a, 0, 200), -5); }
