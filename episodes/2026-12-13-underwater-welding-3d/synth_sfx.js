// Procedural underwater-welding foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, pipe-thud. New: arc-crackle, arc-dry, bubbles, underwater-amb, boil-hiss, arc-zap, underwater-boom, sizzle, switch-clunk, relay-click, machine-hum, deck-air, gas-blow, debris-clink, crack-snap, metal-clunk, shock-zap.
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
// pipe-thud: a heavy hit (kept, used for the habitat landing body)
{ const a = len(0.6); thump(a, 0, 110, 0.8, 16); modal(a, 0, 420, [[1, 1, 1], [2.6, 0.5, 1.5], [4.1, 0.2, 2.5]], 0.35, 14); add(a, svf(noise(SR * 0.05, 7331), 900, 0.5), 0.4); write("pipe-thud.wav", fades(a, 0, 100), -4); }
// ---------- new for underwater-welding ----------
// arc-crackle: a wet welding arc under water (buzzy crackle + bubble rush), 3 s (loops)
{ const a = len(3), r = rng(9101), h = svf(noise(a.length, 9102), 3200, 0.4), l = svf(noise(a.length, 9103), 300, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 100 / SR; const g = Math.abs(r()) > 0.985 ? 1.0 : 0.35; a[i] = g * 0.45 * h[i] + 0.5 * l[i] + 0.12 * Math.sin(p) * (0.6 + 0.4 * Math.sin(2 * Math.PI * i / SR * 13)); }
  blips(a, 120, 0, 2.9, 160, 520, 0.28, 9104, 26); write("arc-crackle.wav", fades(a, 200, 250), -13); }
// arc-dry: the same arc in the dry habitat (crisper, no bubbles), 3 s (loops)
{ const a = len(3), r = rng(9111), h = svf(noise(a.length, 9112), 4200, 0.35);
  for (let i = 0; i < a.length; i++) { const g = Math.abs(r()) > 0.97 ? 1.0 : 0.3; a[i] = g * 0.6 * h[i]; }
  write("arc-dry.wav", fades(a, 200, 250), -15); }
// bubbles: exhaust bubbles rising past the helmet, 3 s (loops)
{ const a = len(3), l = svf(noise(a.length, 9121), 220, 0.7, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.35 * l[i]; blips(a, 70, 0, 2.9, 140, 420, 0.5, 9122, 18); write("bubbles.wav", fades(a, 250, 300), -14); }
// underwater-amb: deep pressure rumble + distant creaks, 4 s (loops)
{ const a = len(4), l = svf(noise(a.length, 9131), t => 90 + 25 * Math.sin(2 * Math.PI * t * 0.25), 0.8, "low"), m = svf(noise(a.length, 9132), 420, 0.6);
  for (let i = 0; i < a.length; i++) a[i] = 1.0 * l[i] + 0.12 * m[i]; write("underwater-amb.wav", fades(a, 500, 500), -22); }
// boil-hiss: water flashing to steam at the arc, 1.6 s
{ const a = len(1.6), n = svf(noise(a.length, 9141), t => 2500 + 1500 * t, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.5 * n[i] * Math.min(1, t / 0.15); } blips(a, 60, 0, 1.5, 300, 900, 0.3, 9142, 30); write("boil-hiss.wav", fades(a, 10, 300), -9); }
// arc-zap: the arc striking (snap + buzz), 0.7 s
{ const a = len(0.7), n = svf(noise(a.length, 9151), 3000, 0.4); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * 120 / SR; a[i] = (0.8 * n[i] + 0.3 * Math.sign(Math.sin(p))) * Math.exp(-t * 5) * (t < 0.01 ? t / 0.01 : 1); }
  thump(a, 0, 220, 0.4, 40); write("arc-zap.wav", fades(a, 0, 120), -6); }
// underwater-boom: a gas pocket going off (low muffled boom + rumble), 1.8 s
{ const a = len(1.8); thump(a, 0, 42, 1.0, 3.2); add(a, svf(noise(a.length, 9161), 160, 0.7, "low"), 0.8); blips(a, 30, 0.05, 1.2, 120, 300, 0.25, 9162, 14);
  for (let i = 0; i < a.length; i++) a[i] *= Math.exp(-i / SR * 2.2); write("underwater-boom.wav", fades(a, 0, 300), -3); }
