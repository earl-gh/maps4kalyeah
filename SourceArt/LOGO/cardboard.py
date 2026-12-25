# The exact K + Y as thick blocks on a torn piece of cardboard. python cardboard.py FOLDER OUT.png SIZE SAMPLES     DRAFT=1 paints at a third of the size
# The half slingshot has the guava wood of the slingshot, the K parts have the rift berry. The board lies level and faces the viewer, as in the reference picture.
# The logo stands upright, its level strokes climb to the right as the K of the reference does, and all depth runs down and to the right, so the right sides and the undersides show.
import sys, os, math, bpy, numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon
from scipy.spatial import cKDTree
from shapely import contains_xy
from shapely.geometry import LineString, Polygon, box
import outline
outline.SET.update(outline.EXACT)                                               # before the paint is loaded, so the grain follows the exact shape
from outline import pieces, even
from wood import noise, st
from render import picture, lamp, mesh, strip, paint, wood_material, berry_material, PAGE, HEARTS, L as LIGHT
U, FINE = 100., 1.2 if os.environ.get('DRAFT') else 3.6
DEEP, FAR, FOOT, WIDE, MID = 205., 1500., (960., -830.), 1290., (330., 196.)       # depth of the blocks, camera distance to the front, the point all depth runs to, width of the picture on the front, its middle
CLIMB, LEAN, MOVE = 10., 2., (22., -38.)                                     # how the logo is glued on: level strokes climb, upright ones lean to the right, in degrees, and the shift
BEVEL, T, OUT = 12., 105., 50.                                       # round edge of the blocks, thickness of the board, how far its lower paper sticks out at the open ends
C = lambda *v: np.array(v, float) / 255
CARD = C(182, 121, 72)
REF_TOP = [(5, 98), (50, 88), (51, 56), (160, 16), (325, 0), (336, 12), (515, 36), (530, 30), (608, 36), (614, 20), (700, 17), (765, 25), (866, 58), (872, 76), (965, 106), (992, 130)]      # the outline of the board in the reference, in its pixels
REF_LOW = [(996, 300), (925, 342), (850, 351), (735, 344), (560, 332), (440, 334), (336, 345), (330, 296), (230, 308), (105, 352), (62, 350), (36, 326)]
at = lambda x, y: (-342 + x * 1.18, (890 if y < 180 else 342) - y * 1.35 - (100 if y < 180 else 60) * (x / 500 - 1) ** 2)      # arched a little more than in the reference, because this board is shorter
BOARD = [at(*p) for p in REF_TOP] + [(846, 470), (826, 452), (833, 250), (858, 226), (853, 20)] + [at(*p) for p in REF_LOW] + [(-304, 20), (-330, 44), (-326, 250), (-303, 274), (-307, 440), (-333, 464)]
CREASES = [[at(*p) for p in c] for c in (((160, 16), (166, 60), (158, 120)), ((325, 0), (318, 60), (326, 130)), ((640, 30), (650, 90), (640, 150)), ((866, 58), (858, 110), (868, 170)), ((336, 298), (450, 291), (600, 288), (735, 298), (900, 306)), ((51, 88), (110, 70), (190, 66)), ((560, 332), (556, 290), (564, 262)), ((890, 340), (884, 280), (892, 230)), ((700, 17), (706, 100), (694, 170)), ((230, 20), (236, 80), (228, 176)), ((866, 100), (930, 128), (990, 176)), ((51, 230), (60, 190), (50, 178)), ((740, 351), (736, 270), (744, 200)), ((105, 312), (200, 282), (330, 274)))]
mix = lambda a, b, t: a + (np.asarray(b) - a) * t[:, None]


def grid(x0, y0, w, h, k):
    x, y = np.meshgrid(x0 + (np.arange(int(w * k)) + .5) / k, y0 + (np.arange(int(h * k)) + .5) / k); return x, y
def fractal(P, s, seed, n=3): return sum(noise(np.c_[P * s * 2 ** i, np.full(len(P), seed * 3.7)], seed + i) / 2 ** i for i in range(n)) / 1.6
def near(P, lines): return cKDTree(np.concatenate([even_line(l) for l in lines])).query(P, workers=-1)
def even_line(l): l = LineString(l); return np.array([l.interpolate(t).coords[0] for t in np.arange(0, l.length, 1.)])


