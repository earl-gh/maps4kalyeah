# The shape of the tirador, from nothing: a freshly cut guava branch, black inner tube strips, a red patch.
# Units: cm. Frame: X across the fork, +Y to the shooter, Z up the handle. It is the frame of the old model.
import numpy as np
nz = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
V = lambda *a: np.array(a, float)
SIDES = 16            # a multiple of 4. The tips stay round in a close picture

# centre line points x, y, z and radius. The branch is crooked and its two arms are not twins.
HANDLE = V((.75, .35, -4.2, 1.33), (.42, .12, -2.4, 1.25), (.02, -.08, .2, 1.2), (-.12, -.05, 2.8, 1.21), (.05, .05, 5.2, 1.27), (.1, .05, 7.4, 1.42))
RIGHT = V((.1, .05, 7.4, 1.3), (1.75, .0, 9.3, 1.18), (3.55, .1, 10.9, 1.1), (5.0, .45, 13.1, 1.06), (5.75, .75, 15.3, .96), (6.75, 1.0, 17.3, .92), (7.15, 1.1, 19.2, .9))
LEFT = V((.1, .05, 7.4, 1.26), (-1.75, .2, 8.9, 1.08), (-4.0, .45, 10.1, 1.0), (-5.75, .5, 12.1, .97), (-6.35, .8, 14.3, .87), (-7.25, 1.05, 16.2, .84), (-7.5, 1.15, 17.9, .82))
# cut twig stubs: start, end, radius at start and end
STUBS = [(V(4.95, .45, 13.0), V(7.0, -.05, 13.4), .62, .48), (V(-3.9, .4, 10.1), V(-4.4, -.85, 8.65), .48, .36)]


def curve(P, n=40):
    """Catmull-Rom line through the points, evenly spaced."""
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(Q) - 2):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]; a, b, c, d = Q[i - 1:i + 3]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.vstack(out + [P[-1:]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out[:, :3], axis=0), axis=1))]
    u = np.linspace(0, s[-1], n); return np.stack([np.interp(u, s, out[:, k]) for k in range(out.shape[1])], 1), u


LINES = {k: curve(p) for k, p in (('handle', HANDLE), ('right', RIGHT), ('left', LEFT))}
# notch for the rubber: how far from the start of the arm, in cm along the arm
NOTCH = {'right': LINES['right'][1][-1] - 1.9, 'left': LINES['left'][1][-1] - 1.75}
# branch nodes: arm, length along it, swelling, width. A twig grew at each of them.
NODES = [('right', 3.3, .13, .6), ('right', 7.35, .2, .7), ('left', 4.75, .17, .6), ('left', 7.6, .12, .55), ('handle', 9.6, .07, .7)]
# flat knife strokes: arm, length along it, side it faces, how deep it goes into the round
SHAVES = [('right', 11.4, (.25, -1, 0), .15), ('right', 10.4, (1, -.2, 0), .11), ('left', 10.2, (-.75, -.7, 0), .12), ('left', 9.2, (.35, -1, 0), .1), ('handle', 1.1, (-.8, -.6, 0), .17), ('handle', 2.0, (.5, -.85, 0), .1), ('right', 5.2, (-.3, -1, .1), .1), ('left', 6.2, (-.1, -1, .1), .1)]
CUT = {'right': (.45, .25, 1.), 'left': (-.1, -.5, 1.), 'handle': (-.42, .2, -1.)}


def at(name, s):
    L, u = LINES[name]; p = np.array([np.interp(s, u, L[:, k]) for k in range(4)])
    q = np.array([np.interp(s + .25, u, L[:, k]) - np.interp(s - .25, u, L[:, k]) for k in range(3)]); return p[:3], nz(q), p[3]


_r = np.random.default_rng(7); _K = _r.normal(size=(9, 3)) * [.75, .75, .42]; _F = _r.uniform(0, 6.28, 9)
def lumps(p): return np.cos(p @ _K.T + _F).mean(-1)


