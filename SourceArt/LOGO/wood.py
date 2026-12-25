# Paint of the slingshot pieces: fresh guava branch. Colors and habits come from SourceArt/CHARACTERS/slingshot/sheet.py, painted new for this shape.
import numpy as np
from scipy.spatial import cKDTree
from outline import STEM, HEIGHT, SET, U, arm_path

FOOT = (SET['foot'] - SET['stem'] * SET['thin'] / np.sin(np.radians(SET['leg'])) / 2) * U
CM = 46.      # units of the logo for one cm of the real branch
TURN = np.linalg.qr(np.random.default_rng(5).normal(size=(3, 3)))[0]
def noise(p, seed=0):
    p = np.asarray(p, float) @ TURN.T + 50; i = np.floor(p).astype(int); f = p - i; f = f * f * f * (f * (f * 6 - 15) + 10); T = np.random.default_rng(seed).random(4096); o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                h = ((i[..., 0] + a) * 73 + (i[..., 1] + b) * 179 + (i[..., 2] + c) * 283 + (i[..., 0] + a) * (i[..., 1] + b) * 7 + (i[..., 1] + b) * (i[..., 2] + c) * 13) % 4096
                o = o + T[h] * (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
    return o * 2 - 1
st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
C = lambda *a: np.array(a, float)
mix = lambda a, b, t: a + (b - a) * (t[..., None] if np.ndim(t) else t)
nz = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
COPPER, COPPER2, SAGE, CREAM = C(169, 131, 102), C(143, 105, 86), C(161, 153, 114), C(203, 183, 143)
CUTW, HEART, GREEN = C(229, 208, 162), C(206, 160, 118), C(141, 152, 92)


def flakes(p, seeds, axes, size, level, k=12):
    """Flat pieces with crisp straight edges. Gives the piece, its level, and the distance in cm to the nearest lower and higher piece."""
    _, J = cKDTree(seeds).query(p, k=k, workers=-1); q = p[:, None] - seeds[J]; al = (q * axes[J]).sum(-1); ac = np.sqrt(np.maximum((q ** 2).sum(-1) - al ** 2, 0)); L, S = size[J, 0], size[J, 1]
    D = np.sqrt((al / L) ** 2 + (ac / S) ** 2); o = np.argmin(D, 1)[:, None]; me = np.take_along_axis(J, o, 1)[:, 0]; d0 = np.take_along_axis(D, o, 1); lv = level[me]; e = (D - d0) * .5 * np.sqrt(L * S); far = 9.
    return me, lv, np.where(level[J] < lv[:, None], e, far).min(1), np.where(level[J] > lv[:, None], e, far).min(1), np.where(J != me[:, None], e, far).min(1)


_c, _a = arm_path(); _keep = _c[:, 1] < HEIGHT + 200; _c, _a = _c[_keep], _a[_keep]; _s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_c, axis=0), axis=1))]; _k = np.argmin(abs(_c[:, 0] - 100)); _s = _s - _s[_k]; _T = cKDTree(_c)
def straight(foot, a):
    """The same frame for a straight piece of branch: its foot and its direction."""
    t = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]); n = C(-t[1], t[0])
    def f(P): q = P[:, :2] - foot; return q @ t / CM, q @ n / CM, np.tile(np.r_[t, 0], (len(P), 1)), np.zeros(len(P))
    return f
def along(P):
    """Branch frame in cm: way along the branch from the foot, way across, and the direction of the grain. The handle runs into the arm at the bend."""
    x, y = P[:, 0], P[:, 1]; _, i = _T.query(P[:, :2], workers=-1); t = np.stack([np.cos(_a[i]), np.sin(_a[i])], 1); n = np.stack([-t[:, 1], t[:, 0]], 1); v = ((P[:, :2] - _c[i]) * n).sum(1); s = _s[i] + ((P[:, :2] - _c[i]) * t).sum(1); h = C(0, 1); w = st(200, 330, y + .55 * (x - 40)) * st(40, 175, x + .15 * (y - 300))
    g = nz(mix(np.broadcast_to(h, t.shape), t, w)); return (y * (1 - w) + (330 + s) * w) / CM, ((STEM / 2 - x) * (1 - w) + v * w) / CM, np.c_[g, 0 * w], w


def scatter(P, n, seed, ratio, wide, frame):
    r = np.random.default_rng(seed); c = P[r.choice(len(P), min(len(P), 9000), replace=False)]; got = [c[0]]; d = np.linalg.norm(c - c[0], axis=1)
    for _ in range(n - 1): i = np.argmax(d * r.uniform(.72, 1, len(d))); got.append(c[i]); d = np.minimum(d, np.linalg.norm(c - c[i], axis=1))
    S = np.array(got); w = r.uniform(*wide, n); return S / CM, nz(frame(S)[2] + r.normal(size=(n, 3)) * .1), np.stack([w * ratio * r.uniform(.8, 1.3, n), w], 1), r


