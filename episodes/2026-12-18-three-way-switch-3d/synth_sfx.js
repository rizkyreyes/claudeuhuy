// Procedural three-way-switch foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, room-hum, breaker-flip, current-hum. New: switch-click, lever-clack, plate-clatter, box-slide, live-buzz, power-down.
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
// room-hum: quiet room tone with a faint 60 Hz mains hum, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 4101), 320, 0.6, "low"); let ph = 0;
  for (let i = 0; i < a.length; i++) { ph += 2 * Math.PI * 60 / SR; a[i] = 0.8 * n[i] + 0.04 * Math.sin(ph) + 0.03 * Math.sin(3 * ph); }
  write("room-hum.wav", fades(a, 400, 400), -24); }
// breaker-flip: the handle pushed OFF/ON (stiff click), 0.3 s
{ const a = len(0.3); add(a, svf(noise(SR * 0.005, 4121), 2400, 0.4), 1.0); modal(a, 0.003, 900, [[1, 1, 1], [2.3, 0.4, 1.8]], 0.35, 45);
  add(a, svf(noise(SR * 0.003, 4122), 3200, 0.4), 0.6, 0.05); write("breaker-flip.wav", fades(a, 0, 60), -5); }
// current-hum: electric line buzz (60 Hz family), 2 s (loops)
{ const a = len(2), n = svf(noise(a.length, 4151), 2400, 0.5); let ph = 0;
  for (let i = 0; i < a.length; i++) { ph += 2 * Math.PI * 60 / SR; a[i] = 0.5 * Math.sin(2 * ph) + 0.25 * Math.sin(4 * ph) + 0.15 * Math.sin(6 * ph) + 0.08 * n[i]; }
  write("current-hum.wav", fades(a, 150, 150), -14); }
// switch-click: a wall toggle snapping over (two-stage plastic click + tiny spring ring), 0.25 s
{ const a = len(0.25); add(a, svf(noise(SR * 0.004, 5101), 4200, 0.35), 0.7); add(a, svf(noise(SR * 0.005, 5102), 2600, 0.35), 1.0, 0.018);
  modal(a, 0.019, 2900, METAL, 0.12, 60); thump(a, 0.018, 180, 0.25, 45); write("switch-click.wav", fades(a, 0, 40), -4); }
// lever-clack: the giant copper lever landing on a contact (metal clack + ring), 0.3 s
{ const a = len(0.3); add(a, svf(noise(SR * 0.005, 5111), 2400, 0.4), 0.8); modal(a, 0.001, 820, METAL, 0.5, 26); thump(a, 0, 95, 0.4, 32);
  write("lever-clack.wav", fades(a, 0, 50), -4); }
// plate-clatter: a plastic cover plate dropping (tick off the wall, then a clatter on wood), 0.7 s
{ const a = len(0.7); add(a, svf(noise(SR * 0.004, 5121), 3800, 0.4), 0.5);
  for (const [t0, g] of [[0.06, 1.0], [0.13, 0.55], [0.19, 0.35], [0.24, 0.2]]) { add(a, svf(noise(SR * 0.006, 5122 + t0 * 100), 2100, 0.35), g, t0); modal(a, t0, 1450, [[1, 1, 1], [2.3, 0.4, 1.8]], 0.12 * g, 70); }
  write("plate-clatter.wav", fades(a, 0, 80), -5); }
// box-slide: the four-way box sliding into place (filtered air + a soft seat), 0.6 s
{ const a = len(0.6), n = noise(a.length, 5131), f = svf(n, t => 400 + 2400 * Math.min(1, t / 0.45), 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = f[i] * Math.sin(Math.PI * Math.min(1, t / 0.5)) * 0.6; }
  thump(a, 0.5, 120, 0.5, 40); write("box-slide.wav", fades(a, 20, 60), -7); }
// live-buzz: a tense electrical buzz for the "still live" beats (120 Hz rasp, swells), 1.5 s
{ const a = len(1.5); let ph = 0; const n = svf(noise(a.length, 5141), 3000, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; ph += 2 * Math.PI * 120 / SR; const saw = (ph / Math.PI) % 2 - 1;
    a[i] = (0.5 * Math.sign(Math.sin(ph)) * 0.3 + 0.35 * saw + 0.1 * n[i]) * Math.sin(Math.PI * Math.min(1, t / 1.5)); }
  write("live-buzz.wav", fades(a, 40, 200), -14); }
// power-down: the house goes quiet after the breaker (falling hum), 0.9 s
{ const a = len(0.9); let ph = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR, f = 120 * Math.exp(-t * 2.2) + 20; ph += 2 * Math.PI * f / SR; a[i] = (Math.sin(ph) + 0.4 * Math.sin(2 * ph)) * Math.exp(-t * 3.0); }
  write("power-down.wav", fades(a, 5, 200), -8); }
