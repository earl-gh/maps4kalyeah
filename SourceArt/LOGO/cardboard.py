# The exact K + Y as thick blocks on one thick sheet of corrugated cardboard. python cardboard.py FOLDER OUT.png SIZE SAMPLES [yaw,pitch]     DRAFT=1 paints at a third of the size
# The half slingshot has the guava wood of the slingshot, the K parts have the rift berry. Logo and cardboard are one scene in front of one plain camera, nothing is faked for the view.
# A sheet is two flat papers with a wave of paper between them. The tubes run up, so the lower edges show open ends.
import sys, os, math, bpy, numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
from scipy.spatial import cKDTree, Delaunay
from shapely import contains_xy
from shapely.geometry import LineString, Polygon
import outline
outline.SET.update(outline.EXACT)                                               # before the paint is loaded, so the grain follows the exact shape
from outline import pieces, even
from wood import noise, st
from render import picture, lamp, mesh, strip, paint, wood_material, berry_material, PAGE, HEARTS, L as LIGHT
U, FINE = 100., 1.2 if os.environ.get('DRAFT') else 3.
DEEP, BEVEL = 175., 12.                                                         # depth and round edge of the blocks
THICK, PAPER, PITCH = 140., 9., 96.                                              # one sheet, one paper, one wave
VIEW, AIM, DIST, WIDE = (19., -22.), (302., 306., 0.), 2700., 1290.             # camera to the right and below, the point it looks at, how far, width of the picture there
FOLD = ((598., 17.), (-92., 13.))                                                # the sheet is folded forward here: place, degrees
FRONT = [(-240, -40), (-160, -112), (330, -120), (752, -108), (760, 260), (746, 640), (754, 760), (690, 826), (300, 838), (292, 812), (40, 828), (-232, 834), (-226, 420), (-238, 300)]
TEAR = [(-500, 118), (-228, 126), (-188, 96), (-162, 104), (-128, 50), (-98, 32), (-86, -18), (-44, -40), (-32, -86), (6, -102), (12, -300), (-500, -300)]      # here the upper paper is ripped off
CARD, PALE = np.array((186, 129, 78)) / 255, np.array((222, 172, 116)) / 255
mix = lambda a, b, t: a + (np.asarray(b) - a) * t[:, None]


def grid(x0, y0, w, h, k):
    x, y = np.meshgrid(x0 + (np.arange(int(w * k)) + .5) / k, y0 + (np.arange(int(h * k)) + .5) / k); return x, y
def fractal(P, s, seed, n=3): return sum(noise(np.c_[P * s * 2 ** i, np.full(len(P), seed * 3.7)], seed + i) / 2 ** i for i in range(n)) / 1.6


def material(name, f=None, color=(.5, .5, .5), rough=.6, bump=.5, dist=.05, spec=.3, grime=None, scale=3., stretch=(1, 1, 1)):
    """Paint from a picture with the height in its alpha, or one color with soft uneven spots."""
    a = bpy.data.materials.new(name); a.use_nodes = True; t = a.node_tree; new, link = t.nodes.new, t.links.new; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec; k = new('ShaderNodeBump'); k.inputs['Strength'].default_value = bump; k.inputs['Distance'].default_value = dist; link(k.outputs[0], b.inputs['Normal'])
    if f: i = new('ShaderNodeTexImage'); i.image = bpy.data.images.load(f); i.image.colorspace_settings.name = 'Non-Color'; i.image.alpha_mode = 'CHANNEL_PACKED'; i.interpolation = 'Cubic'; i.extension = 'EXTEND'; g = new('ShaderNodeGamma'); g.inputs[1].default_value = 2.2; link(i.outputs[0], g.inputs[0]); link(g.outputs[0], b.inputs['Base Color']); link(i.outputs[1], k.inputs['Height']); return a
    c, m, n, r = new('ShaderNodeTexCoord'), new('ShaderNodeMapping'), new('ShaderNodeTexNoise'), new('ShaderNodeValToRGB'); m.inputs['Scale'].default_value = stretch; n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 5; link(c.outputs['Object'], m.inputs[0]); link(m.outputs[0], n.inputs['Vector']); link(n.outputs[0], r.inputs[0]); link(n.outputs[0], k.inputs['Height'])
    lin = lambda v: (*(np.asarray(v) ** 2.2), 1); r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .34, .62; r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = lin(grime if grime is not None else color), lin(color); link(r.outputs[0], b.inputs['Base Color']); return a


