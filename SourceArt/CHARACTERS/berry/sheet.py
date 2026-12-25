# Paint. python3 sheet.py FOLDER 1024   writes berry_c.png (color or tint of the film, alpha = smoothness), berry_n.png (relief),
# berry_e.png (light of the open flesh, alpha = where the clear film is) and 
# and berry_i.png (the inside as a cube: wide folds of glowing liquid, alpha = the deeper folds)
import sys, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
from shape import *; from shape import _cells

C = lambda *a: (np.array(a, float) / 255) ** 2.2                      # sRGB to linear
mix = lambda a, b, t: a + (b - a) * np.asarray(t)[..., None]
DUSK, NIGHT, BLUSH, FILM = C(112, 220, 230), C(94, 206, 222), C(86, 198, 216), C(206, 244, 250)      # tints of the clear film, and its cut edge
# the light of the rift: deep, sky blue, bluish cyan, a little greenish cyan, pale core
DEEP, SKY, CYAN, GREEN, CORE = map(np.array, ((.004, .110, .200), (.022, .490, .880), (.020, .700, .880), (.030, .800, .620), (.58, 1., .98)))
LEAF, LEAFLO, LEAFHI, WOOD, WINE = C(116, 142, 84), C(74, 104, 70), C(166, 182, 112), C(140, 116, 78), C(146, 112, 66)


@njit(parallel=True, cache=False)
def _noise(p, T):
    o = np.zeros(len(p))
    for k in prange(len(p)):
        i, j, l = np.floor(p[k, 0]), np.floor(p[k, 1]), np.floor(p[k, 2]); f, g, h = p[k, 0] - i, p[k, 1] - j, p[k, 2] - l; f, g, h = f * f * f * (f * (f * 6 - 15) + 10), g * g * g * (g * (g * 6 - 15) + 10), h * h * h * (h * (h * 6 - 15) + 10)
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1): o[k] += T[int((i + a) * 73 + (j + b) * 1179 + (l + c) * 283) % 4096] * (f if a else 1 - f) * (g if b else 1 - g) * (h if c else 1 - h)
    return o


TURN = np.linalg.qr(np.random.default_rng(5).normal(size=(3, 3)))[0]
def noise(p, seed): return _noise(np.ascontiguousarray(np.reshape(p, (-1, 3)) @ TURN + 90), np.random.default_rng(seed).random(4096)).reshape(np.shape(p)[:-1])
def specks(P, seed, cell): return _cells(np.ascontiguousarray(P.reshape(-1, 3) / cell), np.random.default_rng(seed).random((4096, 4)), .5, .7)[0].reshape(P.shape[:-1]) * cell


