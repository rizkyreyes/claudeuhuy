// Procedural fire-sprinkler foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept from brick-veneer: deny-thud, studio-hum, water-drip, house-creak. New: room-tone, fire-crackle, fire-whoomp, smoke-air, pipe-groan, bubble-squeeze, pressure-whine, glass-burst, shard-tinkle, plug-clank, jet-blast, spray-hiss, fire-douse, ghost-swell.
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
// house-creak: wood framing under strain, 1.2 s
{ const a = len(1.2), r = rng(9601);
  for (let i = 0; i < a.length; i++) { const t = i / SR, f = 140 + 60 * Math.sin(2 * Math.PI * 1.3 * t); const pulse = Math.max(0, Math.sin(2 * Math.PI * f * t)) ** 6;
    a[i] = pulse * (0.6 + 0.4 * r()) * Math.sin(Math.PI * Math.min(1, t / 1.2)); }
  write("house-creak.wav", fades(svf(a, 900, 0.5), 30, 200), -9); }
// ---------- new for fire-sprinkler ----------
// room-tone: quiet living room (low air + faint fridge-like hum), 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 20101), 320, 0.7, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 60 / SR; a[i] = 0.8 * n[i] + 0.03 * Math.sin(p) + 0.02 * Math.sin(2 * p); }
  write("room-tone.wav", fades(a, 400, 400), -28); }
// fire-crackle: paper/wood fire, roar + crackles, 3 s (loops)
{ const a = len(3), roar = svf(noise(a.length, 20201), t => 380 + 120 * Math.sin(2 * Math.PI * 0.7 * t), 0.4, "low"), r = rng(20202);
  for (let i = 0; i < a.length; i++) a[i] = 0.9 * roar[i];
  for (let k = 0; k < 70; k++) { const t0 = 2.9 * Math.abs(r()); modal(a, t0, 1800 + 3500 * Math.abs(r()), [[1, 1, 1], [1.9, 0.5, 1.5]], 0.25 * Math.abs(r()), 160); }
  write("fire-crackle.wav", fades(a, 300, 300), -14); }
// fire-whoomp: paper catching (soft whoosh up + low body), 1.0 s
{ const a = len(1.0), n = svf(noise(a.length, 20301), t => 200 + 1600 * t, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t / 0.25) * Math.exp(-Math.max(0, t - 0.25) * 4); }
  thump(a, 0.15, 70, 0.5, 6); write("fire-whoomp.wav", fades(a, 10, 200), -6); }
// smoke-air: gentle rising air for smoke, 1.6 s
{ const a = len(1.6), n = svf(noise(a.length, 20401), t => 600 + 500 * t, 0.6);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * t / 1.6); } write("smoke-air.wav", fades(a, 20, 200), -14); }
// pipe-groan: water under pressure in the line (low tonal groan), 1.4 s
{ const a = len(1.4), n = svf(noise(a.length, 20501), 140, 0.3, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (62 + 6 * Math.sin(2 * Math.PI * 0.9 * t)) / SR; a[i] = (0.4 * Math.sin(p) + 0.6 * n[i]) * Math.sin(Math.PI * t / 1.4); }
  write("pipe-groan.wav", fades(a, 30, 200), -9); }
// bubble-squeeze: the air bubble getting smaller (falling glassy tone), 0.7 s
{ const a = len(0.7); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (900 + 900 * t) / SR; a[i] = 0.5 * Math.sin(p) * Math.exp(-t * 3) * Math.min(1, t / 0.05); }
  write("bubble-squeeze.wav", fades(a, 5, 150), -12); }
// pressure-whine: stress rising in the glass (rising whine + rumble), 1.5 s
{ const a = len(1.5), n = svf(noise(a.length, 20701), t => 300 + 3000 * t * t, 0.15); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (500 + 1600 * t * t) / SR; a[i] = (0.35 * Math.sin(p) + 0.4 * n[i]) * (t / 1.5) ** 1.5; }
  write("pressure-whine.wav", fades(a, 30, 20), -10); }
// glass-burst: the bulb shatters (sharp crack + glassy ring), 0.9 s
{ const a = len(0.9); add(a, svf(noise(SR * 0.03, 20801), 5000, 0.5, "high"), 1.0);
  modal(a, 0, 3100, [[1, 1, 1], [2.3, 0.6, 1.4], [4.1, 0.4, 2], [6.7, 0.25, 3]], 0.6, 9); modal(a, 0.01, 4700, METAL, 0.3, 12); thump(a, 0, 120, 0.4, 25);
  write("glass-burst.wav", fades(a, 0, 200), -3); }
// shard-tinkle: glass bits hitting brass, 1.0 s
{ const a = len(1.0), r = rng(20901);
  for (let k = 0; k < 14; k++) { const t0 = 0.8 * Math.abs(r()) ** 1.3; modal(a, t0, 3500 + 4000 * Math.abs(r()), [[1, 1, 1], [2.7, 0.4, 2]], 0.25 * (1 - t0), 60); }
  write("shard-tinkle.wav", fades(a, 0, 150), -10); }
// plug-clank: the cap knocked out (metal clank), 0.6 s
{ const a = len(0.6); modal(a, 0, 1350, METAL, 0.6, 16); thump(a, 0, 220, 0.3, 40); modal(a, 0.22, 1400, METAL, 0.25, 22); write("plug-clank.wav", fades(a, 0, 120), -6); }
// jet-blast: water bursting out onto the deflector, 1.4 s
{ const a = len(1.4), n = svf(noise(a.length, 21101), t => 900 + 2500 * Math.exp(-t * 3), 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t / 0.03) * (0.4 + 0.6 * Math.exp(-t * 2.5)); }
  thump(a, 0, 90, 0.5, 10); write("jet-blast.wav", fades(a, 0, 250), -4); }
// spray-hiss: steady sprinkler spray, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 21201), 2600, 0.6), l = svf(noise(a.length, 21202), 500, 0.7, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.6 * n[i] + 0.4 * l[i]; blips(a, 40, 0.1, 3.9, 900, 1600, 0.12, 21203, 50); write("spray-hiss.wav", fades(a, 300, 300), -16); }
// fire-douse: water on flames (steam sizzle), 1.8 s
{ const a = len(1.8), n = svf(noise(a.length, 21301), t => 4500 - 1500 * t, 0.4);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t / 0.08) * Math.exp(-t * 1.6); }
  write("fire-douse.wav", fades(a, 0, 300), -8); }
// ghost-swell: the movie "every sprinkler at once" whoosh (reverse swell), 1.2 s
{ const a = len(1.2), n = svf(noise(a.length, 21401), t => 800 + 1800 * t, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (t / 1.2) ** 2; } write("ghost-swell.wav", fades(a, 10, 30), -8); }
