// Procedural floor foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, studio-hum, room-tone. New: floor-squeak, wood-creak, step-thud, chirp, hammer-tap, wood-tap, glue-squish, drill-whir, chip-tick, winter-wind, furnace-hum, dry-crackle.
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
const WOOD = [[1, 1, 1], [2.3, 0.45, 1.8], [3.9, 0.25, 2.6], [6.1, 0.1, 3.5]];
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// studio-hum: dark studio bed for the cutaways, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 8111), 260, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 55 / SR; a[i] = 0.7 * n[i] + 0.08 * Math.sin(p) + 0.04 * Math.sin(3 * p); }
  write("studio-hum.wav", fades(a, 400, 400), -26); }
// room-tone: quiet house, 4 s (loops)
{ const a = len(4), l = svf(noise(a.length, 7201), 220, 0.7, "low"), h = svf(noise(a.length, 7202), 1800, 0.5);
  for (let i = 0; i < a.length; i++) a[i] = 0.9 * l[i] + 0.08 * h[i]; write("room-tone.wav", fades(a, 400, 400), -30); }
// floor-squeak: wood sliding on a nail = stick-slip pulses through a resonant body (squeal rising then falling), 0.65 s
{ const a = len(0.65), r = rng(9301); let ph = 0, next = 0;
  for (let i = 0; i < a.length; i++) {
    const t = i / SR, env = Math.sin(Math.PI * Math.min(1, t / 0.62)) ** 0.7;
    const rate = 520 + 260 * Math.sin(Math.PI * t / 0.65) + 30 * r();     // slip pulses per second
    ph += rate / SR; if (ph >= 1) { ph -= 1; next = 1; }
    a[i] = next * env; next *= 0.0;
  }
  const b = add(svf(a, 1150, 0.06), svf(a, 2380, 0.08), 0.5); add(b, svf(a, 640, 0.1), 0.6);
  write("floor-squeak.wav", fades(b, 15, 90), -6); }
// wood-creak: slower, lower creak for the board giving, 0.9 s
{ const a = len(0.9), r = rng(9311); let ph = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR, rate = 90 + 70 * Math.sin(Math.PI * t / 0.9) + 8 * r(); ph += rate / SR; if (ph >= 1) { ph -= 1; a[i] = Math.sin(Math.PI * t / 0.9); } }
  const b = add(svf(a, 420, 0.08), svf(a, 900, 0.12), 0.6); write("wood-creak.wav", fades(b, 20, 120), -7); }
// step-thud: a soft foot landing on a wood floor, 0.45 s
{ const a = len(0.45); thump(a, 0, 70, 1, 14); add(a, svf(noise(SR * 0.06, 9321), 300, 0.5, "low"), 0.8); modal(a, 0.002, 180, WOOD, 0.25, 30);
  write("step-thud.wav", fades(a, 0, 80), -6); }
// chirp: a bird-like squeak (floor chirp), two quick up-sweeps, 0.42 s
{ const a = len(0.42); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR, k = t < 0.18 ? t : t - 0.2, on = t < 0.18 || (t > 0.2 && t < 0.4);
    p += 2 * Math.PI * (2400 + 2600 * Math.min(1, k / 0.16) + 120 * Math.sin(2 * Math.PI * 38 * t)) / SR;
    a[i] = on ? Math.sin(p) * Math.sin(Math.PI * Math.min(1, k / 0.18)) : 0; }
  write("chirp.wav", fades(a, 5, 40), -10); }
// hammer-tap: steel hammer on a nail head into wood, 0.4 s
{ const a = len(0.4); add(a, svf(noise(SR * 0.003, 9331), 6000, 0.3), 0.9); modal(a, 0.001, 2900, METAL, 0.35, 60); thump(a, 0, 110, 0.6, 25); modal(a, 0.002, 260, WOOD, 0.3, 35);
  write("hammer-tap.wav", fades(a, 0, 60), -5); }
// wood-tap: a hammer tapping a wooden shim, 0.3 s
{ const a = len(0.3); add(a, svf(noise(SR * 0.004, 9341), 2500, 0.4), 0.8); modal(a, 0.001, 620, WOOD, 0.5, 45); thump(a, 0, 140, 0.5, 30);
  write("wood-tap.wav", fades(a, 0, 50), -6); }
// glue-squish: construction adhesive bead, 0.8 s
{ const a = len(0.8), n = svf(noise(a.length, 9351), t => 500 + 900 * t, 0.4, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * t / 0.8) * (0.7 + 0.3 * Math.sin(2 * Math.PI * 9 * t)); }
  blips(a, 10, 0.05, 0.7, 300, 700, 0.12, 9352, 50); write("glue-squish.wav", fades(a, 30, 120), -12); }
// drill-whir: a driver spinning a screw into wood (motor whine + bite), 2.2 s
{ const a = len(2.2), n = svf(noise(a.length, 9361), 1400, 0.3); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR, f = 380 + 140 * Math.min(1, t / 0.3) - 80 * Math.max(0, t - 1.6); p += 2 * Math.PI * f / SR;
    const load = 0.75 + 0.25 * Math.sin(2 * Math.PI * 11 * t); a[i] = (0.45 * Math.sin(p) + 0.2 * Math.sin(2 * p) + 0.12 * Math.sign(Math.sin(3 * p))) * load + 0.35 * n[i]; }
  write("drill-whir.wav", fades(a, 60, 200), -10); }
// chip-tick: tiny wood chip landing, 0.15 s
{ const a = len(0.15); modal(a, 0, 1800, WOOD, 0.6, 80); add(a, svf(noise(SR * 0.002, 9371), 4000, 0.4), 0.5); write("chip-tick.wav", fades(a, 0, 30), -14); }
// winter-wind: soft wind outside the window, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 9381), t => 500 + 250 * Math.sin(2 * Math.PI * 0.4 * t), 0.25);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.6 + 0.4 * Math.sin(2 * Math.PI * 0.25 * t + 1)); } write("winter-wind.wav", fades(a, 400, 400), -20); }
// furnace-hum: forced-air heat running (blower rumble + air), 3 s (loops)
{ const a = len(3), l = svf(noise(a.length, 9391), 160, 0.6, "low"), h = svf(noise(a.length, 9392), 1200, 0.4); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 58 / SR; a[i] = 0.7 * l[i] + 0.25 * h[i] + 0.1 * Math.sin(p); } write("furnace-hum.wav", fades(a, 300, 300), -18); }
// dry-crackle: wood drying / shrinking (sparse ticks), 1.5 s
{ const a = len(1.5); blips(a, 26, 0.02, 1.4, 900, 2600, 0.25, 9401, 140); for (let k = 0; k < 6; k++) modal(a, 0.1 + 0.22 * k, 1300 + 120 * k, WOOD, 0.12, 70);
  write("dry-crackle.wav", fades(a, 30, 150), -14); }
