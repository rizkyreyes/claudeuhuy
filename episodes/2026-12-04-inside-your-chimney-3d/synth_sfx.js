// Procedural chimney foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, room-tone, wind-outside. New: fire-crackle, rain-patter, cap-clank, crack-snap, brick-tumble, water-trickle, chimney-roar, damper-squeak, debris-tick, spark-crackle, scan-sweep.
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
// wind-outside: winter wind (slow swelling band noise), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 591), t => 500 + 250 * Math.sin(2 * Math.PI * 0.4 * t), 0.9);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.6 + 0.4 * Math.sin(2 * Math.PI * 0.33 * t)); }
  write("wind-outside.wav", fades(a, 300, 300), -16); }
// fire-crackle: wood fire in the firebox (low roar + random pops), 3 s (loops)
{ const a = len(3), lo = svf(noise(a.length, 801), 260, 0.6, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.5 * lo[i];
  const r = rng(802); for (let k = 0; k < 70; k++) { const t0 = 3 * Math.abs(r()); add(a, svf(noise(SR * 0.006, 803 + k), 1500 + 2500 * Math.abs(r()), 0.5), 0.5 + 0.5 * Math.abs(r()), t0); }
  write("fire-crackle.wav", fades(a, 250, 250), -12); }
// rain-patter: rain on a metal hood, 2.0 s
{ const a = len(2.0); add(a, svf(noise(a.length, 811), 4000, 0.9), 0.12);
  const r = rng(812); for (let k = 0; k < 260; k++) { const t0 = 1.95 * Math.abs(r()); modal(a, t0, 2500 + 2500 * Math.abs(r()), METAL, 0.06, 160); }
  write("rain-patter.wav", fades(a, 100, 250), -12); }
// cap-clank: metal cap set down on the crown, 0.7 s
{ const a = len(0.7); thump(a, 0, 110, 0.5, 18); modal(a, 0.002, 620, METAL, 0.5, 9); write("cap-clank.wav", fades(a, 0, 120), -6); }
// crack-snap: concrete / clay cracking, 0.5 s
{ const a = len(0.5); for (const t0 of [0, 0.05, 0.13]) add(a, svf(noise(SR * 0.012, 821 + t0 * 1000), 2200, 0.4), 0.9, t0);
  thump(a, 0.01, 90, 0.5, 20); write("crack-snap.wav", fades(a, 0, 100), -5); }
// brick-tumble: chunks of brick knocking on the roof, 0.9 s
{ const a = len(0.9); for (const [t0, f] of [[0, 160], [0.17, 210], [0.31, 140], [0.46, 190], [0.6, 170]]) { thump(a, t0, f, 0.6, 26); add(a, svf(noise(SR * 0.03, 831 + f), 1100, 0.6), 0.4, t0); }
  write("brick-tumble.wav", fades(a, 0, 120), -6); }
// water-trickle: water seeping into the crack, 2.0 s
{ const a = len(2.0); add(a, svf(noise(a.length, 841), 1800, 0.9), 0.08); blips(a, 45, 0, 1.9, 600, 1400, 0.3, 842, 40);
  write("water-trickle.wav", fades(a, 100, 250), -13); }
// chimney-roar: a chimney fire, low freight-train rumble with flutter, 3 s (loops)
{ const a = len(3), lo = svf(noise(a.length, 851), t => 90 + 40 * Math.sin(2 * Math.PI * 0.7 * t), 0.5, "low"), mid = svf(noise(a.length, 852), 600, 0.8);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (lo[i] + 0.35 * mid[i]) * (0.75 + 0.25 * Math.sin(2 * Math.PI * 9 * t)) + 0.1 * Math.sin(2 * Math.PI * 45 * t); }
  write("chimney-roar.wav", fades(a, 250, 250), -6); }
// damper-squeak: rusty damper plate swinging (metal squeak + clunk), 0.8 s
{ const a = len(0.8); for (let i = 0; i < a.length; i++) { const t = i / SR, f = 700 + 300 * t; a[i] = 0.25 * Math.sin(2 * Math.PI * f * t + 2 * Math.sin(2 * Math.PI * 37 * t)) * Math.min(1, t / 0.05) * Math.exp(-t * 3); }
  modal(a, 0.55, 420, METAL, 0.45, 12); thump(a, 0.55, 120, 0.4, 20); write("damper-squeak.wav", fades(a, 0, 100), -7); }
// debris-tick: small debris landing on the brick ledge, 0.5 s
{ const a = len(0.5); for (const t0 of [0, 0.08, 0.19, 0.27]) { add(a, svf(noise(SR * 0.006, 861 + t0 * 1000), 2600, 0.5), 0.8, t0); thump(a, t0, 260, 0.2, 40); }
  write("debris-tick.wav", fades(a, 0, 80), -9); }
// spark-crackle: sparks hissing up out of the flue, 1.5 s
{ const a = len(1.5); add(a, svf(noise(a.length, 871), 5000, 0.8), 0.15);
  const r = rng(872); for (let k = 0; k < 90; k++) add(a, svf(noise(SR * 0.003, 873 + k), 4000 + 3000 * Math.abs(r()), 0.5), 0.6, 1.45 * Math.abs(r()));
  write("spark-crackle.wav", fades(a, 50, 250), -10); }
// scan-sweep: inspection light sweeping down (falling sine + shimmer), 1.6 s
{ const a = len(1.6); let ph = 0; for (let i = 0; i < a.length; i++) { const t = i / SR, f = 1400 - 700 * t / 1.6; ph += 2 * Math.PI * f / SR; a[i] = 0.3 * Math.sin(ph) * Math.sin(Math.PI * t / 1.6) + 0.08 * Math.sin(3 * ph); }
  write("scan-sweep.wav", fades(a, 50, 200), -12); }
