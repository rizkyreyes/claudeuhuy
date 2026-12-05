// Procedural house-underpinning foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept from tree-roots-foundation: deny-thud, studio-hum, yard-air, water-drip, crack-stinger, crumble, soil-crackle, house-creak, chip-patter. New: shovel-dig, bracket-clank, bolt-zip, ram-push, tube-clank, ram-strain, gauge-tick, leak-trickle, jack-lift, lock-clunk, soil-pour.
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
// crack-stinger: masonry cracking (sharp snap + gritty tear + low thump), 0.9 s
{ const a = len(0.9); add(a, svf(noise(SR * 0.05, 9201), 3800, 0.4, "high"), 1.0);
  const tear = svf(noise(SR * 0.5, 9202), t => 2600 - 2400 * t, 0.5); for (let i = 0; i < tear.length; i++) tear[i] *= Math.exp(-i / SR * 6);
  add(a, tear, 0.8, 0.03); thump(a, 0.0, 55, 0.7, 9); write("crack-stinger.wav", fades(a, 0, 120), -3); }
// crumble: dry clay / mortar bits trickling down, 1.2 s
{ const a = len(1.2), r = rng(9301);
  for (let k = 0; k < 60; k++) { const t0 = 1.0 * Math.pow(Math.abs(r()), 1.6), f = 1500 + 2500 * Math.abs(r());
    modal(a, t0, f, [[1, 1, 1], [2.3, 0.4, 2]], 0.18 * (1 - t0), 90); }
  add(a, svf(noise(a.length, 9302), 1800, 0.6), 0.25); write("crumble.wav", fades(a, 5, 200), -8); }
// soil-crackle: clay drying and splitting (dry ticks), 1.8 s
{ const a = len(1.8), r = rng(9401);
  for (let k = 0; k < 45; k++) { const t0 = 1.7 * Math.abs(r()); modal(a, t0, 900 + 1800 * Math.abs(r()), [[1, 1, 1], [3.1, 0.3, 2]], 0.25, 120); }
  write("soil-crackle.wav", fades(a, 20, 200), -10); }
// house-creak: wood framing / masonry under strain, 1.2 s
{ const a = len(1.2), r = rng(9601);
  for (let i = 0; i < a.length; i++) { const t = i / SR, f = 140 + 60 * Math.sin(2 * Math.PI * 1.3 * t); const pulse = Math.max(0, Math.sin(2 * Math.PI * f * t)) ** 6;
    a[i] = pulse * (0.6 + 0.4 * r()) * Math.sin(Math.PI * Math.min(1, t / 1.2)); }
  write("house-creak.wav", fades(svf(a, 900, 0.5), 30, 200), -9); }
// chip-patter: mortar chips landing on mulch, 0.9 s
{ const a = len(0.9), r = rng(9951);
  for (let k = 0; k < 12; k++) { const t0 = 0.6 * Math.abs(r()); modal(a, t0, 700 + 900 * Math.abs(r()), [[1, 1, 1], [2.5, 0.3, 2]], 0.3, 70); thump(a, t0, 120, 0.1, 50); }
  write("chip-patter.wav", fades(a, 5, 150), -9); }
// ---------- new for house-underpinning ----------
// shovel-dig: a spade biting into clay + soil tossed, 0.8 s
{ const a = len(0.8); add(a, svf(noise(SR * 0.12, 10101), 2400, 0.5), 0.8); thump(a, 0.02, 90, 0.5, 18);
  const t2 = svf(noise(SR * 0.35, 10102), 900, 0.6); for (let i = 0; i < t2.length; i++) t2[i] *= Math.sin(Math.PI * i / t2.length);
  add(a, t2, 0.6, 0.3); write("shovel-dig.wav", fades(a, 2, 120), -6); }
// bracket-clank: heavy steel bracket set against concrete, 0.9 s
{ const a = len(0.9); modal(a, 0, 310, METAL, 0.8, 7); thump(a, 0, 70, 0.6, 14); add(a, svf(noise(SR * 0.03, 10201), 3000, 0.5, "high"), 0.6);
  write("bracket-clank.wav", fades(a, 0, 150), -4); }
