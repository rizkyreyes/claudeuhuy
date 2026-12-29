// Procedural foley for wood-stove-secondary-burn-3d (48 kHz mono, deterministic). Run: node synth_sfx.js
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
// fire-bed: rumble + sparse crackle, 6 s loop
{ const a = len(6), lo = svf(noise(a.length, 11), t => 120 + 40 * Math.sin(2 * Math.PI * t / 3), 0.5, "low"), mid = svf(noise(a.length, 12), t => 520 + 160 * Math.sin(2 * Math.PI * t / 2), 0.4);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = lo[i] * (0.8 + 0.2 * Math.sin(2 * Math.PI * t * 1.5)) + 0.16 * mid[i]; }
  grains(a, 60, 0.1, 5.8, 2600, 0.5, 13, 0.006); grains(a, 14, 0.2, 5.7, 1100, 0.9, 14, 0.014); write("fire-bed.wav", fades(a, 250, 250), -10); }
// ignite: gas catching (soft fwoomp + roar tail)
{ const a = len(1.8), n = svf(noise(a.length, 21), t => 180 + 900 * Math.exp(-t * 3), 0.45); env(add(a, n, 1), t => Math.min(1, t / 0.07) * Math.exp(-t * 1.9)); thump(a, 0.03, 52, 0.9, 5); write("ignite.wav", fades(a, 8, 400), -4); }
// roar: secondary burn, 5 s loop
{ const a = len(5), n = svf(noise(a.length, 31), t => 330 + 110 * Math.sin(2 * Math.PI * t * 0.8), 0.5), h = svf(noise(a.length, 32), 1500, 0.5); for (let i = 0; i < a.length; i++) a[i] = n[i] * (0.85 + 0.15 * Math.sin(2 * Math.PI * i / SR * 2.4)) + 0.10 * h[i]; write("roar.wav", fades(a, 300, 300), -12); }
// gas-hiss: smoke leaving the wood
{ const a = len(2.2), n = svf(noise(a.length, 41), t => 2600 + 900 * Math.sin(t * 5), 0.5, "high"); env(add(a, n, 1), t => Math.sin(Math.PI * Math.min(1, t / 2.2)) ** 0.7); write("gas-hiss.wav", fades(a, 60, 500), -16); }
// up-draft: air rushing up the pipe
{ const a = len(2.6), n = svf(noise(a.length, 51), t => 240 + 480 * t / 2.6, 0.22); env(add(a, n, 1), t => Math.sin(Math.PI * Math.min(1, t / 2.6))); write("up-draft.wav", fades(a, 80, 400), -10); }
// plate-slide + clank: steel sliding home
{ const a = len(0.95), n = svf(noise(a.length, 61), t => 900 + 1300 * t, 0.18); env(add(a, n, 0.7), t => t < 0.5 ? Math.sin(Math.PI * t / 0.5) ** 0.8 : 0); thump(a, 0.5, 120, 0.8, 18); modal(a, 0.5, 410, METAL, 0.7, 9); write("plate-slide.wav", fades(a, 10, 200), -5); }
// tubes: four short rings
{ const a = len(1.1); [0, 0.09, 0.18, 0.27].forEach((t, i) => modal(a, 0.12 + t, 780 + 120 * i, METAL, 0.6, 9)); const n = svf(noise(a.length, 71), 2300, 0.25); env(add(a, n, 0.25), t => t < 0.35 ? Math.sin(Math.PI * t / 0.35) : 0); write("tubes.wav", fades(a, 5, 250), -7); }
// brick-clack
{ const a = len(0.3); modal(a, 0, 620, STONE, 0.8, 30); add(a, svf(noise(SR * 0.01, 81), 2400, 0.4), 0.5); thump(a, 0, 160, 0.5, 30); write("brick-clack.wav", fades(a, 0, 80), -6); }
// air-jet: hot air out of the holes
{ const a = len(1.5), n = svf(noise(a.length, 91), t => 1500 + 700 * t, 0.3); env(add(a, n, 1), t => Math.min(1, t / 0.12) * Math.exp(-t * 1.5)); write("air-jet.wav", fades(a, 20, 400), -13); }
// tar-crackle: creosote catching
{ const a = len(1.4), n = svf(noise(a.length, 101), 300, 0.5, "low"); env(add(a, n, 1), t => Math.min(1, t / 0.2) * Math.exp(-t * 1.3)); grains(a, 70, 0.05, 1.2, 2200, 0.5, 102, 0.007); write("tar-crackle.wav", fades(a, 20, 300), -7); }
// night-wind: 5 s loop
{ const a = len(5), n = svf(noise(a.length, 111), t => 420 + 260 * Math.sin(2 * Math.PI * t / 5) ** 2, 0.25), lo = svf(noise(a.length, 112), 130, 0.5, "low"); for (let i = 0; i < a.length; i++) a[i] = (0.6 * n[i] + 0.5 * lo[i]) * (0.6 + 0.4 * Math.sin(Math.PI * i / a.length) ** 2); write("night-wind.wav", fades(a, 300, 300), -16); }
// log-off: a log leaving the pile
{ const a = len(0.35); modal(a, 0, 310, WOOD, 0.8, 24); thump(a, 0, 110, 0.5, 26); write("log-off.wav", fades(a, 0, 100), -6); }
// drip, lever
{ const a = len(0.25); let p = 0; for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (1100 + 1500 * Math.exp(-t * 40)) / SR; a[i] = Math.sin(p) * Math.exp(-t * 32); } write("drip.wav", fades(a, 0, 40), -9); }
{ const a = len(1.0), n = svf(noise(a.length, 121), 1300, 0.15); env(add(a, n, 0.6), t => t < 0.75 ? Math.sin(Math.PI * t / 0.75) ** 0.6 : 0); modal(a, 0.76, 900, METAL, 0.6, 26); write("lever.wav", fades(a, 10, 100), -9); }
