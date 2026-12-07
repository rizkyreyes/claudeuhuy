// Procedural hot-water foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, studio-hum, room-tone, contact-tick, knob-detent. New: shower-spray, pipe-rush, jug-thud, pump-hum, faucet-run, button-beep, water-gurgle.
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
// contact-tick: the valve closing, 0.15 s
{ const a = len(0.15); add(a, svf(noise(SR * 0.0015, 12051), 7000, 0.3), 1.0); modal(a, 0.0005, 3100, METAL, 0.2, 110); write("contact-tick.wav", fades(a, 0, 30), -9); }
// knob-detent: timer dial / shower knob, 0.3 s
{ const a = len(0.3); [0, 0.07].forEach((t, k) => { add(a, svf(noise(SR * 0.004, 12041 + k), 2600, 0.35), 0.8 - 0.3 * k, t); modal(a, t + 0.001, 900, WOOD, 0.3, 60); });
  write("knob-detent.wav", fades(a, 0, 60), -7); }
// shower-spray: shower water on tile, 2.0 s (loops)
{ const a = len(2.0), n = svf(noise(a.length, 14001), 3800, 0.3), l = svf(noise(a.length, 14002), 600, 0.5, "low");
  blips(a, 160, 0, 1.95, 1500, 4500, 0.06, 14003, 180);
  for (let i = 0; i < a.length; i++) a[i] += 0.7 * n[i] + 0.3 * l[i]; write("shower-spray.wav", fades(a, 150, 250), -14); }
// pipe-rush: water moving through a pipe in the wall, 1.6 s (loops)
{ const a = len(1.6), n = svf(noise(a.length, 14011), t => 500 + 200 * Math.sin(2 * Math.PI * 1.3 * t), 0.4, "low"), h = svf(noise(a.length, 14012), 1800, 0.5);
  for (let i = 0; i < a.length; i++) a[i] = 0.85 * n[i] + 0.15 * h[i]; blips(a, 10, 0, 1.5, 200, 500, 0.15, 14013, 20); write("pipe-rush.wav", fades(a, 150, 250), -15); }
// jug-thud: a plastic gallon jug landing, 0.5 s
{ const a = len(0.5); add(a, svf(noise(SR * 0.008, 14021), 1200, 0.4), 0.8); modal(a, 0.001, 180, [[1, 1, 1], [2.1, 0.4, 1.6], [3.7, 0.2, 2.4]], 0.6, 16); thump(a, 0.001, 70, 0.5, 14);
  blips(a, 6, 0.02, 0.2, 250, 450, 0.2, 14022, 25); write("jug-thud.wav", fades(a, 0, 120), -6); }
// pump-hum: a small circulator pump running, 3.0 s (loops)
{ const a = len(3.0), n = svf(noise(a.length, 14031), 400, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 120 / SR; a[i] = 0.35 * Math.sin(p) + 0.15 * Math.sin(2 * p) + 0.05 * Math.sin(5 * p) + 0.45 * n[i]; } write("pump-hum.wav", fades(a, 200, 300), -18); }
// faucet-run: tap water into a basin, 2.0 s (loops)
{ const a = len(2.0), n = svf(noise(a.length, 14041), 2200, 0.35); blips(a, 70, 0, 1.95, 700, 2200, 0.1, 14042, 60);
  for (let i = 0; i < a.length; i++) a[i] += 0.6 * n[i]; write("faucet-run.wav", fades(a, 80, 250), -14); }
// button-beep: a soft two-tone beep, 0.35 s
{ const a = len(0.35); [[0, 1320], [0.12, 1760]].forEach(([t, f]) => { const i0 = Math.round(t * SR);
  for (let i = i0; i < i0 + SR * 0.1 && i < a.length; i++) { const u = (i - i0) / SR; a[i] += 0.5 * Math.sin(2 * Math.PI * f * u) * Math.min(1, u / 0.005) * Math.exp(-u * 18); } });
  write("button-beep.wav", fades(a, 2, 60), -10); }
// water-gurgle: cold slug pushed out of a pipe, 1.2 s
{ const a = len(1.2); blips(a, 26, 0, 1.0, 160, 480, 0.4, 14051, 16); add(a, svf(noise(a.length, 14052), 450, 0.5, "low"), 0.3); write("water-gurgle.wav", fades(a, 30, 250), -10); }
// studio-hum: dark studio bed for the macro sets, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 8111), 260, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 55 / SR; a[i] = 0.7 * n[i] + 0.08 * Math.sin(p) + 0.04 * Math.sin(3 * p); }
  write("studio-hum.wav", fades(a, 400, 400), -26); }
// room-tone: quiet kitchen, 4 s (loops)
{ const a = len(4), l = svf(noise(a.length, 7201), 220, 0.7, "low"), h = svf(noise(a.length, 7202), 1800, 0.5);
  for (let i = 0; i < a.length; i++) a[i] = 0.9 * l[i] + 0.08 * h[i]; write("room-tone.wav", fades(a, 400, 400), -30); }
// mains-hum: quiet 60 Hz hum bed inside the module, 3 s (loops)
