// Procedural plumbing-vent foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, bath-room-tone. New: roof-wind, toilet-flush, pipe-rush, trap-slurp, drain-gurgle, gas-hiss, ice-patter, air-rush.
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
// bath-room-tone: small tiled room (bright air + faint fan), 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 6101), 900, 0.7, "low"), h = svf(noise(a.length, 6102), 4000, 0.6);
  for (let i = 0; i < a.length; i++) a[i] = 0.8 * n[i] + 0.12 * h[i]; write("bath-room-tone.wav", fades(a, 400, 400), -26); }
// roof-wind: outdoor wind over the roof (slow gusts), 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 7101), t => 300 + 250 * Math.sin(2 * Math.PI * t / 4), 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.6 + 0.4 * Math.sin(2 * Math.PI * t / 4 + 1)); }
  write("roof-wind.wav", fades(a, 400, 400), -18); }
// toilet-flush: valve thunk + rushing water swirl, 2.6 s
{ const a = len(2.6), n = svf(noise(a.length, 7111), t => 900 + 600 * Math.sin(2 * Math.PI * t * 1.3), 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t / 0.15) * Math.exp(-Math.max(0, t - 1.2) * 1.6); }
  thump(a, 0, 90, 0.5, 25); blips(a, 14, 0.8, 2.4, 300, 900, 0.18, 7112, 25); write("toilet-flush.wav", fades(a, 0, 200), -4); }
// pipe-rush: a slug of water rushing down a drain pipe (falling band noise + hollow body), 1.8 s
{ const a = len(1.8), n = svf(noise(a.length, 7121), t => 1400 - 900 * Math.min(1, t / 1.6), 0.45); let ph = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; ph += 2 * Math.PI * 110 / SR; a[i] = (n[i] + 0.15 * Math.sin(ph)) * Math.sin(Math.PI * Math.min(1, t / 1.8)); }
  write("pipe-rush.wav", fades(a, 30, 200), -5); }
// trap-slurp: the trap water sucked out (slurp + gulp), 1.3 s
{ const a = len(1.3), n = svf(noise(a.length, 7131), t => 600 + 1800 * Math.min(1, t / 0.9), 0.3);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * Math.min(1, t / 1.0)) * (t < 1.0 ? 1 : 0); }
  thump(a, 1.0, 75, 0.6, 18); blips(a, 6, 0.1, 0.9, 200, 500, 0.3, 7132, 20); write("trap-slurp.wav", fades(a, 10, 120), -4); }
// drain-gurgle: air bubbling through the trap water, 1.8 s
{ const a = len(1.8); blips(a, 26, 0.0, 1.7, 160, 520, 0.6, 7141, 18); add(a, svf(noise(a.length, 7142), 400, 0.6, "low"), 0.15);
  write("drain-gurgle.wav", fades(a, 20, 200), -4); }
// gas-hiss: soft gas seeping (high band noise swell), 1.6 s
{ const a = len(1.6), n = svf(noise(a.length, 7151), 5200, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * Math.min(1, t / 1.6)); }
  write("gas-hiss.wav", fades(a, 50, 200), -16); }
// ice-patter: ice bits + leaves landing on the pipe and the roof, 1.5 s
{ const a = len(1.5), r = rng(7161);
  for (let k = 0; k < 11; k++) { const t0 = 0.05 + 1.2 * Math.abs(r()); add(a, svf(noise(SR * 0.006, 7162 + k), 2600 + 1400 * Math.abs(r()), 0.35), 0.4 + 0.6 * Math.abs(r()), t0);
    modal(a, t0, 1900 + 900 * Math.abs(r()), [[1, 1, 1], [2.4, 0.4, 1.8]], 0.06, 60); }
  write("ice-patter.wav", fades(a, 0, 120), -6); }
// air-rush: air pulled down the vent (rising breathy whoosh), 1.5 s
{ const a = len(1.5), n = svf(noise(a.length, 7171), t => 500 + 1500 * Math.min(1, t / 1.2), 0.6);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * Math.min(1, t / 1.5)); }
  write("air-rush.wav", fades(a, 30, 200), -8); }
