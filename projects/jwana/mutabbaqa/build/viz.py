import sys, numpy as np
from PIL import Image
img = np.array(Image.open('src.png').convert('RGB')).astype(float)
cols = [(255,0,0),(0,255,0),(0,0,255),(255,255,0),(255,0,255),(0,255,255),(255,128,0),(128,0,255),(255,255,255),(0,128,0)]
for i, n in enumerate(sys.argv[2:]):
    m = np.array(Image.open(f'build/mask_{n}.png').convert('L')) > 127
    img[m] = img[m] * 0.5 + np.array(cols[i % len(cols)]) * 0.5
Image.fromarray(img.astype('uint8')).crop((60,280,896,1050)).save(sys.argv[1])
