// Procedural bottle-cap foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept from breaker: deny-thud, button-click, room-tone. New: cap-pop, fizz-hiss, crimp-press, glass-clink, cap-clatter, line-hum, opener-scrape, tooth-tick.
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
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// button-click: plastic push button, 0.25 s
{ const a = len(0.25); add(a, svf(noise(300, 9031), 3000, 0.5), 0.8); modal(a, 0.002, 1800, [[1, 1, 1], [2.4, 0.4, 2]], 0.3, 60); write("button-click.wav", fades(a, 0, 60), -6); }
// room-tone: quiet hallway (low air + faint hum), 3 s (loops)
{ const a = len(3), lo = svf(noise(a.length, 9051), 300, 0.4, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = lo[i] + 0.05 * Math.sin(2 * Math.PI * 120 * t); }
  write("room-tone.wav", fades(a, 300, 300), -20); }
// cap-pop: the cap lets go (sharp pop + gas whoosh + tiny metal ring), 0.9 s
{ const a = len(0.9); add(a, svf(noise(SR * 0.012, 201), 2200, 0.4), 1.3); thump(a, 0, 180, 0.5, 40); modal(a, 0.003, 4200, METAL, 0.12, 40);
  const h = svf(noise(a.length, 202), 3500, 0.6, "high"); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] += 0.45 * h[i] * Math.min(1, t / 0.01) * Math.exp(-t * 4); }
  write("cap-pop.wav", fades(a, 0, 150), -2); }
// fizz-hiss: CO2 hissing out + tiny bubble crackle, 2 s (loops)
{ const a = len(2), h = svf(noise(a.length, 211), 6500, 0.5, "high"); for (let i = 0; i < a.length; i++) a[i] = 0.5 * h[i];
  blips(a, 70, 0.02, 1.95, 2500, 6000, 0.12, 212, 200); write("fizz-hiss.wav", fades(a, 120, 200), -12); }
// crimp-press: the crowning head comes down (pneumatic push + metal crunch), 0.8 s
{ const a = len(0.8), h = svf(noise(a.length, 221), 1800, 0.7); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.35 * h[i] * Math.exp(-t * 6); }
  thump(a, 0.18, 95, 0.8, 18); add(a, svf(noise(SR * 0.08, 222), 3800, 0.4), 0.7, 0.2); modal(a, 0.2, 1900, METAL, 0.25, 35);
  write("crimp-press.wav", fades(a, 20, 120), -3); }
// glass-clink: bottles knocking on the line, 0.6 s
{ const a = len(0.6); modal(a, 0, 2650, [[1, 1, 1], [2.32, 0.5, 1.4], [4.25, 0.25, 2.2], [6.8, 0.12, 3]], 0.7, 9); add(a, svf(noise(200, 231), 5000, 0.4), 0.3);
  write("glass-clink.wav", fades(a, 0, 120), -8); }
// cap-clatter: the popped cap lands on the table and spins down, 0.9 s
{ const a = len(0.9); for (const [t0, g] of [[0, 1], [0.16, 0.6], [0.27, 0.4], [0.35, 0.3], [0.41, 0.25], [0.46, 0.2], [0.5, 0.15]]) {
    add(a, svf(noise(300, 241 + g * 20), 5200, 0.4), 0.5 * g, t0); modal(a, t0 + 0.001, 3600, METAL, 0.18 * g, 55); }
  write("cap-clatter.wav", fades(a, 0, 120), -5); }
// line-hum: bottling line motor + belt rumble, 3 s (loops)
{ const a = len(3), lo = svf(noise(a.length, 251), 350, 0.5, "low"), r = rng(252);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.7 * lo[i] + 0.18 * Math.sin(2 * Math.PI * 100 * t) + 0.08 * Math.sin(2 * Math.PI * 300 * t); }
  write("line-hum.wav", fades(a, 200, 200), -16); }
// opener-scrape: steel opener sliding over the cap and catching the teeth, 0.5 s
{ const a = len(0.5), h = svf(noise(a.length, 261), 3200, 0.3); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.4 * h[i] * Math.sin(Math.PI * Math.min(1, t / 0.4)); }
  modal(a, 0.4, 2800, METAL, 0.3, 50); write("opener-scrape.wav", fades(a, 10, 80), -8); }
// tooth-tick: one tooth lights up (tiny bright tick), 0.12 s
{ const a = len(0.12); modal(a, 0, 5200, [[1, 1, 1], [2.1, 0.3, 2]], 0.6, 90); write("tooth-tick.wav", fades(a, 0, 30), -10); }
