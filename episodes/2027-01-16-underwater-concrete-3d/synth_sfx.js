// Procedural foley for underwater-concrete-3d (48 kHz mono, deterministic). Run: node synth_sfx.js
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
// river surface: soft moving water with small laps
{ const a = len(8), n = noise(a.length, 601); const lo = svf(n, t => 420 + 160 * Math.sin(t * 1.1) + 80 * Math.sin(t * 2.7), 0.6), hi = svf(n, t => 1500 + 500 * Math.sin(t * 0.8 + 1), 0.4); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = lo[i] * (0.7 + 0.3 * Math.sin(t * 1.9)) + 0.3 * hi[i] * (0.5 + 0.5 * Math.sin(t * 2.6 + 1)); } blips(a, 26, 0.2, 7.6, 380, 900, 0.05, 607); write("river.wav", a, -12); }
// under the surface: low rumble and bubbles
{ const a = len(8), n = noise(a.length, 611); const lo = svf(n, t => 150 + 40 * Math.sin(t * 0.9), 0.7, "low"); for (let i = 0; i < a.length; i++) a[i] = lo[i] * 1.2; blips(a, 90, 0.1, 7.7, 260, 760, 0.16, 613); write("under.wav", a, -11); }
// concrete dumped into the river: slap, splash, bubbles
{ const a = len(2.2); add(a, svf(noise(SR * 0.9, 621), t => 1900 - 1300 * t, 0.7), 0.9); env(a, t => Math.min(1, t * 60) * Math.exp(-t * 3.2)); thump(a, 0.01, 70, 0.9, 7); grains(a, 160, 0, 0.9, 2600, 0.35, 623, 0.02, t => Math.exp(-t * 2.4)); blips(a, 60, 0.15, 1.9, 240, 900, 0.22, 627, 22); write("splash.wav", fades(a, 0, 500), -3); }
// stones rattling down onto stones, heard under water
{ const a = len(2.4), r = rng(631); for (let k = 0; k < 90; k++) { const t = 2.0 * Math.abs(r()); modal(a, t, 420 + 900 * Math.abs(r()), STONE, 0.28 * (0.4 + 0.6 * Math.abs(r())), 42); } const y = svf(a, 1400, 0.7, "low"); write("stones.wav", fades(y, 20, 400), -6); }
// one steel sheet driven in
{ const a = len(0.8); modal(a, 0, 172, METAL, 0.9, 13); modal(a, 0.004, 331, METAL, 0.45, 18); thump(a, 0, 58, 1.2, 12); add(a, svf(noise(SR * 0.02, 641), 2100, 0.4), 0.6); write("pile.wav", fades(a, 0, 300), -3); }
// pipe sliding down, long hollow ring
{ const a = len(2.4); const n = svf(noise(a.length, 651), t => 300 - 60 * t, 0.10); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * Math.min(1, t / 2.4)) ** 0.7; } modal(a, 0, 118, METAL, 0.25, 2.2); write("pipe-down.wav", fades(a, 60, 300), -8); }
// plate / steel clunk
{ const a = len(0.7); modal(a, 0, 236, METAL, 0.9, 12); modal(a, 0.012, 95, METAL, 0.8, 14); thump(a, 0, 74, 0.9, 13); write("clunk.wav", fades(a, 0, 260), -3); }
// wet concrete moving through the pipe: thick gurgling slurry (loop)
{ const a = len(6), n = noise(a.length, 661); const b1 = svf(n, t => 240 + 70 * Math.sin(t * 7.3) + 50 * Math.sin(t * 12.1), 0.35); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = b1[i] * (0.65 + 0.35 * Math.sin(t * 9 + 2 * Math.sin(t * 3.1))); } grains(a, 420, 0, 5.9, 900, 0.5, 663, 0.02); blips(a, 60, 0.1, 5.7, 110, 300, 0.28, 667, 18); write("slurry.wav", a, -8); }
// water rushing into the pipe
{ const a = len(2.6); add(a, svf(noise(a.length, 671), t => 500 + 700 * Math.min(1, t * 1.2), 0.5), 0.9); env(a, t => Math.min(1, t * 6) * Math.exp(-t * 0.7)); blips(a, 80, 0.1, 2.3, 200, 800, 0.2, 673, 20); thump(a, 0, 55, 0.7, 6); write("rush.wav", fades(a, 0, 700), -3); }
// pump running, water draining
{ const a = len(2.4); const n = svf(noise(a.length, 681), t => 900 - 220 * t, 0.5); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.5 * n[i] + 0.35 * Math.sin(2 * Math.PI * 58 * t) * (0.7 + 0.3 * Math.sin(2 * Math.PI * 9 * t)); } blips(a, 50, 0.8, 2.2, 160, 520, 0.22, 683, 20); write("pump.wav", fades(a, 200, 400), -7); }
// crystals growing: dry, quiet ticks that get denser
{ const a = len(4.6), r = rng(691); for (let k = 0; k < 150; k++) { const t = 4.3 * Math.sqrt(Math.abs(r())); modal(a, t, 2300 + 2600 * Math.abs(r()), [[1, 1, 1], [2.1, 0.3, 1.5]], 0.12 + 0.1 * Math.abs(r()), 60); } write("crystals.wav", fades(a, 50, 200), -12); }
// pressure building, rubber squeak
{ const a = len(1.3); let ph = 0; const imp = new Float32Array(a.length); for (let i = 0; i < a.length; i++) { const t = i / SR; ph += (70 + 130 * t * t + 9 * Math.sin(t * 40)) / SR; if (ph >= 1) { ph -= 1; imp[i] = 1; } } const b1 = svf(imp, t => 480 + 420 * t, 0.07), b2 = svf(imp, 210, 0.12); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (b1[i] + b2[i]) * Math.min(1, t / 1.1); } write("squeeze.wav", fades(a, 60, 30), -8); }
// the ball implodes
{ const a = len(1.8); thump(a, 0, 52, 1.6, 5); add(a, svf(noise(SR * 0.09, 701), 900, 0.4), 1.0); add(a, svf(noise(SR * 0.5, 703), t => 700 - 900 * t, 0.5, "low"), 0.6, 0.02); blips(a, 70, 0.08, 1.4, 180, 760, 0.25, 707, 18); write("implode.wav", fades(a, 0, 600), -1); }