def cone(p, a, b, ra, rb):
    d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)


def sdf(p, stubs=True):
    """Distance to the wood. Below zero is inside."""
    p = np.asarray(p, float); D = []
    for n, (L, u) in LINES.items():
        d = np.full(p.shape[:-1], 1e9)
        for i in range(0, len(L) - 1): d = np.minimum(d, cone(p, L[i, :3], L[i + 1, :3], L[i, 3], L[i + 1, 3]))
        D.append(d)
    d = smin(D[0], smin(D[1], D[2], 1.1), .8)
    if stubs:
        for a, b, ra, rb in STUBS: d = smin(d, cone(p, a, b, ra, rb), .45)
    d = d - .16 * lumps(p)
    for n, s, h, w in NODES:
        c, t, r = at(n, s); q = p - c; near = np.linalg.norm(q, axis=-1) < 3; d = d - near * h * np.exp(-((q @ t) / w) ** 2)
    for n, s, v, k in SHAVES:
        c, t, r = at(n, s); v = nz(V(*v) - t * (V(*v) @ t)); q = p - c; w = np.exp(-((q @ t) / 1.25) ** 4) * (np.linalg.norm(q, axis=-1) < 3); f = q @ v - (r - k); d = np.where(w > .01, d + w * (np.maximum(d, f) - d), d)
    for n in ('right', 'left'):       # the carved notch
        c, t, r = at(n, NOTCH[n]); q = p - c; h = q @ t; near = np.linalg.norm(q, axis=-1) < 2
        d = d + near * .13 * np.exp(-(h / .62) ** 4)
    return d


def grad(p, e=.04, **k):
    return nz(np.stack([sdf(p + e * np.eye(3)[i], **k) - sdf(p - e * np.eye(3)[i], **k) for i in range(3)], -1))


def out(c, d, far=2.6, **k):
    """Walk from the centre outwards and stop on the wood."""
    d = nz(d); lo = np.zeros(d.shape[:-1]); hi = np.full(d.shape[:-1], far)
    for t in np.linspace(0, far, 53)[1:]:
        s = sdf(c + d * t, **k); new = (s > 0) & (hi == far); hi = np.where(new, t, hi)
    lo = hi - .05
    for _ in range(12):
        m = (lo + hi) / 2; s = sdf(c + d * m[..., None], **k) > 0; hi = np.where(s, m, hi); lo = np.where(s, lo, m)
    return c + d * hi[..., None]


class Mesh:
    """A list of quad grids. Each grid is one island on the sheet."""
    def __init__(self): self.g = []
    def add(self, P, part, N=None, A=None, uv=None, wrap=None, scale=1., W=0., flip=False, grp=None, share=None):
        P = np.asarray(P, float); ni, nj = P.shape[:2]
        if N is None:
            Q = np.concatenate([P[:, -2:-1], P, P[:, 1:2]], 1) if wrap else P
            du = np.gradient(Q, axis=0); dv = np.gradient(Q, axis=1); N = nz(np.cross(du, dv))
            if wrap: N = N[:, 1:-1]; N[:, 0] = N[:, -1] = nz(N[:, 0] + N[:, -1])
        if flip: N = -N
        if uv is None:
            a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]; b = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0))]
            uv = np.stack(np.meshgrid(a, b, indexing='ij'), -1)
        self.g.append(dict(P=P, N=N, A=np.zeros((ni, nj, 4)) if A is None else np.asarray(A, float), uv=uv, part=part, scale=scale, grp=grp, share=share, W=np.broadcast_to(np.asarray(W, float), (ni, nj)).copy()))


