# The K + Y struck on an old coin, with sharp corners. python coin.py error|round|cut OUT.png SIZE SAMPLES     or: python coin.py flat FOLDER   for pure black and white
# error: a coin with six corners and the mistakes of a mint machine. It is struck off center, so the rim is thick on one side and thin on the other, and long use has worn its edge down a little. Nothing is added to it.
# round: an old round medallion. cut: an uneven coin that is cut by hand with straight edges.
import sys, os, tempfile, numpy as np
import outline
from shapely import Polygon, Point, LineString, contains_xy, affinity, unary_union
SHARP = {**outline.EXACT, 'round': .03, 'inner': .03, 'top': 25, 'foot': 25}
CUT = np.array([(-.66, .88), (.46, 1.02), (1.0, .34), (.74, -.84), (-.24, -1.03), (-1.0, -.46)])      # corners of the cut coin. Six uneven sides, so that it is no road sign
TALL = 1.36                                                                      # height of the logo on a coin of radius 1


def logo():
    P = outline.pieces(**SHARP); u = unary_union(list(P.values())); c = u.centroid; x0, y0, x1, y1 = u.bounds; s = TALL / (y1 - y0); mx, my = ((x0 + x1) / 2 + c.x) / 2, ((y0 + y1) / 2 + c.y) / 2      # the middle between box and weight
    return affinity.scale(affinity.translate(u, -mx, -my), s, s, origin=(0, 0))


SIX = np.array([(np.cos(np.radians(a)) * q, np.sin(np.radians(a)) * q) for a, q in ((-4, 1.03), (57, 1.0), (118, 1.02), (177, 1.0), (236, 1.03), (299, .9765))])      # six corners, not quite even
OFF, SMALL, SKEW = (-.040, .030), .87, 1.5                                       # how far the stamp is off, the size of the field inside the rim, its turn in degrees
DENTS = (22, .005, .040), (81, .004, .034), (151, .005, .045), (203, .004, .034), (-31, .013, .130)      # soft wear of the edge: where in degrees, how deep, how wide. Shallow, because old coins wear down slowly and do not lose chunks


def stamp(g): return affinity.translate(g, *OFF)


def field(): return stamp(affinity.rotate(affinity.scale(Polygon(SIX), SMALL, SMALL, origin=(0, 0)), SKEW, origin=(0, 0)))


def mark(kind): return stamp(affinity.scale(logo(), .84, .84, origin=(0, 0))) if kind == 'error' else logo()


def shape(kind):
    if kind == 'error': return Polygon(SIX)
    return Point(0, 0).buffer(1, 256) if kind == 'round' else Polygon(CUT)


