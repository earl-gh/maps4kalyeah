# The cardboard of the logo on a preview sphere, as in a material library. python cardboard_ball.py OUT.png SIZE SAMPLES     DRAFT=1 paints at half the size
# The wave and the torn paper are real relief of the mesh. The fine fibers come from a painted map.
import sys, os, math, tempfile, numpy as np
from multiprocessing import Pool
from wood import noise, st
DRAFT = bool(os.environ.get('DRAFT'))
CARD, PALE = np.array((190, 138, 90)) / 255, np.array((232, 194, 146)) / 255
WAVES, DEEP, PAPER = 31, .070, .011                                             # waves from pole to pole, depth of the wave and strength of the paper for a ball of radius 1
unit = lambda v: np.array(v, float) / np.linalg.norm(v)
CRACKS = None                                                                    # or a search tree of points on the ball and the half width of the crack at each
HOLE = -.10                                                                      # a crack goes through the cardboard, down to whatever is inside
AXIS = unit((-.30, .34, .89)); _x = unit(np.cross((0, 1, 0), AXIS)); TURN = np.stack([_x, np.cross(AXIS, _x), AXIS], 1)      # the poles of the ball lean out of sight
RIPS = ((unit((-.30, -.90, -.16)), .54, .86),)      # where the upper paper is ripped off, seen from the camera at minus y: middle, size, how flat
mix = lambda a, b, t: a + (np.asarray(b) - a) * t[:, None]
def fractal(P, s, seed, n=3): return sum(noise(P * s * 2 ** i + seed, seed + i) / 2 ** i for i in range(n)) / 1.6


def field(a):
    """Color, height and fine relief for rows of the map. Longitude runs along the row."""
    lat, wide = a; lon = (np.arange(wide) + .5) / wide * 2 * np.pi; la, lo = (q.ravel() for q in np.meshgrid(lat, lon, indexing='ij')); D = np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]; P = D @ TURN.T
    big, mid, fine = fractal(P, 1.6, 3), fractal(P, 6., 11), fractal(P, 34., 19, 2); grain = noise(P * [150, 90, 40], 27) * .6 + noise(P * [40, 150, 110], 28) * .6
    u = la / np.pi * WAVES + .06 * noise(P * 2.2, 33); wave = .5 + .5 * np.cos(2 * np.pi * u); wave = wave ** .85                       # 1 on a ridge
    jag = .15 * fractal(P, 3.0, 41, 3) + .022 * noise(P * 26, 47) + .010 * noise(P * 70, 48); e = np.full(len(P), -9.)
    for c, r, flat in RIPS: v = P - c * (P @ c)[:, None]; along = v @ AXIS; q = np.sqrt(np.maximum((v ** 2).sum(1) + along ** 2 * (1 / flat ** 2 - 1), 0)); e = np.maximum(e, np.where(P @ c > 0, r - q, -9))
    gap = np.full(len(P), -9.)
    if CRACKS: d, j = CRACKS[0].query(P, k=10, distance_upper_bound=.12); gap = np.where(np.isfinite(d), np.append(CRACKS[1], -9.)[j] - np.where(np.isfinite(d), d, 9), -9).max(1) + .0022 * noise(P * 60, 52) + .0012 * noise(P * 150, 53)
    e = np.maximum(e + jag + .03 * (wave - .5), gap + np.where(gap > -.05, .001 + .004 * noise(P * 17, 54) + .002 * noise(P * 60, 55), 0)); torn = st(-.003, .003, e); up = np.maximum(-e, 0)
    # the upper paper: flat, with a faint print of the wave, pale rubbed spots
    paper = .0050 * 31 / WAVES * wave + .009 * big + .002 * mid; paper = paper + .007 * np.exp(-(up / .035) ** 2) * (.5 + 1.2 * mid)      # the torn lip curls up
    q = CARD * (1 + .10 * big + .06 * mid + .05 * fine + .035 * grain + .075 * (wave - .5))[:, None]; q = mix(q, CARD * .78, st(.30, .60, mid * .6 + big * .6) * .30); q = mix(q, PALE, st(.40, .66, fine * .55 + mid * .7) * .35)
    q = mix(q, PALE * 1.06, np.exp(-(up / (.020 + .020 * mid)) ** 2) * np.clip(.85 + .5 * fine, 0, 1))
    # below it the wave, with shreds of the upper paper left on the ridges
    left = st(.93, .985, wave + .10 * mid + .05 * fine) * st(-.10, .25, noise(P * 5 + 3, 71)); low = -PAPER - DEEP * (1 - wave) + .004 * mid * wave + .010 * left
    c = CARD * (.90 + .16 * wave + .07 * mid + .05 * fine + .05 * grain)[:, None]; c = mix(c, PALE * 1.05, left * np.clip(.8 + .6 * fine, 0, 1)); c = mix(c, CARD * .62, (1 - wave) ** 2 * .45)
    hole = st(-.0015, .0035, gap); c = mix(c, PALE * (.95 + .1 * fine[:, None]), np.exp(-(gap / .003) ** 2) * .4); low = low + (HOLE - low) * hole; torn = np.maximum(torn, hole)
    return np.c_[np.clip(mix(q, c, torn), 0, 1), paper + (low - paper) * torn, .5 + .25 * fine + .20 * grain].astype(np.float32)


