# The K broken open in the wood, with the rift berry inside. python3 broken.py FOLDER OUT.png SIZE SAMPLES     DRAFT=1 paints at half size
import sys, os, bpy, numpy as np
from multiprocessing import Pool
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely import contains_xy
import wood
from outline import pieces, even, STEM
from wood import noise, st, CM
AREA, MESH = (-255., -156., 1032.), .85                               # start x, start y, side of the square of wood, step of the mesh
FINE = 1.8 if os.environ.get('DRAFT') else 3.0                   # paint pixels for each unit
DEEP = 84.                                                       # how far the berry lies under the bark
SPLITS = ((20, 700, 1, 84, 15), (106, 704, 1, 40, 10), (506, 700, 1, 104, 16), (400, 704, 1, 44, 10), (122, 18, -1, 92, 16), (36, 14, -1, 40, 10), (520, 18, -1, 80, 15), (416, 14, -1, 36, 9))      # short splits along the grain: start, up or down, length, width


def shapes():
    """The pieces of the logo. The round berry gets a wider hole, because the wall takes more of a small round shape."""
    return {k: p.buffer(9, quad_segs=64) if k == 'O' else p for k, p in pieces().items()}


def opening(splits=True):
    """The logo as a break. Along the grain the edge stays straight, across the grain it splinters. The shape and its strokes stay the same."""
    out = []
    for i, p in enumerate(shapes().values()):
        E = even(p, .8); T = np.roll(E, -1, 0) - np.roll(E, 1, 0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.stack([T[:, 1], -T[:, 0]], 1); q = np.c_[E, np.full(len(E), i * 40.)]
        saw = noise(q * [.115, .012, 1], 3) * .65 + noise(q * [.26, .02, 1], 4) * .35; chip = noise(q * .045, 5) * .6 + noise(q * .13, 6) * .4; across = abs(N[:, 1]) ** 1.5; out.append(Polygon(E + N * (across * 7.5 * saw + 2.6 * chip)[:, None] + np.c_[0 * across, np.sign(N[:, 1]) * across * 3 * saw]).buffer(0))
    for k, (x, y, up, long, wide) in enumerate(SPLITS if splits else ()):
        t = np.linspace(0, 1, 40); m = x + 9 * noise(np.stack([t * long / 24, 0 * t + k * 9, 0 * t], 1), 8) * t ** .5 + (6 if k % 3 else -5) * t; w = wide / 2 * (1 - t) ** .85 * (1 + .35 * noise(np.stack([t * long / 7, 0 * t + k * 5, 0 * t], 1), 9)); Y = y + up * long * t; out.append(Polygon(np.r_[np.c_[m - w, Y], np.c_[m + w, Y][::-1]]).buffer(0))
    return unary_union(out)


def edge_distance(P, hole):
    """Distance to the edge of the break, below zero inside it."""
    g = [q for q in (hole.geoms if hasattr(hole, 'geoms') else [hole])]; d = cKDTree(np.concatenate([even(q, .3) for q in g])).query(P, workers=-1)[0]; return np.where(contains_xy(hole, P[:, 0], P[:, 1]), -d, d)


class Bark(wood.Paint):
    """The wood of the slingshot, laid out flat. The grain runs up. The bark has jumped off around the break."""
    def __init__(self, hole):
        r = np.random.default_rng(3); P = np.c_[r.uniform(AREA[0], AREA[0] + AREA[2], 9000), r.uniform(AREA[1], AREA[1] + AREA[2], 9000), np.zeros(9000)]; self.hole = hole
        slits = tuple((s / CM, (s + n) / CM, (STEM / 2 - x) / CM, .06) for x, s, n in ((-120, 520, 84), (-70, 150, 70), (-150, 20, 60), (600, 250, 80), (650, 560, 66), (225, 40, 62)))
        wood.PART['G'] = (wood.straight((STEM / 2, 0), 90), 250, 1300, 6, (), slits)
        self.clean = opening(False); super().__init__(P, 'G'); z = .42 * self.a[3].random(len(self.a[0])) + .58 * (.5 + noise(self.a[0] * .16 + 7, 23)); self.lv = np.digitize(z, np.quantile(z, [.004, .07, .60]))      # calm: mostly copper, few green patches
    def cuts(self, P, u, ring):
        d = self.far / CM; p = P / CM * [1, .45, 1]; return (.13 + .42 * noise(p * .9 + 4, 52) + .16 * noise(p * 2.6 + 8, 54) + .06 * noise(p * 7, 53) - d,)      # fresh wood shows in some places, in others the bark holds on to the edge
    def __call__(self, P, N):
        self.d, self.far = edge_distance(P[:, :2], self.hole), edge_distance(P[:, :2], self.clean); c, h = super().__call__(P, N); inside = 1 - st(-3, 2, self.d); split = inside * st(0, 5, self.far); wall = inside * (1 - split); fib = st(-.2, .3, noise(P / CM * [6, 6, 1], 63))
        w = wood.mix(wood.CUTW * .93, wood.HEART * .92, st(1, 13, -self.d)) * (1 - .10 * fib)[:, None]; c = wood.mix(c, w, wall); c = wood.mix(c, wood.C(84, 50, 40), split * .8)      # the wall of the break is raw wood, warmer with depth. A split is dark
        return c, h * (1 - inside)


def _part(P): return BARK(P, None)
def texture(f):
    from render import picture
    global BARK; BARK = Bark(opening()); n = int(AREA[2] * FINE); a = (np.arange(n) + .5) / FINE; x, y = np.meshgrid(AREA[0] + a, AREA[1] + a); P = np.c_[x.ravel(), y.ravel(), np.zeros(n * n)]
    with Pool(3) as p: o = p.map(_part, np.array_split(P, 40), 1)
    picture(np.concatenate([np.c_[c / 255, h] for c, h in o]).reshape(n, n, 4), f)


if __name__ == '__main__':
    d, out, size, samples = sys.argv[1:5]; d = os.path.abspath(d); f = d + '/wood_broken.exr'
    if not os.path.exists(f): texture(f)
    import render as R; from solid import solid, normals, SOFT
    s = R.stage(int(size), int(samples)); s.camera.data.ortho_scale = 10.; R.paint(d, {}, ('berry',)); hole = opening()
    # the wood: flat bark, a broken lip, a steep wall
    n = int(AREA[2] / MESH); a = np.linspace(0, AREA[2], n); x, y = np.meshgrid(AREA[0] + a, AREA[1] + a); P = np.c_[x.ravel(), y.ravel()]; e = edge_distance(P, hole); q = np.c_[P / CM, 0 * e]; rough = noise(q * [7, 1.6, 1], 61)
    z = -7 * (1 - st(-1, 11, e)) ** 1.5 * (1 + .25 * rough) - (DEEP + 14) * np.clip((-e - 1.4 * rough) / 13.5, 0, 1) ** 1.25; I = np.arange(n * n).reshape(n, n); F = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4); F = F[(e[F] > -20).any(1)]
    me = bpy.data.meshes.new('wood'); V = (np.c_[P, z] / R.U).astype(np.float32); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', ((P - AREA[:2]) / AREA[2])[F].astype(np.float32).ravel()); me.materials.append(R.wood_material('wood', f, False)); s.collection.objects.link(bpy.data.objects.new('wood', me))
    # the berry behind it. Its light reaches the walls of the break and nothing on the bark
    for k, p in shapes().items():
        r, g, D = solid(p.buffer(-26).buffer(18, quad_segs=64), IN=SOFT); Nr, Nf, quad = normals(r, g, D); h, ax, sh, ed = R.HEARTS[k]; m = R.berry_material('berry_' + k, d, (h[0], h[1], h[2] - DEEP), ax, sh, ed, R.L, False); j = [0, 0, -DEEP]; c = r.shape[1]
        R.mesh(k + '_rim', (r + j).reshape(-1, 3), Nr.reshape(-1, 3), quad, np.zeros((len(quad), 4, 2)), m, False); R.mesh(k + '_front', g + j, Nf, D, np.zeros((len(D), 3, 2)), m, False)
    x0, y0, w = AREA; R.mesh('floor', np.array([[x0, y0, -DEEP - 2], [x0 + w, y0, -DEEP - 2], [x0 + w, y0 + w, -DEEP - 2], [x0, y0 + w, -DEEP - 2.]]), np.tile([0, 0, 1.], (4, 1)), np.array([[0, 1, 2, 3]]), np.zeros((1, 4, 2)), m, False)
    s.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
