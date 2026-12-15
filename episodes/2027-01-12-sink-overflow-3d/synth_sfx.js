// Procedural water / bathroom foley for sink-overflow-3d (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// adapted from knob-and-tube-3d + cast-iron-drain-rot-3d + p-trap synth_sfx.js; kept: deny-thud, studio-hum, water-drip, splash, slime-squelch,
// switch-click (stopper). New: water-fill, water-pour, drain-gurgle, air-whoosh, water-roar, timer-tick, faucet-run, rubber-crack, sniff-whoosh.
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
const WOOD = [[1, 1, 1], [2.3, 0.45, 1.8], [3.9, 0.25, 2.6], [6.1, 0.1, 3.5]];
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
// studio-hum: quiet bathroom room tone, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 8111), 260, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 55 / SR; a[i] = 0.7 * n[i] + 0.05 * Math.sin(p) + 0.03 * Math.sin(3 * p); }
  write("studio-hum.wav", fades(a, 400, 400), -26); }
// water-drip: a single drop, 0.3 s
{ const a = len(0.3); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (900 + 1600 * Math.exp(-t * 40)) / SR; a[i] = Math.sin(p) * Math.exp(-t * 28); } write("water-drip.wav", fades(a, 1, 60), -10); }
// splash: water hitting the floor / brimming over, 0.7 s
{ const a = len(0.7); add(a, svf(noise(a.length, 3301), 2600, 0.5), 0.8); thump(a, 0, 140, 0.4, 25); blips(a, 30, 0.02, 0.5, 900, 2400, 0.35, 3302, 55);
  for (let i = 0; i < a.length; i++) a[i] *= Math.exp(-i / SR * 6); write("splash.wav", fades(a, 2, 150), -6); }
// slime-squelch: gunk in the channel, 0.8 s
{ const a = len(0.8), n = svf(noise(a.length, 30301), t => 300 + 500 * Math.sin(Math.PI * t / 0.8), 0.4); blips(a, 8, 0.05, 0.6, 150, 380, 0.4, 30302, 18);
  for (let i = 0; i < a.length; i++) a[i] += 0.5 * n[i] * Math.sin(Math.PI * i / a.length); write("slime-squelch.wav", fades(a, 20, 150), -8); }
// switch-click: the pop-up stopper seating, 0.15 s
{ const a = len(0.15); modal(a, 0, 2400, [[1, 1, 1], [2.3, 0.5, 2]], 0.6, 80); add(a, svf(noise(400, 30401), 4000, 0.4), 0.5); write("switch-click.wav", fades(a, 0, 30), -6); }
// faucet-run: tap water falling into a basin, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 51), 2600, 0.5), lo = svf(noise(a.length, 52), 500, 0.4);
  for (let i = 0; i < a.length; i++) a[i] = 0.5 * n[i] + 0.35 * lo[i];
  blips(a, 40, 0.1, 3.8, 700, 1600, 0.06, 53, 45); write("faucet-run.wav", fades(a, 120, 300), -12); }
// water-fill: basin filling, the pitch of the stream rises as the water gets deeper, 3 s
{ const a = len(3), n = svf(noise(a.length, 61), t => 500 + 700 * t / 3, 0.25), h = svf(noise(a.length, 62), 2400, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.55 * n[i] + 0.25 * h[i] * Math.min(1, t / 0.2); }
  blips(a, 50, 0.05, 2.9, 400, 1300, 0.08, 63, 40); write("water-fill.wav", fades(a, 80, 300), -11); }
// water-pour: a ribbon of water pouring into the hole and down the channel, 1.5 s
{ const a = len(1.5), n = svf(noise(a.length, 71), t => 900 - 400 * t / 1.5, 0.3);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.6 * n[i] * Math.sin(Math.PI * Math.min(1, t / 1.5)) ** 0.4; }
  blips(a, 36, 0.05, 1.4, 250, 700, 0.3, 72, 24); write("water-pour.wav", fades(a, 30, 200), -8); }
// drain-gurgle: sink draining, glugs, 2.5 s
{ const a = len(2.5), n = svf(noise(a.length, 54), 700, 0.4);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.35 * n[i] * Math.sin(Math.PI * Math.min(1, t / 2.5)); }
  blips(a, 26, 0.05, 2.3, 160, 420, 0.35, 55, 22); write("drain-gurgle.wav", fades(a, 30, 300), -9); }
// air-whoosh: air drawn in through the overflow hole, 1.2 s
{ const a = len(1.2), n = svf(noise(a.length, 81), t => 400 + 1400 * Math.sin(Math.PI * t / 1.2), 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * t / 1.2) ** 1.5; } write("air-whoosh.wav", fades(a, 20, 150), -8); }
// sniff-whoosh: a short nasal sniff-like breath for the smell beats, 0.6 s
{ const a = len(0.6), n = svf(noise(a.length, 91), t => 1800 + 1500 * t, 0.6);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (t < 0.25 ? Math.sin(Math.PI * t / 0.25) : 0.6 * Math.sin(Math.PI * Math.min(1, (t - 0.28) / 0.3))); }
  write("sniff-whoosh.wav", fades(a, 10, 100), -10); }
// water-roar: faucet on full blast, 3 s (loops)
{ const a = len(3), lo = svf(noise(a.length, 101), 380, 0.4, "low"), mid = svf(noise(a.length, 102), 1300, 0.4), hi = svf(noise(a.length, 103), 4200, 0.5);
  for (let i = 0; i < a.length; i++) a[i] = 0.7 * lo[i] + 0.5 * mid[i] + 0.25 * hi[i];
  blips(a, 80, 0, 2.9, 500, 1800, 0.08, 104, 40); write("water-roar.wav", fades(a, 150, 300), -9); }
// timer-tick: a dry clock tick for the draining timer ring, 0.12 s
{ const a = len(0.12); modal(a, 0, 3400, [[1, 1, 1], [2.6, 0.4, 2]], 0.6, 110); add(a, svf(noise(300, 111), 5000, 0.4), 0.4); write("timer-tick.wav", fades(a, 0, 20), -8); }
// rubber-crack: an old gasket splitting, 0.5 s
{ const a = len(0.5); add(a, svf(noise(SR * 0.05, 121), 1200, 0.4), 0.8); thump(a, 0.0, 120, 0.5, 30); add(a, svf(noise(SR * 0.04, 122), 900, 0.4), 0.5, 0.08);
  write("rubber-crack.wav", fades(a, 0, 120), -6); }
