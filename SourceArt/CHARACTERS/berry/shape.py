# The berry, built from nothing. Centimeters, Z up along the stem, zero in the middle of the body, -Y is the front.
# python3 shape.py   prints size and counts of the near (0) and far (1) version
import numpy as np
from numba import njit, prange
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

R, SEAM = 1.27, 2.02           # half width; the polar angle where the two UV discs meet
TOP, BOT, PXC = (.335, .335, .318), (.815, .195, .172), 1024      # UV discs: center and radius
st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


# ---------------------------------------------------------------- the soft body, without cracks
def body(th, ph):
    """A ripe berry that gives a little: widest below the middle, a soft bowl at the stem, slack places on the cheeks."""
    th, ph = np.broadcast_arrays(np.asarray(th, float), np.asarray(ph, float)); s, c = np.sin(th), np.cos(th)
    slack = .014 * np.sin(2 * ph + .7) * s ** 2 + .006 * np.sin(3 * ph + 1.9 + 1.1 * c) * s ** 3 + .010 * np.sin(ph - 1.) * c * s
    r = R * (1 + .026 * np.sin(2 * th) ** 2 + .012 * np.sin(th) ** 2 * -c + slack / R)
    r = r - .010 * np.exp(-((th - .42) / .26) ** 2) * (.5 + .5 * np.cos(5 * ph + .9 + .5 * np.sin(ph)))      # soft pleats round the stem
    x, y = r * s * np.sin(ph), -r * s * np.cos(ph)
    z = r * .965 * c - .20 * np.exp(-(th / .30) ** 2) + .045 * np.exp(-((np.pi - th) / .50) ** 2) + .012 * s ** 2 * np.sin(ph + .5)
    return np.stack([x, y, z], -1)


def body_normal(th, ph, e=1e-3):
    t = np.maximum(th, 2 * e); a = body(t + e, ph) - body(t - e, ph); b = body(t, ph + e) - body(t, ph - e); return unit(np.cross(a, b))


# ---------------------------------------------------------------- cracks: the way the rift cracks run, but in fruit skin
# The stem bowl is the heart of the star. Each leg bends left and right, swells and pinches, and thins to a point. Forks have about half the width.
def bend(q, times=1):
    for _ in range(times):      # round the corners: the skin is soft
        a, b = q[:-1], q[1:]; q = np.concatenate([q[:1], np.stack([a * .72 + b * .28, a * .28 + b * .72], 1).reshape(-1, 3), q[-1:]])
    return q


def leg(t0, t1, ph, wide, side, peak=.35, tip=.008):
    """Opens like a real split: a point, the widest place at peak, then a long thin end."""
    n = len(side); u = np.linspace(0, 1, n); t = t0 + (t1 - t0) * u; p = ph + np.asarray(side) / (R * np.maximum(np.sin(t), .3)); w = wide / 2 * np.where(u < peak, st(-.25 * peak, peak, u) ** .8, 1 - .92 * (np.maximum(u - peak, 0) / (1 - peak)) ** 1.15) * np.where(np.arange(n) % 2, 1.12, .88)
    return bend(np.c_[t, p, np.maximum(w, tip)], 2)


def fork(m, at, dth, side, wide):
    i = int(at * (len(m) - 1)); t, p, _ = m[i]; n = len(side); u = np.linspace(0, 1, n); return bend(np.c_[t + dth * u, p + np.asarray(side) / (R * np.sin(t)), np.maximum(wide / 2 * (1 - .9 * u ** 1.2), .008)], 2)


def cracks():
    A = leg(.36, 1.38, .12, .086, [0, .055, -.065, .07, -.055, .06, -.03, .01], .36); A1 = fork(A, .42, .34, [0, .16, .20, .36, .42], .054); A2 = fork(A, .62, .24, [0, -.12, -.15, -.27], .040)
    B = leg(.36, 1.08, 2.30, .068, [0, -.055, .055, -.05, .02], .42); B1 = fork(B, .55, .22, [0, .12, .15, .25], .036)
    D = leg(1.00, 1.62, -1.75, .064, [-.10, .00, -.03, .10, .08, .19], .45)
    E = leg(np.pi - .40, 2.25, -.55, .058, [0, .05, -.045, .035, -.01], .40)
    return [A, A1, A2, B, B1, D, E]


CR = cracks()
_s = []
for q in CR:
    P = body(q[:, 0], q[:, 1]); _s.append(np.c_[P[:-1], q[:-1, 2], P[1:], q[1:, 2]])
