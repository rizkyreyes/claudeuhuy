// Procedural Christmas-light / shunt foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, room-tone, glint-sparkle. New: lights-hum, electric-zap, power-down, power-up, filament-snap, volt-buzz, coating-sizzle, weld-zap, plastic-click, bulb-tink.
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
// lights-hum: faint 60 Hz mains hum of a lit string (soft, loops), 3 s
{ const a = len(3);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.3 * Math.sin(2 * Math.PI * 120 * t) + 0.12 * Math.sin(2 * Math.PI * 240 * t) + 0.05 * Math.sin(2 * Math.PI * 360 * t); }
  add(a, svf(noise(a.length, 7101), 2500, 0.7), 0.04); write("lights-hum.wav", fades(a, 300, 300), -22); }
// electric-zap: a short arc at a broken socket (crackly burst + buzz), 0.5 s
{ const a = len(0.5), r = rng(7111), n = svf(noise(a.length, 7112), 3200, 0.6);
  for (let i = 0; i < a.length; i++) { const t = i / SR, env = Math.exp(-t * 9); a[i] = env * (n[i] * (Math.abs(r()) > 0.55 ? 1 : 0.2) + 0.35 * Math.sign(Math.sin(2 * Math.PI * 120 * t))); }
  write("electric-zap.wav", fades(a, 2, 120), -6); }
// power-down / power-up: the whole string going dark / lighting up (pitch slide + soft click), 0.7 / 0.6 s
for (const [name, up, dur] of [["power-down.wav", false, 0.7], ["power-up.wav", true, 0.6]]) {
  const a = len(dur); let ph = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR, u = t / dur, f = up ? 80 + 260 * u : 340 - 280 * u; ph += 2 * Math.PI * f / SR;
    a[i] = (0.6 * Math.sin(ph) + 0.2 * Math.sin(3 * ph)) * (up ? Math.min(1, u * 4) * (1 - u * 0.5) : (1 - u)); }
  add(a, svf(noise(SR * 0.01, up ? 7121 : 7122), 2000, 0.6), 0.5, up ? 0 : 0.0);
  write(name, fades(a, 5, 150), -9); }
// filament-snap: tiny glass tink + a dry snap, 0.6 s
{ const a = len(0.6); add(a, svf(noise(SR * 0.006, 7131), 5000, 0.5), 1.0); modal(a, 0.004, 3400, [[1, 1, 1], [2.3, 0.5, 1.4], [4.1, 0.25, 2.2]], 0.5, 14);
  write("filament-snap.wav", fades(a, 0, 150), -5); }
// volt-buzz: full line voltage across the dead bulb (angry 120 Hz buzz, crackle), 1.5 s
{ const a = len(1.5), cr = svf(noise(a.length, 7141), 4000, 0.5), r = rng(7142);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.5 * Math.sign(Math.sin(2 * Math.PI * 120 * t)) * 0.5 + 0.25 * Math.sin(2 * Math.PI * 240 * t) + cr[i] * (Math.abs(r()) > 0.9 ? 1.2 : 0.1); }
  write("volt-buzz.wav", fades(a, 60, 300), -12); }
// coating-sizzle: the insulation burning off (frying crackle), 1.5 s
{ const a = len(1.5), r = rng(7151), hs = svf(noise(a.length, 7152), 6000, 0.6, "high");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = hs[i] * 0.35 * (0.6 + 0.4 * Math.sin(Math.PI * t / 1.5)); }
  for (let k = 0; k < 70; k++) add(a, svf(noise(SR * 0.003, 7153 + k), 3500, 0.5), 0.7 * Math.abs(r()), 1.45 * Math.abs(r()));
  write("coating-sizzle.wav", fades(a, 40, 250), -8); }
// weld-zap: the shunt welding shut (bright zap + metallic ring), 0.7 s
{ const a = len(0.7); add(a, svf(noise(SR * 0.05, 7161), 2600, 0.5), 0.9); thump(a, 0, 160, 0.5, 18); modal(a, 0.01, 1800, METAL, 0.25, 9);
  write("weld-zap.wav", fades(a, 0, 200), -6); }
// plastic-click: the bulb pulled out of its plastic socket, 0.25 s
{ const a = len(0.25); add(a, svf(noise(SR * 0.004, 7171), 2400, 0.4), 1.0); modal(a, 0.002, 1300, [[1, 1, 1], [2.7, 0.4, 1.6]], 0.3, 60);
  add(a, svf(noise(SR * 0.003, 7172), 3000, 0.4), 0.6, 0.06); write("plastic-click.wav", fades(a, 0, 60), -6); }
// bulb-tink: the loose bulb landing on the rug and tapping the floor (soft thud + glass tink), 0.6 s
{ const a = len(0.6); thump(a, 0, 180, 0.6, 35); modal(a, 0.01, 3900, [[1, 1, 1], [2.4, 0.4, 1.5]], 0.35, 20); modal(a, 0.16, 4200, [[1, 1, 1]], 0.15, 25);
  write("bulb-tink.wav", fades(a, 0, 150), -8); }
// glint-sparkle: uranium glints flaring (tiny glassy chimes), 1.0 s
{ const a = len(1.0), r = rng(5201); for (let k = 0; k < 10; k++) modal(a, 0.7 * Math.abs(r()), 2600 + 2400 * Math.abs(r()), [[1, 1, 1], [2.4, 0.3, 1.5]], 0.15, 18);
  write("glint-sparkle.wav", fades(a, 0, 200), -12); }
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// room-tone: quiet basement (low air + faint furnace hum), 3 s (loops)
{ const a = len(3), lo = svf(noise(a.length, 9051), 300, 0.4, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = lo[i] + 0.05 * Math.sin(2 * Math.PI * 120 * t); }
  write("room-tone.wav", fades(a, 300, 300), -20); }
