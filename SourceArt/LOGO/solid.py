# The solid pieces: a soft pillow front, a straight wall, a round back edge. All smooth, no crease along the middle.
import numpy as np
from scipy.spatial import Delaunay, cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from shapely import contains_xy
from outline import pieces, even

TALL, FULL, WALL, BACK = 50., 2.3, 62., 14.      # height of the front, how full it is, straight wall, radius of the back edge
HALF = 70.                                       # half the stroke
IN = np.array([0, .12, .45, 1., 1.8, 2.9, 4.2, 5.8, 7.6, 9.6, 11.8, 14.])      # rings from the edge to the inside


SOFT = IN[:-4]                                   # fewer rings for the glass, so they stay clear of the corner centers


def solid(p, step=1.6, IN=IN):
    """Returns the rim strip (a grid: rings by points) and the front (points and triangles), with the height solved as a soap film over the outline."""
    E = even(p, 1.2); n = len(E); T = np.roll(E, -1, 0) - np.roll(E, 1, 0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.stack([T[:, 1], -T[:, 0]], 1)
    R = np.stack([E - N * d for d in IN]); q = p.buffer(-IN[-1] - .9); x0, y0, x1, y1 = q.bounds; gx, gy = np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step * .866)); gx = gx + (np.arange(len(gx)) % 2)[:, None] * step / 2; G = np.stack([gx.ravel(), gy.ravel()], 1); G = G[contains_xy(q, G[:, 0], G[:, 1])]
    F = np.r_[R[-1], G]; D = Delaunay(F).simplices; c = F[D].mean(1); D = D[contains_xy(p.buffer(-IN[-1] + .05), c[:, 0], c[:, 1])]; a, b, c = (F[D[:, i]] for i in range(3)); s = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); D = D[abs(s) > 1e-6]; s = s[abs(s) > 1e-6]; D[s < 0] = D[s < 0][:, ::-1]
    m = len(IN); I = np.arange(m * n).reshape(m, n); J = np.roll(I, -1, 1); quads = np.stack([I[:-1], J[:-1], J[1:], I[1:]], -1).reshape(-1, 4); V = np.r_[R.reshape(-1, 2), G]; off = lambda k: np.where(k < n, (m - 1) * n + k, m * n + k - n); tri = np.r_[quads[:, [0, 1, 2]], quads[:, [0, 2, 3]], off(D)]
    # soap film: second derivative constant inside, zero on the edge
    P = V[tri]; A = []; e = [P[:, 2] - P[:, 1], P[:, 0] - P[:, 2], P[:, 1] - P[:, 0]]; ar = np.abs(e[0][:, 0] * e[1][:, 1] - e[0][:, 1] * e[1][:, 0]) / 2; r, cc, v = [], [], []
    for i in range(3):
        for j in range(3): r.append(tri[:, i]); cc.append(tri[:, j]); v.append((e[i] * e[j]).sum(1) / (4 * ar))
    K = coo_matrix((np.concatenate(v), (np.concatenate(r), np.concatenate(cc))), (len(V), len(V))).tocsr(); f = np.bincount(tri.ravel(), np.repeat(ar / 3, 3), len(V)); free = np.arange(len(V)) >= n; u = np.zeros(len(V)); u[free] = spsolve(K[free][:, free], f[free])
    z = TALL * np.sqrt(1 - np.exp(-FULL * np.maximum(2 * u, 0) / HALF ** 2)) / np.sqrt(1 - np.exp(-FULL))
    zr = z[:m * n].reshape(m, n); front = np.c_[F, np.r_[zr[-1], z[m * n:]]]; rim = [np.c_[R[i], zr[i]] for i in range(m)][::-1]
    for d in np.linspace(0, WALL, 12)[1:]: rim.append(np.c_[E, np.full(n, -d)])
    for a in np.linspace(0, np.pi / 2, 9)[1:]: rim.append(np.c_[E - N * BACK * (1 - np.cos(a)), np.full(n, -WALL - BACK * np.sin(a))])
    return np.stack(rim), front, D


def normals(rim, front, D):
    """One smooth normal field over both parts."""
    m, n = rim.shape[:2]; I = np.arange(m * n).reshape(m, n); J = np.roll(I, -1, 1); q = np.stack([I[:-1], I[1:], J[1:], J[:-1]], -1).reshape(-1, 4); V = np.r_[rim.reshape(-1, 3), front]; k = lambda t: np.where(t < n, t, t + m * n); T = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]], k(D)]
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.zeros_like(V); [np.add.at(N, T[:, i], f) for i in range(3)]; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
    M = coo_matrix((np.ones(6 * len(T)), (np.r_[T, T[:, [1, 2, 0]]].T.ravel(), np.r_[T[:, [1, 2, 0]], T].T.ravel())), (len(V), len(V))).tocsr(); M.data[:] = 1; M = M.multiply(1 / np.maximum(M.sum(1), 1)).tocsr(); k = np.arange(len(V)) >= 3 * n; k[3 * n:m * n] = False; k[:4 * n] = True
    for _ in range(12): N[k] = (N * .5 + (M @ N) * .5)[k]                          # evens out the small steps where the rings meet the grid
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12; a = N[:m * n].reshape(m, n, 3); return a, np.r_[a[0], N[m * n + n:]], q


if __name__ == '__main__':
    for k, p in pieces().items(): r, f, D = solid(p); a, b, q = normals(r, f, D); print(k, 'rim', r.shape, 'front', f.shape, len(D), 'top', round(f[:, 2].max(), 1), 'lowest front normal z', round(b[:, 2].min(), 3))
