# The K + Y struck on an old coin, with sharp corners. python coin.py error|round|cut OUT.png SIZE SAMPLES     or: python coin.py flat FOLDER   for pure black and white
# error: an even coin with fourteen corners. The rim has the same width all around and the stamp sits in the middle. The name is from an earlier version that had the mistakes of a mint machine.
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


CORNERS = 14
EVEN = np.array([(np.cos(a), np.sin(a)) for a in np.radians(-90 + (np.arange(CORNERS) + .5) * 360 / CORNERS)])      # equal sides. It stands flat on the lower one
OFF, SMALL, SKEW = (0., 0.), .87, 0.                                             # how far the stamp is off, the size of the field inside the rim, its turn in degrees
# The style is painted and graphic, not a photo of old metal: large planes, few clean cuts, three clear values, warm light and cool shade


def stamp(g): return affinity.translate(g, *OFF)


def field(): return stamp(affinity.rotate(affinity.scale(Polygon(EVEN), SMALL, SMALL, origin=(0, 0)), SKEW, origin=(0, 0)))


def order(m): return sorted(m.geoms, key=lambda G: (G.centroid.x, -G.centroid.y))                      # top of the K, the Y or half slingshot, leg of the K


def blades(size=.87, gap=.150):
    """The K + Y whose strokes run out to the coin. One side of the coin cuts every end, so that letters and coin belong together."""
    f = field(); f = f if f.exterior.is_ccw else Polygon(f.exterior.coords[::-1]); c = np.array(f.exterior.coords); far = f.buffer(-gap, join_style='mitre'); out = []; slant = np.array([np.cos(np.radians(68)), np.sin(np.radians(68))])
    for G, ends in zip(order(stamp(affinity.scale(logo(), size, size, origin=(0, 0)))), ([(1, (0, 1))], [(1, slant), (-1, (0, -1))], [(-1, slant * (1, -1))])):
        for up, way in ends:
            y = OFF[1] + up * .50; x0, _, x1, _ = G.intersection(LineString([(-2, y), (2, y)])).bounds if up > 0 or G.bounds[0] > -.3 else (G.bounds[0], 0, G.intersection(LineString([(-2, y), (2, y)])).bounds[2], 0); w = np.array(way); a, b = np.array((x0, y)), np.array((x1, y)); G = unary_union([G, Polygon([a, b, b + w * 1.2, a + w * 1.2])]); mid = a * .92 + b * .08 if abs(w[0]) < .01 else (a + b) / 2; near = gap + (.055 if abs(w[0]) < .01 else .012 if up < 0 else 0)
            k = min(range(len(c) - 1), key=lambda k: LineString([mid, mid + 3 * w]).intersection(LineString([c[k], c[k + 1]])).distance(Point(*mid)) if LineString([mid, mid + 3 * w]).intersects(LineString([c[k], c[k + 1]])) else 99)
            t = (c[k + 1] - c[k]) / np.linalg.norm(c[k + 1] - c[k]); o = np.array([t[1], -t[0]]); p = c[k] - o * near; G = G.difference(Polygon([p - 4 * t, p + 4 * t, p + 4 * t + 4 * o, p - 4 * t + 4 * o]))      # the side of the coin that the stroke runs into, moved in by the gap
        out.append(G.intersection(far))
    return unary_union(out)


def mark(kind): return blades() if kind == 'error' else logo()


def shape(kind):
    if kind == 'error': return Polygon(EVEN)
    return Point(0, 0).buffer(1, 256) if kind == 'round' else Polygon(CUT)


RIM, LOW, HIGH = .026, .020, .023                                              # low relief, as on a real coin: height of the rim, of the K parts and of the half slingshot. The rim stands above the letters and takes the wear


