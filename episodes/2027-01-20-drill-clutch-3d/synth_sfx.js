// Procedural foley for drill-clutch-3d (48 kHz mono, deterministic). Run: node synth_sfx.js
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
// workshop room (loop)
{ const a = len(6), n = noise(a.length, 5001), lo = svf(n, 180, 0.5); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.6 * lo[i] + 0.04 * Math.sin(2 * Math.PI * 100 * t); } write("room.wav", fades(a, 60, 60), -23); }
// motor (loop)
const motor = (f0, sec, seed) => { const a = len(sec), n = noise(a.length, seed), b = svf(n, f0 * 9, 0.3); for (let i = 0; i < a.length; i++) { const t = i / SR, p = 2 * Math.PI * f0 * t; a[i] = 0.30 * Math.sin(p) + 0.22 * Math.sin(2 * p + 0.4) + 0.16 * Math.sin(5 * p + 0.7 * Math.sin(p * 0.25)) + 0.10 * Math.sin(12 * p) + 0.30 * b[i] * (0.7 + 0.3 * Math.sin(p)); } return a; };
write("motor.wav", fades(motor(150, 4, 5011), 30, 30), -14); write("motorslow.wav", fades(motor(70, 4, 5012), 40, 40), -18);
// one clutch click
{ const a = len(0.22); thump(a, 0.0, 180, 0.7, 60); modal(a, 0.0, 1350, METAL, 0.8, 90); modal(a, 0.007, 2300, METAL, 0.35, 120); write("click.wav", fades(a, 0, 40), -3); }
// fast clicking (loop, nine per second)
{ const a = len(1.0); for (let k = 0; k < 9; k++) { const t0 = k / 9; thump(a, t0, 170, 0.6, 60); modal(a, t0, 1300 + 40 * (k % 3), METAL, 0.8, 90); modal(a, t0 + 0.007, 2250, METAL, 0.3, 120); } write("rattle.wav", a, -6); }
// number ring detent
{ const a = len(0.16); thump(a, 0.0, 260, 0.5, 60); modal(a, 0.0, 1700, WOOD, 0.7, 80); write("tick.wav", fades(a, 0, 30), -6); }
// housing comes off
{ const a = len(0.9), n = noise(a.length, 5031), b = svf(n, t => 700 + 1800 * t, 0.35); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.5 * b[i] * Math.exp(-t * 5) * Math.min(1, t * 30); } modal(a, 0.0, 620, WOOD, 0.7, 40); thump(a, 0.0, 130, 0.7, 26); write("off.wav", fades(a, 0, 250), -5); }
// screw biting into wood (loop)
{ const a = len(2); grains(a, 300, 0.0, 1.95, 1300, 0.7, 5041, 0.008); const n = noise(a.length, 5042), b = svf(n, 700, 0.4); for (let i = 0; i < a.length; i++) a[i] += 0.25 * b[i] * (0.6 + 0.4 * Math.sin(i / SR * 2 * Math.PI * 7)); write("bite.wav", fades(a, 30, 30), -13); }
// spring under pressure
{ const a = len(1.0); for (let i = 0; i < a.length; i++) { const t = i / SR, f = 240 + 210 * t; a[i] = (Math.sin(2 * Math.PI * f * t) + 0.4 * Math.sin(2 * Math.PI * f * 2.4 * t)) * Math.sin(Math.PI * t) * (0.7 + 0.3 * Math.sin(t * 90)); } write("squeeze.wav", fades(a, 30, 200), -12); }
// bit tearing up the head
{ const a = len(1.0); grains(a, 200, 0.0, 0.85, 3400, 0.8, 5061, 0.006); for (let k = 0; k < 12; k++) modal(a, 0.07 * k, 1900 + 230 * ((k * 5) % 4), METAL, 0.3, 44); write("chew.wav", fades(a, 10, 200), -5); }
