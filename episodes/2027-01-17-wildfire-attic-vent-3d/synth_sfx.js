// Procedural foley for wildfire-attic-vent-3d (48 kHz mono, deterministic). Run: node synth_sfx.js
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
// hot wind: broad gusts with a low body (loop)
{ const a = len(8), n = noise(a.length, 801); const lo = svf(n, t => 260 + 120 * Math.sin(t * 0.9) + 60 * Math.sin(t * 2.3), 0.5), hi = svf(n, t => 900 + 420 * Math.sin(t * 0.7 + 1), 0.35); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = lo[i] * (0.7 + 0.3 * Math.sin(t * 1.4)) + 0.35 * hi[i] * (0.5 + 0.5 * Math.sin(t * 1.9 + 2)); } write("hot-wind.wav", a, -11); }
// wildfire far away: deep rumble, soft crackle (loop)
{ const a = len(8), n = noise(a.length, 811); const lo = svf(n, t => 95 + 25 * Math.sin(t * 1.3), 0.6, "low"); for (let i = 0; i < a.length; i++) a[i] = lo[i] * (1.1 + 0.3 * Math.sin(i / SR * 3.7)); grains(a, 260, 0, 7.8, 1300, 0.28, 813, 0.010); write("far-fire.wav", a, -10); }
// fire close by: roar and snapping wood (loop)
{ const a = len(6), n = noise(a.length, 821); const b1 = svf(n, t => 320 + 110 * Math.sin(t * 5.1) + 70 * Math.sin(t * 8.7), 0.5), lo = svf(n, 120, 0.6, "low"); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = b1[i] * (0.7 + 0.3 * Math.sin(t * 6.3 + Math.sin(t * 2))) + 0.9 * lo[i]; } grains(a, 380, 0, 5.8, 2600, 0.9, 823, 0.007); const r = rng(827); for (let k = 0; k < 26; k++) modal(a, 5.6 * Math.abs(r()), 700 + 900 * Math.abs(r()), WOOD, 0.35, 70); write("fire.wav", a, -7); }
// something catches: whoomp
{ const a = len(1.6); add(a, svf(noise(a.length, 831), t => 240 + 900 * Math.exp(-Math.pow((t - 0.28) / 0.22, 2)), 0.5), 0.9); env(a, t => Math.exp(-Math.pow((t - 0.32) / 0.26, 2)) + 0.28 * Math.min(1, t * 3) * Math.exp(-t * 1.6)); thump(a, 0.16, 48, 0.9, 6); write("whoomp.wav", fades(a, 20, 400), -3); }
// embers rattling on a gutter, leaves, a wall: light ticks
{ const a = len(2.4), r = rng(841); for (let k = 0; k < 110; k++) modal(a, 2.2 * Math.abs(r()), 1500 + 2300 * Math.abs(r()), [[1, 1, 1], [2.2, 0.4, 1.6]], 0.16 * (0.4 + 0.6 * Math.abs(r())), 95); grains(a, 160, 0, 2.2, 4200, 0.35, 843, 0.006); write("ticks.wav", fades(a, 30, 300), -8); }
// embers against wire mesh: thin metal pings
{ const a = len(2.4), r = rng(851); for (let k = 0; k < 70; k++) modal(a, 2.2 * Math.abs(r()), 2100 + 1900 * Math.abs(r()), METAL, 0.2 * (0.4 + 0.6 * Math.abs(r())), 38); write("mesh.wav", fades(a, 20, 300), -7); }
// one ember passing close
{ const a = len(1.0); add(a, svf(noise(a.length, 861), t => 700 + 2100 * Math.exp(-Math.pow((t - 0.42) / 0.16, 2)), 0.25), 0.9); env(a, t => Math.exp(-Math.pow((t - 0.44) / 0.17, 2))); grains(a, 40, 0.2, 0.8, 3600, 0.4, 863, 0.006); write("flyby.wav", fades(a, 20, 200), -6); }
// hiss of an ember dying on stone
{ const a = len(1.3); add(a, svf(noise(a.length, 871), t => 5200 - 1500 * t, 0.7), 0.8); env(a, t => Math.min(1, t * 40) * Math.exp(-t * 3.6)); write("hiss.wav", fades(a, 0, 300), -12); }
// air drawn through a vent
{ const a = len(2.0); add(a, svf(noise(a.length, 881), t => 620 + 180 * Math.sin(t * 2.4), 0.12), 0.9); env(a, t => Math.sin(Math.PI * Math.min(1, t / 2.0)) ** 0.8); write("draft.wav", fades(a, 60, 300), -9); }
