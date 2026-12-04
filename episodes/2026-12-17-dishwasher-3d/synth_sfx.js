// Procedural dishwasher foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, water-fill, faucet-run. New: kitchen-hum, wash-spray, pump-whir, drain-gurgle, heater-tick, lid-snap, tablet-clack, enzyme-snip, jug-pop, filter-twist, food-squelch.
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
// faucet-run: tap water stream into a sink, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 5141), 2600, 0.5);
  for (let i = 0; i < a.length; i++) a[i] = n[i] * (0.85 + 0.15 * Math.sin(2 * Math.PI * 9 * i / SR)); blips(a, 25, 0, 2.9, 900, 2000, 0.12, 5142, 50);
  write("faucet-run.wav", fades(a, 150, 250), -12); }
// kitchen-hum: quiet kitchen room tone + fridge hum, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 7101), 320, 0.6, "low"); let ph = 0;
  for (let i = 0; i < a.length; i++) { ph += 2 * Math.PI * 120 / SR; a[i] = 0.85 * n[i] + 0.025 * Math.sin(ph); }
  write("kitchen-hum.wav", fades(a, 400, 400), -25); }
// wash-spray: water jets drumming on dishes inside a closed tub (swishing band noise with a slow sweep = the arm passing), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7111), t => 1400 + 700 * Math.sin(2 * Math.PI * 0.67 * t), 0.7), h = svf(noise(a.length, 7112), 4200, 0.5, "high");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.75 + 0.25 * Math.sin(2 * Math.PI * 0.67 * t)) + 0.18 * h[i]; }
  blips(a, 40, 0, 3, 600, 1400, 0.05, 7113, 60);
  write("wash-spray.wav", fades(a, 200, 200), -12); }
// pump-whir: circulation pump spinning up (motor whine rising + water rush), 1.5 s
{ const a = len(1.5), n = svf(noise(a.length, 7121), 700, 0.6); let ph = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR, f = 90 + 140 * Math.min(1, t / 0.5); ph += 2 * Math.PI * f / SR;
    a[i] = (0.35 * Math.sin(ph) + 0.12 * Math.sin(3 * ph)) * Math.min(1, t / 0.1) + 0.5 * n[i] * Math.min(1, t / 0.4); }
  write("pump-whir.wav", fades(a, 10, 300), -9); }
// drain-gurgle: water pushed out the hose (low glugs + bubbles), 2.2 s
{ const a = len(2.2), n = svf(noise(a.length, 7131), t => 300 + 200 * Math.sin(2 * Math.PI * 3.1 * t), 1.4);
  for (let i = 0; i < a.length; i++) a[i] = 0.8 * n[i];
  blips(a, 30, 0, 2.1, 180, 420, 0.35, 7132, 22);
  write("drain-gurgle.wav", fades(a, 40, 400), -9); }
// heater-tick: element warming (soft ticks + faint sizzle), 1.2 s
{ const a = len(1.2), h = svf(noise(a.length, 7141), 6000, 0.5, "high");
  for (let i = 0; i < a.length; i++) a[i] = 0.08 * h[i] * Math.min(1, i / SR * 3);
  for (const t of [0.05, 0.32, 0.51, 0.78, 1.0]) modal(a, t, 2600, METAL, 0.25, 80);
  write("heater-tick.wav", fades(a, 10, 200), -12); }
// lid-snap: detergent cup lid springing open (plastic snap + spring), 0.35 s
{ const a = len(0.35); add(a, svf(noise(SR * 0.006, 7151), 2600, 0.4), 1.0); modal(a, 0.003, 950, [[1, 1, 1], [2.3, 0.5, 1.5], [4.1, 0.25, 2.2]], 0.5, 35);
  write("lid-snap.wav", fades(a, 0, 60), -4); }
// tablet-clack: tablet hits the tub floor (dull plastic clack + small bounce), 0.4 s
{ const a = len(0.4); thump(a, 0, 180, 0.6, 30); modal(a, 0.0, 1300, METAL, 0.2, 60); modal(a, 0.14, 1300, METAL, 0.08, 70);
  add(a, svf(noise(SR * 0.01, 7161), 1800, 0.5), 0.5);
  write("tablet-clack.wav", fades(a, 0, 60), -5); }
// enzyme-snip: tiny bright snip (a link breaking), 0.25 s
{ const a = len(0.25); add(a, svf(noise(SR * 0.003, 7171), 5200, 0.4), 0.6);
  const i0 = 0; for (let i = i0; i < a.length; i++) { const t = i / SR; a[i] += 0.4 * Math.sin(2 * Math.PI * 2200 * (1 + 1.5 * t) * t) * Math.exp(-t * 40); }
  write("enzyme-snip.wav", fades(a, 0, 40), -8); }
// jug-pop: hollow plastic jug set down (low hollow boom + plastic tap), 0.3 s
{ const a = len(0.3); thump(a, 0, 140, 0.7, 18); modal(a, 0.0, 700, [[1, 1, 1], [1.9, 0.4, 1.4]], 0.25, 30);
  write("jug-pop.wav", fades(a, 0, 60), -6); }
// filter-twist: plastic filter turned out of its seat (ratchet clicks + scrape), 0.7 s
{ const a = len(0.7), n = svf(noise(a.length, 7181), 1500, 0.8);
  for (let i = 0; i < a.length; i++) a[i] = 0.25 * n[i];
  for (let k = 0; k < 7; k++) add(a, svf(noise(SR * 0.004, 7190 + k), 3000, 0.4), 0.7, 0.05 + 0.08 * k);
  write("filter-twist.wav", fades(a, 20, 120), -7); }
// food-squelch: wet bits splatting onto a plate, 0.6 s
{ const a = len(0.6), n = svf(noise(a.length, 7201), t => 900 - 600 * Math.min(1, t * 3), 1.2, "band");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.exp(-t * 7); }
  blips(a, 10, 0, 0.4, 250, 600, 0.3, 7202, 35);
  write("food-squelch.wav", fades(a, 5, 120), -7); }
