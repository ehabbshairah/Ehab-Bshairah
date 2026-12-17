# Cut the movable pieces out of the photo and fill the holes they leave.
# python3 build/prep.py SRC.png  (src may be the 4x upscale; masks are scaled to fit)
import sys, cv2, numpy as np
src = cv2.imread(sys.argv[1]); H, W = src.shape[:2]; S = W / 896
def mask(n, grow=2):
    m = cv2.imread(f'build/mask_{n}.png', 0); m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)
    m = (m > 127).astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((int(9*S)|1,)*2, np.uint8))
    return cv2.dilate(m, np.ones((int(grow*S)|1,)*2, np.uint8))
hole = np.zeros((H, W), np.uint8); boxes = {}
for n in ('front', 'i'):
    m = mask(n, 3); a = cv2.GaussianBlur(m, (0, 0), 1.2 * S)
    ys, xs = np.nonzero(a); x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    rgba = np.dstack([src, a])[y0:y1, x0:x1]; cv2.imwrite(f'build/piece_{n}.png', rgba)
    boxes[n] = [x0 / S, y0 / S, (x1 - x0) / S, (y1 - y0) / S]
    hole |= cv2.dilate(m, np.ones((int(10*S)|1,)*2, np.uint8))
# rebuild the board under the pieces from board pixels only (all food is masked out, so no cheese/grey smears)
food = mask('food', 14) | hole
small = cv2.resize(src, (W // 3, H // 3)); fs = cv2.resize(food, (W // 3, H // 3))
fill = cv2.inpaint(small, (fs > 0).astype(np.uint8) * 255, 25, cv2.INPAINT_TELEA)
fill = cv2.resize(fill, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32)
# light wood grain: directional noise along the board fibres
rng = np.random.default_rng(3); nz = rng.standard_normal((H, W)).astype(np.float32)
k = cv2.getRotationMatrix2D((0, 0), 0, 1)
nz = cv2.GaussianBlur(nz, (0, 0), sigmaX=14 * S, sigmaY=1.2 * S)
M = cv2.getRotationMatrix2D((W / 2, H / 2), 25, 1.0); nz = cv2.warpAffine(nz, M, (W, H), borderMode=cv2.BORDER_REFLECT)
filled = np.clip(fill * (1 + nz[..., None] * 0.9), 0, 255)
soft = cv2.GaussianBlur(hole, (0, 0), 4 * S)[..., None] / 255.0
base = src * (1 - soft) + filled * soft
cv2.imwrite('build/base.png', base.astype(np.uint8))
cv2.imwrite('build/hole.png', hole)
import json; json.dump({'w': 896, 'h': 1195, 'pieces': boxes}, open('build/layers.json', 'w')); print('ok', W, H, boxes)
