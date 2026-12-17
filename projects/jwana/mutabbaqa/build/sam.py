# SAM point-prompt segmentation of single pieces. usage: python sam.py NAME x,y [x,y ...] [-x,y negative]
import sys, numpy as np
from PIL import Image
from rembg import new_session, remove
img = Image.open('src.png').convert('RGB')
sess = new_session('sam')
name = sys.argv[1]; prompts = []
for a in sys.argv[2:]:
    lab = 0 if a.startswith('-') else 1
    x, y = map(int, a.lstrip('-').split(','))
    prompts.append({'type': 'point', 'data': [x, y], 'label': lab})
out = remove(img, session=sess, sam_prompt=prompts, only_mask=True)
out.save(f'build/mask_{name}.png')
m = np.array(out) > 127; print(name, m.sum())
