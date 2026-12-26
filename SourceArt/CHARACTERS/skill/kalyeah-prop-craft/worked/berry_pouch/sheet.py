# UV sheet and paint. python3 sheet.py OUT.png 1024   writes OUT.png and OUT_n.png, the relief (CLOTH is the cloth folder)
import sys, numpy as np, bpy, mathutils
from numba import njit
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt
from shape import *


def layout(m, size=1024, gap=14):
    G = []; use = {}; seen = {}
    for i, g in enumerate(m.g):
        if g['share'] and g['share'] in seen: use[i] = seen[g['share']]; continue
        if g['share']: seen[g['share']] = i
        uv = g['uv'] * g['scale']; uv = uv - uv.min((0, 1)); G.append((*uv.max((0, 1)), i, uv))
    G.sort(key=lambda b: -b[0] * b[1])
    def pack(k):
        free = [(gap / 2, gap / 2, size - gap, size - gap)]; pos = []
        for w, h, i, _ in G:
            best = None
            for rot in (0, 1):
                W, H = (h * k + gap, w * k + gap) if rot else (w * k + gap, h * k + gap)
                for x, y, fw, fh in free:
                    if W <= fw and H <= fh and (best is None or (y + H, x) < best[0]): best = ((y + H, x), x, y, W, H, rot)
            if best is None: return None
            _, x, y, W, H, rot = best; pos.append((x, y, rot)); new = []
            for fx, fy, fw, fh in free:
                if x >= fx + fw or x + W <= fx or y >= fy + fh or y + H <= fy: new.append((fx, fy, fw, fh)); continue
                if x > fx: new.append((fx, fy, x - fx, fh))
                if x + W < fx + fw: new.append((x + W, fy, fx + fw - x - W, fh))
                if y > fy: new.append((fx, fy, fw, y - fy))
                if y + H < fy + fh: new.append((fx, y + H, fw, fy + fh - y - H))
            free = [a for n, a in enumerate(new) if not any(j != n and b[0] <= a[0] and b[1] <= a[1] and b[0] + b[2] >= a[0] + a[2] and b[1] + b[3] >= a[1] + a[3] and (a != b or j < n) for j, b in enumerate(new))]
        return pos
    k = 90.
    while not pack(k): k *= .99
    o = [None] * len(m.g)
    for (w, h, i, uv), (x, y, rot) in zip(G, pack(k)):
        if rot: uv = np.stack([uv[..., 1], w - uv[..., 0]], -1)
        o[i] = (uv * k + [x + gap / 2, y + gap / 2]) / size
    for i, j in use.items(): o[i] = o[j].copy()
    return np.concatenate([u.reshape(-1, 2) for u in o]), dict(px=k, islands=len(G), shared=use)


