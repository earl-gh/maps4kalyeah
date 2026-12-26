# UV layout and paint. python3 sheet.py OUT.png SIZE   (writes OUT.png and OUT_n.png, the soft relief)
import sys, numpy as np
from shape import *
LONG = {'patch': 1.1, 'rubber': .95, 'bevel': .8}


# ---------------------------------------------------------------- UV
def layout(m, size=1024, gap=12):
    """Every branch, band and edge is a straight strip. The four sides of a strip stay together. Twins share one place."""
    G = {}; seen = {}; use = {}
    for i, g in enumerate(m.g):
        if g['share'] and g['share'] in seen: use[i] = seen[g['share']]; continue
        if g['share']: seen[g['share']] = i
        G.setdefault(g['grp'] or i, []).append(i)
    B = []
    for ids in G.values():
        L = []; h = 0; w = 0
        for i in ids:
            k = LONG.get(m.g[i]['part'], 1.); uv = m.g[i]['uv'] * k; uv = uv - uv.min((0, 1)); s = uv.max((0, 1)); L.append((i, uv + [0, h])); h += s[1]; w = max(w, s[0])
        B.append((w, h, L))
    B.sort(key=lambda b: -max(b[0], b[1]) - .2 * min(b[0], b[1]))
    def pack(k):
        """Largest first, into the free rectangle where the short side is tightest."""
        free = [(gap / 2, gap / 2, size - gap, size - gap)]; pos = []
        for w, h, L in B:
            best = None
            for rot in (0, 1):
                W, H = (h * k + gap, w * k + gap) if rot else (w * k + gap, h * k + gap)
                for x, y, fw, fh in free:
                    if W <= fw and H <= fh and (best is None or min(fw - W, fh - H) < best[0]): best = (min(fw - W, fh - H), x, y, W, H, rot)
            if best is None: return None
            _, x, y, W, H, rot = best; pos.append((x, y, rot, H)); new = []
            for fx, fy, fw, fh in free:
                if x >= fx + fw or x + W <= fx or y >= fy + fh or y + H <= fy: new.append((fx, fy, fw, fh)); continue
                if x > fx: new.append((fx, fy, x - fx, fh))
                if x + W < fx + fw: new.append((x + W, fy, fx + fw - x - W, fh))
                if y > fy: new.append((fx, fy, fw, y - fy))
                if y + H < fy + fh: new.append((fx, y + H, fw, fy + fh - y - H))
            free = [a for i, a in enumerate(new) if not any(j != i and b[0] <= a[0] and b[1] <= a[1] and b[0] + b[2] >= a[0] + a[2] and b[1] + b[3] >= a[1] + a[3] and (a != b or j < i) for j, b in enumerate(new))]
        return pos
    k = 90.
    while not pack(k): k *= .994
    o = [None] * len(m.g)
    for (w, h, L), (x, y, rot, H) in zip(B, pack(k)):
        for i, uv in L:
            if rot: uv = np.stack([uv[..., 1], w - uv[..., 0]], -1)
            o[i] = (uv * k + [x + gap / 2, y + gap / 2]) / size
    for i, j in use.items(): o[i] = o[j].copy()
    return np.concatenate([u.reshape(-1, 2) for u in o]), dict(px=k, use=sum(b[0] * b[1] for b in B) * k * k / size ** 2, islands=len(B), shared=use)


# ---------------------------------------------------------------- tools
TURN = np.linalg.qr(np.random.default_rng(5).normal(size=(3, 3)))[0]      # turned, so no pattern follows an axis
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


