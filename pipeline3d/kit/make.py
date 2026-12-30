# kit/make.py: build_scene.py = shared head + kit + checks/mid1.py, mid2.py, cam.py. Run in the episode folder; checks/title.txt holds the first comment line, seed.txt the seed.
import os, re
H = os.path.dirname(os.path.abspath(__file__)); rd = lambda p: open(p, encoding='utf-8').read(); kit = lambda n: rd(os.path.join(H, n))
s = rd(os.path.join(H, '../../episodes/2027-01-15-load-bearing-wall-3d/build_scene.py')); L = s.split('\n')
i = next(k for k, l in enumerate(L) if l.startswith('# cues and states')) - 1; ti, seed = rd('checks/title.txt').strip().split('\n')
head = '\n'.join(['# ' + ti] + L[1:i]).replace('random.seed(142)', f'random.seed({seed})')
a = s.index('# ---------- rings, bursts'); b = s.index('# =====================================================================================================\n# SET A'); fxs = '\n'.join(l for l in s[a:b].split('\n') if not l.startswith(('CUTS_ =', 'next_cut =')))
t = s.index('fx.glare(threshold'); c = s.index('SHOTS = ['); d = s.index('cam_loc, cam_tgt, cam_lens = []'); tail = s[d:]
tail = re.sub(r'AP_ = \{.*\}\n', 'AP_ = {"main": (0, 0, 8)}\n', tail, count=1)
tail = tail.replace('u = p if k == 0 else 0.35 * p + 0.65 * ease(p)', 'u = p if k == 0 or t1 - t0_ < .5 else 0.35 * p + 0.65 * ease(p)')
tail = re.sub(r'bake_scalar\(cam_d, "dof\.aperture_fstop".*\n', 'bake_scalar(cam_d, "dof.aperture_fstop", [FST(t, (g_ - l).length) for t, l, g_ in zip(TS, cam_loc, cam_tgt)])\n', tail, count=1)
tail = tail.replace('"anchors": anchors}', '"anchors": anchors, "marks": MARKS}')
out = head + '\n' + kit('lib1.py') + '\n' + rd('checks/mid1.py') + '\n' + fxs + kit('lib2.py') + rd('checks/mid2.py') + '\n' + s[t:c] + rd('checks/cam.py') + tail
open('build_scene.py', 'w', encoding='utf-8', newline='\n').write(out); compile(out, 'build_scene.py', 'exec'); print('built', len(out))