def relief(kind, n):
    """Height of the metal, and three masks: old dirt in the hollows, polish on the high edges, and 1 on the struck high places."""
    from scipy.ndimage import gaussian_filter as blur, zoom
    from scipy.spatial import cKDTree
    e = 1.12; g = (np.arange(n) + .5) / n * 2 * e - e; X, Y = np.meshgrid(g, g); px = 2 * e / n; r = np.random.default_rng(8); xy = np.c_[X.ravel(), Y.ravel()]
    def cloud(k, seed): z = zoom(np.random.default_rng(seed).normal(size=(k, k)), n / k, order=3)[:n, :n]; return z / z.std()
    def dist(p):
        """Exact distance to the edge, more than 0 inside, so that every edge is smooth."""
        q = [walk(l) for G in getattr(p, 'geoms', [p]) for l in (G.exterior, *G.interiors)]
        d = np.minimum(cKDTree(np.concatenate(q)).query(xy, distance_upper_bound=.2, workers=-1)[0], .2); return np.where(contains_xy(p, xy[:, 0], xy[:, 1]), d, -d).reshape(n, n)
    def walk(l): c = np.array(l.coords); a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; t = np.arange(0, a[-1], .0008); return np.c_[np.interp(t, a, c[:, 0]), np.interp(t, a, c[:, 1])]
    st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    big, mid = cloud(6, 1), cloud(20, 2); D = dist(shape(kind)) + .003 * big; m = mark(kind)
    for a, deep, wide in DENTS: t = np.radians(a); c = np.array([np.cos(t), np.sin(t)]); q = np.array(shape(kind).exterior.intersection(LineString([(0, 0), 2 * c])).coords[0]); D = D - deep * np.exp(-((X - q[0]) ** 2 + (Y - q[1]) ** 2) / wide ** 2)      # small soft dents in the edge
    L = dist(m) + .0006 * mid
    lift = lambda q, a: a * (.86 * st(-.010, .008, q) + .14 * st(.0, .030, q))                                 # a steep wall, and a shoulder that wear has made round
    top = lift(L, .050); rim = 0 * X
    if kind == 'error':
        b = np.array([.84, -.54]); weak = 1 - .35 * st(.55, .95, -(X * b[0] + Y * b[1]) / np.maximum(np.hypot(X, Y), .2))      # on the upper left the rim is a little weak, because the stamp stood a little askew
        rim = .046 * st(.012, -.012, dist(field())) * weak
    elif kind == 'round': rim = .042 * st(.112, .090, D)
    h = np.maximum(top, rim) + .0030 * big
    a = np.arctan2(Y, X); flow = np.interp(a, np.linspace(-np.pi, np.pi, 420), blur(r.normal(size=420), .7, mode='wrap')) * st(.25, .9, np.hypot(X, Y)); h += .00007 * flow * (np.maximum(top, rim) < .004)                                  # fine lines where the metal ran outward under the stamp
    for _ in range(26):                                                                                   # few small knocks of long use
        x, y, t, l, w = r.uniform(-.95, .95), r.uniform(-.95, .95), r.uniform(0, np.pi), r.uniform(.006, .035), r.uniform(.0022, .0045); u, v = (X - x) * np.cos(t) + (Y - y) * np.sin(t), -(X - x) * np.sin(t) + (Y - y) * np.cos(t); h -= r.uniform(.0010, .0028) * np.exp(-(u / l) ** 2 - (v / w) ** 2)
    age = (cloud(9, 4) + .6 * cloud(26, 5) + .4 * cloud(70, 6) + .25 * cloud(180, 7)) / 1.3; low = np.maximum(top, rim) < .004; h += blur(np.where(low, .00018, .00005), .01 / px) * (cloud(150, 9) + .7 * cloud(330, 10)); h = .35 * h + .65 * blur(h, .0032 / px)       # a skin that is a little uneven, and edges that hands have made soft
    soft = lambda k: blur(h, k / px)
    dirt = np.clip((soft(.020) - h) * 95 + (soft(.007) - h) * 60, 0, 1) * st(.0, .02, D); shine = np.clip((h - soft(.012)) * 70, 0, 1); high = np.clip(np.maximum(top, rim) / .040, 0, 1)
    edge = np.clip(D / .020, 0, 1); h = h - .012 * (1 - edge) ** 2; h = h - .16 * st(.006, -.010, D); return X, Y, h, D, dirt, shine, high, age


