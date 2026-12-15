// Procedural electrical / attic foley for knob-and-tube-3d (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// adapted from cast-iron-drain-rot-3d/synth_sfx.js; kept: deny-thud, studio-hum, crumble, stone-thud. New: elec-hum, fire-crackle, blower-roar, arc-zap,
// tester-beep, porcelain-clink, nail-tap, wood-creak, flame-puff, tape-rip, heat-sizzle.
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
const WOOD = [[1, 1, 1], [2.3, 0.45, 1.8], [3.9, 0.25, 2.6], [6.1, 0.1, 3.5]];
// bubbles / blips: n short rising blips scattered over t0..t1
function blips(a, n, t0, t1, f0, f1, amp, seed, decay = 28) {
  const r = rng(seed);
  for (let k = 0; k < n; k++) {
    const ts = t0 + (t1 - t0) * Math.abs(r()), f = f0 + (f1 - f0) * Math.abs(r()), i0 = Math.round(ts * SR);
    for (let i = i0; i < a.length && i < i0 + SR * 0.12; i++) { const t = (i - i0) / SR; a[i] += amp * Math.sin(2 * Math.PI * f * (1 + 2.2 * t) * t) * Math.exp(-t * decay); }
  }
}
// deny-thud: the stinger
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// studio-hum: dark attic bed, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 8111), 260, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 55 / SR; a[i] = 0.7 * n[i] + 0.08 * Math.sin(p) + 0.04 * Math.sin(3 * p); }
  write("studio-hum.wav", fades(a, 400, 400), -26); }
// crumble: dry cloth insulation crumbling off the wire, 1.2 s
{ const a = len(1.2); for (let k = 0; k < 14; k++) { const t0 = 0.03 + k * 0.07 + 0.03 * Math.sin(k * 7.1); thump(a, t0, 140 + 25 * (k % 4), 0.25, 30); }
  add(a, svf(noise(a.length, 7301), 2200, 0.5), 0.3); write("crumble.wav", fades(a, 0, 250), -6); }
// stone-thud: the code stamp, 0.5 s
{ const a = len(0.5); thump(a, 0, 80, 1, 14); modal(a, 0, 520, WOOD, 0.35, 35); add(a, svf(noise(2500, 1801), 1200, 0.6), 0.3); write("stone-thud.wav", fades(a, 0, 80), -4); }
// elec-hum: 60 Hz mains buzz with harmonics, 4 s (loops)
{ const a = len(4); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.5 * Math.sin(2 * Math.PI * 60 * t) + 0.4 * Math.sin(2 * Math.PI * 120 * t) + 0.2 * Math.sin(2 * Math.PI * 180 * t) + 0.12 * Math.sin(2 * Math.PI * 240 * t) * (0.7 + 0.3 * Math.sin(2 * Math.PI * 0.8 * t)); }
  add(a, svf(noise(a.length, 9101), 3000, 0.4), 0.04); write("elec-hum.wav", fades(a, 300, 300), -20); }
// fire-crackle: embers popping in dry wood, 2 s (loops)
{ const a = len(2), r = rng(9201);
  for (let k = 0; k < 70; k++) { const t0 = 1.95 * Math.abs(r()), i0 = Math.round(t0 * SR), n = Math.round(SR * (0.002 + 0.006 * Math.abs(r()))), g = 0.3 + 0.7 * Math.abs(r());
    const b = svf(noise(n, 9300 + k), 1500 + 4000 * Math.abs(r()), 0.3); for (let i = 0; i < n && i0 + i < a.length; i++) a[i0 + i] += g * b[i] * (1 - i / n); }
  add(a, svf(noise(a.length, 9202), 500, 0.6, "low"), 0.25); write("fire-crackle.wav", fades(a, 100, 200), -8); }