def ribbon(m, C, Wd, w, t, part, W=0., ends=(1, 1), inner=True, A=0., Nn=None, wob=0., seed=0, share=None):
    """A cut rubber strip along the points C. Wd is the direction of its width."""
    C = np.asarray(C, float); n = len(C); T = nz(np.gradient(C, axis=0)); Wd = np.broadcast_to(Wd, C.shape)
    if Nn is None: Wd = nz(Wd - T * (Wd * T).sum(-1, keepdims=True)); Nn = np.cross(T, Wd)
    r = np.random.default_rng(seed); w = np.broadcast_to(w, n)[:, None] / 2; t = np.broadcast_to(t, n)[:, None] / 2
    ja = r.uniform(-wob, wob, (n, 1)); jb = r.uniform(-wob, wob, (n, 1))      # scissors never cut straight
    a, b = C + Wd * (w + ja) + Nn * t, C - Wd * (w + jb) + Nn * t; c, d = b - 2 * Nn * t, a - 2 * Nn * t
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; W = np.broadcast_to(W, n)[:, None]
    grp = object()
    def side(p, q, N, x0, x1):
        At = np.zeros((n, 2, 4)); At[:, :, 0] = s[:, None]; At[:, 0, 1] = x0; At[:, 1, 1] = x1; At[:, :, 2] = A; At[:, :, 3] = (0 if abs(x0) != abs(x1) or x0 != x1 else 1)
        G = np.stack([p, q], 1); m.add(G, part, N=np.repeat(N[:, None], 2, 1), A=At, W=np.repeat(W, 2, 1), grp=grp, share=share and (share, x0, x1))
    side(c, b, -Wd, -1, -1); side(b, a, Nn, -1, 1); side(a, d, Wd, 1, 1)
    if inner: side(d, c, -Nn, 1, -1)
    for e, k in ((ends[0], 0), (ends[1], -1)):
        if e:
            G = np.stack([np.stack([a[k], d[k]]), np.stack([b[k], c[k]])]); N = np.broadcast_to(T[k] * (1 if k else -1), (2, 2, 3))
            if k == 0: G = G[::-1]
            At = np.zeros((2, 2, 4)); At[..., 3] = 1; At[..., 0] = s[k]; At[..., 2] = A; m.add(G, part, N=N, A=At, W=np.broadcast_to(W[k], (2, 2)), share='tag end')


def tie(m, c, ax, u, ra, rb, part, W=0., turns=3, cord=.17, sides=8):
    """Turns of a thin rubber string, pulled tight. Each turn is a ridge, and the ridges climb like a screw."""
    ax = nz(ax); u = nz(u - ax * (u @ ax)); v = np.cross(ax, u); th = np.linspace(0, 2 * np.pi, sides + 1); R = []; Ar = []
    k = 2 * turns + 1
    for i in range(k):
        up = i % 2; h = (i - (k - 1) / 2) * cord * .5; e = (.02 if not up else cord * .62) - (.2 if i in (0, k - 1) else 0) + (.03 if i == 3 else 0)
        z = h + cord * .5 * (th / np.pi - 1) * (i not in (0, k - 1))
        o = .12 if i in (0, k - 1) else 1.                       # both ends close on the strips
        R.append(c + ax * z[:, None] + u * (o * (ra + e) * np.cos(th))[:, None] + v * (o * (rb + e) * np.sin(th))[:, None]); Ar.append(np.stack([z, np.full(len(th), up), th, 0 * th], 1))
    R = np.array(R); R[:, -1] = R[:, 0]; m.add(R.transpose(1, 0, 2)[::-1], part, A=np.array(Ar).transpose(1, 0, 2)[::-1], W=W, N=None, share='tie')
    g = m.g[-1]; o = nz(g['P'] - c - ax * ((g['P'] - c) @ ax)[..., None])
    if (g['N'] * o).sum() < 0: g['N'] = -g['N']
    n = nz(.5 * (g['N'][0] + g['N'][-1])); g['N'][0] = g['N'][-1] = n