// sizzle: metal melting under the slag, 2 s (loops)
{ const a = len(2), n = svf(noise(a.length, 9171), 5200, 0.45); for (let i = 0; i < a.length; i++) a[i] = 0.4 * n[i] * (0.7 + 0.3 * Math.sin(2 * Math.PI * i / SR * 5));
  write("sizzle.wav", fades(a, 150, 250), -16); }
// switch-clunk: a knife switch blade seating in its clips, 0.5 s
{ const a = len(0.5); modal(a, 0, 980, METAL, 0.6, 22); thump(a, 0, 150, 0.5, 26); add(a, svf(noise(SR * 0.02, 9181), 2500, 0.5), 0.4); write("switch-clunk.wav", fades(a, 0, 100), -4); }
// relay-click: small contactor click, 0.15 s
{ const a = len(0.15); modal(a, 0, 2400, [[1, 1, 1], [2.4, 0.4, 2]], 0.7, 70); write("relay-click.wav", fades(a, 0, 40), -8); }
// machine-hum: a DC welding machine running (inverter whine + fan), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 9191), 700, 0.6); let p = 0, q = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 120 / SR; q += 2 * Math.PI * 3800 / SR; a[i] = 0.4 * n[i] + 0.25 * Math.sin(p) + 0.03 * Math.sin(q); }
  write("machine-hum.wav", fades(a, 200, 200), -18); }
// deck-air: wind + small waves against the hull, 4 s (loops)
{ const a = len(4), w = svf(noise(a.length, 9201), t => 700 + 300 * Math.sin(2 * Math.PI * t * 0.3), 0.5), l = svf(noise(a.length, 9202), 150, 0.7, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.35 * w[i] + 0.8 * l[i] * (0.6 + 0.4 * Math.sin(2 * Math.PI * t * 0.5)); } write("deck-air.wav", fades(a, 400, 400), -22); }
// gas-blow: gas pushed into the habitat, water burbling out, 2 s
{ const a = len(2), n = svf(noise(a.length, 9211), 1200, 0.5), l = svf(noise(a.length, 9212), 200, 0.6, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.4 * n[i] + 0.7 * l[i]; blips(a, 50, 0, 1.9, 120, 380, 0.5, 9213, 14); write("gas-blow.wav", fades(a, 150, 300), -9); }
// debris-clink: small chunks landing on steel, 0.9 s
{ const a = len(0.9), r = rng(9221); for (let k = 0; k < 10; k++) modal(a, 0.02 + 0.6 * Math.abs(r()), 1500 + 1500 * Math.abs(r()), METAL, 0.25, 50); write("debris-clink.wav", fades(a, 0, 150), -7); }
// crack-snap: brittle weld cracking (sharp snaps), 0.7 s
{ const a = len(0.7), r = rng(9231); for (let k = 0; k < 4; k++) { const t0 = 0.08 * k + 0.02 * Math.abs(r()); add(a, svf(noise(SR * 0.03, 9240 + k), 3500, 0.4), 0.8, t0); modal(a, t0, 2100 + 400 * k, METAL, 0.2, 60); }
  write("crack-snap.wav", fades(a, 0, 120), -5); }
// metal-clunk: the habitat seating on the pipe (big steel hit), 1 s
{ const a = len(1.0); thump(a, 0, 70, 1.0, 6); modal(a, 0, 180, METAL, 0.5, 7); write("metal-clunk.wav", fades(a, 0, 200), -3); }
// shock-zap: a nasty electric shock zap, 0.8 s
{ const a = len(0.8), n = svf(noise(a.length, 9251), 2600, 0.3); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (60 + 40 * Math.sin(2 * Math.PI * t * 9)) / SR; a[i] = (0.6 * n[i] + 0.5 * Math.sign(Math.sin(p))) * (0.5 + 0.5 * Math.abs(Math.sin(2 * Math.PI * t * 11))) * Math.exp(-t * 2.5); }
  write("shock-zap.wav", fades(a, 0, 150), -5); }
