// Procedural castle / siege foley for castle-walls-3d (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// adapted from sink-overflow-3d + great-wall-china-3d synth_sfx.js; kept: deny-thud, studio-hum, splash.
// New: wind-bed, ground-rumble, stone-crack, stone-collapse, chain-rattle, metal-slam, rock-drop, sand-hiss, fire-whoosh, fire-crackle,
// dig-clink, arrow-whoosh, wood-creak, wood-knock, fat-squelch, water-lap, gravel-pour, stone-scrape, stone-clack.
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
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// studio-hum: quiet room tone for the compare set, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 8111), 260, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 55 / SR; a[i] = 0.7 * n[i] + 0.05 * Math.sin(p) + 0.03 * Math.sin(3 * p); }
  write("studio-hum.wav", fades(a, 400, 400), -26); }
// wind-bed: open country wind around the walls, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 901), t => 380 + 220 * Math.sin(2 * Math.PI * t / 4), 0.35), h = svf(noise(a.length, 902), 1600, 0.6);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (n[i] + 0.12 * h[i]) * (0.6 + 0.4 * Math.sin(2 * Math.PI * t / 4 + 0.9)); }
  write("wind-bed.wav", fades(a, 400, 400), -22); }
// ground-rumble: deep earth rumble under the collapses / the soil drop, 3 s
{ const a = len(3), n = svf(noise(a.length, 1001), 70, 0.4, "low");
  env(add(a, n, 1.0), t => Math.sin(Math.PI * Math.min(1, t / 3)) ** 0.6); thump(a, 0.05, 38, 0.5, 2.5); write("ground-rumble.wav", fades(a, 60, 500), -6); }
// stone-crack: a block of masonry splitting, 0.6 s
{ const a = len(0.6); add(a, svf(noise(SR * 0.03, 1101), 2600, 0.3), 1.0); add(a, svf(noise(SR * 0.05, 1102), 900, 0.4), 0.7, 0.02);
  modal(a, 0, 340, STONE, 0.5, 40); thump(a, 0, 90, 0.5, 18); grains(a, 30, 0.03, 0.4, 2200, 0.3, 1103, 0.008, t => Math.exp(-t * 6)); write("stone-crack.wav", fades(a, 0, 150), -4); }
// stone-collapse: the corner coming down (many block hits + rumble + debris), 2.6 s
{ const a = len(2.6); const r = rng(1201);
  for (let k = 0; k < 26; k++) { const ts = 0.05 + 1.9 * Math.abs(r()) ** 1.4, f0 = 70 + 120 * Math.abs(r()); thump(a, ts, f0, 0.55 * (1 - ts / 2.6), 9 + 6 * Math.abs(r())); modal(a, ts, 260 + 300 * Math.abs(r()), STONE, 0.12, 45); }
  add(a, env(svf(noise(a.length, 1202), 90, 0.4, "low"), t => Math.exp(-t * 0.9)), 0.9);
  grains(a, 500, 0.1, 2.4, 1800, 0.18, 1203, 0.01, t => Math.exp(-t * 1.0)); write("stone-collapse.wav", fades(a, 0, 400), -3); }
// chain-rattle: the portcullis chain running out of the winch, 1.0 s
{ const a = len(1.0); const r = rng(1301);
  for (let k = 0; k < 42; k++) { const ts = 0.9 * k / 42 + 0.008 * r(); modal(a, Math.max(0, ts), 1900 + 1400 * Math.abs(r()), METAL, 0.25 * (0.6 + 0.4 * Math.abs(r())), 70); }
  add(a, env(svf(noise(a.length, 1302), 3500, 0.6), t => 0.4), 0.15); write("chain-rattle.wav", fades(a, 5, 120), -7); }
// metal-slam: an iron-shod oak grid slamming down in stone grooves, 0.9 s
{ const a = len(0.9); thump(a, 0, 58, 1, 8); modal(a, 0, 420, METAL, 0.45, 14); modal(a, 0, 180, WOOD, 0.4, 22); add(a, svf(noise(SR * 0.04, 1401), 1500, 0.5), 0.8);
  grains(a, 40, 0.02, 0.5, 2500, 0.15, 1402, 0.006, t => Math.exp(-t * 7)); write("metal-slam.wav", fades(a, 0, 250), -3); }
// rock-drop: a rock landing on stone flags, 0.5 s
{ const a = len(0.5); thump(a, 0, 85, 0.9, 16); modal(a, 0, 520, STONE, 0.35, 50); add(a, svf(noise(SR * 0.02, 1501), 1800, 0.4), 0.6);
  grains(a, 14, 0.02, 0.25, 2600, 0.2, 1502, 0.006, t => Math.exp(-t * 10)); write("rock-drop.wav", fades(a, 0, 120), -5); }
// splash: water dropped through the holes hitting the floor, 0.7 s
{ const a = len(0.7); add(a, svf(noise(a.length, 3301), 2600, 0.5), 0.8); thump(a, 0, 140, 0.4, 25); blips(a, 30, 0.02, 0.5, 900, 2400, 0.35, 3302, 55);
  for (let i = 0; i < a.length; i++) a[i] *= Math.exp(-i / SR * 6); write("splash.wav", fades(a, 2, 150), -6); }
