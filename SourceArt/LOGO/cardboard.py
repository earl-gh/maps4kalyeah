# The exact K + Y as thick painted blocks on a torn piece of cardboard. python cardboard.py FOLDER OUT.png SIZE SAMPLES     DRAFT=1 paints at a third of the size
# Seen from the lower right, turned as the K of the reference picture: the level lines climb to the right, the right sides and the undersides show.
import sys, os, math, bpy, numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon
from scipy.spatial import cKDTree
from shapely import contains_xy
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Polygon, box
from outline import pieces, even, EXACT
from wood import noise, st
from render import picture, lamp
U, FINE = 100., 1.2 if os.environ.get('DRAFT') else 3.6
DEEP = 215.                                                                    # depth of the blocks
# where one step along x, y and forward goes in the picture: x climbs, y leans right, forward goes up and left. Together they are one true turn in space.
# With the logo glued on at a slant, its strokes run as the K of the reference does
def turn(ax=math.radians(8), ay=math.radians(11)):
    from scipy.optimize import fsolve
    f = lambda v: ((v[0] * math.cos(ax)) ** 2 + (v[1] * math.sin(ay)) ** 2 + v[2] ** 2 - 1, (v[0] * math.sin(ax)) ** 2 + (v[1] * math.cos(ay)) ** 2 + v[2] ** 2 - 1, v[0] ** 2 * math.cos(ax) * math.sin(ax) + v[1] ** 2 * math.sin(ay) * math.cos(ay) - v[2] ** 2)
    a, b, c = fsolve(f, (.89, .81, .53)); r1, r2 = np.array([a * math.cos(ax), b * math.sin(ay), -c]), np.array([a * math.sin(ax), b * math.cos(ay), c]); return r1, r2, np.cross(r1, r2)
SIDE, UP, BACK = turn(); AIM, DIST, WIDE = np.array([212., 385., 40.]), 2900., 1340.; EYE = AIM + BACK * DIST; FOOT = EYE[:2]
BEVEL, T, OUT = 13., 105., 50.                                       # round edge of the blocks, thickness of the board, how far its lower paper sticks out at the open ends
C = lambda *v: np.array(v, float) / 255
WHITE, YELLOW, CARD = C(232, 225, 214), C(250, 188, 42), C(178, 117, 66)
REF_TOP = [(5, 98), (50, 88), (51, 56), (160, 16), (325, 0), (336, 12), (515, 36), (530, 30), (608, 36), (614, 20), (700, 17), (765, 25), (866, 58), (872, 76), (965, 106), (992, 130)]      # the outline of the board in the reference, in its pixels
REF_LOW = [(996, 300), (925, 342), (850, 351), (735, 344), (560, 332), (440, 334), (336, 345), (330, 296), (230, 308), (105, 352), (62, 350), (36, 326)]
at = lambda x, y: (-345 + x * 1.13, 868 - y * 1.55) if y < 180 else (-345 + x * 1.13, -92 + (357 - y) * 1.55)
BOARD = [at(*p) for p in REF_TOP] + [(772, 520), (756, 500), (760, 330), (782, 306), (778, 150)] + [at(*p) for p in REF_LOW] + [(-314, 130), (-336, 152), (-332, 300), (-312, 322), (-316, 470), (-340, 492)]
CREASES = [[at(*p) for p in c] for c in (((160, 16), (166, 60), (158, 120)), ((325, 0), (318, 60), (326, 130)), ((640, 30), (650, 90), (640, 150)), ((866, 58), (858, 110), (868, 170)), ((336, 298), (450, 291), (600, 288), (735, 298), (900, 306)), ((51, 88), (110, 70), (190, 66)), ((560, 332), (556, 290), (564, 262)), ((890, 340), (884, 280), (892, 230)), ((105, 312), (200, 282), (330, 274)))]
mix = lambda a, b, t: a + (np.asarray(b) - a) * t[:, None]


def grid(x0, y0, w, h, k):
    x, y = np.meshgrid(x0 + (np.arange(int(w * k)) + .5) / k, y0 + (np.arange(int(h * k)) + .5) / k); return x, y