def flakes(p, seeds, axes, size, level, k=12):
    """Flat pieces with crisp straight edges. Gives the piece, its level, and the distance in cm to the nearest piece of a lower and of a higher level."""
    from scipy.spatial import cKDTree
    _, J = cKDTree(seeds).query(p, k=min(k, len(seeds))); q = p[:, None] - seeds[J]; al = (q * axes[J]).sum(-1); ac = np.sqrt(np.maximum((q ** 2).sum(-1) - al ** 2, 0)); L, S = size[J, 0], size[J, 1]
    D = np.sqrt((al / L) ** 2 + (ac / S) ** 2); o = np.argmin(D, 1)[:, None]; me = np.take_along_axis(J, o, 1)[:, 0]; d0 = np.take_along_axis(D, o, 1); lv = level[me]; e = (D - d0) * .5 * np.sqrt(L * S)
    far = 9.; return me, lv, np.where(level[J] < lv[:, None], e, far).min(1), np.where(level[J] > lv[:, None], e, far).min(1), np.where(J != me[:, None], e, far).min(1)


def seeds(n, seed, ratio, a=(.8, 1.35)):
    """Points spread over the branch, each with the direction of its arm."""
    r = np.random.default_rng(seed); P = []; T = []
    for name, share in (('handle', .4), ('right', .33), ('left', .27)):
        L = LINES[name][1][-1]; A = []
        for _ in range(int(n * share)):
            best = None
            for _ in range(14):
                c, t, rad = at(name, r.uniform(0, L)); v = nz(np.cross(t, r.normal(size=3))); x = c + v * rad; d = min([np.linalg.norm((x - y) - .6 * t * ((x - y) @ t)) for y in A] or [9])
                if best is None or d > best[0]: best = (d, x, t)
            A.append(best[1]); P.append(best[1]); T.append(nz(best[2] + r.normal(size=3) * .1))
    w = r.uniform(*a, len(P)); return np.array(P), np.array(T), np.stack([w * ratio * r.uniform(.8, 1.3, len(P)), w], 1), r


# colors of a living guava branch: copper skin, sage under it, cream where a flake just fell
COPPER, COPPER2, SAGE, CREAM = C(169, 131, 102), C(143, 105, 86), C(161, 153, 114), C(203, 183, 143)
CUTW, HEART, GREEN = C(229, 208, 162), C(206, 160, 118), C(141, 152, 92)
RUB, RUBHI, RUBLO, RUBEDGE = C(56, 53, 53), C(72, 69, 68), C(46, 44, 46), C(112, 106, 101)
RED, REDHI, REDLO, REDEDGE, CORE = C(165, 42, 44), C(186, 58, 54), C(128, 29, 40), C(213, 104, 86), C(205, 168, 134)

P1, T1, S1, _r1 = seeds(118, 4, 2.3); _z = .45 * _r1.random(len(P1)) + .55 * (.5 + noise(P1 * .28 + 7, 12)); LV1 = np.digitize(_z, np.quantile(_z, [.08, .23, .76]))      # 0 cream, 1 sage, 2 copper, 3 old copper
P2, T2, S2, _r2 = seeds(330, 9, 3.6, (.5, 1.)); LV2 = _r2.integers(0, 3, len(P2))


def arm_coords(name, s, P):
    L, u = LINES[name]; c = np.stack([np.interp(s, u, L[:, k]) for k in range(3)], -1); t = nz(np.stack([np.interp(s + .25, u, L[:, k]) - np.interp(s - .25, u, L[:, k]) for k in range(3)], -1))
    f = nz(C(0, -1, 0) + t * t[:, 1:2]); g = np.cross(t, f); q = P - c; return (q * f).sum(1), (q * g).sum(1), np.interp(s, u, L[:, 3])


# the only bare knife strokes: one at the bottom, one under the left notch. More looks like a pattern
PEEL = [SHAVES[4], SHAVES[2]]
# short closed slits of living skin: arm, from, to, angle, half width
SLITS = [('handle', 2.4, 4.0, -40, .05), ('handle', 6.9, 8.6, 35, .055), ('handle', 4.6, 5.7, 160, .05), ('handle', 8.4, 9.7, -140, .05), ('right', 3.9, 5.0, 40, .05), ('right', 8.3, 9.9, -20, .055), ('right', 5.4, 6.6, 170, .05), ('left', 3.0, 4.1, -45, .05), ('left', 6.0, 7.2, 30, .05), ('left', 5.2, 6.3, 185, .045)]


