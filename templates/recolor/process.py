"""frames dir -> person masks (u2net_human_seg, smoothed over time) -> black clothes -> out dir"""
import os, sys, glob, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from recolor import recolor
from rembg import new_session, remove
src, mdir, out = sys.argv[1:4]; os.makedirs(mdir, exist_ok=True); os.makedirs(out, exist_ok=True)
fs = sorted(glob.glob(os.path.join(src, '*.png')))
s = new_session('u2net_human_seg')
for f in fs:
    mp = os.path.join(mdir, os.path.basename(f))
    if not os.path.exists(mp): remove(Image.open(f), session=s, only_mask=True).save(mp)
print('masks done', flush=True)
M = lambda i: np.asarray(Image.open(os.path.join(mdir, os.path.basename(fs[max(0, min(len(fs) - 1, i))])))).astype(np.float32)
for i, f in enumerate(fs):
    m = 0.25 * M(i - 1) + 0.5 * M(i) + 0.25 * M(i + 1)              # temporal smoothing against flicker
    recolor(Image.open(f), Image.fromarray(m.astype(np.uint8))).save(os.path.join(out, os.path.basename(f)))
print('recolor done', flush=True)
