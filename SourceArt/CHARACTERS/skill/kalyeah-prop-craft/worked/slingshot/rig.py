# The moving slingshot: one bone for the pouch and one shape, "Pull". python3 rig.py runs the checks.
import numpy as np
from shape import *


def pulled(y=42., z=15., x=0.):
    """The pouch pulled straight to the shooter. X stays across the fork, -Y looks at the target."""
    M = np.eye(4); M[:3, 3] = (x, y, z); d = V(0, 17, 17.) - M[:3, 3]; f = nz(-d); s = nz(np.cross(f, V(0, 0, 1))); M[:3, 0] = s; M[:3, 1] = f; M[:3, 2] = np.cross(s, f); return M


def data():
    """Rest points, the Pull shape, and the share of the pouch bone (0 = fork, 1 = pouch) for every point.
    The Pull shape is the exact pulled model, taken backwards through the bones. So at full pull nothing is off."""
    a, e = build(0); b, _ = build(1, pulled()); P, N, A, W, Q, I = flat(a); P1, N1, _, _, Q1, _ = flat(b); assert (Q == Q1).all()
    S = skin(W, pulled()); X = np.linalg.solve(S[:, :3, :3], (P1 - S[:, :3, 3])[..., None])[..., 0]; K = nz(np.linalg.solve(S[:, :3, :3], N1[..., None])[..., 0]); return dict(P=P, N=N, W=W, Q=Q, I=I, D=X - P, N1=K, m=a, ends=e, P1=P1)


def skin(W, M): B = M @ np.linalg.inv(REST_POUCH); return np.eye(4) * (1 - W)[:, None, None] + B * W[:, None, None]


def pose(d, pull=0., M=None):
    """pull 0 to 1 is the shape. M is the place of the pouch bone in the slingshot frame."""
    S = skin(d['W'], REST_POUCH if M is None else M); X = d['P'] + d['D'] * pull; N = nz(d['N'] * (1 - pull) + d['N1'] * pull); return np.einsum('nij,nj->ni', S[:, :3, :3], X) + S[:, :3, 3], nz(np.einsum('nij,nj->ni', S[:, :3, :3], N))


if __name__ == '__main__':
    d = data(); W = d['W']; print('smallest scale in the bone blend', round(float(np.linalg.svd(skin(W, pulled())[:, :3, :3], compute_uv=False).min()), 3)); P0, _ = pose(d); print('rest moves by', np.abs(P0 - d['P']).max()); P, N = pose(d, 1, pulled()); part = np.concatenate([np.full(g['P'].size // 3, k) for k, g in enumerate(d['m'].g)]); share = np.array([str(g['share']) for g in d['m'].g])[part]
    fixed = W == 0; wd = np.isin(np.array([g['part'] for g in d['m'].g])[part], ['handle', 'right', 'left', 'stub', 'cut', 'bevel']); print('wood moves by', round(float(np.linalg.norm(P - d['P'], axis=1)[wd].max()), 4), 'cm, bones against the exact pulled model', round(float(np.linalg.norm(P - d['P1'], axis=1).max()), 4), 'cm'); band = np.char.find(share, "'band'") >= 0
    A = anchors(); M = pulled()
    for n in ('right', 'left'):       # the pulled band must be a straight line from the tie at the fork to the tie at the patch
        k = band & ((d['P'][:, 0] > 0) == (n == 'right')); a = P[k & (W < .001)].mean(0); b = P[k & (W > .999)].mean(0); u = nz(b - a); off = np.linalg.norm((P[k] - a) - ((P[k] - a) @ u)[:, None] * u, axis=1); print(n, 'band: length', round(float(np.linalg.norm(b - a)), 1), 'cm, rest', round(d['ends'][n][2], 1), 'stretch', round(float(np.linalg.norm(b - a) / d['ends'][n][2]), 2), 'furthest point from the line', round(float(off.max()), 2), 'cm (half its width is about .33)')
    # does anything of the rubber or the patch go into the wood at rest
    rub = np.isin(np.array([g['part'] for g in d['m'].g])[part], ['rubber', 'patch', 'patchrim', 'tie']); s = sdf(d['P'][rub]); print('rubber or patch deeper than .05 cm in the wood:', int((s < -.05).sum()), 'of', int(rub.sum()), 'deepest', round(float(s.min()), 2))
    # strength of the fork: pull on both bands, bending at the thinnest place of each arm
    F = 45.; print('bending check with', F, 'N on each band')
    for n in ('right', 'left'):
        best = 0
        for q in np.linspace(1.2, NOTCH[n], 40): c, t, r = at(n, q); arm = np.linalg.norm(np.cross(at(n, NOTCH[n])[0] - c, V(0, 1, 0))); best = max(best, F * arm * 10 * 4 / (np.pi * (r * 10) ** 3))
        print(' ', n, 'arm', round(best, 1), 'MPa')
    c, t, r = at('handle', 9.); m = F * (np.linalg.norm(np.cross(at('right', NOTCH['right'])[0] - c, V(0, 1, 0))) + np.linalg.norm(np.cross(at('left', NOTCH['left'])[0] - c, V(0, 1, 0)))); print('  handle', round(m * 10 * 4 / (np.pi * (r * 10) ** 3), 1), 'MPa')
    for z in (-3, -1, 1, 3, 5): k = (np.abs(d['P'][:, 2] - z) < .9) & (share == 'None') & (W == 0) & ~rub; q = out(at('handle', z + 4.2)[0], np.stack([np.cos(np.linspace(0, 6.28, 40)), np.sin(np.linspace(0, 6.28, 40)), np.zeros(40)], 1)); r_ = np.linalg.norm(q - at('handle', z + 4.2)[0], axis=1); print('  grip at height', z, 'thickness', round(2 * r_.mean(), 2), 'cm, round within', round((r_.max() - r_.min()), 2))
    print('grip centre', at('handle', 5.4)[0].round(2), 'direction', at('handle', 5.4)[1].round(3)); [print('fork tie', n, A[n]['p'].round(2), 'tip', LINES[n][0][-1, :3].round(2)) for n in A]; print('pouch at rest', REST_POUCH[:3, 3]); print('REST_POUCH', REST_POUCH.round(4).tolist())
