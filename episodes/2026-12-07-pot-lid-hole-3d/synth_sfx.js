// Procedural pot-lid foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, room-tone. New: boil-bubble, steam-hiss, lid-clank, lid-rattle, burner-whoosh, pasta-splash, plug-thunk, valve-jiggle, thermo-clatter, lock-click.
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
// gurgle-ish bubbles: n short rising blips scattered over dur
function blips(a, n, t0, t1, f0, f1, amp, seed, decay = 28) {
  const r = rng(seed);
  for (let k = 0; k < n; k++) { const ts = t0 + (t1 - t0) * Math.abs(r()), f = f0 + (f1 - f0) * Math.abs(r()), i0 = Math.round(ts * SR);
    for (let i = i0; i < a.length && i < i0 + SR * 0.12; i++) { const t = (i - i0) / SR; a[i] += amp * Math.sin(2 * Math.PI * f * (1 + 2.2 * t) * t) * Math.exp(-t * decay); } }
}
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// room-tone: quiet hallway (low air + faint hum), 3 s (loops)
{ const a = len(3), lo = svf(noise(a.length, 9051), 300, 0.4, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = lo[i] + 0.05 * Math.sin(2 * Math.PI * 120 * t); }
  write("room-tone.wav", fades(a, 300, 300), -20); }
const GLASS = [[1, 1, 1], [2.32, 0.6, 1.4], [4.25, 0.35, 2.0], [6.8, 0.2, 2.8]];
// boil-bubble: rolling boil (many low blips + soft rumble), 3 s (loops)
{ const a = len(3); blips(a, 160, 0, 2.9, 180, 520, 0.25, 301, 34);
  const lo = svf(noise(a.length, 302), 140, 0.5, "low"); for (let i = 0; i < a.length; i++) a[i] += 0.6 * lo[i];
  write("boil-bubble.wav", fades(a, 200, 200), -12); }
// steam-hiss: steam escaping (band noise with a soft attack), 1.5 s
{ const a = len(1.5), h = svf(noise(a.length, 311), 5200, 0.7);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = h[i] * Math.min(1, t / 0.05) * (0.7 + 0.3 * Math.sin(2 * Math.PI * 5 * t)) * Math.exp(-t * 1.3); }
  write("steam-hiss.wav", fades(a, 10, 250), -8); }
// lid-clank: glass lid with a steel rim dropping onto the pot, 0.5 s
{ const a = len(0.5); add(a, svf(noise(SR * 0.01, 321), 3000, 0.5), 0.9); modal(a, 0, 1150, METAL, 0.35, 22); modal(a, 0.002, 2600, GLASS, 0.18, 30);
  thump(a, 0, 120, 0.4, 35); write("lid-clank.wav", fades(a, 0, 80), -3); }
// lid-rattle: quick chatter of the lid on the rim, 1.2 s
{ const a = len(1.2); const r = rng(331);
  for (let k = 0; k < 14; k++) { const t0 = 0.02 + k * 0.08 + 0.015 * r(); modal(a, t0, 1100 + 120 * r(), METAL, 0.25 * (1 - k / 18), 45); add(a, svf(noise(SR * 0.004, 340 + k), 3500, 0.5), 0.4, t0); }
  write("lid-rattle.wav", fades(a, 0, 120), -4); }
// burner-whoosh: gas burner catching, 0.9 s
{ const a = len(0.9), n = svf(noise(a.length, 351), t => 300 + 1600 * Math.min(1, t / 0.15), 0.8);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t / 0.03) * Math.exp(-t * 3); }
  add(a, svf(noise(SR * 0.006, 352), 4000, 0.4), 0.8); write("burner-whoosh.wav", fades(a, 0, 200), -5); }
// pasta-splash: a handful of pasta into boiling water, 0.7 s
{ const a = len(0.7); const r = rng(361);
  for (let k = 0; k < 9; k++) { const t0 = 0.03 * k + 0.02 * Math.abs(r()); add(a, svf(noise(SR * 0.05, 370 + k), 1400 + 900 * Math.abs(r()), 0.6), 0.5, t0); }
  blips(a, 30, 0.05, 0.6, 400, 1100, 0.3, 362, 40); write("pasta-splash.wav", fades(a, 0, 150), -5); }
// plug-thunk: rubber plug pushed into the hole, 0.4 s
{ const a = len(0.4); thump(a, 0, 160, 1, 28); add(a, svf(noise(SR * 0.02, 381), 900, 0.5), 0.5); write("plug-thunk.wav", fades(a, 0, 80), -3); }
// valve-jiggle: pressure-cooker weight rocking + hiss, 1.5 s
{ const a = len(1.5), h = svf(noise(a.length, 391), 4800, 0.7);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.5 * h[i] * Math.min(1, t / 0.1); }
  for (let k = 0; k < 16; k++) modal(a, 0.05 + k * 0.09, 2100, METAL, 0.12, 60); write("valve-jiggle.wav", fades(a, 20, 250), -6); }
// thermo-clatter: a metal probe thermometer landing on the cooktop glass, 0.7 s
{ const a = len(0.7); modal(a, 0, 2400, METAL, 0.3, 30); modal(a, 0.09, 2700, METAL, 0.18, 34); modal(a, 0.16, 2300, METAL, 0.1, 40);
  add(a, svf(noise(SR * 0.005, 401), 5000, 0.5), 0.6); write("thermo-clatter.wav", fades(a, 0, 120), -4); }
// lock-click: pressure-cooker lid tabs locking, 0.3 s
{ const a = len(0.3); add(a, svf(noise(SR * 0.006, 411), 3200, 0.5), 1); modal(a, 0.001, 1700, METAL, 0.3, 50); modal(a, 0.06, 1900, METAL, 0.25, 55);
  write("lock-click.wav", fades(a, 0, 60), -4); }
