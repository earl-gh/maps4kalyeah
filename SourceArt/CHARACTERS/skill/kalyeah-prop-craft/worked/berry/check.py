# Checks. python3 check.py FOLDER   back faces from 26 views, near and far (once with 12 faces left out on purpose, which it must find), and the share of violet in the look
import sys, os, subprocess, numpy as np
from PIL import Image
out = sys.argv[1]; here = os.path.dirname(os.path.abspath(__file__)); V = [(a, e) for e in (-50, -15, 20, 55) for a in range(0, 360, 60)] + [(0, 89), (0, -89)]
def run(name, lod, mode, plant=0): subprocess.run(['node', here + '/shot.js', out, f'{out}/{name}.png', '320', '320', '7'] + [f'{a},{e},3.2,0,0,.3,{lod},{mode}' for a, e in V], env={**os.environ, 'PLANT': str(plant)}, stdout=subprocess.DEVNULL); return Image.open(f'{out}/{name}.png').convert('RGB')
for nm, lod, pl in (('near', 0, 0), ('far', 1, 0), ('near, faces missing', 0, 12)):
    a = np.asarray(run('ck', lod, 3, pl)).astype(int); print('back face pixels', nm, int(((a[..., 0] > 120) & (a[..., 1] < 60) & (a[..., 2] < 60)).sum()))
a = np.asarray(run('ck', 0, 0).convert('HSV')).astype(float); h, s, v = a[..., 0] * 360 / 255, a[..., 1] / 255, a[..., 2] / 255; k = (s > .2) & (v > .1); b = k & (h > 140) & (h < 340); print('hue of the body, 1 50 99 100 percent', np.percentile(h[b], (1, 50, 99, 100)).round(), '| violet share', ((h > 235) & (h < 330) & k).sum() / k.sum())
