# Checks. CLOTH=FOLDER python3 check.py [plant]   back faces from 24 sides, room for two fingers, distance to the hip. plant takes six faces out, to show that the check sees a hole
import sys, tempfile, bpy, numpy as np
from show import *
from cloth import HIP
f = tempfile.mkdtemp()
for lod in LODS:
    P, N_, A, Q, I = flat(build(lod)); T = tris(P, Q, I)[0]
    if 'plant' in sys.argv: T = np.delete(T, np.arange(600, 606) if lod == 0 else np.arange(60, 66), 0)
    s = scene((420, 420), 1); s.cycles.use_denoising = False; s.render.film_transparent = True; a = material('m'); n = a.node_tree.nodes; g = n.new('ShaderNodeNewGeometry'); m1 = n.new('ShaderNodeEmission'); m2 = n.new('ShaderNodeEmission'); m1.inputs[0].default_value = (0, .5, 0, 1); m2.inputs[0].default_value = (1, 0, 1, 1); x = n.new('ShaderNodeMixShader'); L = a.node_tree.links; L.new(g.outputs['Backfacing'], x.inputs[0]); L.new(m1.outputs[0], x.inputs[1]); L.new(m2.outputs[0], x.inputs[2]); L.new(x.outputs[0], n['Material Output'].inputs[0])
    o = mesh(s, P, N_, T, None, a); o.data.normals_split_custom_set([(0, 0, 0)] * len(o.data.loops)); shoot(s, [(az, el, 15, 0, -2.8, -6) for el in (-35, 10, 60) for az in range(0, 360, 45)], f + '/h.png', (420, 420), 8)
    im = np.asarray(Image.open(f + '/h.png').convert('RGB')).astype(int); b = (im[..., 0] > 150) & (im[..., 1] < 90) & (im[..., 2] > 150); hit = b.reshape(3, 420, 8, 420).sum((1, 3)); Image.open(f + '/h.png').save(FOLDER + '/holes%d.png' % lod); print('LOD', lod, 'back face pixels in 24 views', int(b.sum()), 'worst view', int(hit.max()), 'at', [int(v) for v in np.unravel_index(hit.argmax(), hit.shape)])
m = build(0); W = np.concatenate([g['P'].reshape(-1, 3) for g in m.g if g['part'] == 'inside']); d = W - NC; z = d @ UP; q = np.stack([d[:, 0], d @ FRONTDIR], 1); top = z.max()
for deep in (.5, 1., 1.5, 2., 2.4):      # two fingers side by side are 2.6 wide and 1.3 thick
    k = (z > top - deep - .35) & (z < top - deep + .35); best = max((np.hypot(np.maximum(np.abs(q[k, 0] - x) - .65, 0), q[k, 1] - y).min() * 2, x, y) for x in np.linspace(-.6, .6, 25) for y in np.linspace(-.6, .6, 25)); print('depth %.1f cm: room %.1f wide, %.1f long, thickness for two fingers %.2f' % (deep, np.ptp(q[k, 0]), np.ptp(q[k, 1]), best[0]), 'middle', np.round(best[1:], 2))
P = np.concatenate([g['P'].reshape(-1, 3) for g in m.g]); r = NC + UP * top; c = P[np.concatenate([np.full(g['P'][..., 0].size, g['part'] in ('front', 'back')) for g in m.g])]
print('reaches the hip at Y', P[:, 1].max().round(2), 'mouth middle', r.round(2), 'mouth direction', UP.round(3), 'belly middle', ((c[c[:, 2] < -3.5].max(0) + c[c[:, 2] < -3.5].min(0)) / 2).round(2), 'lowest', P[:, 2].min().round(2), 'size with loop', np.ptp(P, axis=0).round(2), 'cloth only', np.ptp(c, axis=0).round(2))
