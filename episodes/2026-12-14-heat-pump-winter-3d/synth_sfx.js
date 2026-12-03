// Procedural heat-pump foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud. New: compressor-hum, fan-whoosh, valve-click, refrigerant-hiss, frost-crackle, reversing-clunk, steam-hiss, ice-tinkle, blower-air, winter-wind.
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
// compressor-hum: compressor running (60/120 Hz hum + rattle), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 4101), 800, 0.6);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.5 * Math.sin(2 * Math.PI * 60 * t) + 0.35 * Math.sin(2 * Math.PI * 120 * t) + 0.12 * Math.sin(2 * Math.PI * 180 * t) + 0.1 * n[i]; }
  write("compressor-hum.wav", fades(a, 200, 200), -16); }
// fan-whoosh: outdoor fan running (broad airy rush with blade pulse), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 4111), 700, 0.7);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.8 + 0.2 * Math.sin(2 * Math.PI * 14 * t)); }
  write("fan-whoosh.wav", fades(a, 200, 200), -14); }
// valve-click: small expansion / reversing valve click, 0.3 s
{ const a = len(0.3); add(a, svf(noise(SR * 0.003, 4121), 3800, 0.4), 0.9); modal(a, 0.001, 2600, [[1, 1, 1], [2.3, 0.5, 1.6]], 0.3, 60); write("valve-click.wav", fades(a, 0, 60), -6); }
// refrigerant-hiss: refrigerant flashing through the valve (narrow hiss), 1.4 s
{ const a = len(1.4), h = svf(noise(a.length, 4131), 5200, 0.8);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = h[i] * Math.min(1, t / 0.15) * Math.exp(-Math.max(0, t - 0.9) * 4); }
  write("refrigerant-hiss.wav", fades(a, 20, 150), -14); }
// frost-crackle: frost growing on the fins (tiny crystal ticks), 1.8 s
{ const a = len(1.8), r = rng(4141);
  for (let k = 0; k < 60; k++) { const ts = 1.7 * Math.abs(r()); add(a, svf(noise(SR * 0.0015, 4142 + k), 6000, 0.4), 0.25 * Math.abs(r()), ts); }
  write("frost-crackle.wav", fades(a, 30, 200), -12); }
// reversing-clunk: the reversing valve shifting (solenoid clunk + refrigerant whoosh), 1.0 s
{ const a = len(1.0); thump(a, 0, 110, 0.8, 22); modal(a, 0.002, 1500, [[1, 1, 1], [2.4, 0.5, 1.5]], 0.35, 30);
  const w = svf(noise(a.length, 4151), t => 1200 + 2600 * t, 0.6); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] += 0.35 * w[i] * Math.sin(Math.PI * Math.min(1, t / 0.9)) * (t > 0.05 ? 1 : 0); }
  write("reversing-clunk.wav", fades(a, 0, 200), -4); }
// steam-hiss: steam pouring off the coil (soft broad hiss), 2.6 s
{ const a = len(2.6), h = svf(noise(a.length, 4161), 2400, 0.9), lo = svf(noise(a.length, 4162), 600, 0.7);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (0.7 * h[i] + 0.4 * lo[i]) * Math.sin(Math.PI * t / 2.6); }
  write("steam-hiss.wav", fades(a, 80, 300), -9); }
// ice-tinkle: ice flakes dropping onto the pad (glassy tinks), 1.2 s
{ const a = len(1.2), r = rng(4171); for (let k = 0; k < 10; k++) { const ts = 1.0 * Math.abs(r()); modal(a, ts, 3400 + 1800 * Math.abs(r()), [[1, 1, 1], [2.7, 0.4, 1.6]], 0.2, 40); }
  write("ice-tinkle.wav", fades(a, 0, 200), -9); }
// blower-air: indoor blower + warm air out of the register (soft low rush), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 4181), 420, 0.7);
  for (let i = 0; i < a.length; i++) a[i] = n[i];
  write("blower-air.wav", fades(a, 200, 200), -16); }
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// winter-wind: cold air (slow filtered wind), 3 s (loops)
{ const a = len(3), w = svf(noise(a.length, 6211), t => 500 + 250 * Math.sin(2 * Math.PI * t / 3), 0.8);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = w[i] * (0.7 + 0.3 * Math.sin(2 * Math.PI * t / 3)); }
  write("winter-wind.wav", fades(a, 300, 300), -20); }