# ---------------------------------------------------------------- tools
TURN = np.linalg.qr(np.random.default_rng(5).normal(size=(3, 3)))[0]
def noise(p, seed=0):
    p = np.asarray(p, float) @ TURN.T + 50; i = np.floor(p).astype(int); f = p - i; f = f * f * f * (f * (f * 6 - 15) + 10); T = np.random.default_rng(seed).random(4096); o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                h = ((i[..., 0] + a) * 73 + (i[..., 1] + b) * 179 + (i[..., 2] + c) * 283 + (i[..., 0] + a) * (i[..., 1] + b) * 7 + (i[..., 1] + b) * (i[..., 2] + c) * 13) % 4096; o = o + T[h] * (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
    return o * 2 - 1
flat2 = lambda a, b, seed: noise(np.stack([a, b, 0 * a], -1), seed)
st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
C = lambda *a: np.array(a, float)
mix = lambda a, b, t: a + (b - a) * (t[..., None] if np.ndim(t) else t)
BROWN, FADED, DEEP, GAP = C(141, 104, 69), C(178, 143, 101), C(92, 63, 44), C(70, 48, 36)
THREAD, STRAW, STRAWLO, STRAWHI = C(214, 190, 148), C(190, 158, 108), C(112, 82, 52), C(219, 192, 144)
RED, REDLO, REDEDGE, CORE = C(165, 42, 44), C(128, 29, 40), C(213, 104, 86), C(205, 168, 134)      # the leather patch of the slingshot
JUICE = C(92, 44, 52)
PITCH = .135                       # one thread, about five texture pixels


def weave(u, v):
    """Coarse plain weave of old sacking. Returns tone, height, and how deep in a gap between threads."""
    u = u + .035 * flat2(u * .5, v * .7, 21); v = v + .035 * flat2(u * .7, v * .5, 22); a, b = u / PITCH, v / PITCH; i, j = np.floor(a).astype(int), np.floor(b).astype(int); x, y = a - i - .5, b - j - .5; over = (i + j) % 2 == 0
    r = np.random.default_rng(31); W1, W2 = r.normal(size=512), r.normal(size=512); fat = np.where(over, W1[i % 512], W2[j % 512]); slub = np.where(over, flat2(i * 7.3, v * .9, 23), flat2(u * .9, j * 7.3, 24))
    c, l = np.where(over, x, y), np.where(over, y, x); half = .43 + .03 * fat + .05 * slub; d = np.abs(c) / half; h = np.sqrt(np.clip(1 - d ** 2, 0, 1)) * (.55 + .45 * np.cos(np.pi * l)); gap = st(.80, 1.08, d) * st(.05, .45, np.abs(l) + .25); return .6 * fat + 1.1 * slub, h, gap


def stitch(col, h, d, s, L=.46, gapl=.24, w=.07, seed=0, tone=THREAD):
    """A row of hand stitches at d = 0. s runs along it."""
    P = L + gapl; k = np.floor(s / P).astype(int); r = np.random.default_rng(seed); J = r.uniform(-1, 1, (257, 3)); j = J[k % 257]; x = s - k * P - P / 2 - .05 * j[..., 0]; d = d - .03 * j[..., 1] - .10 * j[..., 2] * x; q = np.hypot(np.maximum(np.abs(x) - L / 2 + w, 0), d); on = 1 - st(w - .012, w + .014, q); sh = 1 - st(w, w + .10, q)
    end = np.exp(-((np.abs(x) - L / 2 - .01) / .05) ** 2 - (d / .06) ** 2); col = mix(col, col * .55, sh * (1 - on) * .8); col = mix(col, DEEP * .8, end * (1 - on)); col = mix(col, mix(tone, tone * .78, st(-.01, .05, d)), on); return col, h * (1 - on) + on * (1.6 * np.sqrt(np.clip(1 - (q / w) ** 2, 0, 1)) + .6) - .9 * end * (1 - on)


class Drape:
    """What the paint knows about the cloth: high points, bumps and valleys, and the way to each seam in cm."""
    def __init__(s):
        s.H, s.N = high(); X = s.H[:, :-1]; blur = lambda k: np.stack([gaussian_filter(X[..., c], (k, k), mode=('nearest', 'wrap')) for c in range(3)], -1); s.bump = np.concatenate([(q := ((X - blur(5)) * s.N[:, :-1]).sum(-1)), q[:, :1]], 1); s.fold = np.concatenate([(q := ((X - blur(2.2)) * s.N[:, :-1]).sum(-1)), q[:, :1]], 1)
        dw = np.linalg.norm(np.diff(s.H, axis=1), axis=-1); cw = np.concatenate([np.zeros((ROWS, 1)), np.cumsum(dw, 1)], 1); half = N // 2; tot = cw[:, half:half + 1]; c = np.arange(N + 1); s.side = np.where(c <= half, np.minimum(cw, tot - cw), np.minimum(cw - tot, cw[:, -1:] - cw)); dh = np.linalg.norm(np.diff(s.H, axis=0), axis=-1); s.up = np.concatenate([np.zeros((1, N + 1)), np.cumsum(dh, 0)]); s.along = np.repeat(cw[:1], ROWS, 0)
    def __call__(s, f, r, c): return map_coordinates(f, [r, c], order=1, mode='nearest') if f.ndim == 2 else np.stack([map_coordinates(f[..., k], [r, c], order=1, mode='nearest') for k in range(f.shape[-1])], -1)


def cloth(P, uv, r, c, ao, D, part):
    u, v = uv.T; tone, hw, gap = weave(u, v); bump, fold = D(D.bump, r, c), D(D.fold, r, c); big = noise(P * .28, 1); mid = noise(P * .9, 2); low = st(-7.5, -12.2, P[:, 2])
    base = mix(BROWN, BROWN * C(.90, .92, 1.0), st(-.3, .5, big)); base = mix(base, BROWN * C(1.10, 1.06, .98), st(-.1, .7, -big))
    worn = st(.05, .34, bump + .05 * mid); base = mix(base, FADED, worn * .5); base = mix(base, DEEP, st(.04, .32, -bump) * .6); base = mix(base, FADED, st(.03, .11, fold) * .35); base = mix(base, DEEP * .9, st(.025, .12, -fold) * .55)
    base = mix(base, base * C(.80, .78, .80), low * (.55 + .35 * mid))                                         # dust and use, darker at the bottom
    for x0, z0, a, k in ((1.6, -11.2, 1.5, .34), (-3.0, -9.6, .85, .24)):                                      # old berry juice that came through: soft, a little darker at its edge
        q = np.hypot(P[:, 0] - x0, (P[:, 2] - z0) * 1.15) / a + .38 * noise(P * .9 + x0, 5) + .16 * noise(P * 3 + x0, 6); on = P[:, 1] < -2.9; base = mix(base, JUICE, (k * (1 - st(.45, 1.05, q)) + .10 * np.exp(-((q - .85) / .14) ** 2)) * on)
    dr = (ROWS - 1 - r) * RIM * SCALE / (ROWS - 1 - NECK); base = mix(base, base * .80, (1 - st(.0, .9, np.abs(dr - RIM * SCALE))) * .8)      # dark under the tie
    base = mix(base, base * C(.86, .83, .82), (1 - st(.0, 1.1, dr + .3 * mid)) * .6)                             # fingers have touched the rim for years
    col = base * (1 + .055 * tone)[:, None]; col = mix(col, col * 1.12, st(.55, 1., hw)); col = mix(col, mix(GAP, col * .5, .4), gap * .55); h = .5 * hw - .35 * gap
    # sewing
    ds, dn = D(D.side, r, c), D(D.up, r, c); near = ds < dn; d = np.where(near, ds, dn); s = np.where(near, dn, D(D.along, r, c) + 40); w = d + .03 * noise(P * 2, 8)
    col = mix(col, col * .48, 1 - st(.03, .10, w)); col = mix(col, mix(col, FADED, .5), np.exp(-((w - .19) / .07) ** 2) * .7); h = h - 1.6 * (1 - st(.0, .11, w)) + .5 * np.exp(-((w - .2) / .1) ** 2); ok = r < NECK - 2
    c2, h2 = stitch(col, h, d - .42, s, seed=3); col, h = np.where(ok[:, None], c2, col), np.where(ok, h2, h)
    e = dr - .98; col = mix(col, col * .55, (1 - st(.02, .09, np.abs(e))) * .9); col = mix(col, mix(col, FADED, .5), np.exp(-((e + .10) / .06) ** 2) * .6); h = h + .9 * st(.04, -.04, e)
    c2, h2 = stitch(col, h, dr - .70, D(D.along * 0 + np.concatenate([np.zeros((ROWS, 1)), np.cumsum(np.linalg.norm(np.diff(D.H, axis=1), axis=-1), 1)], 1), r, c), .42, .26, .062, 9); col, h = c2, h2
    if part == 'front':       # a small tear, closed by hand
        x, y = u - 2.3, v + .3; a = .5; x, y = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a); wd = .055 * np.sqrt(np.clip(1 - (x / .85) ** 2, 0, 1)); dd = np.abs(y + .05 * np.sin(x * 4)); on = np.abs(x) < .85
        col = mix(col, GAP * .85, (1 - st(wd, wd + .05, dd)) * on); h = h - 1.8 * (1 - st(wd, wd + .10, dd)) * on; k = np.round(x / .34); near = np.abs(k) <= 2; xx = x - k * .34; t = np.radians(78 + 13 * np.sin(k * 2.3)); al, ac = xx * np.cos(t) + y * np.sin(t), -xx * np.sin(t) + y * np.cos(t)
        c2, h2 = stitch(col, h, ac, al + (.62 + .24) / 2 - 0, .56, .30, .062, 12); on = near & (np.abs(al) < .40); col = np.where(on[:, None], c2, col); h = np.where(on, h2, h)
    k = .42 + .58 * st(.15, .95, ao); return mix(col * C(.46, .39, .35), col, k), h