SEG = np.concatenate(_s)


@njit(parallel=True, cache=False)
def _dist(P, S):
    n = len(P); o = np.empty(n); w = np.empty(n); f = np.empty(n); K1, K2 = .010, .060
    for i in prange(n):
        m = 1e9; a1 = 0.; a2 = 0.; ww = 0.
        for pas in range(2):
            for j in range(len(S)):
                ax, ay, az = P[i, 0] - S[j, 0], P[i, 1] - S[j, 1], P[i, 2] - S[j, 2]; bx, by, bz = S[j, 4] - S[j, 0], S[j, 5] - S[j, 1], S[j, 6] - S[j, 2]; l = bx * bx + by * by + bz * bz + 1e-12
                t = min(1., max(0., (ax * bx + ay * by + az * bz) / l)); r = S[j, 3] + (S[j, 7] - S[j, 3]) * t
                d = np.sqrt((ax - bx * t) ** 2 + (ay - by * t) ** 2 + (az - bz * t) ** 2) - r
                if pas == 0: m = min(m, d)
                else: q = np.sqrt(l); e = q * np.exp(-(d - m) / K2); a1 += q * np.exp(-(d - m) / K1); a2 += e; ww += e * r
        o[i] = m - K1 * np.log(max(a1 / .03, 1.)) * .5; f[i] = m - K2 * np.log(a2 / .10); w[i] = ww / a2
    return o, w, f


def dist(P):
    """Distance to the edge of the nearest crack in cm (minus inside), half the width there, and a wide smooth distance without creases for the skin round it."""
    s = P.shape[:-1]; d, w, f = _dist(np.ascontiguousarray(P.reshape(-1, 3), float), SEG); d, w, f = d.reshape(s), w.reshape(s), f.reshape(s); return d, w, f


@njit(parallel=True, cache=False)
def _cells(q, T, lo, hi):
    n = len(q); a = np.full(n, 9.); b = np.full(n, 9.)
    for k in prange(n):
        i, j, l = int(np.floor(q[k, 0])), int(np.floor(q[k, 1])), int(np.floor(q[k, 2]))
        for x in range(i - 1, i + 2):
            for y in range(j - 1, j + 2):
                for z in range(l - 1, l + 2):
                    h = T[(x * 73 + y * 1179 + z * 283 + x * y * 7) % 4096]; d = np.sqrt((x + h[0] - q[k, 0]) ** 2 + (y + h[1] - q[k, 1]) ** 2 + (z + h[2] - q[k, 2]) ** 2) / (lo + hi * h[3])
                    if d < a[k]: b[k] = a[k]; a[k] = d
                    elif d < b[k]: b[k] = d
    return a, b


def pulp(P):
    """Soft juice sacs in the open flesh, long in the direction of the core."""
    a, b = _cells(np.ascontiguousarray(P * np.array([1, 1, .8]) / .066), np.random.default_rng(3).random((4096, 4)), 1., 0.); return a, st(.0, .55, b - a)


def height(P, th, fine=True):
    """How far the skin sits above the soft body. The skin is a thin film: it ends in a thin edge that lifts a little, and the soft flesh swells right under it."""
    d, w, f = dist(P); deep = .011 * st(.0, .035, w); wall = np.minimum(.018, w * .7 + .003); e = .006
    h = -deep * st(0, 1, (e - d) / (e + wall)) + .003 * st(.006, .05, w) * np.exp(-(np.maximum(f, 0) / .16) ** 2) * st(-.020, .016, d)
    if fine:
        inn = st(.9, 2.2, -d / wall); k = inn > 0; e = np.zeros_like(h); e[k] = pulp(P[k])[1]; h = h + inn * (.002 * (e - .5) * st(.010, .035, w) + .009 * st(.008, .035, w) * st(.1, 1, -d / np.maximum(w, .012)))
    scar = np.pi - np.asarray(th); h = h + .008 * np.exp(-((scar - .15) / .06) ** 2) - .018 * st(.13, .05, scar)      # the ring that the flower left
    return h, d, w, f


# ---------------------------------------------------------------- UV
def disc_uv(th, ph, low):
    c, r = (BOT, (np.pi - th) / (np.pi - SEAM)) if low else (TOP, th / SEAM); a = -ph if low else ph
    return np.stack([c[0] + c[2] * r * np.sin(a), c[1] - c[2] * r * np.cos(a)], -1)


