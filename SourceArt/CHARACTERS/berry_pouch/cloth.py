# The cloth of the berry pouch, hung over real round berries. python3 cloth.py FOLDER   writes cloth.npz
# Units: cm. Frame: X across, -Y away from the hip, Z up. Zero is the middle of the waist rope at the hang point.
import sys, numpy as np
from numba import njit
from scipy.spatial import cKDTree
PLEATS, SUB = 12, 12
N = PLEATS * SUB                 # columns round the bag: 0 and N/2 are the side seams, 0 to N/2 is the front
ROWS, NECK = 97, 81              # rows from the bottom seam to the rim, and the row under the tie
BUMP = .50                       # height of a berry bulge
OUTER, BSEED = 30, 4             # berries that lie against the cloth
DRAPE = .7                       # how much of the small folds of the drape stays
RIM = 2.15                       # cloth above the tie
HIP = .5                         # the hip is a wall at this Y
NC = np.array([0, -2.45, -3.35]) # middle of the tie
TILT = np.radians(9)             # the mouth leans away from the hip
TIE = (2.10, 1.76, .46)          # half width, half depth, depth of the pleats. Loose enough for two child fingers. The shape is fixed
BERRIES, ROPE_R, PUFF = 32, .45, -.0012      # PUFF below zero: soft old cloth settles between the berries
rng = np.random.default_rng(11)


HALF = np.array([4.65, 3.4, 4.45]); MID = np.array([0, -2.85, -7.3]); NECK_A = np.radians(27)      # the round belly: half sizes, middle, and where the neck cuts it
def pattern():
    """The cut of the cloth: an almost round belly in two halves, with extra width for the gathers. Returns the round form and how much wider the cloth is there."""
    n = N // 2; K = np.radians(50)                               # the grid corners sit this far from the lowest point
    pol = lambda p: np.stack([p[..., 0], p[..., 2]], -1) / np.maximum(np.hypot(p[..., 0], p[..., 2]), 1e-9)[..., None] * np.arccos(np.clip(-p[..., 1], -1, 1))[..., None]      # front half of the ball, laid flat
    t = np.linspace(0, np.pi, n + 1); top = pol(np.stack([-np.cos(t) * np.sin(NECK_A), -np.sin(t) * np.sin(NECK_A), np.full(n + 1, np.cos(NECK_A))], 1))
    b = np.linspace(-K, K, n + 1); bot = np.stack([np.sin(b), -np.cos(b)], 1) * np.pi / 2
    e = np.linspace(np.pi - K, NECK_A, NECK + 1); right = np.stack([np.sin(e), np.cos(e)], 1) * np.pi / 2; left = right * [-1, 1]
    v = np.linspace(0, 1, NECK + 1)[:, None, None]; u = np.linspace(0, 1, n + 1)[None, :, None]
    q = (1 - v) * bot + v * top + (1 - u) * left[:, None] + u * right[:, None] - ((1 - u) * ((1 - v) * bot[0] + v * top[0]) + u * ((1 - v) * bot[-1] + v * top[-1]))
    r = np.linalg.norm(q, axis=-1); P = np.stack([q[..., 0] / np.maximum(r, 1e-9) * np.sin(r), -np.cos(r), q[..., 1] / np.maximum(r, 1e-9) * np.sin(r)], -1)
    z = P[..., 2]; P = P * HALF * np.stack([1 - .11 * z, 1 - .11 * z, np.ones_like(z)], -1)      # a little wider below the middle
    full = 1 + .55 * np.clip((z + .1) / .95, 0, 1) ** 1.6
    return P + MID, full, q