def paint_board(f, line):
    x0, y0, w, h = -520., -290., 1540., 1270.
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
    m = 1 - k * np.asarray(z) / (DEEP + FAR); return FOOT[0] + (X - FOOT[0]) * m, FOOT[1] + (Y - FOOT[1]) * m


def flutes(name, line, left, mat, floor):
    """The open end of the board: wavy paper between two flat papers. The cut is slanted and the tubes lean back, so the viewer looks almost straight into them."""
    y0, y1 = (-100, 622) if left else (-70, 582); y = np.arange(y0, y1, 1.5); o = 0 * y; sgn = -1 if left else 1; wob = noise(np.c_[y * .012, o, o + sgn], 7); sine = np.sin(2 * np.pi * y / 44 + 1.1 * wob); wave = .5 - .47 * np.tanh(1.5 * sine) / math.tanh(1.5) * (1 - .12 * np.abs(noise(np.c_[y * .03, o, o], 8)))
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
    os.makedirs(d, exist_ok=True); board = rough_line(BOARD, 3); flap = rough_line([at(700, 10), at(706, 86), at(846, 100), at(852, 44)], 8, 2.)
    card = material('board', None, CARD * .93, .82, .35, .03, .15, CARD * .74, 1.6, (1, 1, 2.5)); dark = material('inside', None, CARD * .62, .9, .3, .03, .1, CARD * .5); wave = material('wave', None, C(196, 130, 72), .85, .3, .02, .1, CARD * .8, 5.)
    uv = paint_board(f'{d}/board.exr', list(board.exterior.coords)); top = material('paper', f'{d}/board.exr', rough=.9, bump=.8, dist=.09, spec=.05)
    slab('paper', board, 0, -9, 2.5, top, card, uv); slab('body', board.buffer(-2.5).intersection(box(-245, -900, 742, 2000)), -7, -T + 5, 3, card, card, None, 5., 4)
    for l in (True, False): flutes(f'waves_{l}', board, l, wave, dark)
    slab('flap', flap, 9, 0, 2.5, top, card, uv)
    glue = material('tape', None, C(222, 182, 126), .42, .35, .03, .4, C(206, 162, 106), 2.2); t = glue.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Alpha'].default_value = .84
    for o in (tape('tape_1', at(792, 74), 3, 80, 112, None, 21, glue), ): o.location.z = .09
    low = lambda x: board.intersection(LineString([(x, -900), (x, 300)])).bounds[1]; tape('tape_2', at(118, 318), 5, 92, 120, low(at(118, 0)[0]) - 1, 22, glue); tape('tape_3', at(800, 316), -6, 92, 130, low(at(800, 0)[0]) - 1, 23, glue)
    blocks(d)

def rubbed(a):
    """The round edge of the wood is rubbed lighter, so front and sides stay apart."""
    t = a.node_tree; b = t.nodes['Principled BSDF'].inputs['Base Color']; old = b.links[0].from_socket; g, x, c, m = (t.nodes.new('ShaderNode' + n) for n in ('NewGeometry', 'SeparateXYZ', 'ValToRGB', 'Mix')); t.links.new(g.outputs['Normal'], x.inputs[0]); t.links.new(x.outputs[2], c.inputs[0]); e = c.color_ramp.elements
    e[0].position, e[1].position = .12, 1.; e[1].color = (0, 0, 0, 1); [setattr(e.new(p), 'color', (.62,) * 3 + (1,)) for p in (.45, .85)]; m.data_type = 'RGBA'; m.inputs[7].default_value = (.78, .58, .38, 1); t.links.new(c.outputs[0], m.inputs[0]); t.links.new(old, m.inputs[6]); t.links.new(m.outputs[2], b)


