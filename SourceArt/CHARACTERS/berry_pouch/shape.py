# The game model of the berry pouch. python3 shape.py CLOTHFOLDER   prints sizes and counts
# Units: cm. X across, -Y away from the hip, Z up. Zero is the hang point, the middle of the waist rope.
import sys, os, numpy as np
from cloth import N, SUB, ROWS, NECK, RIM, NC as NC_, UP, ROPE_R, pattern
nz = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
V = lambda *a: np.array(a, float)
SCALE = .95; NC = NC_ * SCALE; THICK = .13; CORD = .2; KNOT = 41; FOLDER = os.environ.get('CLOTH', '.')
FRONTDIR = nz(np.cross(V(1, 0, 0), UP))                   # level direction in the plane of the tie
FRONTDIR = FRONTDIR * np.sign(-FRONTDIR[1])


def high():
    """The draped cloth: points and soft normals, all N columns, plus the column 0 again at the end."""
    X = np.load(FOLDER + '/cloth.npz')['rest'] * SCALE; du = np.roll(X, -1, 1) - np.roll(X, 1, 1); dv = np.gradient(X, axis=0); n = np.cross(du, dv); n[0] = 0
    k = np.arange(N); n[0] = n[1] + n[1][(N - k) % N]; n = nz(n); o = np.array([X.mean((0, 1))]); n = n * np.sign(((X - o) * n).sum(-1).mean())
    return np.concatenate([X, X[:, :1]], 1), np.concatenate([n, n[:, :1]], 1)


class Mesh:
    """Quad grids. Each grid is one island on the sheet."""
    def __init__(self): self.g = []
    def add(self, P, part, N=None, uv=None, A=None, scale=1., share=None, flip=False):
        P = np.asarray(P, float); ni, nj = P.shape[:2]
        if N is None: N = nz(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
        if flip: N = -N
        if uv is None:
            a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]; b = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0))]; uv = np.stack(np.meshgrid(b, a, indexing='xy'), -1)
        self.g.append(dict(P=P, N=np.asarray(N, float), uv=np.asarray(uv, float), A=np.zeros((ni, nj, 4)) if A is None else np.asarray(A, float), part=part, scale=scale, share=share))


def line(P, step):
    """A soft line through the points, evenly spaced."""
    P = np.asarray(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); o = []
    for i in range(1, len(Q) - 2):
        t = np.linspace(0, 1, 16, endpoint=False)[:, None]; a, b, c, d = Q[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    o = np.vstack(o + [P[-1:]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))]; n = max(int(round(s[-1] / step)), 3) + 1; u = np.linspace(0, s[-1], n); return np.stack([np.interp(u, s, o[:, k]) for k in range(3)], 1)


