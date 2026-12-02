// Procedural thermostat-wall foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, room-tone, furnace-hum, burner-ignite, thermostat-click, wind-outside. New: door-creak, wind-gust, boil-bubble, vent-whoosh, sun-shimmer, insulation-push, tuft-thud, tv-hum, relay-flutter.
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
// furnace-hum: basement furnace running (low rumble + 60/120 Hz hum + air), 3 s (loops)
{ const a = len(3), lo = svf(noise(a.length, 501), 180, 0.5, "low"), air = svf(noise(a.length, 502), 900, 0.8);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.8 * lo[i] + 0.25 * air[i] + 0.10 * Math.sin(2 * Math.PI * 60 * t) + 0.06 * Math.sin(2 * Math.PI * 120 * t); }
  write("furnace-hum.wav", fades(a, 250, 250), -14); }
// burner-ignite: igniter tick + gas catching with a soft whump, 1.0 s
{ const a = len(1.0); add(a, svf(noise(SR * 0.006, 511), 3500, 0.5), 0.8);
  const n = svf(noise(a.length, 512), t => 250 + 1400 * Math.min(1, t / 0.12), 0.8); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] += 0.9 * n[i] * Math.min(1, t / 0.05) * Math.exp(-t * 2.2); }
  thump(a, 0.03, 70, 0.7, 9); write("burner-ignite.wav", fades(a, 0, 150), -5); }
// thermostat-click: relay click on the wall, 0.25 s
{ const a = len(0.25); add(a, svf(noise(SR * 0.004, 561), 3000, 0.5), 1); modal(a, 0.001, 1900, METAL, 0.2, 70); write("thermostat-click.wav", fades(a, 0, 40), -8); }
// wind-outside: winter wind (slow swelling band noise), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 591), t => 500 + 250 * Math.sin(2 * Math.PI * 0.4 * t), 0.9);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.6 + 0.4 * Math.sin(2 * Math.PI * 0.33 * t)); }
  write("wind-outside.wav", fades(a, 300, 300), -16); }
// door-creak: front door swinging open (slow pitched squeak + latch), 1.2 s
{ const a = len(1.2); add(a, svf(noise(SR * 0.01, 701), 2400, 0.5), 0.7);
  const n = noise(a.length, 702); for (let i = 0; i < a.length; i++) { const t = i / SR, f = 380 + 160 * Math.sin(2 * Math.PI * 1.3 * t);
    a[i] += 0.35 * Math.sin(2 * Math.PI * f * t + 3 * Math.sin(2 * Math.PI * 23 * t)) * Math.min(1, t / 0.1) * Math.exp(-t * 1.4) + 0.05 * n[i]; }
  write("door-creak.wav", fades(a, 0, 200), -9); }
// wind-gust: cold gust through the open door (fast swell of band noise), 1.6 s
{ const a = len(1.6), n = svf(noise(a.length, 711), t => 600 + 900 * Math.sin(Math.PI * Math.min(1, t / 1.6)), 0.8);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * Math.min(1, t / 1.6)); }
  write("wind-gust.wav", fades(a, 50, 200), -9); }
// boil-bubble: pot boiling on the stove, 2.0 s
{ const a = len(2.0); add(a, svf(noise(a.length, 721), 1200, 0.9), 0.15); blips(a, 60, 0, 1.9, 250, 700, 0.35, 722);
  write("boil-bubble.wav", fades(a, 100, 200), -11); }
// vent-whoosh: warm air rushing out of the floor register, 1.4 s
{ const a = len(1.4), n = svf(noise(a.length, 731), t => 300 + 700 * Math.min(1, t / 0.3), 0.85);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t / 0.08) * Math.exp(-t * 1.2); }
  write("vent-whoosh.wav", fades(a, 0, 250), -8); }
// sun-shimmer: soft warm glassy swell when the sunbeam hits, 1.5 s
{ const a = len(1.5); for (let i = 0; i < a.length; i++) { const t = i / SR, e = Math.sin(Math.PI * Math.min(1, t / 1.5));
    a[i] = e * (0.4 * Math.sin(2 * Math.PI * 880 * t) + 0.25 * Math.sin(2 * Math.PI * 1320 * t) + 0.15 * Math.sin(2 * Math.PI * 1760 * t + 0.5)); }
  add(a, svf(noise(a.length, 741), 6000, 0.6), 0.06); write("sun-shimmer.wav", fades(a, 50, 200), -14); }
// insulation-push: fluffy insulation stuffed into the wire hole (soft crunchy rustle), 0.6 s
{ const a = len(0.6), n = svf(noise(a.length, 751), 2600, 0.7); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.exp(-t * 5) * (0.6 + 0.4 * Math.sin(2 * Math.PI * 31 * t)); }
  thump(a, 0.02, 120, 0.3, 25); write("insulation-push.wav", fades(a, 0, 100), -10); }
// tuft-thud: a tuft of insulation landing on wood, 0.3 s
{ const a = len(0.3); thump(a, 0, 140, 0.6, 30); add(a, svf(noise(SR * 0.05, 761), 900, 0.6, "low"), 0.4); write("tuft-thud.wav", fades(a, 0, 60), -14); }
// tv-hum: TV and lamp warming the wall (faint high whine + buzz), 2.0 s
{ const a = len(2.0); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.2 * Math.sin(2 * Math.PI * 120 * t) + 0.05 * Math.sin(2 * Math.PI * 15700 * t) + 0.08 * Math.sin(2 * Math.PI * 240 * t); }
  write("tv-hum.wav", fades(a, 200, 300), -20); }
// relay-flutter: furnace relay clicking on/off (short cycling), 0.4 s
{ const a = len(0.4); for (const t0 of [0, 0.09]) { add(a, svf(noise(SR * 0.004, 771 + t0 * 100), 3200, 0.5), 0.9, t0); modal(a, t0 + 0.001, 1700, METAL, 0.2, 80); }
  write("relay-flutter.wav", fades(a, 0, 60), -8); }