def relief(kind, n):
    """Height of the coin, and what the painter needs: metal color, and where the metal is raised. Clean planes and wide chamfers, no noise."""
    from scipy.ndimage import gaussian_filter as blur
    from scipy.interpolate import LinearNDInterpolator
    from scipy.spatial import cKDTree
    e = 1.12; g = (np.arange(n) + .5) / n * 2 * e - e; X, Y = np.meshgrid(g, g); px = 2 * e / n; xy = np.c_[X.ravel(), Y.ravel()]; soft = lambda q, k: blur(q, k / px)
    def walk(l): c = np.array(l.coords); a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; t = np.arange(0, a[-1], .0008); return np.c_[np.interp(t, a, c[:, 0]), np.interp(t, a, c[:, 1])]
    def dist(p):
        """Exact distance to the edge, more than 0 inside, so that every edge is clean."""
        q = [walk(l) for G in getattr(p, 'geoms', [p]) for l in (G.exterior, *G.interiors)]
        d = np.minimum(cKDTree(np.concatenate(q)).query(xy, distance_upper_bound=.3, workers=-1)[0], .3); return np.where(contains_xy(p, xy[:, 0], xy[:, 1]), d, -d).reshape(n, n)
    def planes(seed, count, tall):
        """A surface of large flat planes that meet in quiet edges, like metal that a hammer and a chisel have shaped."""
        r = np.random.default_rng(seed); p = [r.uniform(-1.2, 1.2, 2)]
        while len(p) < count: q = r.uniform(-1.3, 1.3, (30, 2)); p.append(q[np.argmax(np.min(np.linalg.norm(q[:, None] - np.array(p)[None], axis=2), axis=1))])      # evenly spread, never in rows
        p = np.r_[np.array(p), [(-3, -3), (3, -3), (3, 3), (-3, 3)]]; return LinearNDInterpolator(p, r.uniform(-tall, tall, len(p)))(X, Y)
    wide = 1.; dome = lambda q, w: np.sqrt(np.clip(1 - (1 - np.clip(q / w, 0, 1)) ** 2, 0, 1)) * .55 + .45 * np.clip(q / w, 0, 1)      # a shoulder that is round, not cut
    D = dist(shape(kind)); m = mark(kind); L = dist(m.buffer(-.022).buffer(.036).buffer(-.014))                                    # hands have made the corners of the letters round
    top = HIGH * dome(L, .034); rim = 0 * X
    if kind == 'error':
        F = -dist(field().buffer(-.20).buffer(.20)); t = np.clip((F + .050) / .115, 0, 1); rim = RIM * t * t * (3 - 2 * t)      # the inside of the rim is a wide soft slope with round corners, no line
    elif kind == 'round': rim = RIM * dome(.112 - D, .030)
    if kind == 'error': star = contains_xy(order(m)[1].buffer(.012), xy[:, 0], xy[:, 1]).reshape(n, n); top = top * np.where(star, 1., LOW / HIGH)      # the half slingshot is the hero: it stands a little higher than the two parts of the K, in the same color
    up = np.maximum(top, rim); high = np.maximum(np.clip(top / .012, 0, 1), rim / RIM); h = up + planes(4, 46, .0050) * (1 - high) + planes(9, 150, .0030) * high
    h = soft(h, .0040) - .024 * np.clip(1 - D / .045, 0, 1) ** 1.6
    edge = np.clip((h - soft(h, .012)) * 170, 0, 1); hollow = np.clip((soft(top, .030) - top) * 62, 0, 1) * (1 - high); hollow = soft(hollow, .004)      # painted light on the edges, painted shade in the hollows
    # three clear values: light gold field, deep gold letters and rim, bright edge. Every one goes from warm light at the upper left to cooler shade at the lower right
    f = lambda a, b, t: np.array(a) + (np.array(b) - np.array(a)) * np.clip(t, 0, 1)[..., None]; fall = .5 + .5 * np.clip((X * .55 - Y * .83) / .95, -1, 1); stroke = planes(21, 130, .5)
    dark = f((1., .680, .190), (.900, .490, .100), fall + .40 * stroke); warm = f((.640, .330, .038), (.380, .165, .018), fall + .46 * stroke)
    c = dark + (warm - dark) * high[..., None]; c = c + (np.array((.330, .140, .025)) - c) * (.80 * hollow)[..., None]; c = c + (np.array((1., .80, .36)) - c) * (.75 * edge * np.where(rim > .001, .25, 1) * high)[..., None]
    return X, Y, h, D, c, high