def knife(col, h, z, d, s_grain):
    """A fresh cut. z is one inside, d is the distance to its edge in cm: cream wood, then a thin green line, then the skin."""
    w = mix(CUTW, CUTW * .945, s_grain); w = mix(w, w * 1.05, 1 - st(.10, .16, np.abs(d - .24))); col = mix(col, w, z); col = mix(col, GREEN, z * (1 - st(.045, .10, d)) * .85); col = mix(col, col * .74, (1 - z) * (1 - st(.0, .09, -d)) * .8); return col, h * (1 - z) - .02 * z


def wood_paint(part, P, N, A, ao):
    n = len(P); s = A[:, 0]; Pw = P + .10 * np.stack([noise(P * 1.5 + k, 3 + i) for i, k in enumerate((0, 9, 31))], 1) + .035 * np.stack([noise(P * 5 + k, 6 + i) for i, k in enumerate((0, 9, 31))], 1)
    me, lv, lo, hi, _ = flakes(Pw, P1, T1, S1, LV1); m2, l2, _, _, e2 = flakes(Pw, P2, T2, S2, LV2)
    col = np.array([CREAM, SAGE, COPPER, COPPER2])[lv]; tint = np.random.default_rng(2).uniform(-1, 1, (len(P1), 1))[me]; col = col * (1 + .035 * tint)
    big = noise(P * .2 + 5, 14)[:, None]; col = col * (1 + C(.05, .0, -.05) * big)                       # wide warm and cool drift
    col = col * (1 + np.array([-.075, 0, .06])[l2][:, None] * (.6 + .4 * st(0, .05, e2))[:, None])      # flat brush planes, close in value
    h = np.array([0, .03, .07, .10])[lv]
    e = lo; edge = 1 - st(.045, .095, e); broken = st(-.45, .05, noise(P * 1.1 + 3, 15)); col = mix(col, mix(col * 1.17 + 10, C(214, 178, 142), .25), edge * broken * .85)      # upper flake: thin light lip
    e = hi; q = st(-.42, .30, noise(P * .95 + 17, 16)); wd = .03 + .07 * q; col = mix(col, col * .62 + C(22, 8, 6), (1 - st(wd, wd + .07, e)) * (.12 + .75 * q)); col = mix(col, col * .88, (1 - st(.12, .45, e)) * (.25 + .6 * q))                                                       # lower flake: crisp shade under the lip
    if part == 'stub':      # a young twig is greener
        col = mix(col, GREEN * 1.02, .32 * st(.1, .7, s)); return mix(col * .52 + C(22, 8, 8), col, st(-.1, .55, s)), h
    x, y, r = arm_coords(part, s, P); ang = np.arctan2(y, x); L = LINES[part][1][-1]; ring = np.stack([np.cos(ang) * 1.5, np.sin(ang) * 1.5, 0 * ang + len(part)], 1); grain = st(-.05, .25, noise(np.stack([x * 3.2, y * 3.2, s * .35], 1), 41))
    for i, (nme, sn, hh, ww) in enumerate(NODES):          # a node: dark wrinkle, light upper lip
        if nme != part: continue
        z = s - sn - .15 * np.sin(ang * 2 + i) - .1 * noise(ring * 1.6, 44 + i); g = st(-.8, .0, np.cos(ang - i * 2.1)); col = mix(col, col * .60 + C(18, 6, 8), (1 - st(.035, .10, np.abs(z + .1))) * g * .8); col = mix(col, col * 1.13 + 6, (1 - st(.07, .16, np.abs(z - .08))) * g * .7); h = h - .05 * (1 - st(.03, .14, np.abs(z + .1))) * g
    for nme, s0, s1, a0, hw in SLITS:
        if nme != part: continue
        t = (s - s0) / (s1 - s0); wd = hw * np.sqrt(np.clip(np.sin(np.pi * np.clip(t, 0, 1)), 0, 1)); dA = (ang - np.radians(a0) - .1 * np.sin(s * 1.7 + a0) + np.pi) % (2 * np.pi) - np.pi; d = np.abs(dA) * r; on = wd > .012
        col = mix(col, col * .52 + C(22, 8, 8), (1 - st(wd, wd + .05, d)) * on * .85); col = mix(col, col * 1.16 + 6, (1 - st(.02, .07, np.abs(d - wd - .085))) * on * (dA > 0) * .8); h = h - .05 * (1 - st(wd, wd + .06, d)) * on
    # knife work: strokes on the skin, and clean wood at the notch and the ends
    for S in SHAVES:
        if S not in PEEL or S[0] != part: continue
        c, tt, rr = at(part, S[1]); fx, fy, _ = arm_coords(part, np.array([S[1]]), (c + nz(V(*S[2]) - tt * (V(*S[2]) @ tt)))[None]); a0 = np.arctan2(fy, fx)[0]; dA = (ang - a0 + np.pi) % (2 * np.pi) - np.pi; u, v = (s - S[1]) / 1.75 * (1 if part == 'handle' else -1), (dA * r + .12 * np.sin(s * 1.9)) / .46
        # a stroke starts round and leaves in a point
        q = (np.abs(v) ** 1.5 / np.clip(1 - .75 * np.clip(u + .35, 0, 1.4), .12, 1) + np.abs(u) ** 3 - 1) * .36 + .05 * noise(P * 2.2, 46); col, h = knife(col, h, 1 - st(-.025, .025, q), -q, grain)
    if part == 'handle': q = s - .55 - .42 * np.cos(ang - 2.2) - .32 - .2 * noise(ring, 51)
    else: q = NOTCH[part] - s - .92 - .26 * noise(ring, 52) - .12 * np.cos(ang * 2)
    col, h = knife(col, h, 1 - st(-.025, .025, q), -q, grain)
    if part != 'handle': z = np.abs(s - NOTCH[part]); col = mix(col, col * .55 + C(20, 9, 8), (1 - st(.5, .82, z)) * .75)          # dark under the rubber
    for a_, b_, ra, rb in STUBS: d = cone(P, a_, b_, ra, rb); col = mix(col, col * .58 + C(20, 8, 8), (1 - st(.02, .42, d)) * .7)
    if part == 'handle': col = col * (1 - .07 * (1 - st(-4.2, 3.5, P[:, 2:3])))                                            # hand and dust: a little darker to the bottom
    return mix(col * .55 + C(24, 9, 12), col, ao), h


