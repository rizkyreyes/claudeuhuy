// Procedural shower-valve foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, studio-hum, room-tone, pipe-flow, toilet-trickle, valve-clunk. New: shower-spray, toilet-flush, tank-refill, spool-slide, steam-hiss, stop-click.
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
// room-tone: quiet house interior, 4 s (loops)
{ const a = len(4), l = svf(noise(a.length, 7201), 220, 0.7, "low"), h = svf(noise(a.length, 7202), 1800, 0.5);
  for (let i = 0; i < a.length; i++) a[i] = 0.9 * l[i] + 0.08 * h[i]; write("room-tone.wav", fades(a, 400, 400), -30); }
// pipe-flow: water rushing through a pipe, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7211), t => 700 + 150 * Math.sin(2 * Math.PI * t * 0.7), 0.35), l = svf(noise(a.length, 7212), 160, 0.6, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.5 * n[i] + 0.7 * l[i]; blips(a, 25, 0, 2.9, 500, 900, 0.12, 7213, 40); write("pipe-flow.wav", fades(a, 300, 300), -14); }
// toilet-trickle: thin water trickle into a bowl, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7271), t => 2600 + 400 * Math.sin(2 * Math.PI * t * 1.3), 0.4);
  for (let i = 0; i < a.length; i++) a[i] = 0.25 * n[i]; blips(a, 60, 0, 2.9, 1300, 2600, 0.18, 7272, 45); write("toilet-trickle.wav", fades(a, 300, 300), -16); }
// valve-clunk: a ball valve lever turned 90 degrees, 0.6 s
{ const a = len(0.6); add(a, svf(noise(SR * 0.25, 7261), 1400, 0.6), 0.25, 0.0); thump(a, 0.26, 120, 0.8, 22); modal(a, 0.26, 1100, METAL, 0.35, 18); write("valve-clunk.wav", fades(a, 10, 100), -4); }
// shower-spray: steady shower hiss on a tray, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7401), 3200, 0.5), l = svf(noise(a.length, 7402), 400, 0.6, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.55 * n[i] + 0.35 * l[i]; blips(a, 80, 0, 2.9, 1500, 3000, 0.08, 7403, 70); write("shower-spray.wav", fades(a, 300, 300), -14); }
// toilet-flush: lever + rushing flush, 2.4 s
{ const a = len(2.4); thump(a, 0, 160, 0.4, 30); const n = svf(noise(a.length, 7411), t => 600 + 500 * Math.exp(-t), 0.4);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] += n[i] * Math.min(1, t / 0.15) * Math.exp(-t * 0.9); } blips(a, 50, 0.2, 2.0, 300, 700, 0.15, 7412, 18); write("toilet-flush.wav", fades(a, 10, 300), -4); }
// tank-refill: fill valve hiss + rising water, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7421), t => 1800 + 200 * t, 0.3);
  for (let i = 0; i < a.length; i++) a[i] = 0.35 * n[i]; blips(a, 40, 0, 2.9, 500, 1000, 0.1, 7422, 30); write("tank-refill.wav", fades(a, 200, 200), -15); }
// spool-slide: metal piston sliding in its sleeve, 0.5 s
{ const a = len(0.5), n = svf(noise(a.length, 7431), t => 2500 - 1500 * t, 0.3);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.4 * n[i] * Math.sin(Math.PI * Math.min(1, t / 0.35)); } modal(a, 0.34, 1600, METAL, 0.25, 40); write("spool-slide.wav", fades(a, 10, 80), -7); }
// steam-hiss: hot water steam burst, 1.6 s
{ const a = len(1.6), n = svf(noise(a.length, 7441), 4500, 0.4); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t / 0.1) * Math.exp(-t * 1.2); } write("steam-hiss.wav", fades(a, 10, 300), -8); }
// stop-click: handle hitting its limit stop, 0.3 s
{ const a = len(0.3); modal(a, 0, 2200, METAL, 0.5, 35); thump(a, 0, 220, 0.3, 50); write("stop-click.wav", fades(a, 0, 60), -6); }
