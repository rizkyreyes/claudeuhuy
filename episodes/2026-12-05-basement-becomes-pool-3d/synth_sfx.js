// Procedural basement / sump foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, room-tone, wind-outside (from the chimney set). New: rain-heavy, thunder, water-trickle, pressure-groan, slab-lift, gravel-pour, water-flow, float-click, pump-hum, pump-start, valve-clunk, splash, power-down, battery-on.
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
// room-tone: quiet hallway (low air + faint hum), 3 s (loops)
{ const a = len(3), lo = svf(noise(a.length, 9051), 300, 0.4, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = lo[i] + 0.05 * Math.sin(2 * Math.PI * 120 * t); }
  write("room-tone.wav", fades(a, 300, 300), -20); }
const GLASS = [[1, 1, 1], [2.32, 0.6, 1.4], [4.25, 0.35, 2.0], [6.8, 0.2, 2.8]];
// wind-outside: winter wind (slow swelling band noise), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 591), t => 500 + 250 * Math.sin(2 * Math.PI * 0.4 * t), 0.9);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.6 + 0.4 * Math.sin(2 * Math.PI * 0.33 * t)); }
  write("wind-outside.wav", fades(a, 300, 300), -16); }
// rain-heavy: storm rain on a lawn and siding, 2.0 s (loops)
{ const a = len(2.0); add(a, svf(noise(a.length, 911), 3200, 0.8), 0.35); add(a, svf(noise(a.length, 912), 700, 0.7), 0.25);
  const r = rng(913); for (let k = 0; k < 220; k++) add(a, svf(noise(SR * 0.004, 914 + k), 2500 + 3000 * Math.abs(r()), 0.5), 0.25, 1.95 * Math.abs(r()));
  write("rain-heavy.wav", fades(a, 100, 100), -12); }
// thunder: crack + long low rumble, 3 s
{ const a = len(3); add(a, svf(noise(SR * 0.08, 921), 2500, 0.5), 0.8, 0); const lo = svf(noise(a.length, 922), t => 70 + 40 * Math.exp(-t), 0.5, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] += 1.4 * lo[i] * Math.min(1, t / 0.05) * Math.exp(-t * 1.1); }
  write("thunder.wav", fades(a, 0, 300), -3); }
// water-trickle: water seeping through the seam, 2.0 s
{ const a = len(2.0); add(a, svf(noise(a.length, 841), 1800, 0.9), 0.08); blips(a, 45, 0, 1.9, 600, 1400, 0.3, 842, 40);
  write("water-trickle.wav", fades(a, 100, 250), -13); }
// pressure-groan: concrete wall under load (low creak), 1.2 s
{ const a = len(1.2); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.3 * Math.sin(2 * Math.PI * (55 + 8 * Math.sin(2 * Math.PI * 3 * t)) * t) * Math.sin(Math.PI * t / 1.2); }
  add(a, svf(noise(a.length, 931), 180, 0.7, "low"), 0.5); write("pressure-groan.wav", fades(a, 50, 200), -8); }
// slab-lift: heavy concrete strip scraping up, 1.0 s
{ const a = len(1.0); add(a, svf(noise(a.length, 941), t => 300 + 500 * t, 0.6), 0.6); thump(a, 0, 70, 0.6, 9); write("slab-lift.wav", fades(a, 20, 200), -6); }
// gravel-pour: pebbles landing around the pipe, 1.2 s
{ const a = len(1.2); const r = rng(951); for (let k = 0; k < 120; k++) { const t0 = 1.1 * Math.pow(Math.abs(r()), 0.7); add(a, svf(noise(SR * 0.005, 952 + k), 1800 + 2500 * Math.abs(r()), 0.5), 0.5, t0); }
  write("gravel-pour.wav", fades(a, 10, 200), -8); }
// water-flow: water running through a pipe (gurgle bed), 2.0 s (loops)
{ const a = len(2.0); add(a, svf(noise(a.length, 961), 900, 0.8), 0.2); blips(a, 70, 0, 1.95, 300, 900, 0.25, 962, 30);
  write("water-flow.wav", fades(a, 120, 120), -12); }
// float-click: float switch tipping (plastic click), 0.3 s
{ const a = len(0.3); add(a, svf(noise(SR * 0.004, 971), 3500, 0.4), 1.0, 0); modal(a, 0.001, 1900, METAL, 0.25, 60); write("float-click.wav", fades(a, 0, 60), -8); }
// pump-hum: sump pump motor running, 2.0 s (loops)
{ const a = len(2.0); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.4 * Math.sin(2 * Math.PI * 120 * t) + 0.2 * Math.sin(2 * Math.PI * 240 * t) + 0.08 * Math.sin(2 * Math.PI * 360 * t); }
  add(a, svf(noise(a.length, 981), 600, 0.8), 0.15); write("pump-hum.wav", fades(a, 60, 60), -13); }
// pump-start: motor spin-up, 0.8 s
{ const a = len(0.8); let ph = 0; for (let i = 0; i < a.length; i++) { const t = i / SR, f = 40 + 80 * Math.min(1, t / 0.5); ph += 2 * Math.PI * f / SR; a[i] = 0.5 * Math.sin(ph) + 0.2 * Math.sin(2 * ph); }
  thump(a, 0, 90, 0.4, 20); write("pump-start.wav", fades(a, 0, 100), -7); }
// valve-clunk: check valve flap slamming shut, 0.6 s
{ const a = len(0.6); thump(a, 0, 85, 0.8, 16); modal(a, 0.001, 520, METAL, 0.5, 14); write("valve-clunk.wav", fades(a, 0, 100), -4); }
// splash: water pouring out onto the lawn, 2.0 s
{ const a = len(2.0); add(a, svf(noise(a.length, 991), 1300, 0.7), 0.35); blips(a, 60, 0, 1.9, 400, 1100, 0.2, 992, 35);
  write("splash.wav", fades(a, 80, 300), -11); }
// power-down: hum drops out + relay click, 0.9 s
{ const a = len(0.9); let ph = 0; for (let i = 0; i < a.length; i++) { const t = i / SR, f = 120 * Math.exp(-t * 2.5) + 20; ph += 2 * Math.PI * f / SR; a[i] = 0.5 * Math.sin(ph) * Math.exp(-t * 3); }
  add(a, svf(noise(SR * 0.005, 995), 3000, 0.4), 0.8, 0); write("power-down.wav", fades(a, 0, 150), -6); }
// battery-on: small relay + rising electric chirp, 0.6 s
{ const a = len(0.6); add(a, svf(noise(SR * 0.004, 997), 3000, 0.4), 0.8, 0); let ph = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR, f = 500 + 900 * t; ph += 2 * Math.PI * f / SR; a[i] += 0.2 * Math.sin(ph) * Math.exp(-t * 4); }
  write("battery-on.wav", fades(a, 0, 120), -8); }