def render(kind, out, size, samples):
    n = 900 if size < 1200 else 1900; X, Y, h, D, dirt, shine, high, age = relief(kind, n)
    import bpy; from mathutils import Vector, Matrix; from render import lamp
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; k = s.cycles; k.samples = samples; k.use_denoising = True; k.denoiser = 'OPENIMAGEDENOISE'; k.max_bounces = 5; s.view_settings.view_transform = 'Standard'; s.render.resolution_x = s.render.resolution_y = size
    keep = D > -.014; I = np.full((n, n), -1); I[keep] = np.arange(keep.sum()); Q = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4); Q = Q[(Q >= 0).all(1)]; gy, gx = np.gradient(D); gl = np.maximum(np.hypot(gx, gy), 1e-9); fold = np.clip(-.001 - D, 0, .02) * 2.6; V = np.c_[(X + gx / gl * fold)[keep], (Y + gy / gl * fold)[keep], h[keep]].astype(np.float32)      # the back edge folds inward, so that nothing sticks out behind the coin
    me = bpy.data.meshes.new('coin'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(Q.size); me.loops.foreach_set('vertex_index', Q.ravel().astype(np.int32)); me.polygons.add(len(Q)); me.polygons.foreach_set('loop_start', np.arange(0, Q.size, 4, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(Q), bool)); me.update(calc_edges=True)
    o = bpy.data.objects.new('coin', me); s.collection.objects.link(o); m = bpy.data.materials.new('metal'); m.use_nodes = True; T = m.node_tree; b = T.nodes['Principled BSDF']; link = T.links.new
    # tone: brown toned field to bright worn metal. Dirt is a dull layer that is no metal at all, only in the hollows round the letters
    tone = np.clip(.13 + .50 * high + .50 * shine + .055 * age, 0, 1); rough = np.clip(.50 - .10 * high - .10 * shine - .035 * age, .28, .75); f = lambda c0, c1, t: c0 + (c1 - c0) * t[..., None]
    c = f(np.array([.120, .058, .024]), np.array([.80, .47, .20]), tone); c = f(c, np.array([.022, .015, .010]), dirt * .92); C = np.concatenate([c, np.ones((n, n, 1))], -1)
    q = me.attributes.new('Tone', 'FLOAT_COLOR', 'POINT'); q.data.foreach_set('color', C[keep].astype(np.float32).ravel())
    for name, v in (('Rough', rough + (.85 - rough) * dirt), ('Metal', 1 - .9 * dirt)): q = me.attributes.new(name, 'FLOAT', 'POINT'); q.data.foreach_set('value', v[keep].astype(np.float32))
    for name, to in (('Tone', 'Base Color'), ('Rough', 'Roughness'), ('Metal', 'Metallic')): t = T.nodes.new('ShaderNodeAttribute'); t.attribute_name = name; link(t.outputs['Color' if name == 'Tone' else 'Fac'], b.inputs[to])
    me.materials.append(m)
    o.matrix_world = Matrix.Rotation(np.radians(24), 4, 'Z') @ Matrix.Rotation(np.radians(78), 4, 'X'); bpy.context.view_layer.update(); R = np.array(o.matrix_world)[:3, :3]; low = (V @ R.T)[:, 2].min()      # it leans back a little and shows its edge
    y = np.r_[-8, np.linspace(3, 6, 24), 6.]; z = np.r_[0, 3 - np.sqrt(np.maximum(9 - (np.linspace(3, 6, 24) - 3) ** 2, 0)), 14.]; N = len(y); fl = bpy.data.meshes.new('floor'); fl.from_pydata([(x, p, q + low) for x in (-16, 16) for p, q in zip(y, z)], [], [(i, i + N, i + N + 1, i + 1) for i in range(N - 1)]); fl.polygons.foreach_set('use_smooth', [True] * (N - 1)); g = bpy.data.objects.new('floor', fl); s.collection.objects.link(g); q = bpy.data.materials.new('floor'); q.use_nodes = True; q.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.050, .050, .054, 1); q.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .7; fl.materials.append(q)
    W = bpy.data.worlds.new('w'); s.world = W; W.use_nodes = True; W.node_tree.nodes['Background'].inputs[0].default_value = (.9, .95, 1, 1); W.node_tree.nodes['Background'].inputs[1].default_value = .10
    # light of coin photography: a low light from the side that rakes over the relief, a big soft light where the flat metal mirrors it to the camera, and dark surroundings
    lamp('key', (-3.6, -2.0, 3.0), (0, 0, 0), (1.2, 1.2), 330, (1, .95, .87)); lamp('mirror', (4.3, -3.0, 3.0), (0, 0, 0), (3.2, 3.2), 125, (1, .97, .93)); lamp('rim', (2.2, 2.6, 2.8), (0, 0, 0), (1.4, 2.4), 130, (.90, .95, 1))
    e = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(e); s.camera = e; e.location = (0, -7, .35); e.rotation_euler = (Vector((0, 0, 0)) - e.location).to_track_quat('-Z', 'Y').to_euler(); e.data.lens = 36 * 7 / 2.45
    s.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)


def flat(d):
    """Solid coin with the logo cut out. The round one has the line of its rim."""
    from PIL import Image, ImageDraw
    os.makedirs(d, exist_ok=True); N = 2048
    for kind in ('error', 'round', 'cut'):
        c = shape(kind); g = c.difference(mark(kind)); g = g.difference(field().difference(field().buffer(-.036, join_style='mitre'))) if kind == 'error' else g.difference(c.buffer(-.055, join_style='mitre').difference(c.buffer(-.088, join_style='mitre')) if kind == 'round' else Polygon()); g = g.buffer(-.006, join_style='mitre').buffer(.006, join_style='mitre'); K = N * .43; p = lambda q: (N / 2 + q[0] * K, N / 2 - q[1] * K); im = Image.new('L', (N * 3, N * 3)); w = ImageDraw.Draw(im); o = []
        for G in getattr(g, "geoms", [g]):
            for i, r in enumerate((G.exterior, *G.interiors)): L = [p(q) for q in r.coords]; w.polygon([(x * 3, y * 3) for x, y in L], fill=0 if i else 255); o.append('M' + 'L'.join('%.2f %.2f' % q for q in L[:-1]) + 'Z')
        im = im.resize((N, N), Image.LANCZOS)
        for name, back, ink in (('white_on_black', '#000', '#fff'), ('black_on_white', '#fff', '#000')): (im if ink == '#fff' else im.point(lambda v: 255 - v)).save(f'{d}/kalyeah_coin_{kind}_{name}.png'); open(f'{d}/kalyeah_coin_{kind}_{name}.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {N} {N}"><path fill="{back}" d="M0 0H{N}V{N}H0Z"/><path fill="{ink}" fill-rule="evenodd" d="{"".join(o)}"/></svg>')


if __name__ == '__main__': flat(sys.argv[2]) if sys.argv[1] == 'flat' else render(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
