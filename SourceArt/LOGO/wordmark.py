# KALYEAH in the manner of a hand painted jeepney route board. python wordmark.py board OUT.png WIDTH SAMPLES     or: python wordmark.py flat FOLDER
# The letters are drawn here, not taken from a font. Two habits of the sign painters shape them: strokes of a flat brush that are slimmer in the middle and flare at the ends,
# and letters that fill the board, so that only thin even gaps of dark paint part them.
import sys, os, numpy as np
from shapely import Polygon, LineString, affinity, unary_union, box
S, GAP = .222, .036                                                              # width of a stroke, width of every gap. The letters are 1 high
LETTERS = 'KALYEAH'


def brush(p, q, w0, w1=None, slim=.075, flare=(.016, .016)):
    """One pull of a flat brush from p up to q. The sides bend inward a little and kick out at the ends, which are level."""
    w1 = w1 or w0; p, q = np.array(p, float), np.array(q, float); t = np.linspace(0, 1, 80); c = p + (q - p) * t[:, None]; w = (w0 + (w1 - w0) * t) * (1 - slim * np.sin(np.pi * t)) + 2 * flare[0] * np.exp(-t / .07) + 2 * flare[1] * np.exp(-(1 - t) / .07); o = np.array((1, 0))
    return Polygon(np.r_[c - o * w[:, None] / 2, (c + o * w[:, None] / 2)[::-1]]).buffer(0)


def stem(x, w=S): return brush((x + w / 2, 0), (x + w / 2, 1), w)
def bar(x0, x1, y0, y1, low=True, up=True, slant=.012):
    """A level stroke. The free end is a little taller and not quite upright. low and up: that side bends, else it is straight."""
    t = np.linspace(0, 1, 60); x = x0 + (x1 - x0) * t; k = .012 * np.sin(np.pi * np.minimum(t * 1.0, 1)) - .016 * np.exp(-(1 - t) / .10)
    return Polygon(np.r_[np.c_[x, y0 + k * low], np.c_[x + slant * t, y1 - k * up][::-1]]).buffer(0)
def join(g, r=.018): return g.buffer(r).buffer(-r)                              # paint fills the inner corners where two strokes meet
def biggest(g, key=lambda G: G.area): return max(getattr(g, 'geoms', [g]), key=key)


