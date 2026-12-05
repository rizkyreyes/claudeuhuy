// Procedural downspout-drain foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept from french-drain: deny-thud, studio-hum, yard-air, water-drip, room-tone, pipe-flow, rain-patter, shovel-dig, pipe-thud, wall-seep, gravel-seep. New: cap-pop, cap-shut, water-splash, lawn-spray, leaf-rustle, gutter-gurgle, plastic-clunk.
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
// rain-patter: light rain on a roof and wires, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7151), 3500, 0.7); for (let i = 0; i < a.length; i++) a[i] = 0.35 * n[i];
  blips(a, 70, 0, 2.9, 1800, 3200, 0.25, 7152, 60); write("rain-patter.wav", fades(a, 300, 300), -16); }
// sheet-unroll: a roll of membrane unrolling (paper rustle sweep), 1.2 s
{ const a = len(1.2), n = svf(noise(a.length, 6121), t => 1500 + 1200 * t, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.6 + 0.4 * Math.sin(2 * Math.PI * t * 17)) * Math.sin(Math.PI * t / 1.2); } write("sheet-unroll.wav", fades(a, 20, 150), -9); }
// shovel-dig: a spade biting into soil + soil tossed, 1.4 s
{ const a = len(1.4); for (const t0 of [0.0, 0.7]) { add(a, svf(noise(SR * 0.12, 7301 + t0 * 10), 1400, 0.6), 0.6, t0); thump(a, t0 + 0.02, 140, 0.35, 25);
    add(a, svf(noise(SR * 0.3, 7311 + t0 * 10), 700, 0.5), 0.35, t0 + 0.25); } write("shovel-dig.wav", fades(a, 0, 120), -5); }
// gravel-pour: washed stone poured into a trench, 2 s
{ const a = len(2), n = svf(noise(a.length, 7321), 2400, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.4 * n[i] * Math.sin(Math.PI * Math.min(1, t / 1.9)); }
  const r = rng(7322); for (let k = 0; k < 120; k++) modal(a, 0.05 + 1.8 * Math.abs(r()), 1800 + 1400 * Math.abs(r()), [[1, 1, 1], [2.3, 0.4, 2]], 0.12, 90);
  write("gravel-pour.wav", fades(a, 30, 200), -5); }
// pipe-thud: a plastic drain pipe dropped into the trench, 0.6 s
{ const a = len(0.6); thump(a, 0, 110, 0.8, 16); modal(a, 0, 420, [[1, 1, 1], [2.6, 0.5, 1.5], [4.1, 0.2, 2.5]], 0.35, 14); add(a, svf(noise(SR * 0.05, 7331), 900, 0.5), 0.4); write("pipe-thud.wav", fades(a, 0, 100), -4); }
// gravel-seep: water trickling down through stone, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7341), t => 1700 + 300 * Math.sin(2 * Math.PI * t * 0.9), 0.45);
  for (let i = 0; i < a.length; i++) a[i] = 0.22 * n[i]; blips(a, 90, 0, 2.9, 900, 2100, 0.16, 7342, 50); write("gravel-seep.wav", fades(a, 300, 300), -15); }
// pump-hum: a sump pump running, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7351), 500, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 60 / SR; a[i] = 0.5 * n[i] + 0.35 * Math.sin(p) + 0.18 * Math.sin(2 * p) + 0.08 * Math.sin(5 * p); }
  write("pump-hum.wav", fades(a, 200, 200), -14); }
// page-turn: an old book page turning, 0.8 s
{ const a = len(0.8), n = svf(noise(a.length, 7361), t => 2500 + 2000 * t, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * t / 0.8) * (0.6 + 0.4 * Math.sin(2 * Math.PI * 9 * t)); } write("page-turn.wav", fades(a, 20, 120), -9); }
// wall-seep: water pushing through cracks (hiss + drips), 2.5 s (loops)
{ const a = len(2.5), n = svf(noise(a.length, 7371), 1900, 0.35); for (let i = 0; i < a.length; i++) a[i] = 0.3 * n[i];
  blips(a, 30, 0, 2.4, 900, 1300, 0.3, 7372, 32); write("wall-seep.wav", fades(a, 200, 300), -12); }
// ---------- new for downspout-drain ----------
// cap-pop: plastic emitter cap lifting (soft hollow pop + short water burst)
{ const a = len(0.7); modal(a, 0.0, 420, [[1, 1, 1], [2.3, 0.4, 1.8], [4.1, 0.2, 2.6]], 0.7, 22); thump(a, 0, 140, 0.5, 18);
  add(a, fades(svf(noise(SR * 0.5, 7301), 1800, 0.5), 5, 300), 0.35, 0.05); write("cap-pop.wav", fades(a, 0, 120), -5); }
// cap-shut: cap dropping back onto its seat (dull plastic click)
{ const a = len(0.4); modal(a, 0.0, 610, [[1, 1, 1], [2.7, 0.35, 2]], 0.8, 40); thump(a, 0, 90, 0.4, 30); write("cap-shut.wav", fades(a, 0, 80), -5); }
// water-splash: downspout water hitting the ground at the wall, 2.5 s (loops)
{ const a = len(2.5), n = svf(noise(a.length, 7401), t => 1400 + 500 * Math.sin(2 * Math.PI * t * 3.1), 0.4);
  for (let i = 0; i < a.length; i++) a[i] = n[i] * (0.7 + 0.3 * Math.sin(2 * Math.PI * i / SR * 7.3));
  blips(a, 60, 0, 2.4, 500, 1600, 0.25, 7402, 40); write("water-splash.wav", fades(a, 200, 300), -12); }
// lawn-spray: water bubbling out of the emitter over grass, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7501), 900, 0.5), l = svf(noise(a.length, 7502), 260, 0.7, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.5 * n[i] + 0.6 * l[i]; blips(a, 90, 0, 2.9, 250, 900, 0.3, 7503, 30); write("lawn-spray.wav", fades(a, 250, 300), -14); }
// leaf-rustle: dry leaves landing, 1.2 s
{ const a = len(1.2), r = rng(7601);
  for (let k = 0; k < 26; k++) { const t0 = 0.05 + 0.9 * Math.abs(r()), b = fades(svf(noise(Math.round(SR * 0.05), 7700 + k), 3500 + 1500 * Math.abs(r()), 0.6), 2, 30); add(a, b, 0.6 * Math.abs(r()) + 0.2, t0); }
  write("leaf-rustle.wav", fades(a, 10, 200), -10); }
// gutter-gurgle: water running in the gutter + down the downspout, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7801), t => 600 + 250 * Math.sin(2 * Math.PI * t * 1.7), 0.35);
  for (let i = 0; i < a.length; i++) a[i] = n[i]; blips(a, 70, 0, 2.9, 300, 1100, 0.35, 7802, 22); write("gutter-gurgle.wav", fades(a, 250, 300), -14); }
// plastic-clunk: a pipe fitting seating (adapter, cleanout), 0.5 s
{ const a = len(0.5); modal(a, 0, 260, [[1, 1, 1], [2.1, 0.5, 1.5], [3.9, 0.25, 2.2]], 0.8, 18); thump(a, 0, 110, 0.6, 20); write("plastic-clunk.wav", fades(a, 0, 100), -4); }
