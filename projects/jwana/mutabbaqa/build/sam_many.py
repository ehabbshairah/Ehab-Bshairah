import sys, json, numpy as np
from PIL import Image
from rembg import new_session, remove
img = Image.open('src.png').convert('RGB'); sess = new_session('sam')
spec = json.loads(sys.argv[1])
for name, pts in spec.items():
    pr = [{'type': 'point', 'data': [abs(x), abs(y)], 'label': 0 if x < 0 else 1} for x, y in pts]
    out = remove(img, session=sess, sam_prompt=pr, only_mask=True); out.save(f'build/mask_{name}.png')
    print(name, (np.array(out) > 127).sum())
