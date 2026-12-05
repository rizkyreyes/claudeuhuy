// Procedural brick-veneer foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept from house-underpinning: deny-thud, studio-hum, yard-air, water-drip, crumble, house-creak, chip-patter, leak-trickle. New: brick-slide, brick-tumble, brick-set, tie-tink, nail-tap, mortar-slap, rain-bed, soak-hiss, caulk-squish, mortar-plop, water-rise.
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
// crumble: dry clay / mortar bits trickling down, 1.2 s
{ const a = len(1.2), r = rng(9301);
  for (let k = 0; k < 60; k++) { const t0 = 1.0 * Math.pow(Math.abs(r()), 1.6), f = 1500 + 2500 * Math.abs(r());
    modal(a, t0, f, [[1, 1, 1], [2.3, 0.4, 2]], 0.18 * (1 - t0), 90); }
  add(a, svf(noise(a.length, 9302), 1800, 0.6), 0.25); write("crumble.wav", fades(a, 5, 200), -8); }
// house-creak: wood framing / masonry under strain, 1.2 s
{ const a = len(1.2), r = rng(9601);
  for (let i = 0; i < a.length; i++) { const t = i / SR, f = 140 + 60 * Math.sin(2 * Math.PI * 1.3 * t); const pulse = Math.max(0, Math.sin(2 * Math.PI * f * t)) ** 6;
    a[i] = pulse * (0.6 + 0.4 * r()) * Math.sin(Math.PI * Math.min(1, t / 1.2)); }
  write("house-creak.wav", fades(svf(a, 900, 0.5), 30, 200), -9); }
// chip-patter: mortar chips landing on mulch, 0.9 s
{ const a = len(0.9), r = rng(9951);
  for (let k = 0; k < 12; k++) { const t0 = 0.6 * Math.abs(r()); modal(a, t0, 700 + 900 * Math.abs(r()), [[1, 1, 1], [2.5, 0.3, 2]], 0.3, 70); thump(a, t0, 120, 0.1, 50); }
  write("chip-patter.wav", fades(a, 5, 150), -9); }
// leak-trickle: water seeping out of a cracked drain into soil, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 10801), t => 700 + 200 * Math.sin(2 * Math.PI * t * 0.8), 0.3);
  for (let i = 0; i < a.length; i++) a[i] = 0.5 * n[i]; blips(a, 30, 0.1, 2.9, 700, 1300, 0.2, 10802, 45); write("leak-trickle.wav", fades(a, 300, 300), -22); }
// ---------- new for brick-veneer ----------
// brick-slide: a course of brick scraping off the wall, 0.8 s
{ const a = len(0.8), n = svf(noise(a.length, 12101), t => 1400 - 800 * t, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * Math.min(1, t / 0.8)) * (0.7 + 0.3 * Math.sin(2 * Math.PI * 23 * t)); }
  write("brick-slide.wav", fades(a, 20, 150), -8); }
// brick-tumble: bricks landing on the lawn (dull clacks + thuds), 1.4 s
{ const a = len(1.4), r = rng(12201);
  for (let k = 0; k < 26; k++) { const t0 = 1.2 * Math.pow(Math.abs(r()), 0.8); modal(a, t0, 900 + 700 * Math.abs(r()), [[1, 1, 1], [2.4, 0.4, 2]], 0.25, 55); thump(a, t0, 90 + 40 * Math.abs(r()), 0.3, 30); }
  write("brick-tumble.wav", fades(a, 5, 250), -5); }
// brick-set: one brick tapped into its mortar bed (click + soft body), 0.25 s
{ const a = len(0.25); modal(a, 0, 1350, [[1, 1, 1], [2.6, 0.35, 2]], 0.5, 70); thump(a, 0, 160, 0.25, 40); write("brick-set.wav", fades(a, 0, 60), -9); }
// tie-tink: thin galvanized strip flexed / glinting, 0.5 s
{ const a = len(0.5); modal(a, 0, 2400, METAL, 0.5, 14); modal(a, 0.02, 3300, METAL, 0.2, 18); write("tie-tink.wav", fades(a, 0, 120), -8); }
// nail-tap: a nail driven into a stud (two hammer hits), 0.5 s
{ const a = len(0.5); for (const t0 of [0.0, 0.2]) { modal(a, t0, 1900, METAL, 0.4, 40); thump(a, t0, 180, 0.6, 35); add(a, svf(noise(SR * 0.01, 12501 + t0 * 10), 3000, 0.5, "high"), 0.4, t0); }
  write("nail-tap.wav", fades(a, 0, 100), -5); }
// mortar-slap: wet mortar bed laid on a brick (wet slap + squelch), 0.6 s
{ const a = len(0.6), n = svf(noise(SR * 0.4, 12601), t => 600 + 900 * Math.exp(-t * 8), 0.4);
  for (let i = 0; i < n.length; i++) n[i] *= Math.exp(-i / SR * 9); add(a, n, 1.0); thump(a, 0, 110, 0.4, 25); write("mortar-slap.wav", fades(a, 2, 150), -6); }
// rain-bed: steady rain on brick and lawn, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 12701), 3200, 0.7), l = svf(noise(a.length, 12702), 400, 0.7, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.5 * n[i] + 0.5 * l[i];
  blips(a, 120, 0.05, 3.9, 1500, 3500, 0.12, 12703, 80); write("rain-bed.wav", fades(a, 400, 400), -20); }
// soak-hiss: water wicking into brick (soft fizz rising), 1.6 s
{ const a = len(1.6), n = svf(noise(a.length, 12801), t => 2000 + 1500 * t, 0.5);
  for (let i = 0; i < a.length; i++) a[i] = n[i] * Math.sin(Math.PI * Math.min(1, i / SR / 1.6)) * 0.6;
  blips(a, 18, 0.1, 1.5, 900, 1600, 0.12, 12802, 50); write("soak-hiss.wav", fades(a, 60, 300), -14); }
// caulk-squish: weep holes plugged (gun click + squish), 0.6 s
{ const a = len(0.6); modal(a, 0, 1500, [[1, 1, 1], [2.2, 0.3, 2]], 0.4, 60);
  const n = svf(noise(SR * 0.4, 12901), t => 500 + 400 * Math.sin(Math.PI * t / 0.4), 0.3); for (let i = 0; i < n.length; i++) n[i] *= Math.sin(Math.PI * i / n.length);
  add(a, n, 0.7, 0.08); write("caulk-squish.wav", fades(a, 0, 120), -7); }
// mortar-plop: mortar droppings falling down the gap and landing, 1.0 s
{ const a = len(1.0), r = rng(13001);
  for (let k = 0; k < 12; k++) { const t0 = 0.05 + 0.6 * Math.abs(r()); thump(a, t0, 120 + 60 * Math.abs(r()), 0.35, 30); add(a, svf(noise(SR * 0.05, 13002 + k), 700, 0.5), 0.2, t0); }
  write("mortar-plop.wav", fades(a, 5, 200), -6); }
// water-rise: water filling up behind the brick (low gurgle swelling), 1.8 s
{ const a = len(1.8), n = svf(noise(a.length, 13101), t => 300 + 250 * t, 0.3);
  for (let i = 0; i < a.length; i++) a[i] = 0.6 * n[i] * Math.min(1, i / SR / 1.2);
  blips(a, 26, 0.1, 1.7, 250, 600, 0.25, 13102, 30); write("water-rise.wav", fades(a, 80, 300), -10); }