def paint(part, P, N_, A, uv, ao, D):
    zero = np.zeros(len(P)); a0, a1, a2, a3 = A.T
    if part in ('front', 'back'): return cloth(P, uv, a0, a1, ao, D, part)
    if part == 'rim': t, h, g = weave(uv[:, 0], uv[:, 1] * 1.); col = mix(BROWN * 1.02, FADED * 1.02, st(-.3, .4, noise(P * 1.2, 41))) * (1 + .06 * t)[:, None]; col = mix(col, GAP, g * .4); return mix(col, col * .7, st(1.2, 2., a0)), .4 * h
    if part == 'inside': t, h, g = weave(uv[:, 0], uv[:, 1]); d = st(97, 78, a0); col = mix(BROWN * .78, C(66, 47, 38), st(0, .75, d)); col = mix(col, C(58, 45, 38), st(.7, 1., d)); return col * (1 + (.05 * t - .16 * g) * (1 - d))[:, None], .35 * h * (1 - d)
    if part == 'floor': return np.repeat(C(46, 37, 31)[None], len(P), 0), zero
    if part in ('cord', 'fray'):
        if part == 'fray': q = noise(np.stack([uv[:, 0] * 9, uv[:, 1] * 9, zero], 1), 51); return mix(STRAWLO, STRAWHI, st(-.35, .35, q)), q * .6
        f = a1 / (2 * np.pi) * 3 + a0 / .52; k = np.floor(f).astype(int); x = f - k - .5; fib = noise(np.stack([x * 7 + k * 5, (a0 * .9 - a1 * .12) * 1.1, 0 * x + k * 3.1], 1), 52); col = mix(STRAW, STRAWHI, st(.42, .10, np.abs(x)) * .8); col = col * (1 + .11 * fib)[:, None]; col = mix(col, STRAWLO, st(.32, .47, np.abs(x))); col = mix(col, col * C(.86, .82, .78), st(-.1, .5, noise(P * .8, 53)) * .5)
        return mix(col * C(.5, .44, .42), col, .35 + .65 * st(.1, .9, ao)), 1.5 * np.sqrt(np.clip(1 - (x / .52) ** 2, 0, 1))
    if part == 'strap':
        w = noise(np.stack([a0 * 1.1, a1 * 2, a2 * 4], 1), 61); col = RED * (1 + .06 * w)[:, None]; col = mix(col, REDLO, st(.0, .5, noise(np.stack([a0 * .5, a1 * .8, zero + 3], 1), 62)) * .5); e = .72 - np.abs(a1); edge = np.abs(a2) < .05; col = mix(col, REDEDGE, (1 - st(.07, .13, e + .05 * w)) * .85); col = np.where(edge[:, None], mix(CORE, REDEDGE, .4), col); h = zero
        for s0 in (.25, .62): c2, h2 = stitch(col, h, np.minimum(a0, a3 - a0) - s0, a1 + 3.2, .26, .13, .055, 63); on = ~edge; col, h = np.where(on[:, None], c2, col), np.where(on, h2, h)
        return mix(col * C(.5, .42, .5), col, .4 + .6 * st(.1, .9, ao)), h
    return np.repeat(CORE[None], len(P), 0), zero


