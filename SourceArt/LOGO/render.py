# The logo in Blender. python3 render.py FOLDER OUT.png SIZE SAMPLES yaw,pitch[,wood][,clay]
# Writes a transparent picture. Paint is made once and kept in FOLDER.
import sys, os, re, math, tempfile, bpy, numpy as np
from outline import pieces, HEIGHT
from solid import solid, normals, IN, SOFT
HERE = os.path.dirname(os.path.abspath(__file__)); U = 100.                          # logo units for one Blender unit
FRONT, RIM = (2.5, 2.) if os.environ.get('DRAFT') else (5., 3.5)                                                            # paint pixels for each unit
PAGE = (-40., 600., 800.)                                                          # start, width, height of the page the front paint covers


def picture(a, f, data=True):
    """Rows from the bottom up. Saved with full precision."""
    a = np.dstack([a, np.ones(a.shape[:2])]) if a.shape[2] == 3 else a; im = bpy.data.images.new(os.path.basename(f), a.shape[1], a.shape[0], alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; im.pixels.foreach_set(a.astype(np.float32).ravel()); im.filepath_raw = f; im.file_format = 'OPEN_EXR'; im.save(); return im
def page():
    x, y = np.meshgrid(PAGE[0] + (np.arange(int(PAGE[1] * FRONT)) + .5) / FRONT, PAGE[0] + (np.arange(int(PAGE[2] * FRONT)) + .5) / FRONT); return x, y
def split(f, *a, n=250000): return [np.concatenate(o) for o in zip(*[f(*[q[i:i + n] for q in a]) for i in range(0, len(a[0]), n)])]


def paint(d, S, only):
    """only is berry, or A, B, C for the wood of one piece."""
    from scipy.interpolate import LinearNDInterpolator
    from scipy.ndimage import distance_transform_edt, map_coordinates
    from shapely import contains_xy
    miss = lambda *f: any(not os.path.exists(f'{d}/{q}.exr') for q in f)
    for k in [k for k in 'ABC' if k in only and miss(f'wood_{k}_front', f'wood_{k}_rim')]:
        import wood; rim, front, D, Nr, Nf, _ = S[k]; W = wood.Paint(np.r_[rim[:30:2, ::3].reshape(-1, 3), front[np.random.default_rng(1).choice(len(front), 9000)]], k)
        x, y = page(); ip = LinearNDInterpolator(front[:, :2], np.c_[front[:, 2], Nf]); ok = contains_xy(pieces()[k].buffer(-12), x.ravel(), y.ravel()); X, Y = x.ravel()[ok], y.ravel()[ok]; q = ip(np.stack([X, Y], 1)); q = np.where(np.isnan(q), [0, 0, 0, 1], q); c, h = split(W, np.c_[X, Y, q[:, 0]], q[:, 1:]); o = np.zeros((ok.size, 4), np.float32); o[ok] = np.c_[c / 255, h]; o = o.reshape(*x.shape, 4); j = distance_transform_edt(~ok.reshape(x.shape), return_distances=False, return_indices=True); picture(o[j[0], j[1]], f'{d}/wood_{k}_front.exr')
        m, n = rim.shape[:2]; v = strip(rim); w, t = int(n * 1.2 * RIM), int(v[-1] * RIM); a, b = np.meshgrid((np.arange(w) + .5) / w * n, np.interp((np.arange(t) + .5) / RIM, v, np.arange(m))); g = lambda A: np.stack([map_coordinates(np.c_[A, A[:, :1]], [b.ravel(), a.ravel()], order=1) for A in np.moveaxis(A, 2, 0)], 1); c, h = split(W, g(rim), g(Nr)); picture(np.c_[c / 255, h].reshape(t, w, 4), f'{d}/wood_{k}_rim.exr')
    if 'berry' in only and miss('liquid', 'tint', 'data'):
        import liquid; x, y = page(); c, B, tint = liquid.maps(x[::2, ::2], y[::2, ::2])
        for a, f in ((c, 'liquid'), (tint, 'tint'), (np.repeat(B[..., None], 3, 2), 'data')): picture(a, f'{d}/{f}.exr')
def strip(rim): return np.r_[0, np.cumsum(np.linalg.norm(np.diff(rim, axis=0), axis=2).mean(1))]


def mesh(name, V, N, F, uv, mat, glow):
    me = bpy.data.meshes.new(name); me.from_pydata((V / U).tolist(), [], F.tolist()); me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', [True] * len(F)); me.normals_split_custom_set_from_vertices(N.tolist()); me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if glow: o.visible_diffuse = o.visible_glossy = False      # the light of the liquid stays inside its outline
    return o


def wood_material(name, f, clay):
    a = bpy.data.materials.new(name); a.use_nodes = True; T = a.node_tree; b = T.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .62; b.inputs['Specular IOR Level'].default_value = .32
    if clay: b.inputs['Base Color'].default_value = (.4, .4, .4, 1); return a
    t = T.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f); t.image.colorspace_settings.name = 'Non-Color'; t.image.alpha_mode = 'CHANNEL_PACKED'; t.interpolation = 'Cubic'; t.extension = 'EXTEND'; g = T.nodes.new('ShaderNodeGamma'); g.inputs[1].default_value = 2.2; k = T.nodes.new('ShaderNodeBump'); k.inputs['Strength'].default_value = .75; k.inputs['Distance'].default_value = .46
    T.links.new(t.outputs[0], g.inputs[0]); T.links.new(g.outputs[0], b.inputs['Base Color']); T.links.new(t.outputs[1], k.inputs['Height']); T.links.new(k.outputs[0], b.inputs['Normal']); return a


