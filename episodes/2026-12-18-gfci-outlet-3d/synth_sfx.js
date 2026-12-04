// Procedural GFCI foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, current-hum, power-down. New: bath-room-tone, dryer-whir, water-splash, leak-buzz, gfci-snap, solenoid-thunk, button-click, bottle-clatter.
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
// current-hum: electric line buzz (60 Hz family), 2 s (loops)
{ const a = len(2), n = svf(noise(a.length, 4151), 2400, 0.5); let ph = 0;
  for (let i = 0; i < a.length; i++) { ph += 2 * Math.PI * 60 / SR; a[i] = 0.5 * Math.sin(2 * ph) + 0.25 * Math.sin(4 * ph) + 0.15 * Math.sin(6 * ph) + 0.08 * n[i]; }
  write("current-hum.wav", fades(a, 150, 150), -14); }
// power-down: the house goes quiet after the breaker (falling hum), 0.9 s
{ const a = len(0.9); let ph = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR, f = 120 * Math.exp(-t * 2.2) + 20; ph += 2 * Math.PI * f / SR; a[i] = (Math.sin(ph) + 0.4 * Math.sin(2 * ph)) * Math.exp(-t * 3.0); }
  write("power-down.wav", fades(a, 5, 200), -8); }
// bath-room-tone: small tiled room (bright air + faint fan), 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 6101), 900, 0.7, "low"), h = svf(noise(a.length, 6102), 4000, 0.6);
  for (let i = 0; i < a.length; i++) a[i] = 0.8 * n[i] + 0.12 * h[i]; write("bath-room-tone.wav", fades(a, 400, 400), -26); }
// dryer-whir: hair dryer motor + airflow, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 6111), 1600, 0.6); let ph = 0;
  for (let i = 0; i < a.length; i++) { ph += 2 * Math.PI * 310 / SR; a[i] = 0.7 * n[i] + 0.12 * Math.sin(ph) + 0.06 * Math.sin(2 * ph); }
  write("dryer-whir.wav", fades(a, 200, 200), -12); }
// water-splash: something heavy into a full sink (plop + spray + drips), 1.4 s
{ const a = len(1.4); thump(a, 0, 70, 0.8, 14); add(a, svf(noise(SR * 0.5, 6121), t => 2500 - 2000 * Math.min(1, t / 0.5), 0.5), 0.9, 0.02);
  blips(a, 18, 0.25, 1.3, 900, 2400, 0.25, 6122, 40); write("water-splash.wav", fades(a, 0, 120), -3); }
// leak-buzz: electrical buzz + sizzle for the leak (120 Hz rasp + crackle), 1.5 s
{ const a = len(1.5), n = svf(noise(a.length, 6131), 3500, 0.4), rr = rng(6132); let ph = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; ph += 2 * Math.PI * 120 / SR; const saw = (ph / Math.PI) % 2 - 1;
    a[i] = (0.45 * saw + 0.25 * n[i] * (Math.abs(rr()) < 0.02 ? 3 : 1)) * Math.sin(Math.PI * Math.min(1, t / 1.5)); }
  write("leak-buzz.wav", fades(a, 30, 200), -12); }
// gfci-snap: the contacts snapping open (sharp plastic clack + spring ring), 0.35 s
{ const a = len(0.35); add(a, svf(noise(SR * 0.005, 6141), 3600, 0.35), 1.0); modal(a, 0.002, 1650, METAL, 0.35, 40); thump(a, 0, 140, 0.4, 35);
  write("gfci-snap.wav", fades(a, 0, 50), -3); }
// solenoid-thunk: the electromagnet yanking the plunger (low metal thunk), 0.4 s
{ const a = len(0.4); thump(a, 0, 85, 0.9, 22); modal(a, 0.004, 620, METAL, 0.3, 30); add(a, svf(noise(SR * 0.006, 6151), 1500, 0.4), 0.5);
  write("solenoid-thunk.wav", fades(a, 0, 60), -4); }
// button-click: a TEST/RESET push button (soft click down + up), 0.22 s
{ const a = len(0.22); add(a, svf(noise(SR * 0.004, 6161), 2800, 0.4), 0.8); add(a, svf(noise(SR * 0.003, 6162), 3600, 0.4), 0.5, 0.12);
  thump(a, 0, 200, 0.2, 50); write("button-click.wav", fades(a, 0, 40), -6); }
// bottle-clatter: a plastic soap bottle tipping off the counter onto tile (knock, bounce, roll), 0.9 s
{ const a = len(0.9);
  for (const [t0, g] of [[0.0, 0.6], [0.32, 1.0], [0.45, 0.5], [0.55, 0.3]]) { add(a, svf(noise(SR * 0.008, 6171 + t0 * 100), 1200, 0.4), g, t0); thump(a, t0, 160, 0.25 * g, 40); }
  write("bottle-clatter.wav", fades(a, 0, 120), -6); }
