// Procedural sewer-cleanout foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept from tree-roots-foundation: deny-thud, studio-hum, yard-air, water-drip, rain-patter, crumble. New: pipe-flow, sewage-gurgle, cap-unscrew, cap-pop, snake-rattle, sewage-splash, plastic-crack, shard-clatter, dirt-patter, gas-hiss, basement-hum.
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
// rain-patter: light rain on a roof and wires, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7151), 3500, 0.7); for (let i = 0; i < a.length; i++) a[i] = 0.35 * n[i];
  blips(a, 70, 0, 2.9, 1800, 3200, 0.25, 7152, 60); write("rain-patter.wav", fades(a, 300, 300), -16); }
// crumble: dry clay / mortar bits trickling down, 1.2 s
{ const a = len(1.2), r = rng(9301);
  for (let k = 0; k < 60; k++) { const t0 = 1.0 * Math.pow(Math.abs(r()), 1.6), f = 1500 + 2500 * Math.abs(r());
    modal(a, t0, f, [[1, 1, 1], [2.3, 0.4, 2]], 0.18 * (1 - t0), 90); }
  add(a, svf(noise(a.length, 9302), 1800, 0.6), 0.25); write("crumble.wav", fades(a, 5, 200), -8); }
// ---------- new for sewer-cleanout ----------
// pipe-flow: water running through a buried drain pipe (hollow band noise + small bubbles), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 12101), t => 650 + 150 * Math.sin(2 * Math.PI * t * 0.7), 0.35);
  for (let i = 0; i < a.length; i++) a[i] = 0.6 * n[i]; blips(a, 30, 0.05, 2.9, 600, 1100, 0.16, 12102, 45); write("pipe-flow.wav", fades(a, 300, 300), -22); }
// sewage-gurgle: thick water backing up in a pipe (low glugs rising), 1.6 s
{ const a = len(1.6), n = svf(noise(a.length, 12201), t => 180 + 140 * t, 0.3, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.7 * n[i] * Math.sin(Math.PI * Math.min(1, i / a.length));
  blips(a, 14, 0.05, 1.45, 160, 320, 0.45, 12202, 14); write("sewage-gurgle.wav", fades(a, 40, 250), -8); }
// cap-unscrew: plastic threads squeaking + the cap lifting off, 0.7 s
{ const a = len(0.7), r = rng(12301);
  for (let i = 0; i < SR * 0.45; i++) { const t = i / SR, f = 520 + 180 * Math.sin(2 * Math.PI * 9 * t); a[i] = 0.5 * Math.max(0, Math.sin(2 * Math.PI * f * t)) ** 5 * (0.7 + 0.3 * r()); }
  modal(a, 0.48, 900, [[1, 1, 1], [2.4, 0.4, 2]], 0.4, 40); write("cap-unscrew.wav", fades(svf(a, 1400, 0.5), 10, 120), -8); }
// cap-pop: the relief cap blown off by pressure (pop + air + plastic tumble), 0.9 s
{ const a = len(0.9); thump(a, 0, 140, 0.9, 25); add(a, svf(noise(SR * 0.25, 12401), 1800, 0.5), 0.8);
  modal(a, 0.55, 1100, [[1, 1, 1], [2.7, 0.4, 2]], 0.35, 50); modal(a, 0.72, 1300, [[1, 1, 1], [2.7, 0.4, 2]], 0.2, 60); write("cap-pop.wav", fades(a, 0, 150), -3); }
// snake-rattle: a drain auger cable spinning inside the pipe (metallic rattle + motor whir), 2.4 s (loops)
{ const a = len(2.4), r = rng(12501); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * 95 / SR; a[i] = 0.25 * Math.sin(p) + 0.12 * Math.sin(2 * p); }
  for (let k = 0; k < 120; k++) modal(a, 2.35 * Math.abs(r()), 2200 + 1800 * Math.abs(r()), METAL, 0.08, 90);
  write("snake-rattle.wav", fades(a, 200, 300), -12); }
// sewage-splash: dirty water spilling out over the lawn, 1.4 s
{ const a = len(1.4), n = svf(noise(a.length, 12601), t => 1200 - 500 * t, 0.5);
  for (let i = 0; i < a.length; i++) a[i] = 0.7 * n[i] * Math.exp(-i / SR * 1.6);
  blips(a, 30, 0, 1.2, 400, 900, 0.3, 12602, 22); write("sewage-splash.wav", fades(a, 10, 300), -7); }
// plastic-crack: a PVC cap snapping (sharp snap + brittle split), 0.6 s
{ const a = len(0.6); add(a, svf(noise(SR * 0.03, 12701), 4200, 0.4, "high"), 1.0);
  modal(a, 0.0, 1700, [[1, 1, 1], [2.9, 0.5, 2], [5.1, 0.3, 3]], 0.6, 35); thump(a, 0, 90, 0.4, 25); write("plastic-crack.wav", fades(a, 0, 120), -3); }
// shard-clatter: plastic pieces landing on grass and the riser rim, 0.9 s
{ const a = len(0.9), r = rng(12801);
  for (let k = 0; k < 10; k++) { const t0 = 0.6 * Math.abs(r()); modal(a, t0, 900 + 1200 * Math.abs(r()), [[1, 1, 1], [2.6, 0.3, 2]], 0.3, 60); }
  write("shard-clatter.wav", fades(a, 5, 150), -9); }
// gas-hiss: sewer gas seeping out of the open riser (soft airy hiss), 1.6 s
{ const a = len(1.6), n = svf(noise(a.length, 12901), 5200, 0.6, "high");
  for (let i = 0; i < a.length; i++) a[i] = n[i] * Math.sin(Math.PI * Math.min(1, i / a.length)); write("gas-hiss.wav", fades(a, 80, 300), -20); }
// dirt-patter: soil crumbs falling into a pipe, 0.9 s
{ const a = len(0.9), r = rng(12951);
  for (let k = 0; k < 40; k++) modal(a, 0.75 * Math.abs(r()), 600 + 1200 * Math.abs(r()), [[1, 1, 1], [2.2, 0.4, 2]], 0.15, 90);
  add(a, svf(noise(a.length, 12952), 900, 0.6), 0.2); write("dirt-patter.wav", fades(a, 5, 200), -10); }
// basement-hum: quiet basement room tone (furnace hum), 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 12991), 300, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 60 / SR; a[i] = 0.7 * n[i] + 0.06 * Math.sin(p) + 0.03 * Math.sin(2 * p); }
  write("basement-hum.wav", fades(a, 400, 400), -27); }
