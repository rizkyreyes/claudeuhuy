// Procedural LED-bulb foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, studio-hum, room-tone, elec-zap, click-off, power-buzz, mains-hum. New: plastic-clatter, glass-lift, sizzle, shimmer, liquid-slosh, vapour-hiss, cap-pop, flicker-buzz, glass-clink.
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
// elec-zap: an electric arc snap with a falling buzz, 0.5 s
{ const a = len(0.5), n = noise(a.length, 9511); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (120 + 900 * Math.exp(-t * 12)) / SR; a[i] = (0.6 * Math.sign(Math.sin(p)) + 0.5 * n[i] * Math.exp(-t * 30)) * Math.exp(-t * 7); }
  write("elec-zap.wav", fades(a, 2, 80), -6); }
// click-off: a small LED/switch click, 0.2 s
{ const a = len(0.2); add(a, svf(noise(SR * 0.003, 9561), 5000, 0.3), 1.0); modal(a, 0.001, 2600, METAL, 0.25, 90); write("click-off.wav", fades(a, 0, 40), -8); }
// power-buzz: a harsh 120 Hz buzz for an unprotected spike, 1.0 s
{ const a = len(1.0); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * 120 / SR; a[i] = (Math.sign(Math.sin(p)) * 0.5 + Math.sin(3 * p) * 0.3) * Math.min(1, t / 0.05) * (0.8 + 0.2 * Math.sin(2 * Math.PI * 9 * t)); }
  write("power-buzz.wav", fades(a, 5, 200), -12); }
// mains-hum: quiet 60 Hz electrical hum bed for the cutaways, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 9571), 300, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 60 / SR; a[i] = 0.4 * Math.sin(p) + 0.2 * Math.sin(2 * p) + 0.08 * Math.sin(3 * p) + 0.5 * n[i]; } write("mains-hum.wav", fades(a, 300, 300), -22); }
// plastic-clatter: a plastic shell landing and rattling on a table, 0.9 s
{ const a = len(0.9); const r = rng(9601);
  [0, 0.11, 0.19, 0.26, 0.31].forEach((t, k) => { add(a, svf(noise(SR * 0.012, 9602 + k), 2400, 0.4), 0.9 * Math.pow(0.6, k), t); modal(a, t + 0.001, 620 + 140 * r(), [[1, 1, 1], [2.3, 0.5, 1.7], [4.1, 0.25, 2.5]], 0.45 * Math.pow(0.6, k), 38); });
  write("plastic-clatter.wav", fades(a, 0, 150), -6); }
// glass-lift: an air whoosh with a faint glass ring, 0.8 s
{ const a = len(0.8), n = svf(noise(a.length, 9611), t => 400 + 2400 * Math.sin(Math.PI * Math.min(1, t / 0.8)), 0.4);
  for (let i = 0; i < a.length; i++) a[i] = n[i] * Math.sin(Math.PI * i / a.length);
  modal(a, 0.05, 1760, [[1, 1, 1], [2.32, 0.5, 1.2], [4.25, 0.3, 1.6]], 0.15, 6); write("glass-lift.wav", fades(a, 10, 150), -9); }
// sizzle: hot crackle + fizz (heat), 1.4 s, loops OK
{ const a = len(1.4); add(a, svf(noise(a.length, 9621), 6000, 0.3), 0.35); blips(a, 90, 0, 1.35, 3000, 8000, 0.12, 9622, 260);
  for (let i = 0; i < a.length; i++) a[i] *= 0.7 + 0.3 * Math.sin(2 * Math.PI * 3 * i / SR); write("sizzle.wav", fades(a, 120, 250), -14); }
// shimmer: soft bright chime cluster for light turning white, 1.2 s
{ const a = len(1.2); [0, 0.06, 0.13, 0.2].forEach((t, k) => modal(a, t, [1568, 1976, 2349, 3136][k], [[1, 1, 1], [2.0, 0.3, 1.5]], 0.25, 4)); write("shimmer.wav", fades(a, 5, 300), -12); }
// liquid-slosh: low gurgle inside the can, 1.0 s
{ const a = len(1.0); blips(a, 18, 0, 0.8, 180, 520, 0.4, 9631, 18); add(a, svf(noise(a.length, 9632), 500, 0.5, "low"), 0.25); write("liquid-slosh.wav", fades(a, 30, 250), -10); }
// vapour-hiss: steam escaping from a vent, 2.0 s
{ const a = len(2.0), n = svf(noise(a.length, 9641), t => 4500 - 1200 * t, 0.35);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t / 0.15) * (0.75 + 0.25 * Math.sin(2 * Math.PI * 5 * t)); } write("vapour-hiss.wav", fades(a, 20, 500), -12); }
// cap-pop: a capacitor top bulging with a sharp pop + fizz, 0.6 s
{ const a = len(0.6); add(a, svf(noise(SR * 0.006, 9651), 3200, 0.35), 1.0); thump(a, 0.002, 140, 0.5, 18); add(a, svf(noise(SR * 0.4, 9652), 5000, 0.3), 0.25, 0.03); write("cap-pop.wav", fades(a, 0, 200), -5); }
// flicker-buzz: a failing driver: buzz that stutters on/off, 1.6 s
{ const a = len(1.6); let p = 0; const gate = [[0, 0.12], [0.2, 0.3], [0.42, 0.62], [0.75, 0.82], [0.95, 1.12], [1.3, 1.36]];
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * 120 / SR; const on = gate.some(([x, y]) => t >= x && t < y) ? 1 : 0.05;
    a[i] = (0.5 * Math.sign(Math.sin(p)) + 0.3 * Math.sin(3 * p)) * on; }
  write("flicker-buzz.wav", fades(a, 3, 100), -13); }
// glass-clink: a light glass tap (the dome fixture), 0.6 s
{ const a = len(0.6); add(a, svf(noise(SR * 0.002, 9661), 6000, 0.3), 0.6); modal(a, 0.001, 2100, [[1, 1, 1], [2.32, 0.6, 1.3], [4.25, 0.35, 1.9], [6.8, 0.2, 2.6]], 0.4, 9); write("glass-clink.wav", fades(a, 0, 150), -10); }
