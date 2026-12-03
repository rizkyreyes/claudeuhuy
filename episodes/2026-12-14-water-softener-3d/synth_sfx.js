// Procedural water-softener foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: water-rush, deny-thud. New: valve-motor, salt-pour, brine-gurgle, drain-gush, ion-ping, backwash-bubbles, scale-crust, basement-tone.
// gas-hiss, crack-stinger, wood-creak, crumble, plastic-slide.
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
// water-rush: water running through the tank, 2.5 s (loops)
{ const a = len(2.5), n = svf(noise(a.length, 7111), 900, 0.6), lo = svf(noise(a.length, 7112), 240, 0.5, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (0.6 * n[i] + 0.7 * lo[i]) * (0.85 + 0.15 * Math.sin(2 * Math.PI * 4.3 * t)); }
  write("water-rush.wav", fades(a, 200, 200), -13); }
// valve-motor: the control valve's cam motor turning to the next cycle (small motor whine + click), 1.2 s
{ const a = len(1.2); let ph = 0; for (let i = 0; i < a.length; i++) { const t = i / SR; ph += 2 * Math.PI * (340 + 30 * Math.sin(2 * Math.PI * 2 * t)) / SR; a[i] = 0.3 * Math.sin(ph) * Math.sin(Math.PI * Math.min(1, t / 1.0)) + 0.1 * Math.sin(3 * ph); }
  add(a, svf(noise(SR * 0.003, 3101), 3600, 0.4), 0.8, 1.02); modal(a, 1.02, 2200, [[1, 1, 1]], 0.2, 60); write("valve-motor.wav", fades(a, 20, 120), -8); }
// salt-pour: pellets poured into the brine tank (crunchy rattle), 1.6 s
{ const a = len(1.6), r = rng(3111); for (let k = 0; k < 70; k++) { const ts = 1.4 * Math.abs(r()) * Math.abs(r()); add(a, svf(noise(SR * 0.006, 3112 + k), 2200 + 1800 * Math.abs(r()), 0.5), 0.25, ts); thump(a, ts, 180, 0.04, 50); }
  write("salt-pour.wav", fades(a, 10, 300), -7); }
// brine-gurgle: brine pulled up the tube (slurpy gurgle), 2.0 s
{ const a = len(2.0), lo = svf(noise(a.length, 3121), 220, 0.5, "low"); for (let i = 0; i < a.length; i++) a[i] = 0.45 * lo[i];
  blips(a, 26, 0.05, 1.9, 220, 520, 0.28, 3122, 26); write("brine-gurgle.wav", fades(a, 40, 250), -7); }
// drain-gush: water flushed into the floor drain (rushing splash), 2.2 s
{ const a = len(2.2), n = svf(noise(a.length, 3131), 1500, 0.5), lo = svf(noise(a.length, 3132), 300, 0.5, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (0.7 * n[i] + 0.5 * lo[i]) * Math.min(1, t / 0.2) * (t > 1.6 ? Math.exp(-(t - 1.6) * 4) : 1); }
  write("drain-gush.wav", fades(a, 20, 200), -7); }
// ion-ping: an ion clicking onto / off a bead (tiny glassy ping), 0.4 s
{ const a = len(0.4); modal(a, 0, 3800, [[1, 1, 1], [2.4, 0.3, 1.8]], 0.5, 22); write("ion-ping.wav", fades(a, 0, 100), -10); }
// backwash-bubbles: resin bed lifting in the reverse flow (bubbly churn), 2.4 s
{ const a = len(2.4), n = svf(noise(a.length, 3141), 700, 0.6); for (let i = 0; i < a.length; i++) a[i] = 0.35 * n[i];
  blips(a, 40, 0.05, 2.3, 300, 900, 0.18, 3142, 35); write("backwash-bubbles.wav", fades(a, 60, 250), -8); }
// scale-crust: mineral scale building up (dry crust crackle), 1.6 s
{ const a = len(1.6), r = rng(3151); for (let k = 0; k < 45; k++) { const ts = 1.5 * k / 45 + 0.01 * r(); add(a, svf(noise(SR * 0.004, 3152 + k), 1500 + 900 * Math.abs(r()), 0.4), 0.3 * (0.4 + k / 45), ts); }
  write("scale-crust.wav", fades(a, 30, 200), -9); }
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// basement-tone: quiet basement (low air + faint appliance hum), 3 s (loops)
{ const a = len(3), lo = svf(noise(a.length, 3161), 260, 0.4, "low"); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = lo[i] + 0.04 * Math.sin(2 * Math.PI * 60 * t); }
  write("basement-tone.wav", fades(a, 300, 300), -20); }
