// Procedural well-tank foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud. New: basement-hum, pump-run, switch-click, water-fill, faucet-run, air-hiss, water-squirt, rubber-tear, motor-strain.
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
// basement-hum: quiet basement room tone, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 5101), 260, 0.6, "low"); let ph = 0;
  for (let i = 0; i < a.length; i++) { ph += 2 * Math.PI * 60 / SR; a[i] = 0.85 * n[i] + 0.03 * Math.sin(ph); }
  write("basement-hum.wav", fades(a, 400, 400), -24); }
// pump-run: deep submersible pump thrum heard through the pipe (motor 58 Hz + water rush), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 5111), 420, 0.6); let ph = 0;
  for (let i = 0; i < a.length; i++) { ph += 2 * Math.PI * 58 / SR; a[i] = 0.45 * Math.sin(ph) + 0.2 * Math.sin(2 * ph) + 0.45 * n[i]; }
  write("pump-run.wav", fades(a, 120, 200), -11); }
// switch-click: pressure switch contacts snapping (sharp double click), 0.3 s
{ const a = len(0.3); add(a, svf(noise(SR * 0.004, 5121), 3200, 0.35), 1.0); modal(a, 0.002, 1800, METAL, 0.4, 50);
  add(a, svf(noise(SR * 0.003, 5122), 2600, 0.4), 0.5, 0.03); write("switch-click.wav", fades(a, 0, 60), -4); }
// water-fill: water rushing into the tank (low gurgle + bubbles), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 5131), t => 500 + 250 * Math.sin(2 * Math.PI * 1.3 * t), 1.2, "band");
  for (let i = 0; i < a.length; i++) a[i] = n[i]; blips(a, 30, 0, 2.9, 300, 900, 0.15, 5132, 30);
  write("water-fill.wav", fades(a, 200, 200), -12); }
// faucet-run: tap water stream into a sink, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 5141), 2600, 0.5);
  for (let i = 0; i < a.length; i++) a[i] = n[i] * (0.85 + 0.15 * Math.sin(2 * Math.PI * 9 * i / SR)); blips(a, 25, 0, 2.9, 900, 2000, 0.12, 5142, 50);
  write("faucet-run.wav", fades(a, 150, 250), -12); }
// air-hiss: air out of the Schrader valve, 1.0 s
{ const a = len(1.0), n = svf(noise(a.length, 5151), 5200, 0.4, "high");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t * 40) * Math.exp(-t * 2.2); }
  write("air-hiss.wav", fades(a, 2, 120), -8); }
// water-squirt: spitting water out of the valve (hiss + splutter), 1.4 s
{ const a = len(1.4), n = svf(noise(a.length, 5161), 1800, 0.5), r = rng(5162);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.exp(-t * 1.6) * (0.6 + 0.4 * Math.abs(Math.sin(2 * Math.PI * 14 * t))); }
  blips(a, 30, 0, 1.2, 600, 1600, 0.25, 5163, 40); write("water-squirt.wav", fades(a, 2, 200), -6); }
// rubber-tear: the bladder rips (stretch creak + rip), 0.8 s
{ const a = len(0.8), n = svf(noise(a.length, 5171), t => 300 + 2500 * Math.min(1, t * 2), 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (t < 0.25 ? t * 2 : Math.exp(-(t - 0.25) * 6)) * (0.7 + 0.3 * Math.sign(Math.sin(2 * Math.PI * 70 * t))); }
  thump(a, 0.25, 90, 0.4, 20); write("rubber-tear.wav", fades(a, 5, 120), -5); }
// motor-strain: overheating motor buzz rising in pitch, 3 s
{ const a = len(3), n = svf(noise(a.length, 5181), 1200, 0.6); let ph = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; ph += 2 * Math.PI * (110 + 40 * t) / SR; const saw = ((ph / (2 * Math.PI)) % 1) * 2 - 1; a[i] = 0.4 * saw * Math.min(1, t) + 0.2 * n[i]; }
  write("motor-strain.wav", fades(a, 300, 300), -10); }
