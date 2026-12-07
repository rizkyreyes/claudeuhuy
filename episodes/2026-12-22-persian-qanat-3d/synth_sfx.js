// Procedural qanat foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept from roman-sewer: deny-thud, drip, trickle, stone-thud, stone-clack, shovel-scrape, dirt-thump, drain-flow, gush, splash, flood-rumble, water-lap, wood-creak. New: desert-wind, steam-hiss, crumble, rope-squeak.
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
// drip: single water drop, 0.3 s
{ const a = len(0.3); let p = 0; for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (900 + 2200 * t) / SR; a[i] = Math.sin(p) * Math.exp(-t * 30); }
  write("drip.wav", fades(a, 1, 40), -6); }
// trickle: water running off the crown / through the stones, 2.5 s
{ const a = len(2.5); blips(a, 120, 0, 2.4, 1200, 2600, 0.35, 9971, 60); add(a, svf(noise(a.length, 9972), 2000, 0.5), 0.12); write("trickle.wav", fades(a, 200, 400), -12); }
// stone-thud: a big stone lands, 0.5 s
{ const a = len(0.5); thump(a, 0, 80, 1, 14); modal(a, 0, 520, [[1, 1, 1], [2.2, 0.5, 1.8], [3.7, 0.25, 2.6]], 0.35, 35); add(a, svf(noise(2500, 1801), 1200, 0.6), 0.3); write("stone-thud.wav", fades(a, 0, 80), -4); }
// stone-clack: two stones knocking, 0.3 s
{ const a = len(0.3); modal(a, 0, 1450, [[1, 1, 1], [2.7, 0.5, 1.8], [4.6, 0.3, 2.6]], 0.6, 60); add(a, svf(noise(1200, 1901), 3000, 0.4), 0.3); write("stone-clack.wav", fades(a, 0, 40), -6); }
// shovel-scrape: digging the ditch, 0.8 s
{ const a = len(0.8), n = svf(noise(a.length, 1601), t => 900 + 1500 * t, 0.5); for (let i = 0; i < a.length; i++) a[i] = n[i] * Math.sin(Math.PI * i / a.length) ** 0.6;
  modal(a, 0.02, 1300, METAL, 0.2, 40); write("shovel-scrape.wav", a, -7); }
// dirt-thump: earth dumped on the bank, 0.6 s
{ const a = len(0.6); thump(a, 0, 62, 0.9, 10); add(a, svf(noise(a.length, 1701), 600, 0.6, "low"), 0.7); write("dirt-thump.wav", fades(a, 0, 150), -5); }
// drain-flow: water running through a stone tunnel (low roar + bubbling), 4 s (loops)
{ const a = len(4), lo = svf(noise(a.length, 3101), 260, 0.5, "low"), md = svf(noise(a.length, 3102), t => 900 + 200 * Math.sin(2 * Math.PI * t / 4), 0.6);
  blips(a, 220, 0, 3.9, 500, 1500, 0.18, 3103, 45);
  for (let i = 0; i < a.length; i++) a[i] += 0.9 * lo[i] + 0.35 * md[i];
  write("drain-flow.wav", fades(a, 400, 400), -16); }
// gush: a rush of water (channel opens, flush, backflow), 1.4 s
{ const a = len(1.4), n = svf(noise(a.length, 3201), t => 500 + 1600 * Math.exp(-t * 2), 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t * 12) * Math.exp(-t * 1.6); }
  blips(a, 90, 0.05, 1.2, 600, 1800, 0.3, 3202, 50); write("gush.wav", fades(a, 5, 250), -6); }
// splash: water hitting water / basin brimming over, 0.7 s
{ const a = len(0.7); add(a, svf(noise(a.length, 3301), 2600, 0.5), 0.8); thump(a, 0, 140, 0.4, 25); blips(a, 30, 0.02, 0.5, 900, 2400, 0.35, 3302, 55);
  for (let i = 0; i < a.length; i++) a[i] *= Math.exp(-i / SR * 6); write("splash.wav", fades(a, 2, 150), -6); }
// flood-rumble: the river rising (deep swell), 3 s
{ const a = len(3), n = svf(noise(a.length, 3601), 120, 0.7, "low"), w = svf(noise(a.length, 3602), 700, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (n[i] + 0.3 * w[i]) * Math.min(1, t / 1.2); } write("flood-rumble.wav", fades(a, 50, 500), -8); }
// water-lap: small waves against a wooden hull, 3 s (loops)
{ const a = len(3), r = rng(3701); for (let t = 0.1; t < 2.9; t += 0.35 + 0.25 * Math.abs(r())) { const b = svf(noise(Math.round(SR * 0.3), 3702 + Math.round(t * 100)), 800 + 500 * Math.abs(r()), 0.6);
    for (let i = 0; i < b.length; i++) b[i] *= Math.sin(Math.PI * i / b.length); add(a, b, 0.6, t); thump(a, t + 0.05, 110, 0.12, 30); }
  write("water-lap.wav", fades(a, 300, 300), -12); }
// wood-creak: boat timbers, 0.9 s
{ const a = len(0.9); let p = 0; for (let i = 0; i < a.length; i++) { const t = i / SR; const f = 180 + 60 * Math.sin(2 * Math.PI * 1.3 * t); p += 2 * Math.PI * f / SR;
    a[i] = (Math.sin(p) + 0.5 * Math.sin(2.7 * p)) * (0.5 + 0.5 * Math.sin(2 * Math.PI * 23 * t)) * Math.sin(Math.PI * t / 0.9); }
  write("wood-creak.wav", fades(a, 30, 120), -10); }
// desert-wind: dry wind over sand (slow gusts, band-passed noise), 4 s (loops)
{ const a = len(4.0), n = svf(noise(a.length, 7101), t => 380 + 220 * Math.sin(2 * Math.PI * t / 4), 0.35);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.6 + 0.4 * Math.sin(2 * Math.PI * t / 4 + 1.2)); } write("desert-wind.wav", fades(a, 400, 400), -14); }
// steam-hiss: water lifting off as vapour in the sun, 1.6 s
{ const a = len(1.6), n = svf(noise(a.length, 7201), 5200, 0.3, "high");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t / 0.3) * Math.exp(-Math.max(0, t - 0.9) * 3); } write("steam-hiss.wav", fades(a, 20, 200), -12); }
// crumble: soil chunks breaking off the tunnel roof, 1.2 s
{ const a = len(1.2); for (let k = 0; k < 14; k++) { const t0 = 0.03 + k * 0.07 + 0.03 * Math.sin(k * 7.1); thump(a, t0, 70 + 15 * (k % 4), 0.35, 18); }
  add(a, svf(noise(a.length, 7301), 900, 0.5, "low"), 0.4); write("crumble.wav", fades(a, 0, 250), -5); }
// rope-squeak: windlass rope + wooden axle, 0.7 s
{ const a = len(0.7); let p = 0; for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (520 + 140 * Math.sin(2 * Math.PI * 6 * t)) / SR; a[i] = 0.5 * Math.sin(p) * Math.sin(Math.PI * t / 0.7); }
  add(a, svf(noise(a.length, 7401), 1500, 0.3), 0.15); write("rope-squeak.wav", fades(a, 20, 120), -12); }
