"""voicemask.py <episode folder>...: is the narration clear of the effects? Runs the episode's mix.py and compares voice and
effects in the speech band (300-6000 Hz) for every half second with speech. Target: median >= 14 dB, no half second under 6 dB."""
import os, runpy, sys, tempfile, numpy as np
from scipy.signal import butter, sosfilt
for ep in sys.argv[1:]:
    here = os.getcwd(); os.chdir(ep); old = sys.argv; out = os.path.join(tempfile.gettempdir(), "voicemask.wav"); sys.argv = ["mix.py", out]
    try: G = runpy.run_path("mix.py")
    finally: sys.argv = old; os.chdir(here)
    SR = G["SR"]; sos = butter(4, (300, 6000), "bandpass", fs=SR, output="sos"); h = SR // 2
    V, B = (sosfilt(sos, G[k]) for k in ("vo", "bus")); n = len(V) // h; r = lambda x, i: 20 * np.log10(np.sqrt(np.mean(x[i * h:(i + 1) * h] ** 2)) + 1e-9)
    lv = np.array([r(V, i) for i in range(n)]); lb = np.array([r(B, i) for i in range(n)]); on = lv > np.median(lv) - 12; d = lv - lb
    bad = [(i / 2, round(float(d[i]), 1)) for i in range(n) if on[i] and d[i] < 6]
    print("%s\n  voice over effects: median %.1f dB, worst %.1f dB, under 6 dB in %d of %d half seconds\n  %s" % (os.path.basename(ep), np.median(d[on]), d[on].min(), len(bad), on.sum(), bad))