def paint_paper(f, p, folds, seed, across):
    """Brown paper: long fibers, faint stripes where the wave is glued on, scuffs, pale worn edges and folds."""
    a, b, c, d = p.bounds; a, b, w, h = a - 12, b - 12, c - a + 24, d - b + 24
    if os.path.exists(f): return a, b, w, h
    x, y = grid(a, b, w, h, FINE * .8); P = np.c_[x.ravel(), y.ravel()]; s = P[:, 1 if across else 0]; e = cKDTree(even(p, 1.5)).query(P, workers=-1)[0]; big, mid, fine = fractal(P, .005, seed), fractal(P, .028, seed + 4), fractal(P, .16, seed + 8)
    fiber = noise(np.c_[P * ([.022, .20] if across else [.20, .022]), 0 * s], seed + 13); rib = np.cos(2 * np.pi * s / PITCH); q = CARD * (1 + .085 * big + .045 * mid + .025 * fine + .012 * fiber + .028 * rib)[:, None]; z = .5 + .16 * rib + .03 * mid + .03 * fine
    q = mix(q, CARD * .80, st(.30, .62, mid * .6 + .6 * big) * .30); rub = st(.46, .70, fine * .5 + mid * .7) * .25; q = mix(q, PALE, rub)
    for u, _ in folds: k = P[:, 0] - u - 3 * mid; q = mix(q, CARD * .60, np.exp(-(k / 2.6) ** 2) * (.55 + .35 * fine)); q = mix(q, PALE, np.exp(-((abs(k) - 8) / 5) ** 2) * np.clip(.35 + .9 * fine, 0, 1)); z -= .5 * np.exp(-(k / 6) ** 2)
    q = mix(q, PALE, np.exp(-(e / (5 + 3 * mid)) ** 2) * np.clip(.7 + .7 * fine, 0, 1)); picture(np.c_[np.clip(q, 0, 1), z].reshape(*x.shape, 4), f); return a, b, w, h


def bend(V, N=None):
    """Folds the front sheet forward along upright lines. A short round bend, then flat again. The folded part stays as thick as the rest."""
    V = np.array(V, float); N = None if N is None else np.array(N, float)
    for u, turn in FOLD:
        s = 1 if u > 200 else -1; d = np.arange(0, 700, .5); a = np.radians(turn) * st(0, 26, d); cx, cz = np.cumsum(np.cos(a)) * .5, np.cumsum(np.sin(a)) * .5; k = s * (V[:, 0] - u); on = k > 0; k = k[on]; A = np.interp(k, d, a); z = V[on, 2]
        V[on, 0] = u + s * (np.interp(k, d, cx) - z * np.sin(A)); V[on, 2] = np.interp(k, d, cz) + z * np.cos(A)
        if N is not None: x, w = s * N[on, 0], N[on, 2]; N[on, 0], N[on, 2] = s * (x * np.cos(A) - w * np.sin(A)), x * np.sin(A) + w * np.cos(A)
    return V if N is None else (V, N)


def build_mesh(name, V, F, mats, which=None, uv=None, normals=None):
    me = bpy.data.meshes.new(name); me.from_pydata((np.asarray(V) / U).tolist(), [], F); [me.materials.append(m) for m in mats]
    if which is not None: me.polygons.foreach_set('material_index', which)
    if uv is not None: L = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', L); me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv[L].astype(np.float32).ravel())
    if normals is not None: me.polygons.foreach_set('use_smooth', [True] * len(F)); me.normals_split_custom_set_from_vertices(np.asarray(normals).tolist())
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o