def fractal(P, s, seed, n=3): return sum(noise(np.c_[P * s * 2 ** i, np.full(len(P), seed * 3.7)], seed + i) / 2 ** i for i in range(n)) / 1.6
def near(P, lines): return cKDTree(np.concatenate([even_line(l) for l in lines])).query(P, workers=-1)
def even_line(l): l = LineString(l); return np.array([l.interpolate(t).coords[0] for t in np.arange(0, l.length, 1.)])


def paint_block(p, base, chip, f, seed):
    """Old matte paint: smudges, and chips that start at the edges."""
    a, b, c, d = p.bounds; w, h = c - a + 20, d - b + 20
    if os.path.exists(f): return a - 10, b - 10, w, h
    x, y = grid(a - 10, b - 10, w, h, FINE); P = np.c_[x.ravel(), y.ravel()]; e = cKDTree(even(p, 1.)).query(P, workers=-1)[0]
    big, mid, fine = fractal(P, .009, seed), fractal(P, .045, seed + 5), fractal(P, .16, seed + 9); q = base * (1 + .035 * big + .02 * mid)[:, None]
    smudge = st(.34, .60, mid + .35 * big) * (.6 + .5 * fine); q = mix(q, base * .72 + chip * .26, np.clip(smudge, 0, 1) * .55)
    k = st(.54, .72, mid * .75 + fine * .30 + .45 * big + .30 * np.exp(-e / 22)); q = mix(q, chip, k * np.clip(.55 + .5 * fine, 0, 1))
    rub = np.exp(-(e / 9.) ** 2) * st(-.35, .45, fine + .5 * mid); q = mix(q, np.minimum(base * 1.05 + .07, 1), rub * .5)
    picture(np.c_[q, .5 - .35 * k + .05 * mid].reshape(*x.shape, 4), f); return a - 10, b - 10, w, h


def paint_board(f, line):
    x0, y0, w, h = -420., -140., 1280., 1070.
    if os.path.exists(f): return x0, y0, w, h
    x, y = grid(x0, y0, w, h, FINE * .8); P = np.c_[x.ravel(), y.ravel()]
    e = near(P, [line])[0]; big, mid, fine, rib = fractal(P, .006, 31), fractal(P, .03, 35), fractal(P, .15, 39), noise(np.c_[P[:, 0] * .004, P[:, 1] * .055, 0 * e + 5], 44)
    grain = noise(np.c_[P[:, 0] * .30, P[:, 1] * .05, 0 * e], 47); q = CARD * (1 + .10 * big + .06 * mid + .035 * fine + .03 * rib + .014 * grain)[:, None]; z = .5 + .03 * rib + .05 * mid + .02 * fine
    q = mix(q, CARD * .74, st(.34, .62, mid * .7 + .5 * big) * .35)                                    # old stains
    for i, c in enumerate(CREASES):                                                      # a fold: a dark line, a rubbed bright side, and the paper dips
        L = even_line(c); d, j = cKDTree(L).query(P + 2.6 * np.c_[mid, fine], workers=-1); t = np.gradient(L, axis=0)[j]; v = P - L[j]; s = np.sign(t[:, 0] * v[:, 1] - t[:, 1] * v[:, 0]) * d; fade = st(0, .16, j / len(L)) * st(0, .22, 1 - j / len(L)) if i > 3 else st(0, .3, 1 - j / len(L))
        q = mix(q, CARD * .48, np.exp(-(d / 1.9) ** 2) * fade * (.55 + .35 * fine)); q = mix(q, C(226, 163, 100), np.exp(-((s - 5) / 3.6) ** 2) * fade * np.clip(.55 + .8 * fine, 0, 1)); q = mix(q, CARD * .84, np.exp(-np.maximum(-s, 0) / 26) * (s < 0) * fade * .45); z -= .30 * np.exp(-(d / 5) ** 2) * fade
    worn = np.exp(-(e / (6 + 3 * mid)) ** 2); q = mix(q, C(224, 160, 98), worn * np.clip(.65 + .7 * fine, 0, 1)); q = mix(q, CARD * .72, np.exp(-((e - 15) / 6) ** 2) * .28); z -= .12 * worn
    picture(np.c_[np.clip(q, 0, 1), z].reshape(*x.shape, 4), f); return x0, y0, w, h


