// Procedural retaining-wall foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept from french-drain-3d: deny-thud, studio-hum, yard-air, water-drip, pipe-flow, rain-patter, sheet-unroll, gravel-pour, pipe-thud, gravel-seep, wall-seep. (+ shovel-dig, unused) New: wall-creak, concrete-crack, wall-collapse, grid-slide, stamp-thud, block-tick.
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
// bubbles / blips: n short rising blips scattered over t0..t1
function blips(a, n, t0, t1, f0, f1, amp, seed, decay = 28) {
  const r = rng(seed);
  for (let k = 0; k < n; k++) {
    const ts = t0 + (t1 - t0) * Math.abs(r()), f = f0 + (f1 - f0) * Math.abs(r()), i0 = Math.round(ts * SR);
    for (let i = i0; i < a.length && i < i0 + SR * 0.12; i++) { const t = (i - i0) / SR; a[i] += amp * Math.sin(2 * Math.PI * f * (1 + 2.2 * t) * t) * Math.exp(-t * decay); }
  }
}
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// studio-hum: dark studio bed for the panel macro, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 8111), 260, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 55 / SR; a[i] = 0.7 * n[i] + 0.08 * Math.sin(p) + 0.04 * Math.sin(3 * p); }
  write("studio-hum.wav", fades(a, 400, 400), -26); }
// yard-air: soft outdoor air under light rain, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 6101), t => 900 + 300 * Math.sin(2 * Math.PI * t * 0.25), 0.5), l = svf(noise(a.length, 6102), 180, 0.7, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.4 * n[i] + 0.8 * l[i]; write("yard-air.wav", fades(a, 400, 400), -27); }
// water-drip: one drop landing on wood, 0.3 s
{ const a = len(0.3); blips(a, 1, 0.0, 0.01, 1100, 1250, 0.6, 6161, 32); thump(a, 0.0, 300, 0.15, 60); write("water-drip.wav", fades(a, 0, 60), -6); }
// pipe-flow: water rushing through a pipe, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7211), t => 700 + 150 * Math.sin(2 * Math.PI * t * 0.7), 0.35), l = svf(noise(a.length, 7212), 160, 0.6, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.5 * n[i] + 0.7 * l[i]; blips(a, 25, 0, 2.9, 500, 900, 0.12, 7213, 40); write("pipe-flow.wav", fades(a, 300, 300), -14); }
// rain-patter: light rain on a roof and wires, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7151), 3500, 0.7); for (let i = 0; i < a.length; i++) a[i] = 0.35 * n[i];
  blips(a, 70, 0, 2.9, 1800, 3200, 0.25, 7152, 60); write("rain-patter.wav", fades(a, 300, 300), -16); }
// sheet-unroll: a roll of membrane unrolling (paper rustle sweep), 1.2 s
{ const a = len(1.2), n = svf(noise(a.length, 6121), t => 1500 + 1200 * t, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.6 + 0.4 * Math.sin(2 * Math.PI * t * 17)) * Math.sin(Math.PI * t / 1.2); } write("sheet-unroll.wav", fades(a, 20, 150), -9); }
// shovel-dig: a spade biting into soil + soil tossed, 1.4 s
{ const a = len(1.4); for (const t0 of [0.0, 0.7]) { add(a, svf(noise(SR * 0.12, 7301 + t0 * 10), 1400, 0.6), 0.6, t0); thump(a, t0 + 0.02, 140, 0.35, 25);
    add(a, svf(noise(SR * 0.3, 7311 + t0 * 10), 700, 0.5), 0.35, t0 + 0.25); } write("shovel-dig.wav", fades(a, 0, 120), -5); }
// gravel-pour: washed stone poured into a trench, 2 s
{ const a = len(2), n = svf(noise(a.length, 7321), 2400, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.4 * n[i] * Math.sin(Math.PI * Math.min(1, t / 1.9)); }
  const r = rng(7322); for (let k = 0; k < 120; k++) modal(a, 0.05 + 1.8 * Math.abs(r()), 1800 + 1400 * Math.abs(r()), [[1, 1, 1], [2.3, 0.4, 2]], 0.12, 90);
  write("gravel-pour.wav", fades(a, 30, 200), -5); }