def blocks(d):
    """The three thick pieces. Their mesh stays on the page of the flat logo, so wood and berry are painted as on the other pictures. Then each one is turned and glued on."""
    S = {}; hold = bpy.data.objects.new('hold', None); bpy.context.collection.objects.link(hold)                  # only the parent matrix can hold a slant
    for k, p in pieces().items():
        E = even(p, 1.2); n = len(E); t = np.roll(E, -1, 0) - np.roll(E, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; N = np.c_[t[:, 1], -t[:, 0]]; a = np.linspace(0, math.pi / 2, 14)
        rim = [np.c_[E - N * BEVEL * (1 - math.sin(v)), np.full(n, 1 - BEVEL * (1 - math.cos(v)))] for v in a] + [np.c_[E, np.full(n, z)] for z in np.linspace(1 - BEVEL, -DEEP - 1, 26)[1:]]; Nr = [np.c_[N * math.sin(v), np.full(n, math.cos(v))] for v in a] + [np.c_[N, 0 * N[:, 0]]] * 25
        x0, y0, x1, y1 = p.bounds; q = np.random.default_rng(4).uniform((x0, y0), (x1, y1), (60000, 2)); q = np.r_[rim[0][:, :2], q[contains_xy(p.buffer(-BEVEL), q[:, 0], q[:, 1])]]; front = np.c_[q, np.ones(len(q))]; S[k] = (np.stack(rim), front, None, np.stack(Nr), np.tile([0., 0., 1.], (len(q), 1)), None)
    paint(d, S, ('A', 'berry'))
    for k, (rim, front, _, Nr, Nf, _) in S.items():
        m, n = rim.shape[:2]; I = np.arange(m * n).reshape(m, n); J = np.roll(I, -1, 1); F = np.stack([I[:-1], I[1:], J[1:], J[:-1]], -1).reshape(-1, 4); w = strip(rim); a = np.tile(np.arange(n), m - 1); u = np.stack([a, a, a + 1, a + 1], 1) / n; v = w[F // n] / w[-1]
        cap = np.array([c for c in tessellate_polygon([[Vector(q) for q in rim[0]]])]); q = rim[0]; z = (q[cap[:, 1], 0] - q[cap[:, 0], 0]) * (q[cap[:, 2], 1] - q[cap[:, 0], 1]) - (q[cap[:, 1], 1] - q[cap[:, 0], 1]) * (q[cap[:, 2], 0] - q[cap[:, 0], 0]); cap = cap[abs(z) > 1e-9]; z = z[abs(z) > 1e-9]; cap[z < 0] = cap[z < 0][:, ::-1]
        mr, mf = (wood_material('wood_' + t, f'{d}/wood_A_{t}.exr', False) for t in ('rim', 'front')) if k == 'A' else [berry_material('berry_' + k, d, *HEARTS[k], LIGHT, False, 1.)] * 2
        if k == 'A': rubbed(mr)
        for o in (mesh(k + '_rim', rim.reshape(-1, 3), Nr.reshape(-1, 3), F, np.stack([u, v], -1), mr, k != 'A'), mesh(k + '_front', rim[0], np.tile([0., 0., 1.], (n, 1)), cap, ((rim[0][:, :2] - PAGE[0]) / [PAGE[1], PAGE[2]])[cap], mf, k != 'A')):
            c = Vector((2.5, 3.6, 0)); o.parent = hold; o.matrix_parent_inverse = Matrix.Translation(c + Vector((MOVE[0] / U, MOVE[1] / U, DEEP / U))) @ Matrix(((1, math.tan(math.radians(LEAN)), 0, 0), (math.tan(math.radians(CLIMB)), 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))) @ Matrix.Translation(-c)


def scene(size, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.shading_system = True; c.samples = samples; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 5; c.use_adaptive_sampling = True; c.adaptive_threshold = .012; s.render.film_transparent = True; s.render.image_settings.color_mode = 'RGBA'; s.view_settings.view_transform = 'Standard'; s.render.resolution_x, s.render.resolution_y = size, int(size * .88)
    k = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(k); s.camera = k; k.location = (FOOT[0] / U, FOOT[1] / U, (DEEP + FAR) / U); k.data.sensor_width = 36; k.data.lens = 36 * FAR / WIDE; k.data.shift_x, k.data.shift_y = (MID[0] - FOOT[0]) / WIDE, (MID[1] - FOOT[1]) / WIDE; k.data.clip_end = 200
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; g = w.node_tree.nodes['Background'].inputs; g[0].default_value = (1, .93, .86, 1); g[1].default_value = .24
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.5; sun.data.color = (1, .93, .82); sun.data.angle = math.radians(2.2); sun.rotation_euler = Vector((.50, -.62, -1.)).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(sun)
    lamp('low', (2.5, -14, 9), (2.5, 3, 0), (12, 5), 45, (1, .86, .7)); return s


if __name__ == '__main__':
    d, out, size, samples = sys.argv[1:5]; s = scene(int(size), int(samples)); build(os.path.abspath(d)); s.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
