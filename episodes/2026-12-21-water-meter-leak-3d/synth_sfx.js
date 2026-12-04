// Procedural water-meter foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, studio-hum, yard-air, water-drip. New: pipe-flow, meter-whir, magnet-hum, gear-click, coin-spin, tap-off, valve-clunk, toilet-trickle, leak-hiss, room-tone.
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
// room-tone: quiet house interior, 4 s (loops)
{ const a = len(4), l = svf(noise(a.length, 7201), 220, 0.7, "low"), h = svf(noise(a.length, 7202), 1800, 0.5);
  for (let i = 0; i < a.length; i++) a[i] = 0.9 * l[i] + 0.08 * h[i]; write("room-tone.wav", fades(a, 400, 400), -30); }
// pipe-flow: water rushing through a pipe, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7211), t => 700 + 150 * Math.sin(2 * Math.PI * t * 0.7), 0.35), l = svf(noise(a.length, 7212), 160, 0.6, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.5 * n[i] + 0.7 * l[i]; blips(a, 25, 0, 2.9, 500, 900, 0.12, 7213, 40); write("pipe-flow.wav", fades(a, 300, 300), -14); }
// meter-whir: the disc wobbling + water through the chamber (soft rhythmic swish), 2 s (loops)
{ const a = len(2), n = svf(noise(a.length, 7221), 1100, 0.4);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.55 + 0.45 * Math.sin(2 * Math.PI * t * 3)); }
  for (let k = 0; k < 6; k++) modal(a, k / 3, 900, METAL, 0.06, 40); write("meter-whir.wav", fades(a, 150, 150), -14); }
// magnet-hum: a soft magnetic hum + shimmer when the coupling lights up, 1.4 s
{ const a = len(1.4); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (110 + 8 * Math.sin(2 * Math.PI * t * 2)) / SR;
    a[i] = (0.6 * Math.sin(p) + 0.25 * Math.sin(2 * p) + 0.1 * Math.sin(3 * p)) * Math.sin(Math.PI * t / 1.4); }
  blips(a, 10, 0.1, 1.2, 2400, 3400, 0.05, 7231, 30); write("magnet-hum.wav", fades(a, 60, 200), -10); }
// gear-click: small plastic gear train ticking, 0.6 s
{ const a = len(0.6); for (let k = 0; k < 8; k++) { modal(a, k * 0.07, 2600 + 120 * (k % 3), METAL, 0.25, 60); add(a, svf(noise(SR * 0.003, 7241 + k), 5000, 0.3), 0.3, k * 0.07); }
  write("gear-click.wav", fades(a, 0, 80), -8); }
// coin-spin: a coin settling on a table, rattle speeding up then stop, 1.9 s
{ const a = len(1.9); let t = 0, k = 0;
  while (t < 1.75) { const gap = 0.16 * Math.exp(-1.6 * t) + 0.012; modal(a, t, 3200 + 300 * Math.sin(k), METAL, 0.22 * (0.6 + 0.4 * t / 1.75), 70); t += gap; k++; }
  thump(a, 1.76, 180, 0.3, 30); modal(a, 1.76, 2900, METAL, 0.3, 25); write("coin-spin.wav", fades(a, 10, 120), -6); }
// tap-off: faucet handle closing (squeak + stop), 0.5 s
{ const a = len(0.5); let p = 0;
  for (let i = 0; i < a.length * 0.6; i++) { const t = i / SR; p += 2 * Math.PI * (900 - 500 * t) / SR; a[i] = 0.2 * Math.sin(p) * Math.sin(Math.PI * t / 0.3); }
  thump(a, 0.3, 200, 0.4, 35); write("tap-off.wav", fades(a, 10, 80), -8); }
// valve-clunk: a ball valve lever turned 90 degrees, 0.6 s
{ const a = len(0.6); add(a, svf(noise(SR * 0.25, 7261), 1400, 0.6), 0.25, 0.0); thump(a, 0.26, 120, 0.8, 22); modal(a, 0.26, 1100, METAL, 0.35, 18); write("valve-clunk.wav", fades(a, 10, 100), -4); }
// toilet-trickle: thin water trickle into a bowl, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7271), t => 2600 + 400 * Math.sin(2 * Math.PI * t * 1.3), 0.4);
  for (let i = 0; i < a.length; i++) a[i] = 0.25 * n[i]; blips(a, 60, 0, 2.9, 1300, 2600, 0.18, 7272, 45); write("toilet-trickle.wav", fades(a, 300, 300), -16); }
// leak-hiss: pressurised water spraying into soil, 2.5 s (loops)
{ const a = len(2.5), n = svf(noise(a.length, 7281), 2200, 0.25), l = svf(noise(a.length, 7282), 300, 0.6, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.6 * n[i] + 0.5 * l[i]; blips(a, 40, 0, 2.4, 700, 1400, 0.12, 7283, 30); write("leak-hiss.wav", fades(a, 200, 300), -12); }