def strip_planes(u, v, seed, ratio, n, box):
    r = np.random.default_rng(seed); S = np.stack([r.uniform(box[0], box[1], n), r.uniform(box[2], box[3], n), np.zeros(n)], 1); a = r.normal(0, .07, n); T = np.stack([np.cos(a), np.sin(a), 0 * a], 1); w = r.uniform(.7, 1.3, n); z = np.sqrt((box[1] - box[0]) * (box[3] - box[2]) / n / ratio); _, l, _, _, e = flakes(np.stack([u, v, 0 * u], 1), S, T, np.stack([w * ratio * z, w * z], 1), r.integers(0, 4, n)); return l, e


def paint(part, P, N, A, ao):
    n = len(P); zero = np.zeros(n)
    if part in ('handle', 'right', 'left', 'stub'): return wood_paint(part, P, N, A, ao)
    if part == 'bevel': t = A[:, 1] + .12 * noise(P * 2.6, 61); return mix(mix(COPPER2 * .9, GREEN, st(.16, .30, t)), CUTW * 1.03, st(.52, .66, t)), zero
    if part == 'cut':       # wet cream wood, a warm heart, green under the skin
        R = A[:, 2]; a, b = A[:, 0] / R, A[:, 1] / R; an = np.arctan2(b, a); r0 = np.hypot(a, b); r = np.hypot(a - .1, b + .08) * (1 + .05 * np.sin(an * 3 + 1) + .03 * np.sin(an * 5)); col = mix(CUTW, HEART, (1 - st(.16, .44, r)) * .85)
        k = st(-.02, .06, a * .8 + b * .6 + .1 * np.sin(b * 7)); col = col * (1 + .035 * (k * 2 - 1))[:, None]      # two knife passes meet
        for q, w in ((.47, .5), (.70, .38)): col = mix(col, col * .84 + C(14, 4, 0), (1 - st(.022, .07, np.abs(r - q))) * w)
        col = mix(col, HEART * .68, 1 - st(.05, .10, r)); col = mix(col, GREEN, st(.86, .93, r0) * .8); return col, zero
    if part == 'rubber':
        s, x, _, edge = A.T; l, e = strip_planes(s, x * .5, 71, 6., 60, (-.2, 12, -.55, .55)); col = np.array([RUBLO * 1.06, RUB, RUB * 1.05, RUBHI])[l]; w = noise(np.stack([s * 1.3, x, 0 * s], 1), 73)
        for x0 in (-.45, .12, .5): q = np.abs(x - x0 - .07 * np.sin(s * .8 + x0 * 9)); col = mix(col, RUBHI * 1.1, (1 - st(.03, .10, q)) * st(-.1, .2, noise(np.stack([s * .8, 0 * s + x0 * 9, 0 * s], 1), 74)) * .55)      # long pull marks
        col = mix(col, RUBEDGE, st(.80, .88, np.abs(x) + .05 * w) * (edge < .5) * (.55 + .45 * st(-.2, .2, w))); return mix(col, RUBEDGE * .82, edge), zero
    if part == 'tie': return mix(RUBLO, RUBEDGE * .95, st(.45, .85, A[:, 1])), zero
    if part == 'patchrim': l = noise(np.stack([A[:, 0] * 1.1, 0 * A[:, 0], 0 * A[:, 0]], 1), 81); return mix(mix(CORE, CORE * .86, st(0, .12, l)), REDEDGE, (1 - st(.12, .24, .5 - np.abs(A[:, 1] - .5))) * .8), zero
    if part == 'patch':
        q, h, side, _ = A.T; hl = PATCH_L / 2; prof = np.interp(q / hl, [-1, -.78, -.52, 0, .52, .8, 1], [.58, .88, .98, .98, 1., .86, .58]) * PATCH_H / 2; e = np.minimum(prof - np.abs(h), hl - np.abs(q)); l, d2 = strip_planes(q + side * 9, h, 82, 2.0, 70, (-3.6, 12.6, -2, 2)); w = noise(np.stack([q * 1.2, h * 1.2, side * 5], 1), 83)
        col = np.array([RED * .93, RED, RED, RED * 1.07])[l]; col = mix(col, REDLO, (1 - st(.35, .9, e + .1 * w)) * .35); H = zero.copy()
        c = np.hypot((q + .15) / 1.45, (h + .1) / 1.0) + .22 * w; col = mix(col, REDLO, st(.72, .95, c) * (1 - st(1.0, 1.6, c)) * .42); col = mix(col, REDHI, (1 - st(.55, .95, c)) * .38); H = H - .05 * (1 - st(.7, 1.2, c))      # the stone has pressed a seat
        for q0, h0, a0, L, hw in ((-1.95, .15, 1.3, 1.25, .075), (1.85, -.15, 1.85, 1.2, .075), (-2.2, -.6, .7, .7, .055), (2.15, .65, .75, .7, .055)):      # creases by the slits, where the bands pull
            u = (q - q0) * np.cos(a0) + (h - h0) * np.sin(a0); v = -(q - q0) * np.sin(a0) + (h - h0) * np.cos(a0) + .09 * np.sin(u * 2.3 + q0); wd = hw * np.sqrt(np.clip(1 - (u / L) ** 2, 0, 1)); on = wd > .012; col = mix(col, REDLO * .9, (1 - st(wd * .5, wd * .5 + .05, np.abs(v))) * on * .85); col = mix(col, REDEDGE * .95, (1 - st(.02, .07, np.abs(v - wd - .07))) * on * .32); H = H - .05 * (1 - st(0, wd + .05, np.abs(v))) * on
        col = mix(col, REDEDGE, (1 - st(.10, .155, e + .07 * noise(np.stack([q * 2, h * 2, side], 1), 84))) * .9)          # worn light edge, a little uneven
        for sg in (-1, 1): d = np.maximum(np.abs(q - sg * (hl - .85)) - .07, np.abs(h) - .56); col = mix(col, REDLO * .8, (1 - st(.05, .3, d)) * .6); col = mix(col, C(58, 20, 28), 1 - st(0, .05, d))
        return col, H
    raise KeyError(part)


