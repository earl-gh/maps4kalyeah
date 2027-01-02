"""Skin that clothes cover in every move: the game leaves it out, so it can never come through the cloth.
pos holds the places of the points in the recording of the original, where the cloth lies right.
cover(...) returns for every kept point: out (deep under cloth, its triangles go) and move (cm: skin near an opening goes inwards, a shirt over shorts a little outwards)."""
import base64
import numpy as np
from scipy.spatial import cKDTree

CLOTH = {'shirt', 'tank', 'shorts', 'pcol', 'psl_l', 'psl_r', 'pants', 'pocket'}  # a skirt is open below: what is under it stays
OPEN = 2.2  # cm of skin that stay inside an opening


def hits(o, d, tri, far):
    """Does a ray from o along d (both n x 3) meet one of the triangles before far?"""
    a, e1, e2 = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    mid = tri.mean(1); r = np.linalg.norm(tri - mid[:, None], axis=2).max()
    near = cKDTree(mid).query_ball_point(o + d * far / 2, far / 2 + r); got = np.zeros(len(o), bool)
    n = np.array([len(q) for q in near]); i = np.repeat(np.arange(len(o)), n); j = np.fromiter((x for q in near for x in q), int, n.sum())
    p = np.cross(d[i], e2[j]); det = (e1[j] * p).sum(1); ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = o[i] - a[j]; u = (s * p).sum(1) * inv; q = np.cross(s, e1[j]); v = (d[i] * q).sum(1) * inv; t = (e2[j] * q).sum(1) * inv
    got[i[ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t < far)]] = True
    return got