def flat_paper(name, p, top, face, side, page, folded):
    """One paper of a sheet, with a fine mesh so that it can be folded."""
    E = even(p, 2.5); n = len(E); t = np.roll(E, -1, 0) - np.roll(E, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; N = np.c_[t[:, 1], -t[:, 0]]; x0, y0, x1, y1 = p.bounds; gx, gy = np.meshgrid(np.arange(x0, x1, 7.), np.arange(y0, y1, 24.)); G = np.c_[gx.ravel(), gy.ravel()]; G = G[contains_xy(p.buffer(-3), G[:, 0], G[:, 1])]
    inner = E - N * 1.2; Q = np.r_[inner, G]; D = Delaunay(Q).simplices; c = Q[D].mean(1); D = D[contains_xy(p.buffer(-.3), c[:, 0], c[:, 1])]; a, b, c = (Q[D[:, i]] for i in range(3)); z = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); D, z = D[abs(z) > 1e-6], z[abs(z) > 1e-6]; D[z < 0] = D[z < 0][:, ::-1]
    m = len(Q); V = np.r_[np.c_[Q, np.full(m, top)], np.c_[E, np.full(n, top - 1.2)], np.c_[E, np.full(n, top - PAPER)], np.c_[Q, np.full(m, top - PAPER)]]; M = np.r_[np.tile([0., 0, 1], (m, 1)), np.c_[N, np.full(n, .3)], np.c_[N, np.zeros(n)], np.tile([0., 0, -1], (m, 1))]; i = np.arange(n); j = (i + 1) % n
    F = D.tolist() + np.stack([i, m + i, m + j, j], 1).tolist() + np.stack([m + i, m + n + i, m + n + j, m + j], 1).tolist() + (D[:, ::-1] + m + 2 * n).tolist(); uv = (V[:, :2] - page[:2]) / page[2:]
    if folded: V, M = bend(V, M)
    return build_mesh(name, V, F, [face, side], [0] * (len(D) + n) + [1] * (n + len(D)), uv, M)


def wave(name, p, top, across, mat, folded, seed):
    """The wave between the papers, cut off at the outline. Its ends are a little uneven, as cut with a knife by hand."""
    a, b, c, d = p.bounds; lo, hi = (b, d) if across else (a, c); s = np.arange(lo + 2, hi - 2, PITCH / 48); amp = (THICK - 3 * PAPER) / 2; ph = 2 * np.pi * s / PITCH + .35 * noise(np.c_[s * .008, 0 * s, 0 * s], seed); z = top - THICK / 2 + amp * np.sin(ph); t = np.c_[np.gradient(s), np.gradient(z)]; t /= np.linalg.norm(t, axis=1)[:, None]; n = np.c_[-t[:, 1], t[:, 0]] * PAPER / 2
    ends = []
    for v in s: g = p.intersection(LineString([(a - 9, v), (c + 9, v)] if across else [(v, b - 9), (v, d + 9)])).bounds; ends.append((g[0], g[2]) if across else (g[1], g[3]))
    ends = np.array(ends); rough = 2.2 * noise(np.c_[s * .09, 0 * s, 0 * s], seed + 1); rows = []
    for k, e in ((1, ends[:, 0] + 2 + rough), (1, ends[:, 1] - 2 + rough), (-1, ends[:, 1] - 2 + rough), (-1, ends[:, 0] + 2 + rough)): S, Z = s + k * n[:, 0], z + k * n[:, 1]; rows.append(np.c_[e, S, Z] if across else np.c_[S, e, Z])
    V = np.concatenate(rows); m = len(s); I = np.arange(4 * m).reshape(4, m); ok = np.abs(np.diff(ends, axis=0)).max(1) < 14      # the wave is cut through at a notch
    F = np.concatenate([np.stack([I[i][:-1], I[i][1:], I[(i + 1) % 4][1:], I[(i + 1) % 4][:-1]], -1)[ok] for i in range(4)]).tolist(); o = build_mesh(name, bend(V) if folded else V, F, [mat]); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); o.data.set_sharp_from_angle(angle=.7); return o


