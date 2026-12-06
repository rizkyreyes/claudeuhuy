// Procedural washer-counterweight foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept from fire-sprinkler: deny-thud, studio-hum, water-drip, room-tone. New: washer-spin, drum-thump, tub-bang, cabinet-rattle, spring-boing, towel-flop, concrete-thud, bolt-driver, concrete-crack, rubble-fall, bolt-squeal, water-fill, dust-puff, drum-rock.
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
// studio-hum: dark studio bed for the panel macro, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 8111), 260, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 55 / SR; a[i] = 0.7 * n[i] + 0.08 * Math.sin(p) + 0.04 * Math.sin(3 * p); }
  write("studio-hum.wav", fades(a, 400, 400), -26); }
// water-drip: one drop landing on wood, 0.3 s
{ const a = len(0.3); blips(a, 1, 0.0, 0.01, 1100, 1250, 0.6, 6161, 32); thump(a, 0.0, 300, 0.15, 60); write("water-drip.wav", fades(a, 0, 60), -6); }
// room-tone: quiet living room (low air + faint fridge-like hum), 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 20101), 320, 0.7, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 60 / SR; a[i] = 0.8 * n[i] + 0.03 * Math.sin(p) + 0.02 * Math.sin(2 * p); }
  write("room-tone.wav", fades(a, 400, 400), -28); }
// washer-spin: motor whine + drum whoosh, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 30101), 900, 0.5, "band"); let p = 0, q = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * 180 / SR; q += 2 * Math.PI * 1.6 / SR;
    a[i] = 0.5 * n[i] * (0.7 + 0.3 * Math.sin(q)) + 0.12 * Math.sin(p) + 0.05 * Math.sin(2.02 * p) + 0.04 * Math.sin(2 * Math.PI * 27 * t); }
  write("washer-spin.wav", fades(a, 300, 300), -16); }
// drum-thump: the wet lump hitting the drum once per turn, 0.35 s
{ const a = len(0.35); thump(a, 0, 70, 1, 18); add(a, svf(noise(5000, 30201), 400, 0.6, "low"), 0.3); write("drum-thump.wav", fades(a, 0, 80), -6); }
// tub-bang: the tub slamming the cabinet (sheet metal + body), 0.6 s
{ const a = len(0.6); thump(a, 0, 85, 0.9, 14); modal(a, 0, 420, METAL, 0.55, 9); add(a, svf(noise(3000, 30301), 2500, 0.5, "band"), 0.35); write("tub-bang.wav", fades(a, 0, 120), -3); }
// cabinet-rattle: panels buzzing while the washer walks, 1.5 s
{ const a = len(1.5), r = rng(30401);
  for (let k = 0; k < 26; k++) { const t0 = 1.4 * k / 26 + 0.01 * r(); modal(a, t0, 600 + 300 * Math.abs(r()), METAL, 0.18, 30); }
  add(a, svf(noise(a.length, 30402), 160, 0.6, "low"), 0.5); write("cabinet-rattle.wav", fades(a, 30, 200), -8); }
// spring-boing: coil spring stretch, 0.8 s
{ const a = len(0.8); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (320 + 140 * Math.sin(2 * Math.PI * 7 * t) * Math.exp(-t * 3)) / SR; a[i] = Math.sin(p) * Math.exp(-t * 5) * 0.6; }
  write("spring-boing.wav", fades(a, 5, 150), -9); }
// towel-flop: wet towel landing, 0.4 s
{ const a = len(0.4), n = svf(noise(a.length, 30601), 700, 0.7, "low");
  for (let i = 0; i < a.length; i++) a[i] = n[i] * Math.exp(-i / SR * 14); thump(a, 0, 120, 0.25, 30); write("towel-flop.wav", fades(a, 2, 80), -8); }
// concrete-thud: heavy block landing / bolted on, 0.9 s
{ const a = len(0.9); thump(a, 0, 52, 1, 8); add(a, svf(noise(8000, 30701), 900, 0.6, "low"), 0.45); write("concrete-thud.wav", fades(a, 0, 150), -3); }
// bolt-driver: impact driver running a bolt in, 0.7 s
{ const a = len(0.7), r = rng(30801); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (900 + 300 * t) / SR; a[i] = 0.25 * Math.sign(Math.sin(p)) * (0.5 + 0.5 * Math.sin(2 * Math.PI * 28 * t)) * Math.exp(-Math.max(0, t - 0.5) * 30); }
  for (let k = 0; k < 14; k++) modal(a, 0.04 * k, 2200, METAL, 0.12, 50);
  write("bolt-driver.wav", fades(svf(a, 2500, 0.5, "low"), 5, 80), -9); }
// concrete-crack: sharp crack + grit, 0.7 s
{ const a = len(0.7); add(a, svf(noise(1500, 30901), 3000, 0.4, "band"), 1.0); thump(a, 0, 90, 0.6, 20);
  add(a, svf(noise(15000, 30902), 1800, 0.5, "band"), 0.35, 0.05); write("concrete-crack.wav", fades(a, 0, 120), -3); }
// rubble-fall: concrete bits tumbling inside the cabinet, 1.2 s
{ const a = len(1.2), r = rng(31001);
  for (let k = 0; k < 18; k++) { const t0 = 1.0 * Math.abs(r()) ** 1.2; thump(a, t0, 110 + 90 * Math.abs(r()), 0.3 * (1 - t0 * 0.6), 35); add(a, svf(noise(1200, 31002 + k), 1500, 0.6, "band"), 0.2, t0); }
  write("rubble-fall.wav", fades(a, 0, 200), -6); }
// bolt-squeal: a bolt backing out, 0.9 s
{ const a = len(0.9); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (1900 - 500 * t) / SR; a[i] = Math.sin(p) * (0.5 + 0.5 * Math.sin(2 * Math.PI * 23 * t)) * Math.min(1, t * 8) * Math.exp(-t * 2); }
  write("bolt-squeal.wav", fades(a, 10, 150), -12); }
// water-fill: water pouring into a plastic box, 2.4 s
{ const a = len(2.4), n = svf(noise(a.length, 31201), t => 1300 - 350 * t, 0.5, "band");
  for (let i = 0; i < a.length; i++) a[i] = n[i]; blips(a, 50, 0.1, 2.3, 500, 1100, 0.18, 31202, 40); write("water-fill.wav", fades(a, 80, 300), -10); }
// dust-puff: soft air burst, 0.6 s
{ const a = len(0.6), n = svf(noise(a.length, 31301), 500, 0.8, "low");
  for (let i = 0; i < a.length; i++) a[i] = n[i] * Math.exp(-i / SR * 7) * Math.min(1, i / SR * 60); write("dust-puff.wav", fades(a, 0, 100), -10); }
// drum-rock: drum turning back and forth (soft swish + clunk), 1.1 s
{ const a = len(1.1), n = svf(noise(a.length, 31401), t => 500 + 400 * Math.sin(2 * Math.PI * t / 1.1), 0.6, "band");
  for (let i = 0; i < a.length; i++) a[i] = 0.6 * n[i] * Math.sin(Math.PI * i / a.length); thump(a, 0.52, 90, 0.3, 25); write("drum-rock.wav", fades(a, 20, 100), -10); }