def cover(d, keep, groups, mk, normal, X, bone, wt, Q, T, clip, pos):
    part = np.frombuffer(base64.b64decode(d['part']), np.uint8); part = np.append(part, np.uint8(255))[np.minimum(keep, len(part))]  # points added later have no part
    names = d['parts']; of = np.array([names[p] if p < 255 else '-' for p in part])
    allt = np.concatenate([np.array(g['ix']).reshape(-1, 3) for g in groups])
    # points made later ('fine' folds and rounding) get the name of the piece they are sewn to
    for _ in range(40):
        blank = np.isin(of, ['-', 'fine']) & (keep < 10**6); edge = np.concatenate([allt[:, [0, 1]], allt[:, [1, 2]], allt[:, [2, 0]]]); edge = np.concatenate([edge, edge[:, ::-1]])
        edge = edge[blank[edge[:, 0]] & ~blank[edge[:, 1]] & ((mk > .5)[edge[:, 0]] == (mk > .5)[edge[:, 1]])]
        if not len(edge): break
        of[edge[:, 0]] = of[edge[:, 1]]
    blank = np.isin(of, ['-', 'fine']) & (keep < 10**6)
    for side in (mk > .5, mk <= .5):
        a, b = np.where(blank & side)[0], np.where(~blank & side & (keep < 10**6))[0]
        if len(a): of[a] = of[b[cKDTree(X[b]).query(X[a])[1]]]
    body = [g for g in groups if g['nm'] in ('body', 'leg')]; worn = [g for g in groups if g['nm'] in ('body', 'wear', 'cloth')]
    def posed(f, v): return np.einsum('nk,nkij,nj->ni', wt, Q[f][bone], v)
    def always(s, tri, pics, far):
        """Which of the points s lie under the triangles in all these pictures."""
        missed = np.zeros(len(keep))
        for f in pics:
            P = pos[f]; N = posed(f, normal); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
            left = s[missed[s] <= .04 * len(pics)]
            missed[left[~hits(P[left] - N[left] * 1.5, N[left], P[tri], far)]] += 1
        u = np.zeros(len(keep), bool); u[s] = missed[s] <= .04 * len(pics); return u
    skin = np.zeros(len(keep), bool); skin[np.unique(np.concatenate([g['ix'] for g in body]))] = True
    skin &= (mk > .5) & ~np.isin(of, ['sole_l', 'sole_r', 'strap', 'head', 'scalp', 'hair'])
    tri = np.concatenate([np.array(g['ix']).reshape(-1, 3) for g in worn]); cloth = np.isin(of, list(CLOTH)); tri = tri[cloth[tri].all(1)]
    pics = [np.where(clip == c)[0][k] for c in dict.fromkeys(clip) for k in (0, int((clip == c).sum() * .45))]
    under = always(np.where(skin)[0], tri, pics, 9.5)
    bare = X[skin & ~under]; away = cKDTree(bare).query(X)[0]
    out = under & (away > OPEN)
    push = np.where(under, .55 * np.clip(away / OPEN, 0, 1), 0)
    # a wrist under its band only moves inwards a little
    top = allt[np.isin(of, ['wrist', 'band_w', 'band_r', 'bracelets'])[allt].all(1)]; low = np.where(skin)[0]
    if len(top):
        u = always(low, top, pics, 3)
        if u.any() and not u[low].all(): push = np.maximum(push, np.where(u, .22 * np.clip(cKDTree(X[low[~u[low]]]).query(X)[0] / 1.2, 0, 1), 0))
    # shorts that lie under the shirt in the recording of a picture but came out of it in the copy: the shirt moves out there.
    # The shorts themselves are never thinned, so no skin can show through them.
    shirt = np.isin(of, ['tank', 'shirt']); top = allt[shirt[allt].all(1)]; low = np.where(np.isin(of, ['shorts']))[0]; lift = np.zeros(len(keep))
    if len(top) and len(low):
        for f in [np.where(clip == c)[0][int((clip == c).sum() * k)] for c in dict.fromkeys(clip) for k in (.2, .45, .8)]:
            N = posed(f, normal)[low]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); P = posed(f, X) + np.einsum('nk,nki->ni', wt, T[f][bone])
            b = np.where(hits(pos[f][low] + N * .02, N, pos[f][top], 6))[0]; b = b[~hits(P[low[b]] + N[b] * .02, N[b], P[top], 8)]
            deep = np.zeros(len(low))
            for far in (1.5, 1.2, .9, .6, .3):  # cm down to the shirt: the smallest that reaches it
                b = b[hits(P[low[b]] + N[b] * .02, -N[b], P[top], far)] if len(b) else b; deep[b] = far + .15
            b = np.where(deep)[0]; v = np.where(shirt)[0]
            if len(b):
                for q, near in zip(v, cKDTree(P[low[b]]).query_ball_point(P[v], 5)):
                    if near: lift[q] = max(lift[q], (deep[b[near]] * np.clip(1.5 - np.linalg.norm(P[low[b[near]]] - P[q], axis=1) / 3.4, 0, 1)).max())
        # both faces of the cloth and its seams move as one
        pair = cKDTree(X[shirt]).query_ball_point(X[shirt], 1.); g = lift[shirt]; lift[shirt] = [g[q].max() for q in pair]; print('   shirt moved out', int((lift > 0).sum()), 'points, most', round(float(lift.max()), 2), 'cm')
    axis = X[shirt].mean(0) if shirt.any() else X.mean(0); way = np.sign(((X - axis)[:, :2] * normal[:, :2]).sum(1))  # the lining goes outwards too
    move = normal * (way * lift - push)[:, None]
    worn_on = np.zeros(len(keep), bool)  # the cord and its pouch lie on the shirt and go with it
    for g in groups:
        if g['nm'] in ('rope', 'pouch'): worn_on[np.unique(g['ix'])] = True
    if lift.any() and worn_on.any():
        v = np.where(shirt & (way * (normal[:, :2] * (X - axis)[:, :2]).sum(1) > 0))[0]; near, j = cKDTree(X[v]).query(X[worn_on], k=6); m = move[v[j]].mean(1); big = np.linalg.norm(move[v[j]], axis=2).max(1)
        m[:, 2] = 0; move[worn_on] = m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-6) * big[:, None]
    return out, move, int(skin.sum()), int(under.sum())