# ---------------------------------------------------------------- bake
@njit(cache=True)
def raster(X, F, J, size, out, pid):
    """Fills each triangle with its corner values, half a pixel wider than it is."""
    for t in range(len(X)):
        a, b, c = X[t]; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-9: continue
        x0 = max(int(min(a[0], b[0], c[0])) - 1, 0); x1 = min(int(max(a[0], b[0], c[0])) + 2, size - 1); y0 = max(int(min(a[1], b[1], c[1])) - 1, 0); y1 = min(int(max(a[1], b[1], c[1])) + 2, size - 1); e = -.75 / max(abs(d) ** .5, 1.)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                u = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / d; v = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / d; w = 1 - u - v
                if u < e or v < e or w < e: continue
                if (u < -1e-6 or v < -1e-6 or w < -1e-6) and pid[y, x] >= 0: continue
                out[y, x] = w * F[t, 0] + u * F[t, 1] + v * F[t, 2]; pid[y, x] = J[t]


def occlusion(P, N_, T, rays=56):
    from mathutils.bvhtree import BVHTree
    b = BVHTree.FromPolygons(P.tolist(), T.tolist()); r = np.random.default_rng(1); d = nz(r.normal(size=(rays, 3))); o = np.zeros(len(P))
    for i in range(len(P)):
        n = mathutils.Vector(N_[i]); p = mathutils.Vector(P[i]) + n * .04; k = 0
        for q in nz(d + N_[i] * 1.02):
            h = b.ray_cast(p, mathutils.Vector(q), 3.5)
            if h[0] is None: k += 1
            else: k += min(h[3] / 3.5, 1) * .7
        o[i] = k / rays
    return o