def berry_material(name, d, heart, axis, shine, edge, light, clay, thick=0., wrap=0.):
    if clay: return wood_material(name, None, True)
    # the values go into the shader text, because the bpy package has no oslquery to make sockets
    import _cycles; txt = open(HERE + '/berry.osl').read(); g = lambda v: '"%s"' % v if isinstance(v, str) else '%r' % float(v) if np.ndim(v) == 0 else '(%s)' % ', '.join('%r' % float(x) for x in v)
    for k, v in dict(Liquid=f'{d}/liquid.exr', Tint=f'{d}/tint.exr', Data=f'{d}/data.exr', Page=PAGE, Heart=heart, Long=axis, ToLight=light, Shine=shine, Edge=edge, Unit=U, Thick=thick, Wrap=wrap).items():
        kind = {'Page': 'vector', 'Heart': 'point', 'Long': 'vector', 'ToLight': 'vector', 'Shine': 'point', 'Edge': 'vector'}.get(k, ''); txt, n = re.subn(r'(\b%s = )("[^"]*"|\w+\([^)]*\)|[-.\d]+)' % k, lambda m: m.group(1) + kind + g(v), txt, count=1); assert n, k
    tmp = tempfile.mkdtemp(); open(f'{tmp}/{name}.osl', 'w').write(txt); assert _cycles.osl_compile(f'{tmp}/{name}.osl', f'{tmp}/{name}.oso'), 'the shader does not compile'
    a = bpy.data.materials.new(name); a.use_nodes = True; T = a.node_tree; T.nodes.remove(T.nodes['Principled BSDF']); s = T.nodes.new('ShaderNodeScript'); s.mode = 'EXTERNAL'; s.filepath = f'{tmp}/{name}.oso'
    for q in ('Flat', 'Facing', 'Across', 'Upward') if wrap else (): v = T.nodes.new('ShaderNodeAttribute'); v.attribute_name = q; T.links.new(v.outputs['Vector'], s.inputs.get(q) or s.inputs.new('NodeSocketVector', q))
    o = s.outputs.get('Look') or s.outputs.new('NodeSocketShader', 'Look'); T.links.new(o, T.nodes['Material Output'].inputs[0]); return a


L = (-.62, .66, .62)
HEARTS = dict(A=((190, 325, 4), (.6, .8, 0), (287, 600, 62), (-.927, .375, 0)), B=((66, 505, 4), (0, 1, 0), (0, 640, 42), (-1, 0, 0)), C=((400, 72, 4), (-.4, 1, 0), (285, 170, 44), (-.927, -.375, 0)))      # heart, its long axis, middle and half length of the window, side it lies on