// bolt-zip: impact wrench driving a bolt (rattling burst), 0.6 s
{ const a = len(0.6), r = rng(10301);
  for (let k = 0; k < 22; k++) { const t0 = 0.02 + k * 0.02 + 0.003 * r(); modal(a, t0, 1700 + 200 * r(), METAL, 0.25, 60); }
  add(a, svf(noise(a.length, 10302), 1200, 0.5), 0.2); write("bolt-zip.wav", fades(a, 5, 120), -7); }
// ram-push: hydraulic stroke (pump whine rising + oil hiss + soil thud), 1.0 s
{ const a = len(1.0); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (180 + 120 * t) / SR; a[i] = (0.35 * Math.sin(p) + 0.12 * Math.sin(2 * p)) * Math.sin(Math.PI * Math.min(1, t / 0.9)); }
  add(a, svf(noise(a.length, 10401), 2200, 0.6), 0.12); thump(a, 0.75, 55, 0.45, 12); write("ram-push.wav", fades(a, 30, 120), -8); }
// tube-clank: a steel tube section dropped onto the one below, 0.7 s
{ const a = len(0.7); modal(a, 0, 620, METAL, 0.7, 9); modal(a, 0.05, 880, METAL, 0.3, 12); write("tube-clank.wav", fades(a, 0, 120), -5); }
// ram-strain: refusal at bedrock (hydraulic groan + steel stress + low boom), 1.4 s
{ const a = len(1.4); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (120 - 30 * t + 4 * Math.sin(2 * Math.PI * 9 * t)) / SR; a[i] = 0.5 * Math.sin(p) * Math.sin(Math.PI * Math.min(1, t / 1.3)); }
  modal(a, 0.0, 180, METAL, 0.4, 3); thump(a, 0.0, 40, 0.9, 5); write("ram-strain.wav", fades(a, 10, 250), -4); }
// gauge-tick: needle stop click, 0.12 s
{ const a = len(0.12); modal(a, 0, 3200, [[1, 1, 1], [2.1, 0.4, 2]], 0.6, 120); write("gauge-tick.wav", fades(a, 0, 30), -8); }
// leak-trickle: water seeping out of a cracked drain into soil, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 10801), t => 700 + 200 * Math.sin(2 * Math.PI * t * 0.8), 0.3);
  for (let i = 0; i < a.length; i++) a[i] = 0.5 * n[i]; blips(a, 30, 0.1, 2.9, 700, 1300, 0.2, 10802, 45); write("leak-trickle.wav", fades(a, 300, 300), -22); }
// jack-lift: several hydraulic jacks lifting together (steady pump hum + slow creak), 2.4 s
{ const a = len(2.4); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * 140 / SR; a[i] = (0.3 * Math.sin(p) + 0.1 * Math.sin(1.5 * p) + 0.08 * Math.sin(3 * p)) * Math.sin(Math.PI * t / 2.4); }
  add(a, svf(noise(a.length, 10901), 1800, 0.6), 0.08); write("jack-lift.wav", fades(a, 80, 300), -9); }
// lock-clunk: lock bolts snugged on the bracket, 0.5 s
{ const a = len(0.5); modal(a, 0, 420, METAL, 0.6, 12); thump(a, 0, 95, 0.5, 20); write("lock-clunk.wav", fades(a, 0, 100), -5); }
// soil-pour: backfill clods + soil sliding into the pit, 1.4 s
{ const a = len(1.4), r = rng(11101), n = svf(noise(a.length, 11102), 700, 0.6);
  for (let i = 0; i < a.length; i++) a[i] = 0.5 * n[i] * Math.sin(Math.PI * Math.min(1, i / SR / 1.4));
  for (let k = 0; k < 14; k++) thump(a, 1.1 * Math.abs(r()), 80 + 60 * Math.abs(r()), 0.25, 25);
  write("soil-pour.wav", fades(a, 30, 250), -7); }
