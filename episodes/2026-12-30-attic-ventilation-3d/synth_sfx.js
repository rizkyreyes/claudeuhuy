// Procedural attic-ventilation foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, room-air. New: winter-wind, ice-crackle, air-flow, saw-buzz, cap-thunk, shower-hiss, pot-bubble, drip, seal-pop, insul-squish, baffle-slide, louver-clack, ice-crack, snow-thump, trickle, heat-hum.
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
// room-air: quiet living-room tone (fridge-like low hum + air), 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 7101), 700, 0.5), l = svf(noise(a.length, 7102), 140, 0.7, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 60 / SR; a[i] = 0.25 * n[i] + 0.8 * l[i] + 0.03 * Math.sin(p); }
  write("room-air.wav", fades(a, 400, 400), -28); }
// winter-wind: soft outdoor wind with slow gusts, 4 s (loops)
{ const a = len(4), n = noise(a.length, 9001); const w = svf(n, t => 380 + 260 * Math.sin(2 * Math.PI * t / 4) ** 2, 0.35);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = w[i] * (0.55 + 0.45 * Math.sin(2 * Math.PI * t / 4) ** 2); }
  write("winter-wind.wav", fades(a, 400, 400), -22); }
// ice-crackle: frost / ice forming, many tiny bright ticks, 1.2 s
{ const a = len(1.2), r = rng(9101);
  for (let k = 0; k < 70; k++) { const t0 = 1.1 * Math.abs(r()) ** 0.8, i0 = Math.round(t0 * SR), f = 2500 + 4000 * Math.abs(r());
    for (let i = i0; i < a.length && i < i0 + 600; i++) { const t = (i - i0) / SR; a[i] += (0.3 + 0.7 * Math.abs(r())) * Math.sin(2 * Math.PI * f * t) * Math.exp(-t * 900); } }
  add(a, svf(noise(a.length, 9102), 5000, 0.4, "high"), 0.05); write("ice-crackle.wav", fades(a, 5, 120), -6); }
// air-flow: airy band noise swell for moving air, 2.5 s
{ const a = len(2.5), n = svf(noise(a.length, 9201), t => 600 + 900 * Math.sin(Math.PI * t / 2.5), 0.3);
  for (let i = 0; i < a.length; i++) a[i] = n[i] * Math.sin(Math.PI * i / a.length); write("air-flow.wav", a, -10); }
// saw-buzz: short circular-saw cut for the ridge slot, 0.7 s
{ const a = len(0.7); let p = 0; const n = svf(noise(a.length, 9301), 3000, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (180 + 40 * Math.sin(t * 30)) / SR; a[i] = (0.6 * Math.sign(Math.sin(p)) * 0.4 + 0.5 * n[i]) * Math.min(1, t * 20) * Math.min(1, (0.7 - t) * 8); }
  write("saw-buzz.wav", svf(a, 2200, 0.6), -8); }
// cap-thunk: ridge cap lands (wood + shingle thud), 0.6 s
{ const a = len(0.6); thump(a, 0, 90, 1, 14); add(a, svf(noise(3000, 9401), 900, 0.7), 0.5); modal(a, 0, 210, [[1, 1, 1], [2.3, 0.4, 1.8]], 0.3, 25); write("cap-thunk.wav", fades(a, 0, 60), -4); }
// shower-hiss: running shower, 3 s
{ const a = len(3), n = svf(noise(a.length, 9501), 4200, 0.5), d = svf(noise(a.length, 9502), 900, 0.8);
  for (let i = 0; i < a.length; i++) a[i] = 0.8 * n[i] + 0.3 * d[i]; write("shower-hiss.wav", fades(a, 300, 500), -16); }
// pot-bubble: simmering pot, 3 s
{ const a = len(3); blips(a, 70, 0, 2.9, 260, 700, 0.5, 9601, 40); add(a, svf(noise(a.length, 9602), 500, 0.6, "low"), 0.15); write("pot-bubble.wav", fades(a, 200, 400), -12); }
// drip: single water drop, 0.3 s
{ const a = len(0.3); let p = 0; for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (900 + 2200 * t) / SR; a[i] = Math.sin(p) * Math.exp(-t * 30); }
  write("drip.wav", fades(a, 1, 40), -6); }
// seal-pop: foam/caulk seal snapping on, 0.3 s
{ const a = len(0.3); thump(a, 0, 160, 0.8, 30); add(a, svf(noise(2000, 9701), 1800, 0.5), 0.4); write("seal-pop.wav", fades(a, 0, 40), -5); }
// insul-squish: soft fibrous squash, 0.7 s
{ const a = len(0.7), n = svf(noise(a.length, 9801), t => 1500 - 1100 * t, 0.6); for (let i = 0; i < a.length; i++) a[i] = n[i] * Math.sin(Math.PI * i / a.length) ** 0.7; write("insul-squish.wav", a, -8); }
// baffle-slide: plastic sheet sliding into place, 0.6 s
{ const a = len(0.6), n = svf(noise(a.length, 9901), t => 1200 + 2200 * t, 0.25); for (let i = 0; i < a.length; i++) a[i] = n[i] * Math.min(1, i / (SR * 0.05)) * Math.exp(-(((i / SR) - 0.3) ** 2) * 12);
  modal(a, 0.52, 700, [[1, 1, 1], [2.1, 0.4, 2]], 0.4, 40); write("baffle-slide.wav", fades(a, 5, 40), -6); }
// louver-clack: gable louvers flip open, 0.5 s
{ const a = len(0.5); [0, 0.05, 0.1, 0.15, 0.2].forEach((t, k) => modal(a, t, 900 + 60 * k, METAL, 0.35, 70)); write("louver-clack.wav", fades(a, 0, 60), -5); }
// ice-crack: ice dam crack + chunk thud, 0.9 s
{ const a = len(0.9); add(a, svf(noise(5000, 9951), 3500, 0.3, "high"), 0.9); thump(a, 0.08, 70, 0.8, 9); modal(a, 0, 1800, [[1, 1, 1], [2.9, 0.5, 2]], 0.3, 40); write("ice-crack.wav", fades(a, 0, 120), -4); }
// snow-thump: soft snow load landing, 0.5 s
{ const a = len(0.5); thump(a, 0, 60, 0.7, 12); add(a, svf(noise(a.length, 9961), 700, 0.6, "low"), 0.6); write("snow-thump.wav", fades(a, 0, 120), -6); }
// trickle: water running under the shingles, 2.5 s
{ const a = len(2.5); blips(a, 120, 0, 2.4, 1200, 2600, 0.35, 9971, 60); add(a, svf(noise(a.length, 9972), 2000, 0.5), 0.12); write("trickle.wav", fades(a, 200, 400), -12); }
// heat-hum: low warm hum under the warm-roof beat, 3 s
{ const a = len(3); let p = 0; const n = svf(noise(a.length, 9981), 200, 0.6, "low");
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 70 / SR; a[i] = 0.25 * Math.sin(p) + 0.1 * Math.sin(2 * p) + 0.7 * n[i]; } write("heat-hum.wav", fades(a, 300, 400), -20); }