// pipe-thud: a plastic drain pipe dropped into the trench, 0.6 s
{ const a = len(0.6); thump(a, 0, 110, 0.8, 16); modal(a, 0, 420, [[1, 1, 1], [2.6, 0.5, 1.5], [4.1, 0.2, 2.5]], 0.35, 14); add(a, svf(noise(SR * 0.05, 7331), 900, 0.5), 0.4); write("pipe-thud.wav", fades(a, 0, 100), -4); }
// gravel-seep: water trickling down through stone, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7341), t => 1700 + 300 * Math.sin(2 * Math.PI * t * 0.9), 0.45);
  for (let i = 0; i < a.length; i++) a[i] = 0.22 * n[i]; blips(a, 90, 0, 2.9, 900, 2100, 0.16, 7342, 50); write("gravel-seep.wav", fades(a, 300, 300), -15); }
// wall-seep: water pushing through cracks (hiss + drips), 2.5 s (loops)
{ const a = len(2.5), n = svf(noise(a.length, 7371), 1900, 0.35); for (let i = 0; i < a.length; i++) a[i] = 0.3 * n[i];
  blips(a, 30, 0, 2.4, 900, 1300, 0.3, 7372, 32); write("wall-seep.wav", fades(a, 200, 300), -12); }
// wall-creak: a concrete wall straining (low groaning creak), 1.2 s
{ const a = len(1.2), n = noise(a.length, 8101); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (55 + 25 * Math.sin(2 * Math.PI * 1.3 * t)) / SR;
    a[i] = (0.6 * Math.sign(Math.sin(p)) * Math.exp(-((t * 7) % 1) * 4) + 0.2 * n[i]) * Math.sin(Math.PI * t / 1.2); }
  write("wall-creak.wav", fades(svf(a, 420, 0.5, "low"), 30, 200), -8); }
// concrete-crack: a sharp crack + grit, 0.7 s
{ const a = len(0.7); add(a, svf(noise(SR * 0.04, 8111), 3000, 0.4), 1.0); thump(a, 0.005, 90, 0.5, 20);
  const r = rng(8112); for (let k = 0; k < 30; k++) modal(a, 0.03 + 0.4 * Math.abs(r()), 2500 + 2000 * Math.abs(r()), [[1, 1, 1], [2.1, 0.5, 2]], 0.08, 120);
  write("concrete-crack.wav", fades(a, 0, 150), -3); }
// wall-collapse: the wall slamming down + soil pouring after it, 2.2 s
{ const a = len(2.2); thump(a, 0.0, 42, 1.0, 4.5); add(a, svf(noise(SR * 0.3, 8121), 600, 0.6, "low"), 0.9);
  const n = svf(noise(a.length, 8122), 900, 0.5); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] += 0.5 * n[i] * Math.exp(-t * 1.6) * Math.min(1, t * 8); }
  const r = rng(8123); for (let k = 0; k < 60; k++) modal(a, 0.1 + 1.6 * Math.abs(r()), 700 + 900 * Math.abs(r()), [[1, 1, 1], [2.4, 0.4, 2]], 0.1, 60);
  write("wall-collapse.wav", fades(a, 0, 300), -2); }
// grid-slide: a plastic geogrid sheet sliding into soil, 0.6 s
{ const a = len(0.6), n = svf(noise(a.length, 8131), t => 1200 + 2500 * t, 0.6);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * t / 0.6) * (0.7 + 0.3 * Math.sin(2 * Math.PI * 40 * t)); } write("grid-slide.wav", fades(a, 10, 120), -9); }
// stamp-thud: a rubber stamp on paper (permit), 0.4 s
{ const a = len(0.4); thump(a, 0, 160, 0.8, 30); add(a, svf(noise(SR * 0.03, 8141), 1500, 0.6), 0.5); write("stamp-thud.wav", fades(a, 0, 80), -5); }
// block-tick: a concrete block set in place (short stony knock), 0.25 s
{ const a = len(0.25); modal(a, 0, 650, [[1, 1, 1], [2.3, 0.5, 1.8], [3.9, 0.2, 2.6]], 0.6, 40); add(a, svf(noise(SR * 0.02, 8151), 2200, 0.5), 0.3); write("block-tick.wav", fades(a, 0, 50), -7); }
