# Mesh as plain numbers for the picture page. python3 pack.py FOLDER
import sys, json, numpy as np
from shape import *
out = sys.argv[1]
for lod in (0, 1):
    m = build(lod); t = tris(m); T = np.zeros_like(m.P); a, b, c = (m.P[t[:, i]] for i in range(3)); ua, ub, uc = (m.U[t[:, i]] for i in range(3)); e, f, x, y = b - a, c - a, ub - ua, uc - ua; r = x[:, 0] * y[:, 1] - x[:, 1] * y[:, 0]; g = unit((e * y[:, 1:] - f * x[:, 1:]) * np.sign(r)[:, None])
    for i in range(3): np.add.at(T, t[:, i], g)
    ed = sorted({tuple(sorted(z)) for q in m.Q for z in zip(q, q[1:] + q[:1])})
    json.dump(dict(p=m.P.round(5).ravel().tolist(), n=m.N.round(5).ravel().tolist(), t=unit(T).round(5).ravel().tolist(), u=m.U.round(6).ravel().tolist(), i=t.ravel().tolist(), e=np.array(ed).ravel().tolist()), open(f'{out}/lod{lod}.json', 'w')); print(lod, 'mirrored faces', int((r[np.array([len(set(z)) == 3 for z in t])] < 0).sum()))