def wood(m):
    n = SIDES
    def frame(t, x=None):
        f = nz(V(0, -1, 0) - t * (V(0, -1, 0) @ t)); return f, np.cross(t, f)      # start of each ring: the target side
    def ring(name, s, sgn=1):
        c, t, r = at(name, s); f, g = frame(t); a = np.arange(n) / n * 2 * np.pi; d = f * np.cos(a)[:, None] + g * np.sin(a)[:, None] * sgn
        return out(c, d, stubs=False), c
    # handle, bottom to fork. The bottom is a slanted knife cut.
    U = LINES['handle'][1]; hs = np.r_[.95, 1.8, 2.9, 4.5, 6.1, 7.6, 8.9, 9.8, 10.7]; H = [ring('handle', s) for s in hs]
    def cutring(R, C, t, cp, cn):
        """Slide a ring along the branch on to the plane of the knife cut."""
        k = ((cp - R) @ cn) / (t @ cn); return R + t * k[:, None]
    def close(rows):
        rows = np.roll(rows, -(n // 4), 1); return np.concatenate([rows, rows[:, :1]], 1)
    def attr(P, name, ss): # length along the branch, offset from the centre line, arm number
        A = np.zeros(P.shape[:2] + (4,)); A[..., 0] = np.asarray(ss)[:, None]; return A
    def cap(R, t, part, bev=.1):
        cn = nz(np.cross(R[n // 4] - R[0], R[n // 2] - R[0])); cn = cn if cn @ t > 0 else -cn; c = R.mean(0); r = np.linalg.norm(R - c, axis=1, keepdims=True)
        I = c + (R - c) * (1 - bev * 1.3 / r) + cn * bev * .8; b = np.stack([close(R[None])[0], close(I[None])[0]]); q = nz(R - c); N0 = nz(q * .7 + cn * .75); N = np.stack([close(N0[None])[0]] * 2)
        A = np.zeros((2, n + 1, 4)); A[1, :, 1] = 1; m.add(b, 'bevel', N=N, A=A)
        G = np.stack([I[:n // 2], I[n - 1:n // 2 - 1:-1]]); e1 = nz(R[0] - c); e2 = np.cross(cn, e1); uv = np.stack([(G - c) @ e1, (G - c) @ e2], -1); A = np.zeros((2, n // 2, 4)); A[..., :2] = uv; A[..., 2] = r.mean()
        m.add(G, part, N=np.broadcast_to(cn, G.shape), A=A, uv=uv - uv.min((0, 1)))
    P = np.array([h[0] for h in H]); c, t, r = at('handle', .55); R = cutring(P[0], c, t, c, nz(V(*CUT['handle']))); P = np.concatenate([R[None], P[1:]])
    Pc = close(P); N = grad(Pc, stubs=False); m.add(Pc, 'handle', N=N, A=attr(Pc, 'handle', np.r_[.55, hs[1:]])); cap(P[0], -t, 'cut')
    # the crotch: a line of points from the front to the back, over the saddle between the arms
    top = P[-1]; J = V(.05, .05, 7.55); a = np.linspace(0, np.pi, n // 2 + 1)[1:-1]
    # the direction leans a little, because the arms are not twins
    S = out(J, np.stack([-.02 * np.sin(a), -np.cos(a), np.sin(a)], 1), far=4.5, stubs=False)
    for name, sgn in (('right', 1), ('left', -1)):
        L = LINES[name][1][-1]; q = NOTCH[name]
        ss = np.r_[2.7, 3.4, 4.2, 5.3, 6.4, 7.0, 7.6, 8.4, 9.7, q - 1.1, q - .5, q + .5, L - .5] if name == 'right' else np.r_[2.6, 3.4, 4.2, 4.9, 5.7, 6.8, 7.6, 8.5, q - .95, q - .5, q + .5, L - .5]
        rows = [ring(name, s, sgn)[0] for s in ss]
        half = [top[(sgn * i) % n] for i in range(n // 2 + 1)] + list(S[::-1]); base = np.array(half); c, t, r = at(name, L - .5); rows[-1] = cutring(rows[-1], c, t, c, nz(V(*CUT[name])))
        mid = []                      # two soft rows between the crotch and the first ring of the arm
        for k in (.36, .7):
            M = base * (1 - k) + rows[0] * k; g = grad(M, stubs=False)
            for _ in range(6): M = M - g * sdf(M, stubs=False)[:, None] * .9; g = grad(M, stubs=False)
            mid.append(M)
        G = close(np.concatenate([base[None], np.array(mid + rows)])); N = grad(G, stubs=False)
        if sgn < 0: G, N = G[:, ::-1], N[:, ::-1]
        m.add(G, name, N=N, A=attr(G, name, np.r_[.6, 1.36, 2.07, ss])); cap(rows[-1], t, 'cut')
    relax(m)
    # twig stubs, sunk into the arm
    for i, (a, b, ra, rb) in enumerate(STUBS):
        t = nz(b - a); f = nz(np.cross(t, V(0, 0, 1))); g = np.cross(t, f); k = 8; th = np.arange(k + 1) / k * 2 * np.pi; d = f * np.cos(th)[:, None] + g * np.sin(th)[:, None]; ln = np.linalg.norm(b - a)
        root = a + t * (.72 if i == 0 else .55); rr = ra * (1.42 if i == 0 else 1.35)
        cn = nz(t + (V(0, .1, .45) if i == 0 else V(.4, 0, -.2))); R = np.array([root + d * rr, root + t * .26 + d * (ra * 1.02), b + d * rb]); R[2] += t * (((b - R[2]) @ cn) / (t @ cn))[:, None]
        A = np.zeros((3, k + 1, 4)); A[..., 0] = V(0, .3, ln)[:, None]; m.add(R, 'stub', N=nz(np.stack([d + t * .5, d + t * .35, d])), A=A)
        I = b + (R[2] - b) * .82 + cn * .06; m.add(np.stack([R[2], I]), 'bevel', N=np.stack([nz(d * .7 + cn * .75)] * 2), A=np.stack([np.zeros((k + 1, 4)), np.ones((k + 1, 4))]))
        G = np.stack([I[:4], I[7:3:-1]]); uv = np.stack([(G - b) @ f, (G - b) @ np.cross(cn, f)], -1); A = np.zeros((2, 4, 4)); A[..., :2] = uv; A[..., 2] = rb; m.add(G, 'cut', N=np.broadcast_to(cn, G.shape), A=A, uv=uv - uv.min((0, 1)))


# ---------------------------------------------------------------- rubber and patch
BAND_W, BAND_T = 1.05, .2
PATCH_L, PATCH_H, PATCH_T = 6.6, 3.7, .24


def anchors():
    """Where the bands leave the fork: the point of the tie, the direction of the arm, the pull direction."""
    A = {}
    for n in ('right', 'left'):
        c, t, r = at(n, NOTCH[n]); y = nz(V(0, 1, 0) - t * t[1]); A[n] = dict(c=c, t=t, y=y, r=r, p=c + y * (r + .62))
    return A


REST_POUCH = np.eye(4); REST_POUCH[:3, 3] = (-.35, 4.35, 8.1)
_a = np.radians(-38); REST_POUCH[:3, :3] = np.array([[1, 0, 0], [0, np.cos(_a), -np.sin(_a)], [0, np.sin(_a), np.cos(_a)]])
_b = np.radians(-5); REST_POUCH[:3, :3] = np.array([[np.cos(_b), 0, np.sin(_b)], [0, 1, 0], [-np.sin(_b), 0, np.cos(_b)]]) @ REST_POUCH[:3, :3]


def patch(fold):
    """The middle line of the patch in its own frame: X long, Z high, -Y to the target. fold 0 = lazy cradle, 1 = closed round a stone."""
    s = np.linspace(-1, 1, 201) * PATCH_L / 2
    if fold: k = np.where(abs(s) < 1.45, 1 / .98, 0)          # half circle round the stone, then straight ends
    else: k = .085 + .05 * np.cos(s * 1.1)
    an = np.r_[0, np.cumsum((k[1:] + k[:-1]) / 2 * np.diff(s))]; an -= an[100]
    if fold: an = np.clip(an, -1.47, 1.47)
    x = np.r_[0, np.cumsum(np.cos((an[1:] + an[:-1]) / 2) * np.diff(s))]; y = -np.r_[0, np.cumsum(np.sin((an[1:] + an[:-1]) / 2) * np.diff(s))]
    return s, x - x[100], y - y[100], an


def relax(m, c=V(0, 0, 8.), rad=3.4, steps=14):
    """Even out the faces round the crotch. Every point stays on the wood."""
    g = [x for x in m.g if x['part'] in ('handle', 'right', 'left')]; P = np.concatenate([x['P'].reshape(-1, 3) for x in g]); key, inv = np.unique(P.round(4), axis=0, return_inverse=True); inv = inv.ravel(); E = set(); o = 0
    for x in g:
        ni, nj = x['P'].shape[:2]; d = inv[o:o + ni * nj].reshape(ni, nj); o += ni * nj
        for a, b in ((d[1:], d[:-1]), (d[:, 1:], d[:, :-1])): E |= {(min(p, q), max(p, q)) for p, q in zip(a.ravel(), b.ravel()) if p != q}
    E = np.array(sorted(E)); w = np.clip((rad - np.linalg.norm(key - c, axis=1)) / 1.2, 0, 1)[:, None]; n = np.zeros(len(key)); np.add.at(n, E.ravel(), 1); X = key.copy(); i = np.where(w[:, 0] > 0)[0]
    for _ in range(steps):
        S = np.zeros_like(X); np.add.at(S, E[:, 0], X[E[:, 1]]); np.add.at(S, E[:, 1], X[E[:, 0]]); X = X + .5 * w * (S / n[:, None] - X); X[i] -= grad(X[i], stubs=False) * sdf(X[i], stubs=False)[:, None]
    o = 0
    for x in g: k = x['P'].size // 3; x['P'] = X[inv[o:o + k]].reshape(x['P'].shape); x['N'] = grad(x['P'], stubs=False); o += k


def rubber(m, taut, M=None):
    A = anchors(); M = REST_POUCH if M is None else M; tf = lambda p: np.asarray(p, float) @ M[:3, :3].T + M[:3, 3]; rot = lambda v: np.asarray(v, float) @ M[:3, :3].T
    s, X, Y, an = patch(taut); mid = lambda q: np.stack([np.interp(q, s, X), np.interp(q, s, Y), 0 * np.asarray(q, float)], -1)
    ang = lambda q: np.interp(q, s, an); nor = lambda q: np.stack([-np.sin(ang(q)), -np.cos(ang(q)), 0 * np.asarray(q, float)], -1); tan = lambda q: np.stack([np.cos(ang(q)), -np.sin(ang(q)), 0 * np.asarray(q, float)], -1)
    # patch: an uneven piece cut by hand
    u = V(-1, -.78, -.52, -.34, -.12, .12, .34, .52, .8, 1) * PATCH_L / 2; v = V(-1, -.4, .4, 1)
    hi = V(.6, .87, 1.0, .97, .94, 1.0, 1.03, .97, .82, .56) * PATCH_H / 2; lo = V(.54, .9, .96, 1.02, 1.04, 1.0, .97, 1.0, .9, .6) * PATCH_H / 2; bow = np.r_[-.06, np.zeros(8), .05]
    G = np.zeros((10, 4, 3)); Nn = np.zeros((10, 4, 3)); At = np.zeros((10, 4, 4)); cup = .3 if not taut else .42
    for i in range(10):
        for j in range(4):
            h = v[j] * (hi[i] if v[j] > 0 else lo[i]); q = u[i] + bow[i] * v[j]; e = cup * (v[j] ** 2) * (1 - .65 * abs(u[i] * 2 / PATCH_L) ** 2)
            G[i, j] = mid(q) + nor(q) * e + V(0, 0, h); Nn[i, j] = nz(nor(q) - V(0, 0, 1) * 2 * cup * v[j] / (PATCH_H / 2) * .6); At[i, j] = q, h, 0, 0
    W1 = np.ones((10, 4)); F, B = tf(G + Nn * PATCH_T / 2), tf(G - Nn * PATCH_T / 2); a2 = At.copy(); a2[..., 2] = 1
    m.add(F, 'patch', N=rot(Nn), A=At, W=W1, flip=False); m.add(B[:, ::-1], 'patch', N=-rot(Nn)[:, ::-1], A=a2[:, ::-1], W=W1)
    b = [(i, 0) for i in range(10)] + [(9, j) for j in range(1, 4)] + [(i, 3) for i in range(8, -1, -1)] + [(0, j) for j in (2, 1)] + [(0, 0)]; I = np.array(b)
    f, k = F[I[:, 0], I[:, 1]], B[I[:, 0], I[:, 1]]; o = np.roll(f[:-1], -1, 0) - np.roll(f[:-1], 1, 0); o = np.concatenate([o, o[:1]]); O = nz(np.cross(o, f - k)); c0 = f.mean(0)
    if (O * (f - c0)).sum() < 0: O = -O
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(f, axis=0), axis=1))]; Ar = np.zeros((len(I), 2, 4)); Ar[..., 0] = L[:, None]; Ar[:, 1, 1] = 1; m.add(np.stack([k, f], 1), 'patchrim', N=np.stack([O, O], 1), A=Ar, W=1.)
    ends = {}
    for name, sg in (('right', 1), ('left', -1)):
        g = A[name]; wd = g['t']; y = g['y']; x = np.cross(y, wd)
        # loop round the notch of the arm, both ends pinched in the tie
        r = g['r'] - .13 + .16; ph = np.radians(np.linspace(-138, 138, 13)); th = ph
        body = [g['c'] + (-y * np.cos(p) + x * np.sin(p)) * r for p in th]; rr = out(g['c'], np.array([-y * np.cos(p) + x * np.sin(p) for p in th]), stubs=False) ; body = rr + nz(rr - g['c']) * (BAND_T / 2 + .02)
        C = np.vstack([g['p'] - x * .13, body, g['p'] + x * .13]); wl = np.r_[.72, .95, np.full(11, BAND_W), .95, .72]; ribbon(m, C, wd, wl, BAND_T, 'rubber', ends=(0, 0), wob=.03, seed=3 + sg, share='fork loop')
        tie(m, g['p'] - y * .08, y, x, .3, .43, 'tie')
        # loop through the slit of the patch
        qe = PATCH_L / 2 * sg; ce = mid(qe); te = tan(qe) * sg; ne = nor(qe); qi = sg * (PATCH_L / 2 - .85)
        T0 = ce + te * .55; h = PATCH_T / 2 + BAND_T / 2 + .015; C = np.array([T0 + ne * .12 + te * .12, ce + te * .08 + ne * h, mid(sg * (PATCH_L / 2 - .42)) + nor(sg * (PATCH_L / 2 - .42)) * h, mid(qi) + nor(qi) * (h * .95), mid(qi - sg * .13), mid(qi) - nor(qi) * (h * .95), mid(sg * (PATCH_L / 2 - .42)) - nor(sg * (PATCH_L / 2 - .42)) * h, ce + te * .08 - ne * h, T0 - ne * .12 + te * .12])
        ribbon(m, tf(C), rot(V(0, 0, 1)), V(.6, .82, .9, .9, .9, .9, .9, .82, .6), .17, 'rubber', W=1., ends=(0, 0), wob=.02, seed=9 + sg, share='patch loop'); tc = tf(T0 + te * .1); tdir = rot(te)
        tie(m, tc, tdir, rot(ne), .28, .37, 'tie', W=1.)
        # the band itself
        p0 = g['p'] + y * .1; p1 = tc + tdir * .1; n = 18; t = np.r_[0, .03, .065, .11, .165, .225, .29, .37, .46, .55, .635, .71, .78, .84, .895, .945, .98, 1]
        if taut: C = p0 + (p1 - p0) * t[:, None]; w = np.r_[.6, .64, .66, np.full(n - 5, .6), .56, .54]; th_ = np.full(n, .13)
        else:
            q1 = p0 + y * 3.1 + V(0, 0, .1); q2 = p1 + tdir * 3.6 + V(sg * .2, .5, -1.5); tt = t[:, None]; C = (1 - tt) ** 3 * p0 + 3 * (1 - tt) ** 2 * tt * q1 + 3 * (1 - tt) * tt ** 2 * q2 + tt ** 3 * p1
            w = np.r_[.62, .78, .95, 1.04, np.full(n - 7, BAND_W), 1.0, .84, .6]; th_ = np.full(n, BAND_T)
        wv = nz(wd * (1 - t[:, None]) + rot(V(0, 0, 1)) * t[:, None]); ribbon(m, C, wv, w, th_, 'rubber', W=t, ends=(0, 0), wob=.035 if not taut else .02, seed=20 + sg, share='band'); ends[name] = (p0, p1, np.linalg.norm(np.diff(C, axis=0), axis=1).sum())
        # the short free ends behind each tie
        q = g['p'] + y * .2 - x * .16 * sg; C = np.array([q, q + y * .5 - x * .16 * sg - V(0, 0, .04), q + y * .95 - x * .5 * sg - V(0, 0, .3)]); ribbon(m, C, wd, V(.6, .74, .66), .15, 'rubber', ends=(0, 1), wob=.04, seed=30 + sg, share='tag')
        nn = rot(ne); q = tc + tdir * .1 - nn * .1; C = np.array([q, q + tdir * .42 - nn * .12, q + tdir * .8 - nn * .36]); ribbon(m, C, rot(V(0, 0, 1)), V(.5, .62, .55), .14, 'rubber', W=1., ends=(0, 1), wob=.04, seed=40 + sg, share='tag 2')
    return ends


def build(taut=0, M=None):
    """taut 1 with M gives the slingshot with its patch closed and pulled to the place M."""
    m = Mesh(); wood(m); e = rubber(m, taut, M); return m, e


def flat(m):
    """One list of points, quads and corner values."""
    P = np.concatenate([g['P'].reshape(-1, 3) for g in m.g]); N = np.concatenate([g['N'].reshape(-1, 3) for g in m.g]); A = np.concatenate([g['A'].reshape(-1, 4) for g in m.g]); W = np.concatenate([g['W'].ravel() for g in m.g]); Q = []; I = []; o = 0
    for k, g in enumerate(m.g):
        ni, nj = g['P'].shape[:2]; i, j = np.meshgrid(np.arange(ni - 1), np.arange(nj - 1), indexing='ij'); a = o + (i * nj + j).ravel(); q = np.stack([a, a + nj, a + nj + 1, a + 1], 1)
        n = np.cross(P[q[:, 2]] - P[q[:, 0]], P[q[:, 3]] - P[q[:, 1]]); s = (n * N[q].mean(1)).sum()
        if s < 0: q = q[:, ::-1]
        Q.append(q); I.append(np.full(len(q), k)); o += ni * nj
    return P, N, A, W, np.concatenate(Q), np.concatenate(I)


if __name__ == '__main__':
    m, e = build(); P, N, A, W, Q, I = flat(m); print('quads', len(Q), 'triangles', 2 * len(Q), 'islands', len(m.g)); from collections import Counter
    c = Counter(); [c.update({m.g[i]['part']: 2}) for i in I]; print(dict(c)); print('size', P.min(0).round(2), P.max(0).round(2))
    for k, v in e.items(): print(k, 'band rest length', round(v[2], 2))
    n = np.cross(P[Q[:, 2]] - P[Q[:, 0]], P[Q[:, 3]] - P[Q[:, 1]]); print('faces against their normal', int(((n * N[Q].mean(1)).sum(1) < 0).sum()), 'tiny faces', int((np.linalg.norm(n, axis=1) / 2 < .002).sum()))
