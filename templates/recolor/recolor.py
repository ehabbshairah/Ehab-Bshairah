"""black clothes: inside the person mask, grey (sweater) and blue (jeans) pixels -> black keeping the knit texture"""
import numpy as np
from PIL import Image, ImageFilter
def recolor(img, mask):
    a = np.asarray(img.convert('RGB')).astype(np.float32) / 255
    m = np.asarray(mask.convert('L')).astype(np.float32) / 255
    mx, mn = a.max(2), a.min(2); v = mx; s = (mx - mn) / np.maximum(mx, 1e-4)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    grey = (s < 0.16) & (v > 0.22)
    blue = (b > r + 0.04) & (b >= g) & (s > 0.12)
    cloth = (grey | blue).astype(np.float32)
    cloth = np.asarray(Image.fromarray((cloth * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32) / 255
    k = (cloth * m)[..., None]
    lum = (0.3 * r + 0.59 * g + 0.11 * b)
    dark = (0.035 + 0.20 * np.power(lum, 1.6))[..., None].repeat(3, 2)        # near black, texture kept
    out = a * (1 - k) + dark * k
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))
if __name__ == '__main__':
    import sys
    recolor(Image.open(sys.argv[1]), Image.open(sys.argv[2])).save(sys.argv[3])