def K():
    """The K of the coin: stem, half slingshot and leg, parted by two gaps."""
    t = np.linspace(0, 1, 60)[:, None]; a, b, c, d = (np.array(v) for v in ((0., .37), (.24, .45), (.335, .60), (.475, 1.0))); m = (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t ** 2 * (1 - t) * c + t ** 3 * d
    w = S * 1.04 * (1 - .05 * np.sin(np.pi * t[:, 0])); g = np.gradient(m, axis=0); g /= np.linalg.norm(g, axis=1)[:, None]; n = np.c_[-g[:, 1], g[:, 0]]; up, low = m + n * w[:, None] / 2, m - n * w[:, None] / 2; back, on = g[0] * .4, g[-1] * .4
    s = stem(0); l = np.array([q for q in s.exterior.coords]); right = unary_union([s, box(.1, 0, 2, 1)]); arm = Polygon(np.r_[[up[0] - back], up, [up[-1] + on, low[-1] + on], low[::-1], [low[0] - back]]).buffer(0).intersection(right)
    y = join(unary_union([arm, s.intersection(box(-1, 0, 1, .36))]), .03).intersection(right); top = biggest(s.difference(y.buffer(GAP, join_style='mitre')), lambda G: G.centroid.y)
    leg = biggest(brush((.490, 0), (.255, .66), S * 1.08, S * 1.02, flare=(.016, 0)).difference(y.buffer(GAP, join_style='mitre'))); return unary_union([top, y, leg])
def A(w=.62, y=.215):
    legs = unary_union([brush((S * .56, 0), (w / 2 - .030, 1), S, S * .92, flare=(.016, .008)), brush((w - S * .56, 0), (w / 2 + .030, 1), S, S * .92, flare=(.016, .008))]); return join(unary_union([legs, Polygon([(w * .28, y - .060), (w * .72, y - .052), (w * .68, y + .088), (w * .32, y + .080)])]), .008)
def L(): return join(unary_union([stem(0), bar(.08, .425, 0, .175, low=False)]))
def Y():
    c = .325; return join(unary_union([brush((c, 0), (c, .42), S * 1.02, flare=(.016, 0), slim=.03), brush((c, .33), (.106, 1), S * 1.02, S * .98, flare=(0, .014), slim=.05), brush((c, .33), (2 * c - .106, 1), S * 1.02, S * .98, flare=(0, .014), slim=.05)]), .016)
def E(): return join(unary_union([stem(0), bar(.08, .425, .830, 1, up=False), bar(.08, .385, .430, .580), bar(.08, .435, 0, .175, low=False)]))
def H(): return join(unary_union([stem(0), stem(S + .135), box(.1, .425, .45, .580)]))


def letters(gap=GAP * 1.0):
    """Set the letters so that the nearest edges of two neighbors are always one gap apart, as a painter spaces them by eye."""
    out = []; x = 0
    for G in (K(), A(), L(), Y(), E(), A(.60, .205), H()):
        G = affinity.translate(G, -G.bounds[0])
        if out:
            a, b = out[-1].bounds[0], out[-1].bounds[2] + gap
            for _ in range(40): m = (a + b) / 2; a, b = (a, m) if affinity.translate(G, m).distance(out[-1]) >= gap else (m, b)
            G = affinity.translate(G, b)
        out.append(G)
    x1 = out[-1].bounds[2]; return [affinity.translate(G, -x1 / 2, -.5) for G in out]


def flat(d):
    from PIL import Image, ImageDraw
    os.makedirs(d, exist_ok=True); G = unary_union(letters()); x = G.bounds[2]; W, Hh = 3000, int(3000 * (1.0 + .30) / (2 * x + .30)); k = W / (2 * x + .30); p = lambda q: (W / 2 + q[0] * k, Hh / 2 - q[1] * k); im = Image.new('L', (W * 2, Hh * 2)); w = ImageDraw.Draw(im); o = []
    for g in getattr(G, 'geoms', [G]):
        for i, r in enumerate((g.exterior, *g.interiors)): c = [p(q) for q in r.coords]; w.polygon([(a * 2, b * 2) for a, b in c], fill=0 if i else 255); o.append('M' + 'L'.join('%.2f %.2f' % q for q in c[:-1]) + 'Z')
    im = im.resize((W, Hh), Image.LANCZOS)
    for name, back, ink in (('white_on_black', '#000', '#fff'), ('black_on_white', '#fff', '#000')): (im if ink == '#fff' else im.point(lambda v: 255 - v)).save(f'{d}/kalyeah_wordmark_{name}.png'); open(f'{d}/kalyeah_wordmark_{name}.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {Hh}"><path fill="{back}" d="M0 0H{W}V{Hh}H0Z"/><path fill="{ink}" fill-rule="evenodd" d="{"".join(o)}"/></svg>')


def paint(n):
    """Height and color of the painted letters. Painted and graphic: a neon fade in large clean strokes, light on the upper edges, warm shade on the lower ones, no noise."""
    from scipy.ndimage import gaussian_filter as blur
    from scipy.spatial import cKDTree
    G = letters(); x = max(g.bounds[2] for g in G); X, Y = np.meshgrid(np.arange(-x - .03, x + .03, 1 / n), np.arange(-.53, .53, 1 / n)); xy = np.c_[X.ravel(), Y.ravel()]; L = np.full(X.shape, -.1); C = np.zeros(X.shape + (3,)); r = np.random.default_rng(5)
    from shapely import contains_xy
    st = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1)); soft = lambda q, k: blur(q, k * n)
    for g in G:
        for p in getattr(g, 'geoms', [g]):
            p = p.buffer(-.006).buffer(.006); q = [np.array([l.interpolate(v).coords[0] for v in np.arange(0, l.length, .0009)]) for l in (p.exterior, *p.interiors)]; a, b, c, d = p.bounds; m = (X > a - .05) & (X < c + .05); w = xy[m.ravel()]
            v = np.minimum(cKDTree(np.concatenate(q)).query(w, distance_upper_bound=.1, workers=-1)[0], .1); L[m] = np.maximum(L[m], np.where(contains_xy(p, w[:, 0], w[:, 1]), v, -v))
    # the fade of a neon base coat, laid down in level passes of a wide brush whose edges stay visible
    edge = np.cumsum(r.uniform(.055, .12, 16)) - .60; tone = np.zeros(X.shape); side = .030 * np.sin(X * 1.7 + .6) + .018 * np.sin(X * 4.1)
    for i, e in enumerate(edge): tone += (1 / len(edge)) * st(e - .010, e + .010, Y + side + .020 * np.sin(X * 2.3 + i * 2.1))
    fade = np.clip(.62 * (Y + .5) + .38 * tone, 0, 1); keys = np.array([(.800, .020, .085), (1., .120, .030), (1., .400, .020), (1., .700, .050)]); C = np.stack([np.interp(fade, (0, .30, .64, 1), keys[:, k]) for k in range(3)], -1)
    t = np.clip(L / .024, 0, 1); h = np.where(L > -.004, .024 * np.sqrt(1 - (1 - t) ** 2) * .7 + .024 * t * .3, -.02); lean = (soft(L, .004) - np.roll(soft(L, .004), (-int(.012 * n), int(.012 * n)), (0, 1))) / .017      # more than 0 on edges that look to the upper left
    band = st(.004, .010, L) * st(.030, .022, L); C = C + (np.array((1., .93, .62)) - C) * (.60 * band * np.clip(lean, 0, 1))[..., None]; C = C * (1 - (np.array((.25, .55, .45))) * (st(.034, .004, L) * np.clip(-lean, 0, 1))[..., None])
    return X, Y, h, L, C