# ---------------------------------------------------------------- the mesh of the body: columns follow the cracks
def grid(rows, reg=1.):
    off = lambda n: (np.array([-1, -.45, 0, .45, 1]) if n == 5 else np.array([-1, 0, 1])); T = np.concatenate([rows]); nr = len(T)
    order = sorted(range(len(CR)), key=lambda k: np.median(CR[k][:, 1]) % (2 * np.pi)); base = []; owner = []
    for n, k in enumerate(order):
        nxt = np.median(CR[order[(n + 1) % len(order)]][:, 1]) % (2 * np.pi) + (2 * np.pi if n == len(order) - 1 else 0); me = np.median(CR[k][:, 1]) % (2 * np.pi); gap = nxt - me; fill = max(0, int(round(gap * R / .125)) - 5)
        for j, o in enumerate((-2, -1, 0, 1, 2)): owner.append((k, o))
        owner += [None] * fill
    m = len(owner) + len(owner) % 2; owner += [None] * (m - len(owner)); I, J, V, Y = [], [], [], []; e = 0; shift = np.median(CR[order[0]][:, 1]) % (2 * np.pi) - 2 * 2 * np.pi / m; reg_t = shift + np.arange(m) * 2 * np.pi / m
    ix = lambda i, j: i * m + j % m
    def eq(c, y, w):
        nonlocal e
        for a, v in c: I.append(e); J.append(a); V.append(v * w)
        Y.append(y * w); e += 1
    for i, t in enumerate(T):
        for j in range(m):
            eq([(ix(i, j), 1)], reg_t[j], .05)
            wrap = lambda jj: 2 * np.pi * (jj // m); eq([(ix(i, j - 1), 1), (ix(i, j), -2), (ix(i, j + 1), 1)], -(wrap(j - 1) + wrap(j + 1)), .5)
            if 0 < i < nr - 1: eq([(ix(i - 1, j), 1), (ix(i, j), -2), (ix(i + 1, j), 1)], 0, .8)
            if owner[j]:
                k, o = owner[j]; q = CR[k]; q = q[np.argsort(q[:, 0])]
                if q[0, 0] - .02 <= t <= q[-1, 0] + .02:
                    c = np.interp(t, q[:, 0], q[:, 1]) % (2 * np.pi); c += 2 * np.pi * round((reg_t[j] - c) / (2 * np.pi)); w = max(np.interp(t, q[:, 0], q[:, 2]), .018); s = R * np.sin(t); u = {0: 0, 1: w * .95, 2: w + .075}[abs(o)] * np.sign(o) / s; near = 1.
                    if k in (1, 2, 4):     # a fork leaves its mother slowly
                        mo = CR[{1: 0, 2: 0, 4: 3}[k]]; cm = np.interp(t, mo[:, 0], mo[:, 1]); d = abs((c - cm + np.pi) % (2 * np.pi) - np.pi) * s; near = float(st(.16, .34, d))
                    eq([(ix(i, j), 1)], c + u, 3. * near + .001)
    X = coo_matrix((V, (I, J)), (e, nr * m)).tocsr(); Y = np.array(Y); x = spsolve((X.T @ X).tocsc(), X.T @ Y).reshape(nr, m)
    for _ in range(400):      # columns keep a smallest distance and never cross
        g = np.diff(np.c_[x, x[:, :1] + 2 * np.pi], axis=1); need = np.maximum(.030 / (R * np.sin(T))[:, None] - g, 0) * .5
        if need.max() < 1e-4: break
        x = x - need + np.roll(need, 1, 1)
    return x


class Mesh:
    def __init__(s): s.P, s.N, s.U, s.Q, s.n, s.part = [], [], [], [], 0, []
    def add(s, P, N, U, Q, part): s.P.append(np.reshape(P, (-1, 3))); s.N.append(np.reshape(N, (-1, 3))); s.U.append(np.reshape(U, (-1, 2))); s.Q += [tuple(int(v) + s.n for v in q) for q in Q]; s.part += [part] * len(Q); s.n += len(s.P[-1])
    def done(s): s.P, s.N, s.U = map(np.concatenate, (s.P, s.N, s.U)); return s


def strip(nr, m, closed): return [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(nr - 1) for j in range(m if closed else m - 1)]
def ladder(m, base, flip): r = [(base + j, base + j + 1, base + m - 2 - j, base + m - 1 - j) for j in range(m // 2 - 1)]; return [q[::-1] for q in r] if flip else r


STEM = np.array([[0, 0, .86], [0, 0, 1.0], [.015, -.01, 1.16], [.05, -.02, 1.34], [.11, -.03, 1.52], [.185, -.03, 1.68], [.225, -.03, 1.745], [.245, -.03, 1.772]]); STEM[:, 2] += body(.05, 0.)[2] - .955; STEM_R = np.array([.165, .118, .082, .073, .073, .088, .100, .086])
def _fine(keep=18):
    from scipy.interpolate import PchipInterpolator, CubicSpline
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(STEM, axis=0), axis=-1))]; t = np.r_[np.linspace(0, l[-3], keep - 5)[:-1], np.linspace(l[-3], l[-1], 6)]; return CubicSpline(l, STEM)(t), PchipInterpolator(l, STEM_R)(t)
STEM, STEM_R = _fine()
SEPALS = [(.74, .66, .50), (1.86, .59, .46), (3.10, .68, .51), (4.34, .60, .47), (5.53, .65, .49)]       # direction, length, half width x2
STEM_UV, SEP_UV = (.70, .41, .27, .20), [(.045 + .185 * i, .70, .165, .27) for i in range(5)]