def tube(m, P, r, up, sides=8, closed=False, part='cord', share=None, s0=0.):
    """Cord. A holds the length along it and the angle round it."""
    n = len(P); T = nz(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else nz(np.gradient(P, axis=0)); u = nz(np.cross(T, np.broadcast_to(up, P.shape))); v = np.cross(T, u); r = np.broadcast_to(r, n)
    if closed: P, T, u, v, r = (np.concatenate([x, x[:1]]) for x in (P, T, u, v, r)); n += 1
    s = s0 + np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; a = np.linspace(0, 2 * np.pi, sides + 1); d = u[:, None] * np.cos(a)[None, :, None] + v[:, None] * np.sin(a)[None, :, None]
    G = P[:, None] + d * r[:, None, None]; A = np.zeros((n, sides + 1, 4)); A[..., 0] = s[:, None]; A[..., 1] = a; A[..., 2] = r[:, None]; uv = np.stack([np.repeat(s[:, None], sides + 1, 1), np.repeat(a[None] * CORD, n, 0)], -1)
    m.add(G.transpose(1, 0, 2), part, N=d.transpose(1, 0, 2), uv=uv.transpose(1, 0, 2), A=A.transpose(1, 0, 2), share=share)


LODS = {0: (2, [0, 2, 4, 7, 10, 13, 16, 19, 22, 25, 28, 31, 34, 37, 40, 43, 46, 49, 52, 55, 58, 61, 64, 67, 70, 73, 75, 77, 79, 81, 83, 86, 90, 93, 96]), 1: (6, [0, 6, 14, 22, 30, 38, 46, 54, 62, 70, 75, 78, 81, 84, 90, 96])}
def build(lod=0):
    H, HN = high(); step, rows = LODS[lod]; m = Mesh(); half = N // 2; F, full, q = pattern(); q = q * 4.55 * SCALE; q = q * np.stack([full, np.ones_like(full)], -1)
    q = np.concatenate([q, q[-1:] + np.linspace(0, RIM * SCALE, ROWS - NECK)[1:, None, None] * [0, 1]]); cols = np.arange(0, half + 1, step)
    def par(r, c, k=0.): return np.stack([*np.meshgrid(np.asarray(r, float), np.asarray(c, float), indexing='ij'), np.full((len(r), len(c)), k), np.zeros((len(r), len(c)))], -1)
    for nm, c in (('front', cols), ('back', cols + half)):
        u = q[np.ix_(rows, cols if nm == 'front' else half - cols)] * ([1, 1] if nm == 'front' else [-1, 1]); hem = np.clip((np.array(rows) - 88.5) / 1.5, 0, 1)[:, None, None] * .05
        m.add(H[np.ix_(rows, c)] + HN[np.ix_(rows, c)] * hem, nm, N=HN[np.ix_(rows, c)], uv=u, A=par(rows, c), scale=1. if nm == 'front' else .7)
        top, n = H[-1, c], HN[-1, c]; up = nz(H[-1, c] - H[-4, c]); lip = np.stack([top + n * .05, top + up * .07 - n * .03, top - n * .17]); ln = np.stack([nz(n + up * .3), up, nz(up * .3 - n)]); w = np.r_[0, np.cumsum(np.linalg.norm(np.diff(top, axis=0), axis=1))]
        m.add(lip, 'rim', N=ln, uv=np.stack(np.meshgrid(w, [0, .13, .27]), -1), A=par([0, 1, 2], c, 1), share='rim')
        ri = [96, 90, 85, 81, 78, 73, 67] if lod == 0 else [96, 90, 84, 81, 78, 73, 67]; off = np.interp(ri, [81, 90, 96], [.15, .165, .17] if lod == 0 else [.22, .20, .17])[:, None, None]; I = H[np.ix_(ri, c)] - HN[np.ix_(ri, c)] * off
        w81 = H[NECK, c] - HN[NECK, c] * off[ri.index(NECK), 0]; ax = (w81 - NC) - ((w81 - NC) @ UP)[:, None] * UP      # under the tie the inside is a plain sleeve, well clear of the outer cloth
        for z, rr in enumerate(ri):
            t = np.clip((NECK - rr) / 8, 0, 1); rx, ry = np.abs(ax[:, 0]).max() * (.92 if lod == 0 else .84), (1.32 if lod == 0 else 1.15); an = np.arctan2(ax @ FRONTDIR / ry, ax[:, 0] / rx); oval = (np.cos(an) * rx)[:, None] * V(1, 0, 0) + (np.sin(an) * ry)[:, None] * FRONTDIR
            if rr < NECK: I[z] = NC + ax * (1 - t) + oval * t - UP * (NECK - rr) * .125
        m.add(I[:, ::-1], 'inside', N=-HN[np.ix_(ri, c)][:, ::-1], uv=q[np.ix_(ri, cols)] * [1, 1], A=par(ri, c, 2)[:, ::-1], scale=.42, share='inside')
        if nm == 'front': wall = I[-1]
        else:      # the dark floor. It closes the view, so nobody sees what is in the bag
            t = np.linspace(0, 1, 5 if lod == 0 else 3)[:, None, None]; G = wall * (1 - t) + I[-1][::-1] * t; m.add(G, 'floor', N=np.broadcast_to(UP, G.shape).copy(), scale=.25)
    # ---- the tie: two turns of twisted cord that lie on the gathers and press in a little
    R = (H[NECK - 2:NECK + 3, :-1] - NC).reshape(-1, 3); a = np.arctan2(R @ FRONTDIR, R[:, 0]); rad = np.hypot(R @ FRONTDIR, R[:, 0]); K = 48 if lod == 0 else 20; th = np.linspace(-np.pi, np.pi, 160, endpoint=False)
    big = np.array([rad[np.abs((a - t + np.pi) % (2 * np.pi) - np.pi) < .16].max() for t in th]); g = np.exp(-.5 * (np.arange(-20, 21) / 5.) ** 2); g /= g.sum(); big = np.convolve(np.r_[big[-20:], big, big[:20]], g, 'valid')
    at = lambda t: np.interp(t % (2 * np.pi), np.r_[th % (2 * np.pi)][np.argsort(th % (2 * np.pi))], big[np.argsort(th % (2 * np.pi))], period=2 * np.pi)
    ring = lambda t, z, o=0.: NC + (at(t) + CORD * .45 + o)[..., None] * (np.cos(t)[..., None] * V(1, 0, 0) + np.sin(t)[..., None] * FRONTDIR) + np.asarray(z)[..., None] * UP
    kd = H[NECK, KNOT] - NC; tk = np.arctan2(kd @ FRONTDIR, kd[0]); t = tk + np.arange(K) / K * 2 * np.pi; sd = 10 if lod == 0 else 5
    tube(m, ring(t, -.185 + .05 * np.sin(t * 2 + 1)), CORD, UP, sd, True, share='turn'); tube(m, ring(t, .185 + .05 * np.sin(t * 2 + 1.6), .03), CORD, UP, sd, True, share='turn')
    p = ring(np.array([tk]), np.zeros(1), .16)[0]; rho = nz(p - NC - UP * ((p - NC) @ UP)); tau = np.cross(UP, rho); b = np.arange(20 if lod == 0 else 8) / (20 if lod == 0 else 8) * 2 * np.pi
    def wrap(tilt, ro, uo, sh, lift):      # one turn across both cords: the two of them make the knot
        ax = nz(UP * np.cos(tilt) + tau * np.sin(tilt)); return p + rho * (lift + ro * np.cos(b))[:, None] + ax * (uo * np.sin(b))[:, None] + tau * (sh + .10 * np.sin(b * 1.))[:, None]
    tube(m, wrap(.30, .36, .47, -.17, .10), CORD * 1.02, tau, sd, True, share='wrap'); tube(m, wrap(.30, .36, .47, .20, .10), CORD * 1.02, tau, sd, True, share='wrap')
    from scipy.ndimage import gaussian_filter1d as gf
    for k, (c1, r1, bend) in enumerate(((KNOT - 9., 46, 1.4), (KNOT + 5., 52, -1.))):      # two short ends lie on the belly
        w = np.linspace(0, 1, 26); cc = KNOT + (c1 - KNOT) * w ** .8 + bend * np.sin(w * 5) * w; rr = NECK - 5 + (r1 - NECK + 5) * w; c0 = np.floor(cc).astype(int); f = (cc - c0)[:, None]; ri = np.round(rr).astype(int); S = H[ri, c0] * (1 - f) + H[ri, c0 + 1] * f; n = HN[ri, c0]
        S = S + n * (CORD * .95); Q = np.vstack([p + rho * .10 + UP * .12 + tau * (-.10 if k == 0 else .14), p + rho * .16 - UP * .22 + tau * (-.14 if k == 0 else .18), S[4:]]); Q[1:] = gf(Q[1:], 1.6, axis=0, mode='nearest'); out = 0
        Q = line(Q, .16 if lod == 0 else .8); rad_ = np.full(len(Q), CORD * .92); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; e = L[-1] - L; rad_ = rad_ * (1 + .30 * np.exp(-((e - .30) / .22) ** 2)) * np.sqrt(np.clip(1 - np.clip(1 - e / .16, 0, 1) ** 2 * .80, 0, 1)); tube(m, Q, rad_, rho + .01, sd, share='tail%d' % k)
        T = nz(Q[-1] - Q[-2]); g_ = m.g[-1]; E = g_['P'][:, -1]; c_ = Q[-1] - T * .08; G = np.stack([E, np.broadcast_to(c_, E.shape)]); m.add(G, 'fray', N=np.broadcast_to(T, G.shape).copy(), uv=np.stack([(E - c_) @ nz(np.cross(T, rho)), (E - c_) @ nz(np.cross(T, np.cross(T, rho)))], -1)[None].repeat(2, 0) * V(1, 0)[:, None, None], share='fray')
    # ---- the loop on the rope: a red leather strip, the same scrap as the patch of the slingshot
    r = ROPE_R + .10; back = lambda z: float(np.interp(z, *(lambda c: (c[:, 2], c[:, 1]))(H[NECK - 40:NECK + 1, 108]))); a = np.linspace(-.15, np.pi + .3, 15 if lod == 0 else 5)
    arc = np.stack([0 * a, r * np.cos(a), r * np.sin(a)], 1); zz = (-3.45, -4.0, -4.5); y1 = [back(z) for z in zz]
    path = np.vstack([[[0, y + .27, z] for y, z in zip(y1, zz)][::-1], [[0, min(y1[0] + .42, .50), -2.4], [0, .5, -1.2]], arc, [[0, -.44, -1.1], [0, y1[0] - .22, -2.4]], [[0, y + .10, z - .03] for y, z in zip(y1, zz)]])
    C = line(path, .26 if lod == 0 else .42); T = nz(np.gradient(C, axis=0)); X = np.broadcast_to(V(1, 0, 0), C.shape); Nn = np.cross(X, T); w = .72; h = .065; o = np.sign((Nn[len(C) // 2] @ C[len(C) // 2])) or 1; Nn = Nn * o
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    prof = [(-w, h * .4), (-w + .06, h), (0, h), (w - .06, h), (w, h * .4), (w, -h * .4), (w - .06, -h), (-w + .06, -h), (-w, -h * .4), (-w, h * .4)]; G = np.stack([C + X * a_ + Nn * b_ for a_, b_ in prof], 0); PN = [nz(V(-1, .7)), V(-.25, 1), V(0, 1), V(.25, 1), nz(V(1, .7)), nz(V(1, -.7)), V(0, -1), V(0, -1), nz(V(-1, -.7)), nz(V(-1, .7))]
    A = np.zeros((len(prof), len(C), 4)); A[..., 0] = s; A[..., 1] = np.array([a_ for a_, _ in prof])[:, None]; A[..., 2] = np.array([b_ for _, b_ in prof])[:, None]; A[..., 3] = s[-1]
    m.add(G, 'strap', N=np.stack([nz(X * a_ + Nn * b_) for a_, b_ in PN], 0), uv=np.stack(np.meshgrid(s, np.r_[0, np.cumsum([np.hypot(prof[i + 1][0] - prof[i][0], prof[i + 1][1] - prof[i][1]) for i in range(len(prof) - 1)])]), -1), A=A, scale=.9)
    for k in (0, -1):
        G = np.stack([np.stack([C[k] - X[k] * a_ + Nn[k] * b_, C[k] + X[k] * a_ + Nn[k] * b_]) for a_, b_ in ((w - .06, h), (w, h * .4), (w, -h * .4), (w - .06, -h))]); m.add(G, 'strapend', N=np.broadcast_to(T[k] * (-1 if k == 0 else 1), (4, 2, 3)).copy(), share='strapend')
    return m


def flat(m):
    """All grids as one mesh. Each face is turned to agree with its normals."""
    P, N_, A, Q, I = [], [], [], [], []; b = 0
    for k, g in enumerate(m.g):
        ni, nj = g['P'].shape[:2]; i = b + np.arange(ni * nj).reshape(ni, nj); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); p = g['P'].reshape(-1, 3); n = g['N'].reshape(-1, 3); l = q - b
        fn = np.cross(p[l[:, 2]] - p[l[:, 0]], p[l[:, 3]] - p[l[:, 1]]); s = (fn * n[l].sum(1)).sum(1)
        if s.sum() < 0: q = q[:, ::-1]
        P.append(p); N_.append(n); A.append(g['A'].reshape(-1, 4)); Q.append(q); I.append(np.full(len(q), k)); b += ni * nj
    return np.concatenate(P), np.concatenate(N_), np.concatenate(A), np.concatenate(Q), np.concatenate(I)


def tris(P, Q, I):
    """One fixed cut to triangles for paint, pictures and export. Returns triangles and the grid of each."""
    T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); J = np.r_[I, I]; a = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1); k = a > 1e-6; return T[k], J[k]


if __name__ == '__main__':
    if len(sys.argv) > 1: FOLDER = sys.argv[1]
    for l in LODS:
        m = build(l); P, _, _, Q, I = flat(m); T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); area = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1); parts = np.array([g['part'] for g in m.g])[I]
        print('LOD', l, 'quads', len(Q), 'triangles', int((area > 1e-7).sum()), {p: int((parts == p).sum()) * 2 for p in dict.fromkeys(parts)}, 'size', np.ptp(P, axis=0).round(2), 'from', P.min(0).round(2), 'to', P.max(0).round(2))