def render(kind, out, size, samples):
    n = 900 if size < 1200 else 1900; X, Y, h, D, c, high = relief(kind, n)
    import bpy; from mathutils import Vector, Matrix; from render import lamp
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; k = s.cycles; k.samples = samples; k.use_denoising = True; k.denoiser = 'OPENIMAGEDENOISE'; k.max_bounces = 5; s.view_settings.view_transform = 'Standard'; s.render.resolution_x = s.render.resolution_y = size
    keep = D > 2.4 * 2.24 / n; I = np.full((n, n), -1); I[keep] = np.arange(keep.sum()); Q = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4); Q = Q[(Q >= 0).all(1)]; V = np.c_[X[keep], Y[keep], h[keep]].astype(np.float32)
    # the side of the coin is a surface of its own, so that it is straight and clean
    from scipy.ndimage import map_coordinates, gaussian_filter1d
    l = shape(kind).exterior; W = np.array([l.interpolate(t).coords[0] for t in np.linspace(0, l.length, 2400, endpoint=False)]); take = lambda q, k: map_coordinates(q, [(W[:, 1] * k + 1.12) / 2.24 * n - .5, (W[:, 0] * k + 1.12) / 2.24 * n - .5], order=1, mode='nearest'); even = lambda q: gaussian_filter1d(q, 5, mode='wrap'); N = len(W); a = np.arange(N); b_ = (a + 1) % N; v0 = len(V)
    IN = 1 - 4.5 * 2.24 / n; zi = even(take(h, IN)); zt = zi + (zi - even(take(h, IN - .008))) * (1 - IN) / .008; V = np.r_[V, np.c_[W, zt], np.c_[W, 0 * zt - .125], np.c_[W * .985, 0 * zt - .145], np.c_[W * IN, zi + .0003], np.c_[W, zt]].astype(np.float32); Q = np.r_[Q, np.stack([a, a + N, b_ + N, b_], -1) + v0, np.stack([a + N, a + 2 * N, b_ + 2 * N, b_ + N], -1) + v0, np.stack([a + 3 * N, a + 4 * N, b_ + 4 * N, b_ + 3 * N], -1) + v0]
    side = np.clip(.5 + .5 * (W[:, 0] * .55 - W[:, 1] * .83), 0, 1)[:, None]; side = np.array((.50, .25, .035)) * (1 - side) + np.array((.22, .095, .020)) * side; lip = np.stack([take(c[..., i], IN) for i in range(3)], -1); side = np.r_[side, side * .8, side * .5, lip, lip]
    me = bpy.data.meshes.new('coin'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(Q.size); me.loops.foreach_set('vertex_index', Q.ravel().astype(np.int32)); me.polygons.add(len(Q)); me.polygons.foreach_set('loop_start', np.arange(0, Q.size, 4, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(Q), bool)); me.update(calc_edges=True)
    o = bpy.data.objects.new('coin', me); s.collection.objects.link(o); m = bpy.data.materials.new('metal'); m.use_nodes = True; T = m.node_tree; b = T.nodes['Principled BSDF']; link = T.links.new
    C = np.concatenate([c, np.ones((n, n, 1))], -1)
    q = me.attributes.new('Tone', 'FLOAT_COLOR', 'POINT'); q.data.foreach_set('color', np.r_[C[keep], np.c_[side, np.ones(5 * N)]].astype(np.float32).ravel())
    for name, v in (('Rough', .46 - .04 * high), ('Metal', .50 + .04 * high)): q = me.attributes.new(name, 'FLOAT', 'POINT'); q.data.foreach_set('value', np.r_[v[keep], np.full(5 * N, .5)].astype(np.float32))
    for name, to in (('Tone', 'Base Color'), ('Rough', 'Roughness'), ('Metal', 'Metallic')): t = T.nodes.new('ShaderNodeAttribute'); t.attribute_name = name; link(t.outputs['Color' if name == 'Tone' else 'Fac'], b.inputs[to])
    me.materials.append(m)
    o.matrix_world = Matrix.Rotation(np.radians(24), 4, 'Z') @ Matrix.Rotation(np.radians(78), 4, 'X'); bpy.context.view_layer.update(); R = np.array(o.matrix_world)[:3, :3]; low = (V @ R.T)[:, 2].min()      # it leans back a little and shows its edge
    y = np.r_[-8, np.linspace(3, 6, 24), 6.]; z = np.r_[0, 3 - np.sqrt(np.maximum(9 - (np.linspace(3, 6, 24) - 3) ** 2, 0)), 14.]; N = len(y); fl = bpy.data.meshes.new('floor'); fl.from_pydata([(x, p, q + low) for x in (-16, 16) for p, q in zip(y, z)], [], [(i, i + N, i + N + 1, i + 1) for i in range(N - 1)]); fl.polygons.foreach_set('use_smooth', [True] * (N - 1)); g = bpy.data.objects.new('floor', fl); s.collection.objects.link(g); q = bpy.data.materials.new('floor'); q.use_nodes = True; q.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.020, .044, .058, 1); q.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .7; fl.materials.append(q)
    W = bpy.data.worlds.new('w'); s.world = W; W.use_nodes = True; W.node_tree.nodes['Background'].inputs[0].default_value = (1, .82, .62, 1); W.node_tree.nodes['Background'].inputs[1].default_value = .30
    # one warm light from the upper left, a wide soft one in front, and a cool light on the edge from behind
    lamp('key', (-3.4, -3.2, 4.0), (0, 0, 0), (1.4, 1.4), 300, (1, .90, .76)); lamp('front', (3.8, -4.6, 2.2), (0, 0, 0), (3.2, 3.2), 105, (1, .95, .86)); lamp('rim', (3.0, 2.4, 2.4), (0, 0, 0), (2.6, 3.0), 60, (.45, .80, 1)); lamp('side', (-3.2, 1.6, .8), (0, 0, 0), (1.0, 2.4), 22, (.45, .80, 1))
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