def stem(m, sides, keep):
    C, r = STEM[keep], STEM_R[keep]; d = unit(np.gradient(C, axis=0)); a = np.linspace(0, 2 * np.pi, sides + 1); x = unit(np.cross(np.tile([0., 1, 0], (len(C), 1)), d)); y = np.cross(d, x)
    k = 1 + .05 * np.cos(3 * a)[None]; O = np.cos(a)[None, :, None] * x[:, None] + np.sin(a)[None, :, None] * y[:, None]; P = C[:, None] + O * (r[:, None] * k)[..., None]; slope = np.gradient(r) / np.maximum(np.linalg.norm(np.gradient(C, axis=0), axis=-1), 1e-6); N = unit(O - d[:, None] * slope[:, None, None])
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=-1))] / np.linalg.norm(np.diff(STEM, axis=0), axis=-1).sum(); u0, v0, w, h = STEM_UV; U = np.stack(np.broadcast_arrays(u0 + (w - .11) * (a / (2 * np.pi))[None], v0 + h * l[:, None]), -1)
    m.add(P, N, U, [q[::-1] for q in strip(len(C), sides + 1, False)], 1)
    E = P[-1, :-1]; dd = d[-1]; c = E.mean(0); cc = np.array([u0 + w - .05, v0 + .055]); ring = np.stack([np.cos(a[:-1]), np.sin(a[:-1])], -1)
    inner = c + (E - c) * .55 + dd * .012; m.add(np.r_[E, inner], np.r_[unit(N[-1, :-1] * .4 + dd), np.tile(dd, (sides, 1))], np.r_[cc + ring * .046, cc + ring * .025], [(j, (j + 1) % sides, sides + (j + 1) % sides, sides + j) for j in range(sides)] + ladder(sides, sides, False), 1)