// sand-hiss: hot sand pouring + sizzling, 1.2 s
{ const a = len(1.2), n = svf(noise(a.length, 1601), 5200, 0.5); env(add(a, n, 1), t => Math.sin(Math.PI * Math.min(1, t / 1.2)) ** 0.5);
  grains(a, 300, 0.0, 1.15, 4200, 0.25, 1602, 0.004); write("sand-hiss.wav", fades(a, 30, 200), -10); }
// fire-whoosh: flame catching on the fat, 1.2 s
{ const a = len(1.2), n = svf(noise(a.length, 1701), t => 250 + 900 * Math.min(1, t / 0.35), 0.5), lo = svf(noise(a.length, 1702), 120, 0.5, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (n[i] + 0.8 * lo[i]) * Math.min(1, t / 0.25) * Math.exp(-Math.max(0, t - 0.35) * 2.2); }
  grains(a, 60, 0.2, 1.1, 3000, 0.15, 1703, 0.005); write("fire-whoosh.wav", fades(a, 5, 200), -5); }
// fire-crackle: burning timber, 4 s (loops)
{ const a = len(4), lo = svf(noise(a.length, 1801), 180, 0.5, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.35 * lo[i] * (0.7 + 0.3 * Math.sin(2 * Math.PI * i / SR * 0.7));
  grains(a, 520, 0, 3.95, 2600, 0.5, 1802, 0.004); grains(a, 90, 0, 3.9, 900, 0.7, 1803, 0.012); write("fire-crackle.wav", fades(a, 200, 300), -11); }
// dig-clink: a pick striking chalk / flint, 0.25 s
{ const a = len(0.25); modal(a, 0, 1350, METAL, 0.6, 45); thump(a, 0, 120, 0.4, 35); grains(a, 10, 0.01, 0.15, 2000, 0.25, 1901, 0.005, t => Math.exp(-t * 14));
  write("dig-clink.wav", fades(a, 0, 60), -7); }
// arrow-whoosh: a fast arrow past the merlons, 0.6 s
{ const a = len(0.6), n = svf(noise(a.length, 2001), t => 3200 - 2200 * t / 0.6, 0.25);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.exp(-(((t - 0.16) / 0.07) ** 2)); } write("arrow-whoosh.wav", fades(a, 5, 80), -6); }
// wood-creak: siege engines rolling on wooden wheels, 1.2 s
{ const a = len(1.2); let p = 0; const r = rng(2101);
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (140 + 60 * Math.sin(2 * Math.PI * t * 1.3) + 8 * r()) / SR; a[i] = Math.sign(Math.sin(p)) * 0.3 * Math.sin(Math.PI * t / 1.2) ** 2; }
  const b = svf(a, 900, 0.3); write("wood-creak.wav", fades(Float32Array.from(b), 30, 120), -10); }
// wood-knock: a timber prop knocked into place, 0.25 s
{ const a = len(0.25); modal(a, 0, 260, WOOD, 0.8, 32); thump(a, 0, 110, 0.4, 30); add(a, svf(noise(SR * 0.01, 2201), 1500, 0.5), 0.4); write("wood-knock.wav", fades(a, 0, 60), -6); }
// fat-squelch: lumps of pig fat packed in, 0.6 s
{ const a = len(0.6), n = svf(noise(a.length, 2301), t => 250 + 450 * Math.sin(Math.PI * t / 0.6), 0.4); blips(a, 7, 0.03, 0.45, 140, 340, 0.45, 2302, 16);
  for (let i = 0; i < a.length; i++) a[i] += 0.5 * n[i] * Math.sin(Math.PI * i / a.length); write("fat-squelch.wav", fades(a, 15, 120), -8); }
// water-lap: moat water lapping at the bank, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 2401), 600, 0.4);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.4 + 0.6 * Math.max(0, Math.sin(2 * Math.PI * t / 1.5)) ** 3); }
  blips(a, 40, 0, 2.9, 500, 1400, 0.08, 2402, 35); write("water-lap.wav", fades(a, 200, 300), -14); }
// gravel-pour: rubble core spilling / soil falling away, 1.2 s
{ const a = len(1.2); grains(a, 900, 0, 1.1, 2200, 0.35, 2501, 0.008, t => Math.sin(Math.PI * Math.min(1, t / 1.1))); add(a, env(svf(noise(a.length, 2502), 300, 0.5), t => Math.exp(-t * 1.5)), 0.5);
  write("gravel-pour.wav", fades(a, 10, 200), -6); }
// stone-scrape: a heavy stone face sliding, 1.0 s
{ const a = len(1.0), n = svf(noise(a.length, 2601), t => 700 + 300 * Math.sin(2 * Math.PI * t * 3), 0.25);
  grains(a, 200, 0, 0.95, 1400, 0.25, 2602, 0.006); env(add(a, n, 0.8), t => Math.sin(Math.PI * Math.min(1, t / 1.0)) ** 0.7); write("stone-scrape.wav", fades(a, 30, 200), -8); }
// stone-clack: a course of the round turret set down, 0.2 s
{ const a = len(0.2); modal(a, 0, 620, STONE, 0.7, 60); thump(a, 0, 150, 0.5, 40); add(a, svf(noise(SR * 0.008, 2701), 2400, 0.5), 0.5); write("stone-clack.wav", fades(a, 0, 50), -6); }