def board(out, width, samples):
    import bpy; from mathutils import Vector, Matrix; from render import lamp
    n = int(width / 3.4); X, Y, h, L, C = paint(n); x = X.max() - .03; bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; k = s.cycles; k.samples = samples; k.use_denoising = True; k.denoiser = 'OPENIMAGEDENOISE'; k.max_bounces = 4; s.view_settings.view_transform = 'Standard'; s.render.resolution_x = width; s.render.resolution_y = int(width * .46)
    def mat(name, rough): m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; return m, b, m.node_tree
    keep = L > -.012; I = np.full(X.shape, -1); I[keep] = np.arange(keep.sum()); Q = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4); Q = Q[(Q >= 0).all(1)]; V = np.c_[X[keep], Y[keep], h[keep]].astype(np.float32)
    me = bpy.data.meshes.new('letters'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(Q.size); me.loops.foreach_set('vertex_index', Q.ravel().astype(np.int32)); me.polygons.add(len(Q)); me.polygons.foreach_set('loop_start', np.arange(0, Q.size, 4, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(Q), bool)); me.update(calc_edges=True)
    q = me.attributes.new('Tone', 'FLOAT_COLOR', 'POINT'); q.data.foreach_set('color', np.c_[C[keep], np.ones(keep.sum())].astype(np.float32).ravel()); o = bpy.data.objects.new('letters', me); s.collection.objects.link(o); m, b, T = mat('paint', .50); a = T.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'Tone'; T.links.new(a.outputs['Color'], b.inputs['Base Color']); me.materials.append(m)
    # the board: one flat slab with cut corners, dark cut-in paint in large quiet strokes
    P = [(-x - .10, -.60), (x + .10, -.60), (x + .10, .60), (-x - .10, .60)]; bm = bpy.data.meshes.new('board'); bm.from_pydata([(p, r, z) for z in (-.085, 0) for p, r in P], [], [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]); w = bpy.data.objects.new('board', bm); s.collection.objects.link(w); e = w.modifiers.new('b', 'BEVEL'); e.width = .022; e.segments = 3; m, b, T = mat('ink', .55); bm.materials.append(m)
    v = T.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 1.; g = T.nodes.new('ShaderNodeMapping'); g.inputs['Scale'].default_value = (.9, 5., 1.); g.inputs['Rotation'].default_value = (0, 0, .12); c = T.nodes.new('ShaderNodeTexCoord'); T.links.new(c.outputs['Object'], g.inputs[0]); T.links.new(g.outputs[0], v.inputs['Vector']); z = T.nodes.new('ShaderNodeValToRGB'); z.color_ramp.elements[0].color = (.012, .014, .030, 1); z.color_ramp.elements[1].color = (.030, .026, .052, 1); T.links.new(v.outputs['Color'], z.inputs[0]); T.links.new(z.outputs[0], b.inputs['Base Color'])
    M = Matrix.Rotation(np.radians(9), 4, 'Z') @ Matrix.Rotation(np.radians(82), 4, 'X'); o.matrix_world = M; w.matrix_world = M; low = min((M @ Vector((0, -.60, z_)))[2] for z_ in (0, -.085))
    y = np.r_[-8, np.linspace(3, 6, 24), 6.]; z = np.r_[0, 3 - np.sqrt(np.maximum(9 - (np.linspace(3, 6, 24) - 3) ** 2, 0)), 14.]; N = len(y); f = bpy.data.meshes.new('floor'); f.from_pydata([(p, u, v_ + low) for p in (-16, 16) for u, v_ in zip(y, z)], [], [(i, i + N, i + N + 1, i + 1) for i in range(N - 1)]); f.polygons.foreach_set('use_smooth', [True] * (N - 1)); g = bpy.data.objects.new('floor', f); s.collection.objects.link(g); m, b, T = mat('floor', .7); b.inputs['Base Color'].default_value = (.045, .115, .135, 1); f.materials.append(m)
    W = bpy.data.worlds.new('w'); s.world = W; W.use_nodes = True; W.node_tree.nodes['Background'].inputs[0].default_value = (.75, .90, 1, 1); W.node_tree.nodes['Background'].inputs[1].default_value = .45
    lamp('key', (-4.2, -4.4, 5.0), (0, 0, 0), (2.2, 2.2), 760, (1, .94, .84)); lamp('front', (3.0, -6.5, 2.0), (0, 0, 0), (4, 4), 260, (1, .97, .93)); lamp('rim', (4.6, 2.4, 2.6), (0, 0, 0), (2, 3), 220, (.45, .80, 1))
    e = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(e); s.camera = e; e.location = (0, -12, .5); e.rotation_euler = (Vector((0, 0, -.02)) - e.location).to_track_quat('-Z', 'Y').to_euler(); e.data.lens = 36 * 12 / (2 * x + 1.0)
    s.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)


if __name__ == '__main__': flat(sys.argv[2]) if sys.argv[1] == 'flat' else board(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
