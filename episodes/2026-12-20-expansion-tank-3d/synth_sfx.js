// Procedural expansion-tank foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, studio-hum. New: basement-hum, burner-ignite, pipe-flow, valve-clack, pipe-knock, pressure-groan, relief-drip, rubber-flex, air-cushion, schrader-psst.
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
// basement-hum: quiet basement (low air + faint heater hum), 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 9101), 420, 0.7, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 60 / SR; a[i] = 0.8 * n[i] + 0.05 * Math.sin(p); } write("basement-hum.wav", fades(a, 400, 400), -27); }
// studio-hum: dark studio bed for the macro, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 8111), 260, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 55 / SR; a[i] = 0.7 * n[i] + 0.08 * Math.sin(p) + 0.04 * Math.sin(3 * p); }
  write("studio-hum.wav", fades(a, 400, 400), -26); }
// burner-ignite: click + whoomp + steady roar, 1.4 s
{ const a = len(1.4), n = svf(noise(a.length, 9111), 350, 0.5, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, Math.max(0, t - 0.08) / 0.12) * (0.6 + 0.4 * Math.exp(-(t - 0.15) * 6)); }
  add(a, svf(noise(SR * 0.004, 9112), 4000, 0.3), 0.8); thump(a, 0.1, 70, 0.5, 12); write("burner-ignite.wav", fades(a, 0, 250), -5); }
// pipe-flow: water flowing in a pipe, 1.6 s
{ const a = len(1.6), n = svf(noise(a.length, 9121), t => 900 + 300 * Math.sin(2 * Math.PI * t * 1.7), 0.4);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * t / 1.6); } write("pipe-flow.wav", fades(a, 30, 200), -10); }
// valve-clack: a check valve flap slapping shut (metal clack), 0.4 s
{ const a = len(0.4); modal(a, 0, 900, METAL, 0.5, 18); thump(a, 0, 120, 0.4, 30); add(a, svf(noise(SR * 0.006, 9131), 3000, 0.3), 0.6); write("valve-clack.wav", fades(a, 0, 60), -4); }
// pipe-knock: trapped water knocking the line, 0.6 s
{ const a = len(0.6); thump(a, 0, 85, 0.8, 14); thump(a, 0.18, 80, 0.5, 16); modal(a, 0.0, 420, METAL, 0.15, 12); write("pipe-knock.wav", fades(a, 0, 100), -4); }
// pressure-groan: rising strained groan (pressure climbs), 1.8 s
{ const a = len(1.8); let p = 0; const n = svf(noise(a.length, 9141), t => 300 + 500 * t, 0.2);
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (90 + 70 * t) / SR; a[i] = (0.35 * Math.sin(p) * (0.6 + 0.4 * Math.sin(2 * Math.PI * t * 13)) + 0.5 * n[i]) * Math.min(1, t / 1.2); }
  write("pressure-groan.wav", fades(a, 50, 150), -7); }
// relief-drip: one drop into a metal pan, 0.3 s
{ const a = len(0.3); blips(a, 1, 0.0, 0.01, 1300, 1400, 0.6, 9151, 35); modal(a, 0.01, 2100, METAL, 0.1, 40); write("relief-drip.wav", fades(a, 0, 60), -6); }
// rubber-flex: a diaphragm flexing under water (soft stretchy creak), 1.5 s
{ const a = len(1.5); let p = 0; const n = svf(noise(a.length, 9161), 600, 0.3);
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (160 + 60 * Math.sin(2 * Math.PI * t * 0.7)) / SR; a[i] = (0.25 * Math.sin(p) + 0.45 * n[i]) * Math.sin(Math.PI * t / 1.5); }
  write("rubber-flex.wav", fades(a, 30, 150), -9); }
// air-cushion: air squeezed (soft compressing whoosh), 1.5 s
{ const a = len(1.5), n = svf(noise(a.length, 9171), t => 1800 - 1000 * Math.min(1, t / 1.2), 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * t / 1.5); } write("air-cushion.wav", fades(a, 30, 200), -10); }
// schrader-psst: a short air valve hiss, 0.7 s
{ const a = len(0.7), n = svf(noise(a.length, 9181), 6000, 0.4);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.exp(-t * 5) * Math.min(1, t / 0.02); } write("schrader-psst.wav", fades(a, 0, 100), -10); }
