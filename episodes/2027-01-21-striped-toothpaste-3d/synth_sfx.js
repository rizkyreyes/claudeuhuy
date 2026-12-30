// Procedural foley for striped-toothpaste-3d (48 kHz mono, deterministic). Run: node synth_sfx.js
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
// bathroom air (loop)
{ const a = len(6), n = noise(a.length, 6001), lo = svf(n, 240, 0.5); for (let i = 0; i < a.length; i++) a[i] = 0.5 * lo[i] * (0.9 + 0.1 * Math.sin(i / SR * 2)); write("room.wav", fades(a, 60, 60), -25); }
// filling line (loop)
{ const a = len(4), n = noise(a.length, 6005), lo = svf(n, 420, 0.5); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.5 * lo[i] + 0.16 * Math.sin(2 * Math.PI * 95 * t) + 0.08 * Math.sin(2 * Math.PI * 285 * t); } for (let k = 0; k < 8; k++) { modal(a, 0.5 * k + 0.1, 900, METAL, 0.14, 60); thump(a, 0.5 * k, 110, 0.25, 40); } write("line.wav", fades(a, 40, 40), -20); }
// knife through a soft tube
{ const a = len(1.0), n = noise(a.length, 6011), b = svf(n, t => 1500 + 1300 * t, 0.35), lo = svf(noise(a.length, 6012), 380, 0.5); for (let i = 0; i < a.length; i++) { const t = i / SR, m = 0.6 + 0.4 * Math.sin(2 * Math.PI * 3 * t); a[i] = (0.35 * b[i] + 0.8 * lo[i]) * m * Math.min(1, t * 12); } modal(a, 0.0, 2900, METAL, 0.35, 14); write("slice.wav", fades(a, 5, 120), -6); }
// half of the tube falls away
{ const a = len(0.7); thump(a, 0.0, 120, 0.8, 24); modal(a, 0.02, 460, WOOD, 0.4, 40); grains(a, 40, 0.0, 0.25, 900, 0.5, 6021, 0.012); write("open.wav", fades(a, 0, 200), -5); }
// squish: soft wet pops
const squish = (sec, seed, f0) => { const a = len(sec), r = noise(400, seed), lo = svf(noise(a.length, seed + 1), 300, 0.4); for (let k = 0; k < 26; k++) { const t0 = sec * 0.85 * Math.abs(r[k]), f = f0 * (1 + 0.8 * Math.abs(r[k + 40])), i0 = Math.floor(t0 * SR); for (let i = 0; i < SR * 0.07 && i0 + i < a.length; i++) { const t = i / SR; a[i0 + i] += 0.4 * Math.sin(2 * Math.PI * (f + 2600 * t) * t) * Math.exp(-t * 55); } } for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] += 0.7 * lo[i] * Math.sin(Math.PI * Math.min(1, t / sec)); } return a; };
write("squish.wav", fades(squish(0.9, 6031, 260), 5, 150), -5); write("squish2.wav", fades(squish(0.6, 6035, 380), 5, 120), -6);
// paste coming out (loop)
write("ooze.wav", fades(squish(2.0, 6041, 200), 60, 60), -15);
// nozzle motor
{ const a = len(1.2); for (let i = 0; i < a.length; i++) { const t = i / SR, f = 210 + 160 * Math.sin(Math.PI * t / 1.2), p = 2 * Math.PI * f * t; a[i] = (0.5 * Math.sin(p) + 0.25 * Math.sin(3 * p) + 0.12 * Math.sin(7 * p)) * Math.min(1, t * 20) * Math.min(1, (1.2 - t) * 12); } write("servo.wav", fades(a, 10, 60), -15); }
// hot clamp: hit and hiss
{ const a = len(1.0), n = noise(a.length, 6051), hp = svf(n, 5200, 0.3); thump(a, 0.0, 95, 1.0, 22); modal(a, 0.0, 740, METAL, 0.5, 26); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] += 0.30 * hp[i] * Math.exp(-t * 4) * Math.min(1, t * 40); } write("clamp.wav", fades(a, 0, 250), -4); }
// pads stop on the tube
{ const a = len(0.4); thump(a, 0.0, 140, 0.8, 34); modal(a, 0.0, 520, WOOD, 0.4, 60); write("pad.wav", fades(a, 0, 120), -6); }
