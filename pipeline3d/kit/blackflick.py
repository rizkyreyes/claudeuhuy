# blackflick.py <render.mp4>: finds areas that jump between lit and black in one frame inside a shot (surface touching a haze box)
import subprocess, sys, numpy as np
W, H = 54, 96
for f in sys.argv[1:]:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vf", f"scale={W}:{H}:flags=area,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    A = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(float); out = []
    for i in range(1, len(A)):
        a, b = A[i - 1], A[i]; d = np.abs(b - a)
        if np.median(d) > 12 or d.mean() > 25: continue                       # cut
        m = ((np.minimum(a, b) < 5) & (np.maximum(a, b) > 14))
        if m.mean() > .03: out.append((i + 1, round(100 * m.mean())))
    print(f, len(A), "jumps (frame, % of picture):", out[:40])