def object_(name, V, F, mats, which=None, smooth=False, uv=None, normals=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in np.asarray(V) / U], [], F); [me.materials.append(m) for m in (mats if isinstance(mats, (list, tuple)) else [mats])]
    if which is not None: me.polygons.foreach_set('material_index', which)
    if uv: x, y, w, h = uv; L = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', L); me.uv_layers.new(name='UVMap').data.foreach_set('uv', (((np.asarray(V)[L, :2] - [x, y]) / [w, h]).astype(np.float32)).ravel())
    me.polygons.foreach_set('use_smooth', [smooth] * len(F))
    if normals is not None: me.normals_split_custom_set_from_vertices(np.asarray(normals).tolist())
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o


def slab(name, p, top, bottom, r, face, side, uv, wave=0., seed=1):
    """A polygon pushed back from top to bottom, with a round front edge of radius r."""
    E = even(p, 1.5); n = len(E); t = np.roll(E, -1, 0) - np.roll(E, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; N = np.c_[t[:, 1], -t[:, 0]]; rings, nor, a = [], [], np.linspace(0, math.pi / 2, 7)
    for k in a: rings.append(np.c_[E - N * r * (1 - math.sin(k)), np.full(n, top - r * (1 - math.cos(k)))]); nor.append(np.c_[N * math.sin(k), np.full(n, math.cos(k))])
    m = 8
    for k in np.linspace(0, 1, m + 1)[1:]: q = E + N * (wave * math.sin(math.pi * k) * noise(np.c_[E * .02, np.full(n, k * 3 + seed)], seed))[:, None] if wave else E; rings.append(np.c_[q, np.full(n, top - r + (bottom - top + r) * k)]); nor.append(np.c_[N, np.zeros(n)])
    V, M = np.concatenate(rings), np.concatenate(nor); I = np.arange(len(V)).reshape(-1, n); J = np.roll(I, -1, 1); F = np.stack([I[:-1], I[1:], J[1:], J[:-1]], -1).reshape(-1, 4).tolist(); w = [0] * (6 * n) + [1] * (m * n)
    cap = [list(c) for c in tessellate_polygon([[Vector(v) for v in rings[0]]])]; z = lambda c: (V[c[1], 0] - V[c[0], 0]) * (V[c[2], 1] - V[c[0], 1]) - (V[c[1], 1] - V[c[0], 1]) * (V[c[2], 0] - V[c[0], 0]); cap = [c if z(c) > 0 else c[::-1] for c in cap if abs(z(c)) > 1e-9]
    return object_(name, V, F + cap, [face, side], w + [0] * len(cap), True, uv, M)


def material(name, f=None, color=(.5, .5, .5), rough=.6, bump=.5, dist=.05, spec=.3, grime=None, scale=3., stretch=(1, 1, 1)):
    """Paint from a picture with the height in its alpha, or one color with soft uneven spots."""
    a = bpy.data.materials.new(name); a.use_nodes = True; t = a.node_tree; new, link = t.nodes.new, t.links.new; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec; k = new('ShaderNodeBump'); k.inputs['Strength'].default_value = bump; k.inputs['Distance'].default_value = dist; link(k.outputs[0], b.inputs['Normal'])
    if f: i = new('ShaderNodeTexImage'); i.image = bpy.data.images.load(f); i.image.colorspace_settings.name = 'Non-Color'; i.image.alpha_mode = 'CHANNEL_PACKED'; i.interpolation = 'Cubic'; i.extension = 'EXTEND'; g = new('ShaderNodeGamma'); g.inputs[1].default_value = 2.2; link(i.outputs[0], g.inputs[0]); link(g.outputs[0], b.inputs['Base Color']); link(i.outputs[1], k.inputs['Height']); return a
    c, m, n, r = new('ShaderNodeTexCoord'), new('ShaderNodeMapping'), new('ShaderNodeTexNoise'), new('ShaderNodeValToRGB'); m.inputs['Scale'].default_value = stretch; n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 5; link(c.outputs['Object'], m.inputs[0]); link(m.outputs[0], n.inputs['Vector']); link(n.outputs[0], r.inputs[0]); link(n.outputs[0], k.inputs['Height'])
    lin = lambda v: (*(np.asarray(v) ** 2.2), 1); r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .34, .62; r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = lin(grime if grime is not None else color), lin(color); link(r.outputs[0], b.inputs['Base Color']); return a


def tape(name, spot, turn, w, l, over, seed, mat):
    """A strip of paper tape with torn ends. over: it folds down the lower side of the board from this height on."""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); u, v = np.meshgrid(np.linspace(-.5, .5, 40), np.linspace(-.5, .5, 60)); tear = 5 * noise(np.c_[u.ravel() * 11, 0 * u.ravel(), 0 * u.ravel() + seed], seed).reshape(u.shape); y = v * l + tear * np.abs(2 * v) ** 6; x = u * w; X, Y = spot[0] + c * x - s * y, spot[1] + s * x + c * y; Z = 4.5 + .9 * noise(np.c_[X.ravel() * .03, Y.ravel() * .03, 0 * X.ravel()], seed).reshape(X.shape)
    if over is not None: d = np.maximum(over - Y, 0); Z = np.where(d > 0, 4.5 - d, Z); Y = np.maximum(Y, over - 6.)
    I = np.arange(u.size).reshape(u.shape); return object_(name, np.c_[X.ravel(), Y.ravel(), Z.ravel()], np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4).tolist(), mat, smooth=True)