def disc(size, low, sep):
    c, r = (BOT[:2], BOT[2]) if low else (TOP[:2], TOP[2]); R0 = int((r + .012) * size); cx, cy = int(c[0] * size), int((1 - c[1]) * size); box = np.s_[max(cy - R0, 0):cy + R0, max(cx - R0, 0):cx + R0]; y, x = np.mgrid[box]; u, v = (x + .5) / size - c[0], 1 - (y + .5) / size - c[1]; rad = np.hypot(u, v) / r; use = rad < 1 + 7 / size / r
    th = np.maximum(rad, 1e-4) * SEAM if not low else np.pi - np.maximum(rad, 1e-4) * (np.pi - SEAM); ph = np.arctan2(u, -v) * (-1 if low else 1); th = np.clip(th, 1e-4, np.pi - 1e-4)
    P = body(th, ph); N = body_normal(np.clip(th, .004, np.pi - .004), ph); h, d, w, fd = height(P, th)
    F = P + N * h[..., None]; g = lambda A: (np.gradient(A, axis=1), -np.gradient(A, axis=0)); a, b = g(F); n = unit(np.cross(a, b)); ta, tb = g(P); T = unit(ta - N * (ta * N).sum(-1, keepdims=True)); B = np.cross(N, T); nt = np.stack([(n * T).sum(-1), (n * B).sum(-1), (n * N).sum(-1)], -1)
    # --- skin
    f = lambda c, k: sum(noise(P / c * 1.9 ** i + 9 * i, k + i) * .5 ** i for i in range(3)) / 1.75
    up = P[..., 2] / R; big = f(1.4, 1); col = mix(DUSK, NIGHT, st(.35, .70, big)); col = mix(col, BLUSH, st(-.35, .80, up + 1.0 * (f(1.5, 30) - .5)))
    # --- the crack: cut skin, then flesh
    wall = np.minimum(.018, w * .7 + .003); inn = -d / wall; fl = st(.2, 1.1, inn); warm = st(0, .028, w); pe = np.zeros_like(d); K = inn > 0; pe[K] = pulp(P[K])[1]
    edge = np.exp(-((d - .002) / .0085) ** 2) * st(.002, .014, w); film = st(-.010, .006, d)                       # the film is thin: its cut edge is one fine clear line
    hue = noise(P / .55 + 40, 9); lit = mix(CYAN * [1, .92, 1.02], CYAN, st(.40, .55, hue)); lit = mix(lit, GREEN, st(.52, .72, hue) * .7); col = mix(col, lit * .30 + .02, fl); col = mix(col, FILM * .8, edge * .35)
    # --- the light of the open flesh: soft drops of juice, deepest under the edge of the film
    mid = st(.15, 1.0, -d / np.maximum(w, .012)); E = mix(lit * .9, lit, st(.05, .55, mid)) * (st(-.5, .5, inn) * (.92 + .08 * pe))[..., None]; E = mix(E, CORE, st(.05, .85, mid) * (.92 + .08 * pe) * (.4 + .6 * warm))
    E = E + FILM * (edge * .10)[..., None] + (lit * .5 + DEEP) * (np.exp(-np.maximum(fd, 0) / .16) * .05 * film)[..., None]
    # --- shade in the stem bowl, under the sepals, at the flower scar
    near = sep.query(F.reshape(-1, 3), workers=-1)[0].reshape(d.shape); ao = (1 - .50 * np.exp(-near / .070)) * (1 - .35 * st(.36, .12, th)); scar = np.pi - th; dry = st(.17, .10, scar + .035 * np.sin(5 * ph)); col = mix(col, C(150, 118, 92) * (.7 + .5 * noise(P / .05, 15))[..., None], dry); ao = ao * (1 - .35 * st(.07, .02, scar))
    E = E * (1 - dry)[..., None] * (.4 + .6 * ao)[..., None]; thin = film * (1 - dry) * (.25 + .75 * ao); smooth = np.where(dry > .5, .35, .85)
    return use, col * (1 - (1 - ao) * (1 - film))[..., None], smooth, nt, E, thin, dict(d=d, w=w), box


def inside(n=256):
    """The inside as a cube of six pictures: thick glowing liquid in wide soft folds. No thin line and no dot, so nothing in there looks like a crack. Alpha holds the deeper folds."""
    a = (np.arange(n) + .5) / n * 2 - 1; s, t = np.meshgrid(a, a); o = np.ones_like(s); D = unit(np.concatenate([np.stack(f, -1) for f in ((o, -t, -s), (-o, -t, s), (s, o, t), (s, -o, -t), (s, -t, o), (-s, -t, -o))], 1))
    w = lambda D, c, k: np.stack([noise(D / c + 9 * i, k + i) for i in range(3)], -1) - .5
    # stirred: long currents that wind round the middle
    def pour(D, c, k, turn, wide):
        t = 1.2 * D[..., 2] + .9 * np.sin(1.3 * D[..., 0] + k); q = np.stack([D[..., 0] * np.cos(t) - D[..., 1] * np.sin(t), D[..., 0] * np.sin(t) + D[..., 1] * np.cos(t), D[..., 2] * 1.4 + .60 * D[..., 0] * np.cos(k)], -1) * [.62, .62, 1] + turn * w(D, 1.15, k); v = .8 * noise(q / c + 4, k + 9) + .2 * noise(q / c * 2.1 + 8, k + 11); return st(.5 - wide, .5 + wide, v)      # one current melts into the next: no edge, no narrow valley
    up = unit(np.array([0, 0, 1.]) - D * D[..., 2:3] * .98) * .085; A, B = pour(D, .60, 60, .55, .17), pour(D, .66, 80, .50, .17)
    roll = A - pour(unit(D + up), .60, 60, .55, .17); top_, low_ = np.clip(roll, 0, 1), np.clip(-roll, 0, 1)                              # each fold is thick: light lies on its upper side, its lower side is deeper in color
    hue = noise(D / .9 + 40, 9); lit = mix(CYAN, GREEN * [.6, 1.05, 1.15], st(.40, .70, hue) * .6); c = mix(np.array([.003, .27, .36]), lit * .74, A); c = c * (1 - .35 * low_)[..., None]; c = mix(c, CORE * .95, np.clip(top_ * 1.5, 0, .75)); return c, B


def island(size, box):
    y, x = np.mgrid[0:size, 0:size]; u, v = ((x + .5) / size - box[0]) / box[2], (1 - (y + .5) / size - box[1]) / box[3]; e = 5 / size; return u, v, (u > -e / box[2]) & (u < 1 + e / box[2]) & (v > -e / box[3]) & (v < 1 + e / box[3])


