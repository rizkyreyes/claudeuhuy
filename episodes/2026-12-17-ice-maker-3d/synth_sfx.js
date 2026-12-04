// Procedural ice-maker foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, water-fill, heater-tick. New: freezer-hum, valve-buzz, freeze-crackle, motor-grind, ice-creak, ice-clink, wire-tick, ice-rattle, plastic-knock, power-down.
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
// water-fill: water rushing into the tank (low gurgle + bubbles), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 5131), t => 500 + 250 * Math.sin(2 * Math.PI * 1.3 * t), 1.2, "band");
  for (let i = 0; i < a.length; i++) a[i] = n[i]; blips(a, 30, 0, 2.9, 300, 900, 0.15, 5132, 30);
  write("water-fill.wav", fades(a, 200, 200), -12); }
// heater-tick: element warming (soft ticks + faint sizzle), 1.2 s
{ const a = len(1.2), h = svf(noise(a.length, 7141), 6000, 0.5, "high");
  for (let i = 0; i < a.length; i++) a[i] = 0.08 * h[i] * Math.min(1, i / SR * 3);
  for (const t of [0.05, 0.32, 0.51, 0.78, 1.0]) modal(a, t, 2600, METAL, 0.25, 80);
  write("heater-tick.wav", fades(a, 10, 200), -12); }
// freezer-hum: compressor hum + fan air, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 8101), 380, 0.6, "low"); let ph = 0;
  for (let i = 0; i < a.length; i++) { ph += 2 * Math.PI * 60 / SR; a[i] = 0.8 * n[i] + 0.05 * Math.sin(ph) + 0.03 * Math.sin(2 * ph); }
  write("freezer-hum.wav", fades(a, 400, 400), -23); }
// valve-buzz: solenoid valve click + 60 Hz buzz + water hiss, 1.2 s
{ const a = len(1.2), n = svf(noise(a.length, 8111), 3000, 0.5); let ph = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; ph += 2 * Math.PI * 120 / SR; a[i] = (0.25 * Math.sign(Math.sin(ph)) * 0.4 + 0.3 * n[i]) * (t < 1.0 ? 1 : 0); }
  add(a, svf(noise(SR * 0.004, 8112), 2500, 0.4), 1.2); add(a, svf(noise(SR * 0.004, 8113), 2500, 0.4), 0.8, 1.0);
  write("valve-buzz.wav", fades(a, 0, 120), -10); }
// freeze-crackle: ice forming (tiny crackles), 1.5 s
{ const a = len(1.5), r = rng(8121);
  for (let k = 0; k < 70; k++) { const t0 = 1.4 * Math.abs(r()); add(a, svf(noise(SR * 0.003, 8130 + k), 4000 + 3000 * Math.abs(r()), 0.3), 0.3 + 0.5 * Math.abs(r()), t0); }
  write("freeze-crackle.wav", fades(a, 20, 200), -10); }
// motor-grind: small geared motor turning (whine + gear teeth), 2.4 s
{ const a = len(2.4), n = svf(noise(a.length, 8141), 900, 0.7); let ph = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; ph += 2 * Math.PI * 180 / SR; a[i] = 0.3 * Math.sin(ph) * (0.7 + 0.3 * Math.sin(2 * Math.PI * 14 * t)) + 0.25 * n[i]; }
  write("motor-grind.wav", fades(a, 60, 300), -12); }
// ice-creak: ice letting go of metal (low creak + pop), 0.6 s
{ const a = len(0.6), n = svf(noise(a.length, 8151), t => 300 + 500 * t, 2.5);
  for (let i = 0; i < a.length; i++) a[i] = 0.6 * n[i] * Math.exp(-i / SR * 4);
  add(a, svf(noise(SR * 0.004, 8152), 3000, 0.4), 0.8, 0.45);
  write("ice-creak.wav", fades(a, 10, 80), -7); }
// ice-clink: cube landing on cubes (glassy clink), 0.5 s
{ const a = len(0.5); modal(a, 0, 2400, [[1, 1, 1], [2.3, 0.6, 1.5], [3.9, 0.35, 2.2], [5.7, 0.2, 3]], 0.6, 30); add(a, svf(noise(SR * 0.003, 8161), 5000, 0.4), 0.5);
  write("ice-clink.wav", fades(a, 0, 80), -6); }
// wire-tick: the shut-off arm moving (thin metal tick + switch), 0.3 s
{ const a = len(0.3); modal(a, 0.0, 3200, METAL, 0.4, 60); add(a, svf(noise(SR * 0.003, 8171), 2800, 0.4), 0.7, 0.02);
  write("wire-tick.wav", fades(a, 0, 50), -6); }
// ice-rattle: a batch of cubes tumbling into the bin, 1.6 s
{ const a = len(1.6), r = rng(8181);
  for (let k = 0; k < 18; k++) modal(a, 1.2 * Math.abs(r()), 1800 + 1400 * Math.abs(r()), [[1, 1, 1], [2.3, 0.5, 1.5], [3.9, 0.3, 2.2]], 0.3 + 0.3 * Math.abs(r()), 35);
  write("ice-rattle.wav", fades(a, 0, 200), -6); }
// plastic-knock: the scoop hits the arm, 0.4 s
{ const a = len(0.4); thump(a, 0, 220, 0.5, 28); modal(a, 0, 1100, [[1, 1, 1], [2.1, 0.4, 1.6]], 0.35, 40); add(a, svf(noise(SR * 0.006, 8191), 2000, 0.5), 0.6);
  write("plastic-knock.wav", fades(a, 0, 60), -5); }
// power-down: motor winding down + soft click, 0.7 s
{ const a = len(0.7); let ph = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; ph += 2 * Math.PI * (180 * Math.exp(-t * 4)) / SR; a[i] = 0.35 * Math.sin(ph) * Math.exp(-t * 3); }
  add(a, svf(noise(SR * 0.004, 8201), 2500, 0.4), 0.6, 0.55);
  write("power-down.wav", fades(a, 0, 80), -8); }