_w = 1 + .38 * rng.uniform(-1, 1, PLEATS); _w[:PLEATS // 2] /= _w[:PLEATS // 2].sum(); _w[PLEATS // 2:] /= _w[PLEATS // 2:].sum(); _e = np.r_[0, np.cumsum(_w)] * np.pi
_d = 1 + .22 * rng.uniform(-1, 1, PLEATS)
def ring(p, grow=0.):
    """Points of the cloth under the tie. Column 0 and every 12th column lie on a crest."""
    rx, ry, dp = p; i = np.arange(N); k = i // SUB; f = (i % SUB) / SUB; a = _e[k] + (_e[k + 1] - _e[k]) * f
    c = .5 + .5 * np.cos(2 * np.pi * f); c = c ** .8; d = dp * (_d[k] * (f < .5) * 1. + _d[k] * (f >= .5)); r = 1 - (1 - c) * d / np.sqrt(rx * ry); r = r + grow
    q = np.stack([-np.cos(a) * rx * r, -np.sin(a) * ry * r, np.zeros(N)], 1); c, s = np.cos(TILT), np.sin(TILT)
    return NC + np.stack([q[:, 0], q[:, 1] * c, q[:, 1] * s], 1)      # leans out: the front of the ring is lower
UP = np.array([0, -np.sin(TILT), np.cos(TILT)])


def links(F, full, form):
    """Threads (warp, weft), bias, and bend links with their lengths in the cut cloth."""
    n = N // 2; idx = np.arange(ROWS * N).reshape(ROWS, N); O = []; tw = np.gradient(F, axis=1); tw[..., 2] = 0; tw /= np.linalg.norm(tw, axis=-1, keepdims=True) + 1e-9
    def add(a, b, sa, sb, ks, kc):
        d = F[sa] - F[sb]; f = .5 * (full[sa] + full[sb]); h = (d * tw[sa]).sum(-1); l = np.sqrt((d ** 2).sum(-1) + (f ** 2 - 1) * h ** 2); O.append((a.ravel(), b.ravel(), l.ravel(), np.full(a.size, ks), np.full(a.size, kc)))
    f = slice; A = f(None)
    for side in (0, 1):
        I = idx[:, np.arange(n + 1) if side == 0 else np.arange(N, n - 1, -1) % N]
        def grid(dr, dc, ks, kc):
            a = (f(0, ROWS - dr), f(0, n + 1 - dc)) if dc >= 0 else (f(0, ROWS - dr), f(-dc, n + 1)); b = (f(dr, ROWS), f(dc, n + 1)) if dc >= 0 else (f(dr, ROWS), f(0, n + 1 + dc)); add(I[a], I[b], a, b, ks, kc)
        grid(0, 1, 1., .9); grid(1, 0, 1., .9); grid(1, 1, .35, .25); grid(1, -1, .35, .25)
        for k, q in ((2, .14), (4, .08), (8, .05), (14, .03)): grid(0, k, 0., q); grid(k, 0, 0., q)
    def over(a, b, pa, pb, f, q): l = np.linalg.norm(pa - pb, axis=-1) * f; O.append((a.ravel(), b.ravel(), l.ravel(), np.zeros(a.size), np.full(a.size, q)))
    for c in (0, n):                     # the cloth also bends across the side seams and the bottom seam, so no crease stands there
        for k in (1, 2, 4, 6, 9): over(idx[1:, (c - k) % N], idx[1:, (c + k) % N], form[1:, (c - k) % N], form[1:, (c + k) % N], full[1:, min(c, n)], .22)
    for k in (1, 2, 4, 6, 9): c = np.arange(2, n - 1); over(idx[k, c], idx[k, N - c], form[k, c], form[k, N - c], 1., .22)
    for c, q in ((0, np.arange(n // 3, 0, -1)), (n, np.arange(n - n // 3, n))):      # and it runs on smoothly round the four grid corners
        for off in (0, 3, 7):
            r_ = np.r_[np.full(len(q), off), np.arange(off, NECK // 2)]; c_ = np.r_[q, np.full(NECK // 2 - off, c)] + (off if c == 0 else -off) * np.r_[np.ones(len(q), int) * 0, np.ones(NECK // 2 - off, int)]; ok = np.r_[True, np.abs(np.diff(r_)) + np.abs(np.diff(c_)) > 0]; r_, c_ = r_[ok], c_[ok]
            for k in (4, 8, 12): over(idx[r_[:-k], c_[:-k]], idx[r_[k:], c_[k:]], form[r_[:-k], c_[:-k]], form[r_[k:], c_[k:]], 1., .22)
    i, j, l, a, b = (np.concatenate(x) for x in zip(*O)); side = np.isin(i % N, (0, n)) & np.isin(j % N, (0, n)); bottom = (i < N) & (j < N); l = l * np.where(side | bottom, .965, 1.)      # the seam thread pulls the edge together
    wa = np.arange(1, n); wb = N - wa; k = i != j; return [x[k] for x in (i, j, np.maximum(l, 1e-3), a, b)], (wa, wb)      # along the bottom seam the front and the back point are one


@njit(cache=True)
def solve(X, w, i, j, l, ks, kc):
    for c in range(len(i)):
        a, b = i[c], j[c]; ww = w[a] + w[b]
        if ww == 0: continue
        dx = X[a, 0] - X[b, 0]; dy = X[a, 1] - X[b, 1]; dz = X[a, 2] - X[b, 2]; d = (dx * dx + dy * dy + dz * dz) ** .5 + 1e-9; k = ks[c] if d > l[c] else kc[c]; f = k * (d - l[c]) / d / ww
        X[a, 0] -= w[a] * f * dx; X[a, 1] -= w[a] * f * dy; X[a, 2] -= w[a] * f * dz; X[b, 0] += w[b] * f * dx; X[b, 1] += w[b] * f * dy; X[b, 2] += w[b] * f * dz


@njit(cache=True)
def touch(X, w, S, r, th, mb, row0):
    """Berries against cloth (always from the inside) and against each other."""
    for b in range(len(S)):
        for a in range(len(X)):
            dx = X[a, 0] - S[b, 0]; dy = X[a, 1] - S[b, 1]; dz = X[a, 2] - S[b, 2]; R = r[b] + th; d2 = dx * dx + dy * dy + dz * dz
            if d2 < R * R:
                d = d2 ** .5 + 1e-9; f = (R - d) / d / (w[a] + mb); g = w[a] * f; X[a, 0] += g * dx; X[a, 1] += g * dy; X[a, 2] += g * dz; g = mb * f; S[b, 0] -= g * dx; S[b, 1] -= g * dy; S[b, 2] -= g * dz
        for c in range(b):
            dx = S[b, 0] - S[c, 0]; dy = S[b, 1] - S[c, 1]; dz = S[b, 2] - S[c, 2]; R = r[b] + r[c]; d2 = dx * dx + dy * dy + dz * dz
            if d2 < R * R: d = d2 ** .5 + 1e-9; f = .5 * (R - d) / d; S[b, 0] += f * dx; S[b, 1] += f * dy; S[b, 2] += f * dz; S[c, 0] -= f * dx; S[c, 1] -= f * dy; S[c, 2] -= f * dz


@njit(cache=True)
def apart(X, w, p, R):
    for c in range(len(p)):
        a, b = p[c, 0], p[c, 1]; ww = w[a] + w[b]
        if ww == 0: continue
        dx = X[a, 0] - X[b, 0]; dy = X[a, 1] - X[b, 1]; dz = X[a, 2] - X[b, 2]; d = (dx * dx + dy * dy + dz * dz) ** .5 + 1e-9
        if d < R: f = .6 * (R - d) / d / ww; X[a, 0] += w[a] * f * dx; X[a, 1] += w[a] * f * dy; X[a, 2] += w[a] * f * dz; X[b, 0] -= w[b] * f * dx; X[b, 1] -= w[b] * f * dy; X[b, 2] -= w[b] * f * dz


def smooth(X, wa, wb, form):
    """Iron the four places where the grid turns its corner, and take the last ripple out of all of the belly."""
    from scipy.sparse import coo_matrix
    M = len(X); rep = np.arange(M); rep[wb] = wa; I = np.arange(M).reshape(ROWS, N); e = np.concatenate([np.stack([I, np.roll(I, -1, 1)], -1).reshape(-1, 2), np.stack([I[:-1], I[1:]], -1).reshape(-1, 2)]); e = rep[e]; e = e[e[:, 0] != e[:, 1]]
    A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (M, M)).tocsr(); d = np.asarray(A.sum(1)).ravel(); d[d == 0] = 1; c = X[[0, N // 2]]; near = np.exp(-(np.linalg.norm(X[:, None] - c, axis=-1).min(1) / 1.3) ** 2); row = np.arange(M) // N
    for it in range(70): L = (A @ X) / d[:, None] - X; k = .6 * near if it >= 4 else .35 * (row < NECK - 3) + 0 * near; X = X + L * k[:, None]; X = X[rep]
    # the large shape is the round, slightly saggy form. The drape gives the berry bumps and the folds on it
    soft = lambda D, n, k=.9: [D := (D + k * ((A @ D) / d[:, None] - D))[rep] for _ in range(n)][-1]
    F = form.reshape(-1, 3)[rep]; col = np.arange(M) % N; ends = np.minimum(np.minimum(col, N - col), np.abs(col - N // 2)); seam = np.maximum(np.exp(-(row / 8.) ** 2), .6 * np.exp(-(ends / 5.) ** 2) * (row < 60))[:, None]
    body = (1 - np.clip((row - 52) / 26, 0, 1))[:, None]; body = body * body * (3 - 2 * body); E = X - F; fine = soft(E - soft(E, 150), 14)
    Y = F + DRAPE * fine * (1 - .9 * seam) + bulges(F)[:, None] * out_(F) * (1 - .35 * seam); Y = soft(Y, 3, .5); return X + (Y - X) * body


out_ = lambda F: (lambda g: g / np.linalg.norm(g, axis=1, keepdims=True))((F - MID) / HALF ** 2)
def bulges(F):
    """How far the outer berries push the cloth out. Each berry that lies against the cloth makes one round bulge, and the cloth hangs smooth from one to the next."""
    r = np.random.default_rng(BSEED); k = np.arange(OUTER) + .5; z = 1 - 2 * k / OUTER; a = np.pi * (1 + 5 ** .5) * k + .6; D = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1) + r.normal(0, .10, (OUTER, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True)
    C = MID + D * HALF * np.stack([1 - .11 * D[:, 2], 1 - .11 * D[:, 2], np.ones(OUTER)], 1); h = BUMP * r.uniform(.88, 1.12, OUTER) * np.clip(1.6 + D[:, 2] * 1.0, .72, 1); w = r.uniform(.95, 1.15, OUTER) * 1.12
    d = np.linalg.norm(F[:, None] - C, axis=2); H = h * np.exp(-(d / w) ** 2); H = (H ** 3).sum(1) ** (1 / 3); return (H - .35 * BUMP) * (1 - .75 * np.clip(F[:, 1] - MID[1], 0, 3) / 3)      # flatter on the side that rests on the hip


def run(seed=8, puff=PUFF, count=BERRIES):
    rng = np.random.default_rng(seed)
    F, full, _ = pattern(); n = N // 2; h = np.linspace(0, RIM, ROWS - NECK)[1:, None, None]; F = np.concatenate([F, F[-1:] + h * [0, 0, 1]]); full = np.concatenate([full, np.repeat(full[-1:], ROWS - NECK - 1, 0)])
    back = F * [1, -1, 1] + [0, 2 * MID[1], 0]; form = np.concatenate([F[:, :-1], back[:, :0:-1]], 1); (i, j, l, ks, kc), (wa, wb) = links(F, full, form)
    R0 = ring(TIE); t = np.clip((np.arange(NECK + 1) - NECK + 34) / 34, 0, 1)[:, None, None] ** 2; X = form.copy(); X[:NECK + 1] += (R0 - form[NECK]) * t; X[NECK + 1:] = R0 + UP * h
    X = X.reshape(-1, 3); w = np.ones(len(X)); kin = NECK * N + np.arange(N); w[kin] = 0
    r1 = rng.uniform(1.20, 1.42, count); S = rng.normal(size=(count, 3)); S = S / np.linalg.norm(S, axis=1)[:, None] * rng.random((count, 1)) ** .33 * [3, 1.6, 2.8] + MID
    V = 0 * X; VS = 0 * S; out = {}; g = np.array([0, 0, -.0045]); order = np.random.default_rng(3).permutation(len(i)); i, j, l, ks, kc = (x[order].astype(np.int64 if k < 2 else float) for k, x in enumerate((i, j, l, ks, kc)))
    rim = np.arange(len(X)) // N > NECK; hr = np.repeat(h.ravel(), N)[:, None]; gc = np.where(rim, .15, 1.)[:, None]; _a = np.arange(N) * 2 * np.pi / N; fold = (1 + .55 * np.sin(_a * 2 + .4) + .45 * np.sin(_a * 5 + 1) + .25 * np.sin(_a * 7))[:, None]
    def stand(R): c = R.mean(0); d = np.tile(fold * (R - c), (ROWS - NECK - 1, 1)); return np.tile(R, (ROWS - NECK - 1, 1)) + UP * hr * .97 + d * (.30 * hr ** .8) / 1.6      # the rim is folded twice, so it stands
    near = lambda p: (np.abs(p[:, 0] // N - p[:, 1] // N) + np.minimum((p[:, 0] - p[:, 1]) % N, (p[:, 1] - p[:, 0]) % N)) > 3
    for s in range(440):
        k = np.clip(s / 240, .3, 1); r = r1 * k
        R = R0; G = X.reshape(ROWS, N, 3); nn = np.cross(np.roll(G, -1, 1) - np.roll(G, 1, 1), np.gradient(G, axis=0)); nn /= np.linalg.norm(nn, axis=-1, keepdims=True) + 1e-9; nn[NECK - 6:] = 0; nn[0] = 0
        A, AS = X.copy(), S.copy(); X = X + V * .97 + g * w[:, None] * gc + puff * nn.reshape(-1, 3); X[rim] += .06 * (stand(R) - X[rim]); S = S + VS * .97 + g; X[kin] = R
        pr = cKDTree(X).query_pairs(.17, output_type='ndarray'); pr = pr[near(pr)]
        for it in range(14):
            solve(X, w, i, j, l, ks, kc)
            m = .5 * (X[wa] + X[wb]); X[wa] = m; X[wb] = m
            if it % 2: touch(X, w, S, r, .06, .12, 0)
            if len(pr) and it % 3 == 2: apart(X, w, pr.astype(np.int64), .15)
            X[:, 1] = np.minimum(X[:, 1], HIP - .06); X[rim, 1] = np.minimum(X[rim, 1], -.80); S[:, 1] = np.minimum(S[:, 1], HIP - .1 - r)
            d = np.hypot(X[:, 1], X[:, 2]); m = d < ROPE_R + .24; X[m, 1:] *= ((ROPE_R + .24) / (d[m] + 1e-9))[:, None]
        V = np.clip(X - A, -.25, .25); VS = np.clip(S - AS, -.25, .25)
        if s % 60 == 0: print(s, 'move', np.abs(V).max().round(4), 'size', np.ptp(X, axis=0).round(2), 'berry low', S[:, 2].min().round(2), flush=True)
    X = smooth(X, wa, wb, form); X[:, 1] = np.minimum(X[:, 1], HIP - .06); out['rest'] = X.reshape(ROWS, N, 3); out['berries'] = S; out['r'] = r1; return out


if __name__ == '__main__':
    o = run(*(int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else ()); np.savez(sys.argv[1] + '/cloth.npz', **o); X = o['rest']; print('size at rest', np.ptp(X.reshape(-1, 3), axis=0).round(2), 'from', X.reshape(-1, 3).min(0).round(2), 'to', X.reshape(-1, 3).max(0).round(2))