def paint(size=1024):
    m = build(0); idx = sorted({v for q, p in zip(m.Q, m.part) if p > 0 for v in q}); sep = cKDTree(m.P[idx]); col = np.zeros((size, size, 3)) + LEAF; sm = np.full((size, size), .4); nt = np.zeros((size, size, 3)) + [0, 0, 1.]; E = np.zeros((size, size, 3)); thin = np.zeros((size, size)); info = {}
    for low in (0, 1):
        o = disc(size, low, sep); k = o[0]
        for a, b in zip((col, sm, nt, E, thin), o[1:6]): a[o[7]][k] = b[k]
        info[low] = (k, o[6])
    def put(k, c, s, h, box):
        col[k] = c[k]; sm[k] = s if np.ndim(s) == 0 else s[k]; gx, gy = np.gradient(h, axis=1) * size, -np.gradient(h, axis=0) * size; n = unit(np.stack([-gx, -gy, np.ones_like(h)], -1)); nt[k] = n[k]
    u, v, k = island(size, STEM_UV); q = np.stack([u * 5.5, v * 2.0, 0 * u], -1); f = noise(q * [2, 1, 1] + 5, 21); c = mix(LEAFLO, LEAF, st(.1, .5, v)); c = mix(c, WINE, st(.45, .8, noise(q * .8 + 9, 22)) * .55); c = mix(c, WOOD, st(.72, .92, v)); c = c * (.82 + .36 * st(.25, .75, f))[..., None] * (.55 + .45 * st(0, .22, v))[..., None]
    cu, cv = (u * STEM_UV[2] - (STEM_UV[2] - .05)) / .046, (v * STEM_UV[3] - .055) / .046; cr = np.hypot(cu, cv); cut = u * STEM_UV[2] > STEM_UV[2] - .105; c = np.where(cut[..., None], mix(mix(C(196, 186, 140), C(150, 128, 88), st(.45, .75, cr)), C(120, 96, 66), st(.85, 1.02, cr)), c); put(k, c, .34, np.where(cut, 0, .004 * f), STEM_UV)
    for i, b in enumerate(SEP_UV):
        u, v, k = island(size, b); under = u > .5; U = np.where(under, .75 - u, u - .25) / .235; half = np.sin(np.pi * np.clip(.24 + .76 * v, 0, 1) ** 1.25) ** .60 + 1e-3; t = np.clip(U / half, -1.2, 1.2)
        mid = np.exp(-(U / .085) ** 2); s = v * 7 - abs(U) * 3.2; side = np.exp(-((s - np.round(s)) / .16) ** 2) * st(.06, .2, abs(U)) * st(1., .6, abs(t)); c = mix(LEAFLO, LEAF, st(.0, .55, v)); c = mix(c, WINE, st(.62, 1., v) * .55 + .25 * st(.5, .8, noise(np.stack([u * 4, v * 5, 0 * u + i], -1), 23))); c = mix(c, LEAFHI, np.clip(mid * .6 * st(1., .6, v) + side * .22, 0, 1)); c = mix(c, LEAFHI, st(.80, .97, abs(t)) * .45); c = np.where(under[..., None], mix(c, C(150, 160, 118), np.full(v.shape, .35)) * .8, c)
        put(k, c * (.62 + .38 * st(0, .35, v))[..., None], .30, -.0040 * mid * st(1., .7, v) - .0012 * side, b)
    return col, sm, nt, E, thin, info


if __name__ == '__main__':
    out, size = sys.argv[1], int(sys.argv[2]); SS = 2; col, sm, nt, E, thin, info = paint(size * SS)
    dn = lambda a: a.reshape(size, SS, size, SS, -1).mean((1, 3)); srgb = lambda a: np.clip(a, 0, 1) ** (1 / 2.2); im = lambda a, n: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{out}/{n}.png')
    im(np.concatenate([srgb(dn(col)), dn(sm)], -1), 'berry_c'); im(unit(dn(nt)) * .5 + .5, 'berry_n'); im(np.concatenate([srgb(dn(E)), dn(thin)], -1), 'berry_e')
    c, wide = inside(); im(np.concatenate([srgb(c), wide[..., None]], -1), 'berry_i'); k, i = info[0]; print('texture pixels for each cm on the top disc', round(TOP[2] * size / (SEAM * R), 1), '| relief from', round(float(nt[..., 2].min()), 2)); a = (i['d'] < 0) & k; print('share of the top disc that is open', round(a.sum() / k.sum(), 4))
