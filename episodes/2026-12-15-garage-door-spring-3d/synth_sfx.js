// Procedural garage-door foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud. New: door-roll, opener-motor, spring-creak, cable-tick, spring-snap, door-slam, box-tumble, rain-bed.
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
// door-roll: panels rolling in the tracks (rumble + roller ticks), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 2101), 260, 0.5, "low"), r = rng(2102);
  for (let i = 0; i < a.length; i++) a[i] = 0.7 * n[i];
  for (let k = 0; k < 24; k++) modal(a, 0.1 + 2.8 * k / 24 + 0.01 * r(), 900 + 200 * r(), [[1, 1, 1], [2.3, 0.4, 1.5]], 0.08, 60);
  write("door-roll.wav", fades(a, 150, 150), -9); }
// opener-motor: chain/belt opener whine, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 2111), 1400, 0.6); let ph = 0;
  for (let i = 0; i < a.length; i++) { ph += 2 * Math.PI * 120 / SR; a[i] = 0.25 * Math.sin(ph) + 0.12 * Math.sin(2.02 * ph) + 0.25 * n[i]; }
  write("opener-motor.wav", fades(a, 150, 150), -12); }
// spring-creak: the spring winding (metallic stretch creak), 1.6 s
{ const a = len(1.6), r = rng(2121); for (let k = 0; k < 36; k++) modal(a, 0.05 + 1.45 * k / 36 + 0.004 * r(), 620 + 160 * Math.sin(k / 5), METAL, 0.06, 45);
  write("spring-creak.wav", fades(a, 30, 200), -10); }
// cable-tick: cable spooling on the drum (fast dry ticks), 1.0 s
{ const a = len(1.0); for (let k = 0; k < 14; k++) { add(a, svf(noise(SR * 0.002, 2131 + k), 3200, 0.5), 0.5, 0.06 * k); } write("cable-tick.wav", fades(a, 0, 100), -11); }
// spring-snap: torsion spring breaking (gunshot crack + long metal ring), 1.4 s
{ const a = len(1.4); add(a, svf(noise(SR * 0.02, 2141), 2600, 0.3), 1.0); thump(a, 0, 70, 0.9, 9); modal(a, 0.003, 410, METAL, 0.6, 3.5); modal(a, 0.003, 1350, METAL, 0.25, 6);
  write("spring-snap.wav", fades(a, 0, 300), -1); }
// door-slam: the door hitting the floor (heavy rattle thud), 1.0 s
{ const a = len(1.0), r = rng(2151); thump(a, 0, 60, 1, 9); for (let k = 0; k < 10; k++) modal(a, 0.01 + 0.25 * Math.abs(r()), 300 + 500 * Math.abs(r()), METAL, 0.12, 14);
  add(a, svf(noise(SR * 0.05, 2152), 900, 0.5), 0.6); write("door-slam.wav", fades(a, 0, 200), -2); }
// box-tumble: cardboard boxes falling (dull thumps), 1.0 s
{ const a = len(1.0); [[0, 0.8], [0.22, 0.6], [0.4, 0.5]].forEach(([t, g], k) => { thump(a, t, 110 + 20 * k, g, 20); add(a, svf(noise(SR * 0.03, 2161 + k), 700, 0.5), 0.3 * g, t); });
  write("box-tumble.wav", fades(a, 0, 150), -6); }
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// rain-bed: rain outside the garage door, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 2171), 3000, 0.5), lo = svf(noise(a.length, 2172), 600, 0.5);
  for (let i = 0; i < a.length; i++) a[i] = 0.6 * n[i] + 0.4 * lo[i];
  write("rain-bed.wav", fades(a, 300, 300), -20); }