def sink(X, Y, z, k=1.):
    """Moves points from the face of the board down to z, so that they stay at the same place in the picture. k below 1 shows a little of the walls."""
    m = 1 - k * np.asarray(z) / EYE[2]; return FOOT[0] + (X - FOOT[0]) * m, FOOT[1] + (Y - FOOT[1]) * m


def flutes(name, line, left, mat, floor):
    """The open end of the board: wavy paper between two flat papers. The cut is slanted and the tubes lean back, so the viewer looks almost straight into them."""
    y0, y1 = (-36, 706) if left else (4, 656); y = np.arange(y0, y1, 1.5); o = 0 * y; sgn = -1 if left else 1; wob = noise(np.c_[y * .012, o, o + sgn], 7); sine = np.sin(2 * np.pi * y / 44 + 1.1 * wob); wave = .5 - .47 * np.tanh(1.5 * sine) / math.tanh(1.5) * (1 - .12 * np.abs(noise(np.c_[y * .03, o, o], 8)))
    edge = np.array([(lambda g: g.bounds[0] if left else g.bounds[2])(line.intersection(LineString([(-900, v), (1500, v)]))) for v in y])
    tuck = st(y0, y0 + 46, y) * (1 - st(y1 - 46, y1, y)); X, Y = sink(np.r_[edge + sgn * (OUT * tuck - 14 * (1 - tuck)), [edge[-1] - sgn * 60, edge[0] - sgn * 60]], np.r_[y, y[-1], y[0]], -96.); slab(name + '_floor', Polygon(np.c_[X, Y]).buffer(0), -96, -104, 2.5, floor, floor, None)
    for i, (k, thick) in enumerate(((wave, 6.), (o + 1. + .05 * noise(np.c_[y * .05, o, o], 11), 8.))):      # the wave, then the lower paper
        L = np.c_[y, k * OUT * tuck - 14 * (1 - tuck)]; t = np.gradient(L, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.c_[-t[:, 1], t[:, 0]] * thick / 2; rows = []
        for a, back in ((1, 1), (1, 0), (-1, 0), (-1, 1)): X = edge + sgn * (L[:, 1] + a * n[:, 1]); z = -6 - k * 34; X, Y = sink(X, y + a * n[:, 0], z); X, Y = sink(X, Y, -70. * back, .80); rows.append(np.c_[X, Y, z - 70 * back])
        V = np.concatenate(rows); m = len(y); I = np.arange(4 * m).reshape(4, m); object_(f'{name}_{i}', V, np.concatenate([np.stack([I[a][:-1], I[a][1:], I[a + 1][1:], I[a + 1][:-1]], -1) for a in range(3)]).tolist(), mat)


def rough_line(P, seed, a=3.):
    """The outline of torn cardboard: never quite straight."""
    p = Polygon(P); E = even(p, 3.); n = len(E); t = np.roll(E, -1, 0) - np.roll(E, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; q = np.c_[E, np.full(n, seed)]; return Polygon(E + np.c_[t[:, 1], -t[:, 0]] * (a * noise(q * [.02, .02, 1], seed) + a * .55 * noise(q * [.11, .11, 1], seed + 1))[:, None]).buffer(2.5).buffer(-5).buffer(2.5)


def build(d):
    os.makedirs(d, exist_ok=True); K = {k: translate(rotate(p, 8, origin=(250, 360)), 62, 26) for k, p in pieces(**EXACT).items()}; board = rough_line(BOARD, 3); flap = rough_line([at(700, 10), at(706, 86), at(846, 100), at(852, 44)], 8, 2.)
    card = material('board', None, CARD * .93, .82, .35, .03, .15, CARD * .74, 1.6, (1, 1, 2.5)); dark = material('inside', None, CARD * .62, .9, .3, .03, .1, CARD * .5); wave = material('wave', None, C(196, 130, 72), .85, .3, .02, .1, CARD * .8, 5.)
    uv = paint_board(f'{d}/board.exr', list(board.exterior.coords)); top = material('paper', f'{d}/board.exr', rough=.9, bump=.8, dist=.09, spec=.05)
    slab('paper', board, 0, -9, 2.5, top, card, uv); slab('body', board.buffer(-2.5).intersection(box(-250, -900, 660, 2000)), -7, -T + 5, 3, card, card, None, 5., 4)
    for l in (True, False): flutes(f'waves_{l}', board, l, wave, dark)
    slab('flap', flap, 9, 0, 2.5, top, card, uv)
    glue = material('tape', None, C(222, 182, 126), .42, .35, .03, .4, C(206, 162, 106), 2.2); t = glue.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Alpha'].default_value = .84
    for o in (tape('tape_1', at(792, 74), 3, 80, 112, None, 21, glue), ): o.location.z = .09
    low = lambda x: board.intersection(LineString([(x, -900), (x, 300)])).bounds[1]; tape('tape_2', at(118, 318), 5, 92, 120, low(at(118, 0)[0]) - 1, 22, glue); tape('tape_3', at(800, 316), -6, 92, 130, low(at(800, 0)[0]) - 1, 23, glue)
    for k, base, chip, side, grime, seed in (('A', YELLOW, C(214, 190, 130), C(212, 134, 18), C(190, 112, 12), 3), ('B', WHITE, C(198, 172, 140), C(200, 191, 181), C(180, 168, 155), 60), ('C', WHITE, C(198, 172, 140), C(200, 191, 181), C(180, 168, 155), 90)):
        uv = paint_block(K[k], base, chip, f'{d}/block_{k}.exr', seed); slab('block_' + k, K[k], DEEP, -1, BEVEL, material('front_' + k, f'{d}/block_{k}.exr', rough=.68, bump=.45, dist=.03, spec=.12), material('side_' + k, None, side, .52, .25, .03, .35, grime, 1.3), uv, 1.2, seed)


def scene(size, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.samples = samples; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 5; c.use_adaptive_sampling = True; c.adaptive_threshold = .012; s.render.film_transparent = True; s.render.image_settings.color_mode = 'RGBA'; s.view_settings.view_transform = 'Standard'; s.render.resolution_x, s.render.resolution_y = size, int(size * .85)
    k = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(k); s.camera = k; k.location = EYE / U; k.rotation_euler = Matrix((SIDE, UP, BACK)).transposed().to_euler(); k.data.sensor_width = 36; k.data.lens = 36 * DIST / WIDE; k.data.clip_end = 200
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; g = w.node_tree.nodes['Background'].inputs; g[0].default_value = (1, .93, .86, 1); g[1].default_value = .30
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.15; sun.data.color = (1, .93, .82); sun.data.angle = math.radians(2.2); sun.rotation_euler = Vector((.50, -.62, -1.)).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(sun)
    lamp('low', (2.5, -14, 9), (2.5, 3, 0), (12, 5), 110, (1, .86, .7)); return s


if __name__ == '__main__':
    d, out, size, samples = sys.argv[1:5]; s = scene(int(size), int(samples)); build(os.path.abspath(d)); s.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