// blower-roar: insulation blower + air rushing through the hose, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 9401), 700, 0.5), h = svf(noise(a.length, 9402), 2600, 0.6);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.6 * n[i] + 0.35 * h[i] + 0.2 * Math.sin(2 * Math.PI * 140 * t) * (0.8 + 0.2 * Math.sin(2 * Math.PI * 9 * t)); }
  blips(a, 60, 0, 2.9, 600, 1500, 0.08, 9403, 60); write("blower-roar.wav", fades(a, 250, 300), -10); }
// arc-zap: a short arcing burst at a bad splice, 0.5 s
{ const a = len(0.5), r = rng(9501);
  for (let i = 0; i < a.length; i++) { const t = i / SR, gate = Math.sin(2 * Math.PI * 120 * t) > 0.2 ? 1 : 0.15; a[i] = gate * r() * Math.exp(-t * 7); }
  const b = svf(a, 3500, 0.3); for (let i = 0; i < a.length; i++) a[i] = 0.6 * a[i] + 0.6 * b[i]; thump(a, 0, 110, 0.4, 25); write("arc-zap.wav", fades(a, 0, 80), -5); }
// tester-beep: non-contact voltage tester beeping, 0.9 s (three beeps)
{ const a = len(0.9); for (let k = 0; k < 3; k++) { const i0 = Math.round((0.02 + 0.3 * k) * SR); for (let i = 0; i < SR * 0.14; i++) a[i0 + i] += Math.sign(Math.sin(2 * Math.PI * 3200 * i / SR)) * 0.4 * Math.min(1, i / 100, (SR * 0.14 - i) / 100); }
  write("tester-beep.wav", svf(a, 4000, 0.7, "low"), -12); }
// porcelain-clink: glazed porcelain tapped, 0.4 s
{ const a = len(0.4); modal(a, 0, 2900, [[1, 1, 1], [2.32, 0.6, 1.6], [4.25, 0.35, 2.4], [6.8, 0.15, 3]], 0.6, 18); add(a, svf(noise(300, 9601), 6000, 0.4), 0.3); write("porcelain-clink.wav", fades(a, 0, 60), -6); }
// nail-tap: hammer on a nail into old wood, 0.3 s
{ const a = len(0.3); modal(a, 0, 1800, METAL, 0.5, 40); thump(a, 0, 150, 0.6, 30); modal(a, 0, 420, WOOD, 0.4, 30); write("nail-tap.wav", fades(a, 0, 60), -4); }
// wood-creak: attic boards creaking under a step, 1.0 s
{ const a = len(1.0); let p = 0; const r = rng(9701);
  for (let i = 0; i < a.length; i++) { const t = i / SR, f = 180 + 90 * Math.sin(Math.PI * t) + 20 * Math.sin(2 * Math.PI * 7 * t); p += 2 * Math.PI * f / SR;
    a[i] = (Math.sin(p) + 0.5 * Math.sin(2.7 * p)) * (0.5 + 0.5 * Math.abs(r())) * Math.sin(Math.PI * t) ** 0.7; }
  write("wood-creak.wav", fades(svf(a, 900, 0.5), 30, 200), -10); }
// flame-puff: a small flame catching and dying, 1.0 s
{ const a = len(1.0), n = svf(noise(a.length, 9801), t => 300 + 900 * Math.exp(-t * 4), 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t / 0.04) * Math.exp(-t * 3.5); } write("flame-puff.wav", fades(a, 5, 200), -6); }
// tape-rip: electrical tape pulled off the roll, 0.6 s
{ const a = len(0.6), r = rng(9901);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (Math.abs(r()) > 0.75 ? r() : 0.2 * r()) * Math.sin(Math.PI * Math.min(1, t / 0.5)) ** 0.5; }
  write("tape-rip.wav", fades(svf(a, 2500, 0.8), 10, 100), -8); }
// heat-sizzle: wire cooking dry wood under the insulation, 2 s (loops)
{ const a = len(2), n = svf(noise(a.length, 15031), 6000, 0.3); blips(a, 40, 0, 1.9, 2500, 5200, 0.2, 15032, 60);
  for (let i = 0; i < a.length; i++) a[i] += 0.3 * n[i]; write("heat-sizzle.wav", fades(a, 200, 300), -20); }
