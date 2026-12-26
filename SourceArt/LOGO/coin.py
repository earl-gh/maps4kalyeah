# The K + Y struck on an old coin, with sharp corners. python coin.py error|round|cut OUT.png SIZE SAMPLES     or: python coin.py flat FOLDER   for pure black and white
# error: a coin with six corners and the mistakes of a mint machine. It is struck off center, a bite is missing from its edge, and the logo is struck twice.
# round: an old round medallion. cut: an uneven coin that is cut by hand with straight edges.
import sys, os, tempfile, numpy as np
import outline
from shapely import Polygon, Point, contains_xy, affinity, unary_union
SHARP = {**outline.EXACT, 'round': .03, 'inner': .03, 'top': 25, 'foot': 25}
CUT = np.array([(-.66, .88), (.46, 1.02), (1.0, .34), (.74, -.84), (-.24, -1.03), (-1.0, -.46)])      # corners of the cut coin. Six uneven sides, so that it is no road sign
TALL = 1.36                                                                      # height of the logo on a coin of radius 1


def logo():
    P = outline.pieces(**SHARP); u = unary_union(list(P.values())); c = u.centroid; x0, y0, x1, y1 = u.bounds; s = TALL / (y1 - y0); mx, my = ((x0 + x1) / 2 + c.x) / 2, ((y0 + y1) / 2 + c.y) / 2      # the middle between box and weight
    return affinity.scale(affinity.translate(u, -mx, -my), s, s, origin=(0, 0))


SIX = np.array([(np.cos(np.radians(a)) * q, np.sin(np.radians(a)) * q) for a, q in ((-4, 1.03), (57, 1.0), (118, 1.02), (177, 1.0), (236, 1.03), (299, 1.0))])      # six corners, not quite even
OFF, TURN, TWICE, BITE = (-.070, .055), -3.5, (.030, -.024), ((.97, -.57), .33)                      # how far the stamp is off, the turn of the blank coin under it in degrees, so that the logo stays upright, the shift of the second strike, middle and radius of the bite


def stamp(g): return affinity.translate(g, *OFF)


def mark(kind): return stamp(affinity.scale(logo(), .90, .90, origin=(0, 0))) if kind == 'error' else logo()


def shape(kind):
    if kind == 'error': return affinity.rotate(Polygon(SIX), TURN, origin=(0, 0)).difference(Point(*BITE[0]).buffer(BITE[1], 128))
    return Point(0, 0).buffer(1, 256) if kind == 'round' else Polygon(CUT)


def relief(kind, n):
    from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as blur, zoom
    e = 1.12; g = (np.arange(n) + .5) / n * 2 * e - e; X, Y = np.meshgrid(g, g); px = 2 * e / n; r = np.random.default_rng(8)
    def cloud(k, seed): q = np.random.default_rng(seed).normal(size=(k, k)); z = zoom(q, n / k, order=3)[:n, :n]; return z / z.std()
    def dist(p): m = contains_xy(p, X.ravel(), Y.ravel()).reshape(n, n); return (edt(m) - edt(~m)) * px
    st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    big, mid, fine = cloud(7, 1), cloud(28, 2), cloud(110, 3); D = dist(shape(kind)) + (.008 * big + .0015 * mid) * (1 if kind == 'round' else .8); L = dist(mark(kind)); die = dist(stamp(Polygon(SIX))) + .002 * big if kind == 'error' else D
    top = .046 * st(-.007, .010, L + .0012 * mid) * (1 + .05 * big)                                    # the logo stands up with a steep, crisp edge
    if kind == 'error': second = .030 * st(-.007, .010, dist(affinity.translate(mark(kind), *TWICE)) + .0012 * mid); top = np.maximum(top, second)
    rim = .040 * st(.105, .090, D) * st(.0, .022, D) if kind == 'round' else .042 * st(.120, .104, die) * st(-.004, .016, die) if kind == 'error' else 0                          # the cut coin has no rim, because it is cut off by hand
    h = np.maximum(top, rim) + .0055 * big + .0010 * mid + .00025 * fine
    if kind == 'error': h -= .020 * st(.004, -.016, die)                                                # the stamp did not reach here, so the metal is plain and lower
    for _ in range(70):                                                                                   # small knocks and short scratches of long use
        x, y, a, l, w = r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(0, np.pi), r.uniform(.004, .06), r.uniform(.003, .008); u, v = (X - x) * np.cos(a) + (Y - y) * np.sin(a), -(X - x) * np.sin(a) + (Y - y) * np.cos(a); h -= r.uniform(.002, .007) * np.exp(-(u / l) ** 2 - (v / w) ** 2)
    low = blur(h, .022 / px) ; worn = h - low; h = np.where(D > 0, h, 0) - .15 * st(.012, -.004, D)
    return X, Y, h, D, worn, L, mid, fine, big