def bake_raw(size):
    m, _ = build(0); P, N, A, W, Q, I = flat(m); uv, info = layout(m); own = ~np.isin(I, list(info['shared'])); Q, I = Q[own], I[own]; T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); Ti = np.r_[I, I]; X = uv * size - .5
    ao = np.ones(len(P)); wd = np.isin(np.concatenate([np.full(g['P'].size // 3, k) for k, g in enumerate(m.g)]), [k for k, g in enumerate(m.g) if g['part'] in ('handle', 'right', 'left')]); ao[wd] = np.clip(sum(sdf(P[wd] + N[wd] * h) / h for h in (.5, 1.1, 1.9)) / 3, 0, 1) ** 1.3
    at_ = np.concatenate([P, N, A, ao[:, None]], 1); F = np.zeros((size, size, at_.shape[1]), np.float32); pid = np.full((size, size), -1)
    for t, k in zip(T, Ti):
        a, b, c = X[t]; x0, y0 = np.maximum(np.floor(X[t].min(0)).astype(int) - 1, 0); x1, y1 = np.minimum(np.ceil(X[t].max(0)).astype(int) + 2, size); d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-9: continue
        yy, xx = np.mgrid[y0:y1, x0:x1]; u = ((xx - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (yy - a[1])) / d; v = ((b[0] - a[0]) * (yy - a[1]) - (xx - a[0]) * (b[1] - a[1])) / d; w = 1 - u - v; e = -.75 / max(np.sqrt(abs(d)), 1.); ok = (u >= e) & (v >= e) & (w >= e); ins = (u >= -1e-6) & (v >= -1e-6) & (w >= -1e-6); ok &= (pid[y0:y1, x0:x1] < 0) | ins
        F[y0:y1, x0:x1][ok] = (w[..., None] * at_[t[0]] + u[..., None] * at_[t[1]] + v[..., None] * at_[t[2]])[ok]; pid[y0:y1, x0:x1][ok] = k
    im = np.zeros((size, size, 4)); parts = np.array([g['part'] for g in m.g]); pp = np.where(pid >= 0, parts[np.maximum(pid, 0)], '')
    for p in set(parts): k = pp == p; f = F[k].astype(float); c, h = paint(p, f[:, :3], nz(f[:, 3:6]), f[:, 6:10], f[:, 10]); im[k] = np.concatenate([c, h[:, None]], 1)
    from scipy.ndimage import distance_transform_edt as edt
    j = edt(pid < 0, return_distances=False, return_indices=True); im = im[j[0], j[1]]; return im, info, pid


def bake(size=1024):
    """Paint at double size, then scale down. Returns color, relief picture, numbers, island of each pixel."""
    from scipy.ndimage import gaussian_filter
    im, info, pid = bake_raw(size * 2); im = im.reshape(size, 2, size, 2, 4).mean((1, 3)); h = gaussian_filter(im[..., 3], .7) * info['px'] * size / 1024; gy, gx = np.gradient(h); n = nz(np.stack([-gx * .8, -gy * .8, np.ones_like(h)], -1)); return np.clip(im[..., :3], 45, 230), n * 127.5 + 127.5, info, pid[::2, ::2]


if __name__ == '__main__':
    from PIL import Image
    n = int(sys.argv[2]); im, nm, info, pid = bake(n)
    for a, f in ((im, sys.argv[1]), (nm, sys.argv[1].replace('.png', '_n.png'))): Image.fromarray(a[::-1].round().astype('uint8')).save(f)
    print('islands', info['islands'], 'sheet used', round(info['use'] * 100), 'percent, pixels per cm', round(info['px'] * n / 1024, 1))
