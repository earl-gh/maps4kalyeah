"""Skin that clothes cover in every move: the game leaves it out, so it can never come through the cloth.
cover(...) returns for every kept point: out (deep under cloth, its triangles go) and push (cm inwards for the skin near an opening)."""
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


def cover(d, keep, groups, mk, normal, X, bone, wt, Q, T, clip):
    part = np.frombuffer(base64.b64decode(d['part']), np.uint8); part = np.pad(part, (0, max(0, keep.max() + 1 - len(part))), constant_values=255)[keep]
    names = d['parts']; of = np.array([names[p] if p < 255 else '-' for p in part])
    body = [g for g in groups if g['nm'] in ('body', 'leg')]; worn = [g for g in groups if g['nm'] in ('body', 'wear', 'cloth')]
    skin = np.zeros(len(keep), bool); skin[np.unique(np.concatenate([g['ix'] for g in body]))] = True
    skin &= (mk > .5) & ~np.isin(of, ['sole_l', 'sole_r', 'strap', 'head', 'scalp', 'hair'])
    tri = np.concatenate([np.array(g['ix']).reshape(-1, 3) for g in worn]); cloth = np.isin(of, list(CLOTH)) | ((of == 'fine') & (mk < .5)); tri = tri[cloth[tri].all(1)]
    s = np.where(skin)[0]; left = s; pics = [np.where(clip == c)[0][k] for c in dict.fromkeys(clip) for k in (0, int((clip == c).sum() * .45))]
    missed = np.zeros(len(keep))
    for f in pics:
        P = np.einsum('nk,nkij,nj->ni', wt, Q[f][bone], X) + np.einsum('nk,nki->ni', wt, T[f][bone]); N = np.einsum('nk,nkij,nj->ni', wt, Q[f][bone], normal)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); left = s[missed[s] <= .04 * len(pics)]
        missed[left[~hits(P[left] - N[left] * 1.5, N[left], P[tri], 9.5)]] += 1
    under = np.zeros(len(keep), bool); under[s] = missed[s] <= .04 * len(pics)
    bare = X[skin & ~under]; away = cKDTree(bare).query(X)[0]
    out = under & (away > OPEN)
    push = np.where(under, .55 * np.clip(away / OPEN, 0, 1), 0)
    return out, push, int(skin.sum()), int(under.sum())