def bake(wide):
    lat = (np.arange(wide // 2) + .5) / (wide // 2) * np.pi - np.pi / 2; n = 32
    with Pool(4) as p: return np.concatenate(p.map(field, [(l, wide) for l in np.array_split(lat, n)], 1)).reshape(wide // 2, wide, 5)


def maps(): return (bake(2048), bake(2048 if CRACKS else 1024)[..., 3]) if DRAFT else (bake(6144), bake(3584 if CRACKS else 2560)[..., 3])      # before bpy is loaded, because the work is split over processes


def studio(M, H, size, samples, wide=2.75):
    """The ball on a plain gray floor with its light and camera."""
    import bpy; from mathutils import Vector; from render import picture, lamp
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; k = s.cycles; k.samples = samples; k.use_denoising = True; k.denoiser = 'OPENIMAGEDENOISE'; k.use_adaptive_sampling = True; k.adaptive_threshold = .012; k.max_bounces = 5; s.view_settings.view_transform = 'Standard'; s.render.resolution_x = s.render.resolution_y = size
    f = tempfile.mkdtemp() + '/ball.exr'; picture(M[..., [0, 1, 2, 4]], f)
    h, w = H.shape; lon = np.arange(w + 1) / w * 2 * np.pi + np.pi / w; lat = (np.arange(h) + .5) / h * np.pi - np.pi / 2; la, lo = np.meshgrid(lat, lon, indexing='ij'); R = 1 + np.c_[H, H[:, :1]]; V = (np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1) * R[..., None]).reshape(-1, 3) @ TURN.T
    I = np.arange(h * (w + 1)).reshape(h, w + 1); F = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4); me = bpy.data.meshes.new('ball'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    uv = np.stack([(lo - 0) / (2 * np.pi), (la + np.pi / 2) / np.pi], -1).reshape(-1, 2); me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv[F.ravel()].astype(np.float32).ravel()); me.update(calc_edges=True); ball = bpy.data.objects.new('ball', me); s.collection.objects.link(ball); ball.location.z = 1
    a = bpy.data.materials.new('cardboard'); a.use_nodes = True; T = a.node_tree; b = T.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .86; b.inputs['Specular IOR Level'].default_value = .16; b.inputs['Sheen Weight'].default_value = .06; t = T.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f); t.image.colorspace_settings.name = 'Non-Color'; t.image.alpha_mode = 'CHANNEL_PACKED'; t.interpolation = 'Cubic'; g = T.nodes.new('ShaderNodeGamma'); g.inputs[1].default_value = 2.2; u = T.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .35; u.inputs['Distance'].default_value = .008
    T.links.new(t.outputs[0], g.inputs[0]); T.links.new(g.outputs[0], b.inputs['Base Color']); T.links.new(t.outputs[1], u.inputs['Height']); T.links.new(u.outputs[0], b.inputs['Normal']); me.materials.append(a)
    # a plain gray studio: floor that bends up into the wall
    y = np.r_[-8, np.linspace(3, 6, 24), 6.]; z = np.r_[0, 3 - np.sqrt(np.maximum(9 - (np.linspace(3, 6, 24) - 3) ** 2, 0)), 14.]; n = len(y); fl = bpy.data.meshes.new('studio'); fl.from_pydata([(x, p, q) for x in (-16, 16) for p, q in zip(y, z)], [], [(i, i + n, i + n + 1, i + 1) for i in range(n - 1)]); fl.polygons.foreach_set('use_smooth', [True] * (n - 1)); o = bpy.data.objects.new('studio', fl); s.collection.objects.link(o); c = bpy.data.materials.new('studio'); c.use_nodes = True; c.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.36, .36, .37, 1); c.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .8; fl.materials.append(c)
    W = bpy.data.worlds.new('w'); s.world = W; W.use_nodes = True; W.node_tree.nodes['Background'].inputs[0].default_value = (.93, .96, 1, 1); W.node_tree.nodes['Background'].inputs[1].default_value = .32
    lamp('key', (-4.2, -3.6, 5.2), (0, 0, 1), (1.6, 1.6), 430, (1, .95, .88)); lamp('fill', (5, -4, 2.2), (0, 0, 1), (4, 4), 70, (.88, .94, 1)); lamp('rim', (3.4, 3.2, 4.2), (0, 0, 1.1), (1.5, 3), 260, (1, .97, .92))
    e = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(e); s.camera = e; e.location = (0, -9, 2.1); e.rotation_euler = (Vector((0, 0, .98)) - e.location).to_track_quat('-Z', 'Y').to_euler(); e.data.sensor_width = 36; e.data.lens = 36 * 9.05 / wide
    return s


if __name__ == '__main__':
    s = studio(*maps(), int(sys.argv[2]), int(sys.argv[3])); import bpy
    s.render.filepath = os.path.abspath(sys.argv[1]); bpy.ops.render.render(write_still=True)
