"""cinematic camera on original frames: slow push-in, zoom punch + shake + flash on each shot, fade in/out -> 1080x1920"""
import sys, os, json, glob, math, random
import numpy as np
from PIL import Image
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
shots = json.load(open(sys.argv[3])); FPS = 30
fs = sorted(glob.glob(os.path.join(src, '*.png'))); N = len(fs); T = N / FPS
random.seed(4)
for i, f in enumerate(fs):
    t = i / FPS
    z = 1.0 + 0.06 * (t / T)                                          # slow push-in
    dx = dy = 0.0; flash = 0.0
    for s in shots:
        d = t - s
        if 0 <= d < 0.6:
            z += 0.085 * math.exp(-d / 0.16)
            amp = 14 * math.exp(-d / 0.12)
            dx += amp * math.sin(d * 95 + s); dy += amp * math.cos(d * 77 + s * 2)
            flash += 0.22 * math.exp(-d / 0.06)
    im = Image.open(f).convert('RGB'); w, h = im.size
    cw, ch = w / z, h / z
    cx = w / 2 + dx * w / 1080; cy = h * 0.45 + dy * h / 1920        # framing slightly above centre (head/target)
    cx = min(max(cx, cw / 2), w - cw / 2); cy = min(max(cy, ch / 2), h - ch / 2)
    im = im.resize((1080, 1920), Image.LANCZOS, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))
    fade = min(1.0, t / 0.5, (T - t) / 0.7)
    if flash > 0.005 or fade < 1:
        a = np.asarray(im).astype(np.float32)
        a = (a + flash * (255 - a) * 0.6 + flash * 30) * max(0.0, fade)
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    im.save(os.path.join(out, os.path.basename(f)))
print('fx done', N)