def render(kind, out, size, samples):
    n = 700 if size < 1200 else 1700; X, Y, h, D, worn, L, mid, fine, big = relief(kind, n)
    import bpy; from mathutils import Vector, Matrix; from render import lamp
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; k = s.cycles; k.samples = samples; k.use_denoising = True; k.denoiser = 'OPENIMAGEDENOISE'; k.max_bounces = 5; s.view_settings.view_transform = 'Standard'; s.render.resolution_x = s.render.resolution_y = size
    keep = D > -.012; I = np.full((n, n), -1); I[keep] = np.arange(keep.sum()); Q = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4); Q = Q[(Q >= 0).all(1)]; V = np.c_[X[keep], Y[keep], h[keep]].astype(np.float32)
    me = bpy.data.meshes.new('coin'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(Q.size); me.loops.foreach_set('vertex_index', Q.ravel().astype(np.int32)); me.polygons.add(len(Q)); me.polygons.foreach_set('loop_start', np.arange(0, Q.size, 4, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(Q), bool)); me.update(calc_edges=True)
    w = np.clip(.40 + worn * 24 + .022 * mid + .010 * fine + .06 * big, 0, 1); w = np.where(L > .004, np.maximum(w, .70 + .02 * mid + .03 * big), w); w = np.where(D < .0, .35, w)             # 0 in the hollows with old dirt, 1 on the edges that hands have polished
    a = me.attributes.new('Worn', 'FLOAT', 'POINT'); a.data.foreach_set('value', w[keep].astype(np.float32)); o = bpy.data.objects.new('coin', me); s.collection.objects.link(o)
    m = bpy.data.materials.new('metal'); m.use_nodes = True; T = m.node_tree; b = T.nodes['Principled BSDF']; t = T.nodes.new('ShaderNodeAttribute'); t.attribute_name = 'Worn'; c = T.nodes.new('ShaderNodeValToRGB'); c.color_ramp.elements[0].position, c.color_ramp.elements[0].color = .10, (.030, .018, .010, 1); c.color_ramp.elements[1].position, c.color_ramp.elements[1].color = .95, (.95, .66, .30, 1)
    for p, q in ((.38, (.20, .105, .042, 1)), (.64, (.66, .40, .15, 1))): c.color_ramp.elements.new(p).color = q
    f = T.nodes.new('ShaderNodeMapRange'); f.inputs['To Min'].default_value, f.inputs['To Max'].default_value = .72, .30; T.links.new(t.outputs['Fac'], c.inputs[0]); T.links.new(c.outputs[0], b.inputs['Base Color']); T.links.new(t.outputs['Fac'], f.inputs[0]); T.links.new(f.outputs[0], b.inputs['Roughness']); b.inputs['Metallic'].default_value = .92; me.materials.append(m)
    o.matrix_world = Matrix.Rotation(np.radians(24), 4, 'Z') @ Matrix.Rotation(np.radians(76), 4, 'X') @ Matrix.Rotation(np.radians(-4), 4, 'Z'); bpy.context.view_layer.update(); R = np.array(o.matrix_world)[:3, :3]; low = (V @ R.T)[:, 2].min()      # it leans back a little and shows its edge
    y = np.r_[-8, np.linspace(3, 6, 24), 6.]; z = np.r_[0, 3 - np.sqrt(np.maximum(9 - (np.linspace(3, 6, 24) - 3) ** 2, 0)), 14.]; N = len(y); fl = bpy.data.meshes.new('floor'); fl.from_pydata([(x, p, q + low) for x in (-16, 16) for p, q in zip(y, z)], [], [(i, i + N, i + N + 1, i + 1) for i in range(N - 1)]); fl.polygons.foreach_set('use_smooth', [True] * (N - 1)); g = bpy.data.objects.new('floor', fl); s.collection.objects.link(g); q = bpy.data.materials.new('floor'); q.use_nodes = True; q.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.075, .075, .08, 1); q.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .75; fl.materials.append(q)
    W = bpy.data.worlds.new('w'); s.world = W; W.use_nodes = True; W.node_tree.nodes['Background'].inputs[0].default_value = (.9, .95, 1, 1); W.node_tree.nodes['Background'].inputs[1].default_value = .28
    lamp('key', (-3.6, -2.2, 3.6), (0, 0, 0), (1.4, 1.4), 330, (1, .95, .87)); lamp('fill', (3.4, -4.6, 1.0), (0, 0, 0), (3, 4), 95, (.88, .94, 1)); lamp('rim', (2.6, 2.4, 3.0), (0, 0, 0), (1.4, 2.4), 170, (1, .96, .9))
    e = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(e); s.camera = e; e.location = (0, -7, .35); e.rotation_euler = (Vector((0, 0, 0)) - e.location).to_track_quat('-Z', 'Y').to_euler(); e.data.lens = 36 * 7 / 2.55
    s.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)


