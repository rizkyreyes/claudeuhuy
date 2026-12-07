// Procedural foley for great-wall-china-3d (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept from inca-rope-bridge-3d: deny-thud, stone-thud, stone-clack, dirt-thump, splash, gush, crumble, wood-creak, mountain-wind.
// New: rain-heavy, thunder, soil-pour, brick-slide, mud-slump, soup-pour, drip-plink, kiln-roar, crystal-tink.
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
// stone-thud: a big stone lands, 0.5 s
{ const a = len(0.5); thump(a, 0, 80, 1, 14); modal(a, 0, 520, [[1, 1, 1], [2.2, 0.5, 1.8], [3.7, 0.25, 2.6]], 0.35, 35); add(a, svf(noise(2500, 1801), 1200, 0.6), 0.3); write("stone-thud.wav", fades(a, 0, 80), -4); }
// stone-clack: two stones knocking, 0.3 s
{ const a = len(0.3); modal(a, 0, 1450, [[1, 1, 1], [2.7, 0.5, 1.8], [4.6, 0.3, 2.6]], 0.6, 60); add(a, svf(noise(1200, 1901), 3000, 0.4), 0.3); write("stone-clack.wav", fades(a, 0, 40), -6); }
// dirt-thump: earth dumped on the bank, 0.6 s
{ const a = len(0.6); thump(a, 0, 62, 0.9, 10); add(a, svf(noise(a.length, 1701), 600, 0.6, "low"), 0.7); write("dirt-thump.wav", fades(a, 0, 150), -5); }
// splash: water hitting water / basin brimming over, 0.7 s
{ const a = len(0.7); add(a, svf(noise(a.length, 3301), 2600, 0.5), 0.8); thump(a, 0, 140, 0.4, 25); blips(a, 30, 0.02, 0.5, 900, 2400, 0.35, 3302, 55);
  for (let i = 0; i < a.length; i++) a[i] *= Math.exp(-i / SR * 6); write("splash.wav", fades(a, 2, 150), -6); }
// gush: a rush of water (channel opens, flush, backflow), 1.4 s
{ const a = len(1.4), n = svf(noise(a.length, 3201), t => 500 + 1600 * Math.exp(-t * 2), 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t * 12) * Math.exp(-t * 1.6); }
  blips(a, 90, 0.05, 1.2, 600, 1800, 0.3, 3202, 50); write("gush.wav", fades(a, 5, 250), -6); }
// crumble: soil chunks breaking off the tunnel roof, 1.2 s
{ const a = len(1.2); for (let k = 0; k < 14; k++) { const t0 = 0.03 + k * 0.07 + 0.03 * Math.sin(k * 7.1); thump(a, t0, 70 + 15 * (k % 4), 0.35, 18); }
  add(a, svf(noise(a.length, 7301), 900, 0.5, "low"), 0.4); write("crumble.wav", fades(a, 0, 250), -5); }
// wood-creak: boat timbers, 0.9 s
{ const a = len(0.9); let p = 0; for (let i = 0; i < a.length; i++) { const t = i / SR; const f = 180 + 60 * Math.sin(2 * Math.PI * 1.3 * t); p += 2 * Math.PI * f / SR;
    a[i] = (Math.sin(p) + 0.5 * Math.sin(2.7 * p)) * (0.5 + 0.5 * Math.sin(2 * Math.PI * 23 * t)) * Math.sin(Math.PI * t / 0.9); }
  write("wood-creak.wav", fades(a, 30, 120), -10); }
// mountain-wind: high gorge wind with slow gusts, 4 s (loops)
{ const a = len(4.0), n = svf(noise(a.length, 8101), t => 520 + 260 * Math.sin(2 * Math.PI * t / 4), 0.3), h = svf(noise(a.length, 8102), 2400, 0.4);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (n[i] + 0.15 * h[i]) * (0.55 + 0.45 * Math.sin(2 * Math.PI * t / 4 + 0.7)); } write("mountain-wind.wav", fades(a, 400, 400), -14); }
// rain-heavy: dense rain on earth + stone, 4 s (loops)
{ const a = len(4), h = svf(noise(a.length, 9101), 3200, 0.5), l = svf(noise(a.length, 9102), 400, 0.6, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.7 * h[i] + 0.5 * l[i];
  blips(a, 260, 0, 3.9, 1800, 4200, 0.12, 9103, 90); write("rain-heavy.wav", fades(a, 300, 300), -12); }
// thunder: distant roll, 2 s
{ const a = len(2), n = svf(noise(a.length, 9201), t => 90 + 120 * Math.exp(-t * 2), 0.6, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t * 8) * Math.exp(-t * 1.4) * (0.7 + 0.3 * Math.sin(2 * Math.PI * 3.1 * t)); }
  write("thunder.wav", fades(a, 20, 300), -6); }
// soil-pour: loose earth sliding out of a basket, 1.2 s
{ const a = len(1.2), n = svf(noise(a.length, 9301), t => 700 + 500 * Math.sin(2 * Math.PI * 2 * t), 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * t / 1.2) ** 0.6; }
  blips(a, 60, 0.05, 1.1, 150, 400, 0.25, 9302, 40); write("soil-pour.wav", fades(a, 40, 200), -8); }
// brick-slide: fired brick scraping out of / into the wall, 0.8 s
{ const a = len(0.8), n = svf(noise(a.length, 9401), t => 1100 + 400 * Math.sin(2 * Math.PI * 9 * t), 0.35);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * t / 0.8) * (0.7 + 0.3 * Math.sin(2 * Math.PI * 31 * t)); }
  modal(a, 0.72, 900, [[1, 1, 1], [2.4, 0.4, 2]], 0.3, 50); write("brick-slide.wav", fades(a, 20, 60), -8); }
// mud-slump: wet earth sagging and sliding off, 0.8 s
{ const a = len(0.8); thump(a, 0, 55, 0.7, 8); add(a, svf(noise(a.length, 9501), 350, 0.7, "low"), 0.8); blips(a, 25, 0.1, 0.7, 120, 320, 0.3, 9502, 30);
  write("mud-slump.wav", fades(a, 10, 200), -6); }
// soup-pour: thick sticky rice soup poured into lime, 1.0 s
{ const a = len(1.0), n = svf(noise(a.length, 9601), 900, 0.6);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.5 * n[i] * Math.sin(Math.PI * t) ** 0.5; }
  blips(a, 45, 0.05, 0.95, 250, 700, 0.35, 9602, 22); write("soup-pour.wav", fades(a, 30, 150), -8); }
// drip-plink: one drop landing, 0.3 s
{ const a = len(0.3); blips(a, 1, 0, 0.001, 1400, 1400, 1, 9701, 30); write("drip-plink.wav", fades(a, 0, 60), -8); }
// kiln-roar: fire breathing in the kiln, 2 s
{ const a = len(2), n = svf(noise(a.length, 9801), t => 260 + 120 * Math.sin(2 * Math.PI * 1.5 * t), 0.5, "low"), c = rng(9802);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.6 + 0.4 * Math.sin(2 * Math.PI * 0.7 * t)) + (Math.abs(c()) > 0.9993 ? c() * 0.6 : 0); }
  write("kiln-roar.wav", fades(a, 200, 400), -10); }
// crystal-tink: small glassy crystals settling, 0.25 s
{ const a = len(0.25); modal(a, 0, 3200, [[1, 1, 1], [2.9, 0.5, 2], [5.1, 0.2, 3]], 0.6, 40); modal(a, 0.06, 4100, [[1, 1, 1], [2.5, 0.4, 2]], 0.4, 50);
  write("crystal-tink.wav", fades(a, 0, 40), -8); }