def lamp(name, at, to, size, power, color=(1, 1, 1), glossy=True):
    from mathutils import Vector
    l = bpy.data.objects.new(name, bpy.data.lights.new(name, 'AREA')); l.data.shape = 'RECTANGLE'; l.data.size, l.data.size_y = size; l.data.energy = power; l.data.color = color; l.location = at; l.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); l.visible_camera = False; l.visible_glossy = glossy; bpy.context.collection.objects.link(l); return l


def stage(size, samples, yaw=0, pitch=0, osl=True):
    """Empty scene with the camera and the light that all pictures share."""
    from mathutils import Vector, Matrix
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.shading_system = osl; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.denoiser = 'OPENIMAGEDENOISE'; s.cycles.max_bounces = 4; s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = .01
    s.render.film_transparent = True; s.render.image_settings.color_mode = 'RGBA'; s.render.image_settings.color_depth = '16'; s.view_settings.view_transform = 'Standard'; s.render.resolution_x = s.render.resolution_y = size; s.cycles.pixel_filter_type = 'BLACKMAN_HARRIS'
    c = Vector((2.41, HEIGHT / 2 / U, -.1)); e = Vector((math.sin(yaw) * math.cos(pitch), math.sin(pitch), math.cos(yaw) * math.cos(pitch)))
    # the open right side of a K is lighter, so the logo sits 9 units right of the measured middle
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(cam); s.camera = cam; dist = 32.5; cam.location = c + e * dist; X = Vector((0, 1, 0)).cross(e).normalized(); cam.rotation_euler = Matrix((X, e.cross(X), e)).transposed().to_euler(); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 8.5      # no perspective, so the outline of the picture is exactly the vector outline
    W = bpy.data.worlds.new('w'); s.world = W; W.use_nodes = True; W.node_tree.nodes['Background'].inputs[0].default_value = (.80, .90, 1, 1); W.node_tree.nodes['Background'].inputs[1].default_value = .42
    lamp('key', (-6.5, 12, 11), (2.2, 3.6, 0), (4.5, 4.5), 2100, (1, .95, .87)); lamp('fill', (13, 2, 9), (2.2, 3.6, 0), (3, 9), 260, (.86, .94, 1)); lamp('rim', (9, 12, -5), (2.2, 3.6, 0), (6, 3), 700, (.9, .97, 1))
    return s


if __name__ == '__main__':
    from mathutils import Vector
    from mathutils import Vector, Matrix
    if len(sys.argv) == 3:                                                          # render.py FOLDER A (or B, C, berry)  makes the paint of one piece, all can run side by side
        S = {}
        for k, p in pieces().items(): r, f, D = solid(p); S[k] = (r, f, D, *normals(r, f, D))
        paint(os.path.abspath(sys.argv[1]), S, sys.argv[2:]); sys.exit()
    d, out, size, samples, view = sys.argv[1:6]; d = os.path.abspath(d); v = view.split(','); yaw, pitch = math.radians(float(v[0])), math.radians(float(v[1])); clay, woody = 'clay' in v, 'wood' in v
    s = stage(int(size), int(samples), yaw, pitch, not clay)
    S = {}
    for k, p in pieces().items(): r, f, D = solid(p, IN=IN if k == 'A' or woody else SOFT); S[k] = (r, f, D, *normals(r, f, D))
    if not clay: paint(d, S, 'ABC' if woody else ('A', 'berry'))
    for k, (r, f, D, Nr, Nf, q) in S.items():
        m, n = r.shape[:2]
        if k == 'A' or woody: mr, mf = (wood_material(f'wood_{k}_{t}', f'{d}/wood_{k}_{t}.exr', clay) for t in ('rim', 'front'))
        else: mr = mf = berry_material('berry_' + k, d, *HEARTS[k], L, clay)
        i, j = np.divmod(q, n); w = strip(r); j = j.copy(); wrap = (j.max(1) == n - 1) & (j.min(1) == 0); j[wrap] = np.where(j[wrap] == 0, n, j[wrap]); glow = k != 'A' and not woody and not clay; mesh(k + '_rim', r.reshape(-1, 3), Nr.reshape(-1, 3), q, np.stack([j / n, w[i] / w[-1]], -1), mr, glow)
        mesh(k + '_front', f, Nf, D, ((f[:, :2] - PAGE[0]) / [PAGE[1], PAGE[2]])[D], mf, glow)
    s.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