def flat(d):
    """Solid coin with the logo cut out. The round one has the line of its rim."""
    from PIL import Image, ImageDraw
    os.makedirs(d, exist_ok=True); N = 2048
    for kind in ('error', 'round', 'cut'):
        c = shape(kind); g = c.difference(mark(kind)); g = g.difference(stamp(Polygon(SIX).buffer(-.085, join_style='mitre').difference(Polygon(SIX).buffer(-.125, join_style='mitre')))) if kind == 'error' else g.difference(c.buffer(-.055, join_style='mitre').difference(c.buffer(-.088, join_style='mitre')) if kind == 'round' else Polygon()); g = g.buffer(-.006, join_style='mitre').buffer(.006, join_style='mitre'); K = N * .43; p = lambda q: (N / 2 + q[0] * K, N / 2 - q[1] * K); im = Image.new('L', (N * 3, N * 3)); w = ImageDraw.Draw(im); o = []
        for G in getattr(g, "geoms", [g]):
            for i, r in enumerate((G.exterior, *G.interiors)): L = [p(q) for q in r.coords]; w.polygon([(x * 3, y * 3) for x, y in L], fill=0 if i else 255); o.append('M' + 'L'.join('%.2f %.2f' % q for q in L[:-1]) + 'Z')
        im = im.resize((N, N), Image.LANCZOS)
        for name, back, ink in (('white_on_black', '#000', '#fff'), ('black_on_white', '#fff', '#000')): (im if ink == '#fff' else im.point(lambda v: 255 - v)).save(f'{d}/kalyeah_coin_{kind}_{name}.png'); open(f'{d}/kalyeah_coin_{kind}_{name}.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {N} {N}"><path fill="{back}" d="M0 0H{N}V{N}H0Z"/><path fill="{ink}" fill-rule="evenodd" d="{"".join(o)}"/></svg>')


if __name__ == '__main__': flat(sys.argv[2]) if sys.argv[1] == 'flat' else render(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