def layout_as(m, base):
    """Put the far version on the sheet of the near version, part by part, so both use the same paint."""
    o = layout(base)[0]; at = np.r_[0, np.cumsum([g['uv'][..., 0].size for g in base.g])]; R = []; assert [g['part'] for g in m.g] == [g['part'] for g in base.g]
    for i, (g, b) in enumerate(zip(m.g, base.g)):
        x = b['uv'].reshape(-1, 2); y = o[at[i]:at[i + 1]]; lo, hi = x.min(0), x.max(0); u = g['uv'].reshape(-1, 2); u = (u - u.min(0)) / np.maximum(np.ptp(u, axis=0), 1e-9) * (hi - lo) + lo
        M = np.linalg.lstsq(np.c_[x, np.ones(len(x))], y, rcond=None)[0]; R.append(np.c_[u, np.ones(len(u))] @ M)
    return np.concatenate(R)


def tangents(P, N_, T, uv):
    me = bpy.data.meshes.new('t'); me.from_pydata(P.tolist(), [], T.tolist()); l = me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', uv[T].ravel()); me.polygons.foreach_set('use_smooth', [True] * len(T)); me.normals_split_custom_set(N_[T].reshape(-1, 3).tolist()); me.calc_tangents(); n = len(T) * 3; t = np.zeros(n * 3); s = np.zeros(n); me.loops.foreach_get('tangent', t); me.loops.foreach_get('bitangent_sign', s); return t.reshape(-1, 3, 3), s.reshape(-1, 3)


def bake(size=1024, lod=0):
    m = build(lod); P, N_, A, Q, I = flat(m); uv, info = layout(m); T, J = tris(P, Q, I); own = ~np.isin(J, list(info['shared'])); ao = occlusion(P, N_, T); tn, sg = tangents(P, N_, T, uv); cm = np.concatenate([g['uv'].reshape(-1, 2) for g in m.g]); B = size * 2
    F = np.concatenate([P, N_, A, cm, ao[:, None]], 1)[T]; F = np.concatenate([F, tn, sg[..., None]], 2)[own]; out = np.zeros((B, B, F.shape[2])); pid = np.full((B, B), -1); raster(uv[T][own] * B - .5, F, J[own], B, out, pid); D = Drape(); parts = np.array([g['part'] for g in m.g]); col = np.zeros((B, B, 3)); hh = np.zeros((B, B)); tsn = np.zeros((B, B, 3)); tsn[..., 2] = 1
    for i in np.unique(pid[pid >= 0]):
        k = pid == i; f = out[k]; n = nz(f[:, 3:6]); p = parts[i]; col[k], hh[k] = paint(p, f[:, :3], n, f[:, 6:10], f[:, 10:12], f[:, 12], D)
        if p in ('front', 'back'): hn = nz(D(D.N, f[:, 6], f[:, 7])); t = nz(f[:, 13:16] - n * (f[:, 13:16] * n).sum(1, keepdims=True)); b = np.cross(n, t) * np.sign(f[:, 16:17]); tsn[k] = np.stack([(hn * t).sum(1), (hn * b).sum(1), np.maximum((hn * n).sum(1), .3)], 1)
    j = distance_transform_edt(pid < 0, return_distances=False, return_indices=True); col, hh, tsn = col[j[0], j[1]], hh[j[0], j[1]], tsn[j[0], j[1]]; half = lambda a: a.reshape(size, 2, size, 2, -1).mean((1, 3)); col, tsn, hh = half(col), half(tsn), half(hh)[..., 0]
    gy, gx = np.gradient(gaussian_filter(hh, .55)); s = .85 * size / 1024; n = nz(np.stack([tsn[..., 0] / tsn[..., 2] - gx * s, tsn[..., 1] / tsn[..., 2] - gy * s, np.ones_like(hh)], -1)); info['use'] = (pid >= 0).mean(); return np.clip(col, 36, 230), n * 127.5 + 127.5, info


if __name__ == '__main__':
    from PIL import Image
    im, nm, info = bake(int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 0)
    for a, f in ((im, sys.argv[1]), (nm, sys.argv[1].replace('.png', '_n.png'))): Image.fromarray(a[::-1].round().astype('uint8')).save(f)
    print('islands', info['islands'], 'sheet used', round(info['use'] * 100), 'percent, pixels per cm on the front', round(info['px'] * int(sys.argv[2]) / 1024, 1))