# for each piece: its frame, number of large and small flakes, seed, rings where a leaf sat (place along the branch, turn), short closed slits (from, to, across, half width)
PART = dict(A=(along, 74, 230, 21, ((2.55, .3), (10.6, 1.9)), ((4.0, 5.5, .62, .062), (8.7, 9.9, -.62, .055), (12.3, 13.5, .45, .055))),
            B=(straight((STEM / 2, 0), 90), 24, 74, 5, ((11.6, 1.2),), ((12.7, 14.0, .5, .058),)),
            C=(straight((FOOT, 0), 180 - SET['leg']), 24, 74, 1, ((4.3, 2.1),), ((2.0, 3.3, .45, .058),)))


class Paint:
    def __init__(self, surface, part='A'):
        self.frame, big, small, seed, self.nodes, self.slits = PART[part]; self.a = S, T, W, r = scatter(surface, big, seed, 2.3, (.8, 1.35), self.frame); z = .42 * r.random(len(S)) + .58 * (.5 + noise(S * .30 + 7, 23)); self.lv = np.digitize(z, np.quantile(z, [.05, .22, .72])); self.b = scatter(surface, small, 9, 3.6, (.5, 1.), self.frame); self.l2 = self.b[3].integers(0, 3, small)

    def cuts(self, P, u, ring):
        """Where the wood is fresh: above zero, in cm from the edge of the bark."""
        return (P[:, 1] - HEIGHT) / CM + .86 + .26 * noise(ring + 4, 52) + .10 * np.cos(u * 2.4 + 1), .50 - P[:, 1] / CM + .26 * u + .20 * noise(ring, 51)

    def __call__(self, P, N):
        """Color 0 to 255 and the relief in cm for points on the surface."""
        s, v, g, w = self.frame(P); p = P / CM; Pw = p + .10 * np.stack([noise(p * 1.5 + k, 3 + i) for i, k in enumerate((0, 9, 31))], 1) + .035 * np.stack([noise(p * 5 + k, 6 + i) for i, k in enumerate((0, 9, 31))], 1)
        me, lv, lo, hi, _ = flakes(Pw, *self.a[:3], self.lv); m2, l2, _, _, e2 = flakes(Pw, *self.b[:3], self.l2)
        col = np.array([CREAM, SAGE, COPPER, COPPER2])[lv] * (1 + .035 * np.random.default_rng(2).uniform(-1, 1, (len(self.lv), 1))[me]); col = col * (1 + C(.05, .0, -.05) * noise(p * .2 + 5, 14)[:, None])
        col = col * (1 + np.array([-.075, 0, .06])[l2][:, None] * (.6 + .4 * st(0, .05, e2))[:, None]); h = np.array([0, .03, .07, .10])[lv]
        edge = 1 - st(.045, .095, lo); col = mix(col, mix(col * 1.17 + 10, C(214, 178, 142), .25), edge * st(-.45, .05, noise(p * 1.1 + 3, 15)) * .85)                       # light lip of the upper flake
        q = st(-.42, .30, noise(p * .95 + 17, 16)); wd = .03 + .07 * q; col = mix(col, col * .62 + C(22, 8, 6), (1 - st(wd, wd + .07, hi)) * (.12 + .75 * q)); col = mix(col, col * .88, (1 - st(.12, .45, hi)) * (.25 + .6 * q))      # crisp shade under it
        u = v / 1.4; grain = st(-.05, .25, noise(np.stack([v * 3.2, P[:, 2] / CM * 3.2, s * .35], 1), 41))
        for i, (sn, t) in enumerate(self.nodes):
            z = s - sn - .16 * np.sin(u * 2.2 + t) - .10 * noise(np.stack([v * 1.4, P[:, 2] / CM, 0 * s + i], 1), 44 + i); k = st(-1.5, -.6, u * (1 if i else -1)); col = mix(col, col * .60 + C(18, 6, 8), (1 - st(.035, .10, abs(z + .1))) * k * .8); col = mix(col, col * 1.13 + 6, (1 - st(.07, .16, abs(z - .08))) * k * .7); h = h - .05 * (1 - st(.03, .14, abs(z + .1))) * k
        for s0, s1, v0, hw in self.slits:
            t = (s - s0) / (s1 - s0); wd = hw * np.sqrt(np.clip(np.sin(np.pi * np.clip(t, 0, 1)), 0, 1)); dv = v - v0 - .1 * np.sin(s * 1.7 + v0 * 5); d = abs(dv); on = (wd > .012) * (P[:, 2] > 0); col = mix(col, col * .52 + C(22, 8, 8), (1 - st(wd, wd + .05, d)) * on * .85); col = mix(col, col * 1.16 + 6, (1 - st(.02, .07, abs(d - wd - .085))) * on * (dv > 0) * .8); h = h - .05 * (1 - st(wd, wd + .06, d)) * on
        # fresh knife cuts at both ends: cream wood, a thin green line, then the skin
        ring = np.stack([v * 1.1, P[:, 2] / CM * .8, 0 * s], 1)
        for q in self.cuts(P, u, ring):
            z = st(-.025, .025, q); d = q; k = mix(CUTW, CUTW * .945, grain); k = mix(k, k * 1.05, 1 - st(.10, .16, abs(d - .24))); col = mix(col, k, z); col = mix(col, GREEN, z * (1 - st(.045, .10, d)) * .85); col = mix(col, col * .74, (1 - z) * (1 - st(.0, .09, -d)) * .8); h = h * (1 - z) - .03 * z
        return np.clip(col, 45, 236), h