def sepal(m, k, nu, nv, thick):
    az, L, W = SEPALS[k]; v = np.linspace(0, 1, nv); u = np.linspace(-1, 1, nu); V, Uu = np.meshgrid(v, u, indexing='ij')
    half = W / 2 * np.sin(np.pi * np.clip(.24 + .76 * V, 0, 1) ** 1.25) ** .60; half = np.where(V == 1, .014, half); th = .11 + V * L / R * 1.0
    side = half * Uu; ph = az + side / (R * np.sin(np.maximum(th, .14))) * st(-.1, .35, V) + (1 - st(-.1, .35, V)) * Uu * .62 + .10 * np.sin(V * 2.6 + k)
    B = body(th, ph); n = body_normal(th, ph); lift = .050 + .035 * np.sin(np.pi * V) + (.13 + .06 * np.sin(k * 2.1)) * V ** 3.5 + (.045 * Uu ** 2 * V - .02 * abs(Uu) ** 3 * (1 - V)) * half / (W / 2); T = B + n * lift[..., None]
    a = np.gradient(T, axis=0); b = np.gradient(T, axis=1); N = unit(np.cross(a, b)); N *= np.sign((N * n).sum(-1, keepdims=True)); t = thick * (1 - .45 * Uu ** 2) * (1 - .5 * V ** 3); Lo = T - N * t[..., None]
    x, y, w, h = SEP_UV[k]; UV = np.stack([x + w * (.25 - .235 * Uu * half / (W / 2)), y + h * (.02 + .96 * V)], -1); UL = np.stack([x + w * (.75 + .235 * Uu * half / (W / 2)), UV[..., 1]], -1); q = strip(nv, nu, False); rim = unit(N + unit(b) * (Uu * .9)[..., None] * (abs(Uu) == 1)[..., None] + unit(a) * ((V == 1) * .9)[..., None])
    # sides are wrapped: the upper and the lower sheet meet on a rounded edge
    m.add(T, rim, UV, [z[::-1] for z in q] if np.dot(np.cross(T[1, 0] - T[0, 0], T[1, 1] - T[0, 0]), N[0, 0]) < 0 else q, 2); m.add(Lo, unit(-N + unit(b) * (Uu * .9)[..., None] * (abs(Uu) == 1)[..., None]), UL, q if np.dot(np.cross(T[1, 0] - T[0, 0], T[1, 1] - T[0, 0]), N[0, 0]) < 0 else [z[::-1] for z in q], 2)
    edge = [(i, 0) for i in range(nv)] + [(nv - 1, j) for j in range(1, nu)] + [(i, nu - 1) for i in range(nv - 2, -1, -1)] + [(0, j) for j in range(nu - 2, -1, -1)]; n1 = m.n - nu * nv; n0 = n1 - nu * nv; cc = B[nv // 2, nu // 2] + n[nv // 2, nu // 2] * .05
    for p, r in zip(edge, edge[1:]):
        i, j = p[0] * nu + p[1], r[0] * nu + r[1]; f = (n0 + i, n1 + i, n1 + j, n0 + j); X = np.concatenate(m.P); s = np.cross(X[f[1]] - X[f[0]], X[f[3]] - X[f[0]]) @ (T[0, nu // 2] - T[1, nu // 2] if p[0] == r[0] == 0 else rim[p] - N[p] * (rim[p] @ N[p])); m.Q.append(f if s > 0 else f[::-1]); m.part.append(2)


def build(lod):
    m = Mesh()
    if lod == 0:
        rows = np.r_[.055, .12, .21, np.linspace(.30, SEAM, 31), np.linspace(SEAM, np.pi - .36, 15)[1:], np.pi - np.array([.29, .22, .16, .11, .06])]; ph = grid(rows)
    else: rows = np.r_[.055, np.linspace(.2, SEAM, 8), np.linspace(SEAM, np.pi - .1, 5)[1:]]; ph = np.broadcast_to(np.arange(26) * 2 * np.pi / 26, (len(rows), 26))
    k = int(np.argmin(abs(rows - SEAM))); n = ph.shape[1]
    for low, a, b in ((0, 0, k + 1), (1, k, len(rows))):
        t, p = np.broadcast_arrays(rows[a:b, None], ph[a:b]); P = body(t, p); N = body_normal(t, p); h = height(P, t, False)[0]
        if lod: h = np.minimum(h * 0, 0)
        Q = strip(b - a, n, True); m.add(P + N * h[..., None], N, disc_uv(t, p, low), Q, 0)
        if low: m.Q += [tuple(v + m.n - n for v in q) for q in ladder(n, 0, True)]; m.part += [0] * (n // 2 - 1)
    stem(m, 20 if not lod else 6, list(range(len(STEM))) if not lod else [0, 5, 11, 15, 17])
    for s in range(5): sepal(m, s, 7 if not lod else 3, 15 if not lod else 5, .045)
    m = m.done(); fix(m); return m


def fix(m):
    """Every face looks the way its normals look."""
    for i, q in enumerate(m.Q):
        P = m.P[list(q)]; c = np.cross(P[1] - P[0], P[2] - P[0]) + np.cross(P[2] - P[0], P[-1] - P[0])
        if c @ m.N[list(q)].sum(0) < 0: m.Q[i] = q[::-1]


def tris(m): return np.array([t for q in m.Q for t in (((q[0], q[1], q[2]), (q[0], q[2], q[3])) if len(q) == 4 else (q,))])


if __name__ == '__main__':
    for lod in (0, 1):
        m = build(lod); b = m.P[[v for q, p in zip(m.Q, m.part) if p == 0 for v in q]]
        print('LOD', lod, 'quads', len(m.Q), 'triangles', len(tris(m)), 'points', m.n, '| body', (b.max(0) - b.min(0)).round(3), 'z', b[:, 2].min().round(3), b[:, 2].max().round(3), '| all', (m.P.max(0) - m.P.min(0)).round(3), 'top', m.P[:, 2].max().round(3))
    print('widest crack', round(2 * SEG[:, [3, 7]].max(), 3), 'cm')
