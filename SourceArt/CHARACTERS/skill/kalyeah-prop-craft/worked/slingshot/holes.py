# Does any back face show? Looks from many sides with every back face in pure magenta. python3 holes.py [plant]
import sys, os, tempfile, bpy, numpy as np
from show import *; from rig import *
from PIL import Image
d = data(); tot = 0; f = tempfile.mkdtemp()
if 'plant' in sys.argv: d['Q'] = np.delete(d['Q'], np.arange(60, 66), 0)      # a planted fault: six faces are missing
for nm, (P, N), c, sc in (('rest', pose(d), (0, 1.5, 7.5), 25), ('pulled patch', pose(d, 1, pulled()), (0, 40, 15), 12)):
    s = scene((420, 420), 1); s.render.film_transparent = True; a = material('m'); n = a.node_tree.nodes; g = n.new('ShaderNodeNewGeometry'); m1 = n.new('ShaderNodeEmission'); m2 = n.new('ShaderNodeEmission'); m1.inputs[0].default_value = (0, .5, 0, 1); m2.inputs[0].default_value = (1, 0, 1, 1); x = n.new('ShaderNodeMixShader'); L = a.node_tree.links; L.new(g.outputs['Backfacing'], x.inputs[0]); L.new(m1.outputs[0], x.inputs[1]); L.new(m2.outputs[0], x.inputs[2]); L.new(x.outputs[0], n['Material Output'].inputs[0])
    o = mesh(s, P, N, d['Q'], None, a); o.data.normals_split_custom_set([(0, 0, 0)] * len(o.data.loops)); V_ = [(az, el, sc, *c) for el in (-35, 5, 45) for az in range(0, 360, 45)]; shoot(s, V_, f + '/h.png', (420, 420), 8); im = np.asarray(Image.open(f + '/h.png').convert('RGB')).astype(int); b = (im[..., 0] > 150) & (im[..., 1] < 90) & (im[..., 2] > 150); hit = b.reshape(3, 420, 8, 420).sum((1, 3)); print('OUT', nm, 'back face pixels in 24 views', int(b.sum()), 'worst view', int(hit.max()), 'at', np.unravel_index(hit.argmax(), hit.shape)); Image.open(f + '/h.png').save(os.environ.get('HOLES', f) + f'/holes_{nm[:4]}.png')