def rough_line(P, seed, a):
    """A hand cut line is never quite straight."""
    p = Polygon(P); E = even(p, 3.); n = len(E); t = np.roll(E, -1, 0) - np.roll(E, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; q = np.c_[E, np.full(n, seed)]; return Polygon(E + np.c_[t[:, 1], -t[:, 0]] * (a * noise(q * [.012, .012, 1], seed) + a * .35 * noise(q * [.09, .09, 1], seed + 1))[:, None]).buffer(1.5).buffer(-3).buffer(1.5)


def build(d):
    os.makedirs(d, exist_ok=True); side = material('cut', None, PALE * 1.04, .9, .3, .02, .05, CARD * .9, 6.); core = material('core', None, PALE * .98, .9, .3, .02, .05, PALE * .86, 4.); inside = material('inside', None, CARD * 1.05, .92, .3, .02, .05, CARD * .95, 3.)
    for name, P, top, across, folded, seed in (('front', FRONT, 0., False, True, 3),):
        p = rough_line(P, seed, 2.); page = paint_paper(f'{d}/{name}.exr', p, FOLD if folded else (), seed * 10, across); face = material(name, f'{d}/{name}.exr', rough=.88, bump=.55, dist=.06, spec=.08); upper = p
        if folded: upper = p.difference(rough_line(TEAR, 5, 7.)); upper = max(getattr(upper, 'geoms', [upper]), key=lambda g: g.area)
        flat_paper(name + '_upper', upper, top, face, side, page, folded); flat_paper(name + '_lower', p, top - THICK + PAPER, inside, side, page, folded); wave(name + '_wave', p, top, across, core, folded, seed)
    blocks(d)


def rubbed(a, wrap=None):
    """The round edge of the wood is rubbed lighter, so front and sides stay apart."""
    t = a.node_tree; b = t.nodes['Principled BSDF'].inputs['Base Color']; old = b.links[0].from_socket; g, x, c, m = (t.nodes.new('ShaderNode' + n) for n in ('NewGeometry', 'SeparateXYZ', 'ValToRGB', 'Mix')); t.links.new(g.outputs['Normal'], x.inputs[0]); t.links.new(x.outputs[2], c.inputs[0]); e = c.color_ramp.elements
    e[0].position, e[1].position = .12, 1.; e[1].color = (0, 0, 0, 1); [setattr(e.new(p), 'color', (.62,) * 3 + (1,)) for p in (.45, .85)]; m.data_type = 'RGBA'; m.inputs[7].default_value = (.78, .58, .38, 1); t.links.new(c.outputs[0], m.inputs[0]); t.links.new(old, m.inputs[6]); t.links.new(m.outputs[2], b)
    if wrap: g = t.nodes.new('ShaderNodeAttribute'); g.attribute_name = 'Facing'; t.links.new(g.outputs['Vector'], x.inputs[0])


def blocks(d, wrap=None):
    """The three thick pieces. Their mesh stays on the page of the flat logo, so wood and berry are painted as on the other pictures. wrap bends them: it takes flat points and gives places, and the directions across, up, out and of the depth."""
    S = {}
    for k, p in pieces().items():
        E = even(p, 1.2); n = len(E); t = np.roll(E, -1, 0) - np.roll(E, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; N = np.c_[t[:, 1], -t[:, 0]]; a = np.linspace(0, math.pi / 2, 14)
        rim = [np.c_[E - N * BEVEL * (1 - math.sin(v)), np.full(n, 1 - BEVEL * (1 - math.cos(v)))] for v in a] + [np.c_[E, np.full(n, z)] for z in np.linspace(1 - BEVEL, -DEEP - 1, 26)[1:]]; Nr = [np.c_[N * math.sin(v), np.full(n, math.cos(v))] for v in a] + [np.c_[N, 0 * N[:, 0]]] * 25
        x0, y0, x1, y1 = p.bounds; q = np.random.default_rng(4).uniform((x0, y0), (x1, y1), (60000, 2)); q = np.r_[rim[0][:, :2], q[contains_xy(p.buffer(-BEVEL), q[:, 0], q[:, 1])]]; front = np.c_[q, np.ones(len(q))]; S[k] = (np.stack(rim), front, None, np.stack(Nr), np.tile([0., 0., 1.], (len(q), 1)), None)
    paint(d, S, ('A', 'berry'))
    for k, (rim, front, _, Nr, Nf, _) in S.items():
        m, n = rim.shape[:2]; I = np.arange(m * n).reshape(m, n); J = np.roll(I, -1, 1); F = np.stack([I[:-1], I[1:], J[1:], J[:-1]], -1).reshape(-1, 4); w = strip(rim); a = np.tile(np.arange(n), m - 1); u = np.stack([a, a, a + 1, a + 1], 1) / n; v = w[F // n] / w[-1]
        cap = np.array([c for c in tessellate_polygon([[Vector(q) for q in rim[0]]])]); q = rim[0]; z = (q[cap[:, 1], 0] - q[cap[:, 0], 0]) * (q[cap[:, 2], 1] - q[cap[:, 0], 1]) - (q[cap[:, 1], 1] - q[cap[:, 0], 1]) * (q[cap[:, 2], 0] - q[cap[:, 0], 0]); cap = cap[abs(z) > 1e-9]; z = z[abs(z) > 1e-9]; cap[z < 0] = cap[z < 0][:, ::-1]
        mr, mf = (wood_material('wood_' + t, f'{d}/wood_A_{t}.exr', False) for t in ('rim', 'front')) if k == 'A' else [berry_material('berry_' + k, d, *HEARTS[k], LIGHT, False, 1., float(bool(wrap)))] * 2
        if k == 'A': rubbed(mr, wrap)
        flat = [(rim.reshape(-1, 3), Nr.reshape(-1, 3), F, np.stack([u, v], -1), mr), (rim[0], np.tile([0., 0., 1.], (n, 1)), cap, None, mf)]
        if wrap:                                                         # a bent front needs points inside too
            x0, y0, x1, y1 = pieces()[k].bounds; gx, gy = np.meshgrid(np.arange(x0, x1, 7.), np.arange(y0, y1, 7.)); q = np.c_[gx.ravel(), gy.ravel()]; q = q[contains_xy(pieces()[k].buffer(-BEVEL - 3), q[:, 0], q[:, 1])]; q = np.r_[rim[0], np.c_[q, np.ones(len(q))]]; D = Delaunay(q[:, :2]).simplices; c = q[D].mean(1); D = D[contains_xy(Polygon(rim[0][:, :2]).buffer(-.02), c[:, 0], c[:, 1])]
            a, b, c = (q[D[:, i]] for i in range(3)); z = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); D[z < 0] = D[z < 0][:, ::-1]; flat[1] = (q, np.tile([0., 0., 1.], (len(q), 1)), D, None, mf)
        for name, (V, N, F, uv, mat) in zip(('rim', 'front'), flat):
            uv = ((V[:, :2] - PAGE[0]) / [PAGE[1], PAGE[2]])[F] if uv is None else uv
            if not wrap: mesh(f'{k}_{name}', V, N, F, uv, mat, k != 'A').location.z = DEEP / U; continue
            W, X, Y, Z, e = wrap(V + [0, 0, DEEP]); Q = N[:, :1] * X + N[:, 1:2] * Y; Q = Q - Z * ((Q * e).sum(1) / (Z * e).sum(1))[:, None] + N[:, 2:] * Z; o = mesh(f'{k}_{name}', W * U, Q / np.linalg.norm(Q, axis=1)[:, None], F, uv, mat, k != 'A')
            for t, val in (('Flat', V), ('Across', X), ('Upward', Y), ('Facing', N)): o.data.attributes.new(t, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', val.astype(np.float32).ravel())


def scene(size, samples, yaw, pitch):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.shading_system = True; c.samples = samples; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 5; c.use_adaptive_sampling = True; c.adaptive_threshold = .012; s.render.film_transparent = True; s.render.image_settings.color_mode = 'RGBA'; s.view_settings.view_transform = 'Standard'; s.render.resolution_x, s.render.resolution_y = size, int(size * .90)
    k = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(k); s.camera = k; a, b = math.radians(yaw), math.radians(pitch); e = Vector((math.sin(a) * math.cos(b), math.sin(b), math.cos(a) * math.cos(b))); x = Vector((0, 1, 0)).cross(e).normalized(); k.location = (Vector(AIM) + e * DIST) / U; k.rotation_euler = Matrix((x, e.cross(x), e)).transposed().to_euler(); k.data.sensor_width = 36; k.data.lens = 36 * DIST / WIDE; k.data.clip_end = 200
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; g = w.node_tree.nodes['Background'].inputs; g[0].default_value = (1, .93, .86, 1); g[1].default_value = .24
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.5; sun.data.color = (1, .93, .82); sun.data.angle = math.radians(2.2); sun.rotation_euler = Vector((.50, -.62, -1.)).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(sun)
    lamp('low', (4, -15, 2.5), (2.5, -1, -.5), (14, 3), 560, (1, .86, .7)); return s


if __name__ == '__main__':
    d, out, size, samples = sys.argv[1:5]; s = scene(int(size), int(samples), *(map(float, sys.argv[5].split(',')) if len(sys.argv) > 5 else VIEW)); build(os.path.abspath(d)); s.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
