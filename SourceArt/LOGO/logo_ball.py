# The exact K + Y bent round the cardboard sphere, as continents on a globe. python logo_ball.py FOLDER OUT.png SIZE SAMPLES     DRAFT=1 paints at half the size
# The flat logo is laid along the ball from its middle. It reaches a third further upright than across, so that its ends run over the horizon.
import sys, os, numpy as np
import outline
outline.SET.update(outline.EXACT)
import cardboard_ball as cb
unit = cb.unit
TILT = np.radians([9.5, -14.])                                                   # measured: with this turn the visible logo is centered in the picture, by its edges and by its weight
MIDDLE, SCALE, DEEP, EDGE = unit((np.sin(TILT[0]) * np.cos(TILT[1]), -np.cos(TILT[0]) * np.cos(TILT[1]), np.sin(TILT[1]))), .00330, 24., 16.                # the middle of the logo faces the camera, and its top and bottom ends run over the horizon. Size of one logo unit on a ball of radius 1. Depth of the pieces and their round edge
REACH = np.array([.00285, .00385])                                              # size of one logo unit along the ball, across and up. Longer upright, because the curve shortens the height to the eye
RIGHT = unit(np.cross((0, 0, 1), MIDDLE)); UP = np.cross(MIDDLE, RIGHT)
cb.RIPS, cb.WAVES, cb.DEEP, cb.PAPER = (), 58, .026, .006                                                       # no torn place, and finer waves, which make the ball look bigger


def wrap(V):
    p = (V[:, :2] - [250., 360.]) * REACH; r = np.linalg.norm(p, axis=1); a = p / np.maximum(r, 1e-9)[:, None]; t = a[:, :1] * RIGHT + a[:, 1:] * UP; s, c = np.sin(r)[:, None], np.cos(r)[:, None]
    out = MIDDLE * c + t * s; go = t * c - MIDDLE * s; side = a[:, 1:] * RIGHT * -1 + a[:, :1] * UP                      # away from the middle, and round it
    X, Y = a[:, :1] * go - a[:, 1:] * side, a[:, 1:] * go + a[:, :1] * side
    return out * (.986 + V[:, 2:] * SCALE) + [0, 0, 1], X, Y, out, out                                    # the ball stands on the floor, its middle is at 1


def cracks(seed=6):
    """Every crack starts underneath the logo, runs straight away from it, is widest at its edge and gets thinner. It stays thin next to the strokes of the logo and never bridges two pieces, so the letters read first. The edge of the logo itself stays clean."""
    from scipy.spatial import cKDTree
    from shapely import contains_xy
    r = np.random.default_rng(seed); K = outline.pieces(); gx, gy = (a.ravel() for a in np.meshgrid(np.arange(0, 501, 5.), np.arange(0, 721, 5.))); on = lambda V: wrap(np.c_[V, np.zeros(len(V))])[3]
    inside = sum(contains_xy(p, gx, gy) for p in K.values()) > 0; logo = cKDTree(on(np.c_[gx, gy][inside])); spots, P, W, own = [], [], [], []; eye = np.array(EYE) - [0, 0, 1]
    def seen(p):
        """Can the camera see this place on the ball, or is it round the back or behind a piece of the logo."""
        v = unit(eye - p); return v @ p > .40 and not any(np.linalg.norm(q) < 1.066 and logo.query(unit(q))[0] < .010 for q in p + v * np.linspace(.004, .4, 60)[:, None])
    def run(p, h, long):
        """One jagged path. It ends early where it would come close to a piece of the logo or to another crack."""
        path, turn, left, bend, out = [], 0, 0, r.choice([-1, 1]), 0
        for k in range(int(long / .005)):
            if left <= 0: bend = -bend; turn = bend * r.uniform(.15, .65); left = r.integers(6, 18); g = np.cos(turn) * h + np.sin(turn) * np.cross(p, h)      # a new straight stretch, to the other side each time
            p = unit(p + g * .005); h = unit(h - p * (h @ p)); g = unit(g - p * (g @ p)); left -= 1; away = logo.query(p)[0]; out = max(out, away)
            if away < min(out * .8, CLEAR) or own and np.linalg.norm(np.array(own) - p, axis=1).min() < .15: break
            path.append(p)
        return path
    for k, p in K.items():
        E = outline.even(p, 4.); n = len(E); t = np.roll(E, -2, 0) - np.roll(E, 2, 0); t /= np.linalg.norm(t, axis=1)[:, None]; N = np.c_[t[:, 1], -t[:, 0]]; a, b = on(E - N * 6), on(E + N * 9)
        sharp = np.linalg.norm(np.roll(t, -4, 0) - np.roll(t, 4, 0), axis=1)                       # corners crack first
        for i in np.argsort(-sharp - .5 * r.random(n)):
            if any(np.linalg.norm(a[i] - q) < .33 for q in spots): continue
            h = b[i] - a[i]; go = unit(h - a[i] * (h @ a[i]))
            if not seen(unit(b[i] + go * .05)): continue                           # only cracks that visibly come out of the logo
            path = run(a[i], go, r.choice([.26, .42, .62]) * r.uniform(.9, 1.1)); m = len(path)
            if m * .005 < .16: continue                                             # no room here: the space between two pieces stays calm
            P += path; W += list(r.uniform(.0125, .0175) * (1 - np.arange(m) / m) ** .8 + .001); own += path; spots.append(a[i])
    return cKDTree(np.array(P)), np.array(W)


def core(d):
    """What glows inside: the liquid of the rift berry, round a smaller ball."""
    import bpy, cardboard; from render import picture; from liquid import pour, st, mix, CYAN, GREEN, CORE
    w = 1024 if cb.DRAFT else 3072; la, lo = np.meshgrid((np.arange(w // 2) + .5) / (w // 2) * np.pi - np.pi / 2, (np.arange(w) + .5) / w * 2 * np.pi - np.pi, indexing='ij'); q = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1) * 5.5
    A, B, low = pour(q, 60, .20, 1.), pour(q + 3, 80, .20, 1.05), pour(q + [-.02, .085, 0], 60, .20, 1.); c = mix(np.array([.002, .34, .46]), CYAN * .95, A); c = mix(c, GREEN * [.5, 1., 1.15], B * .25); c = mix(c, CORE, np.clip((A - low) * 1.6, 0, .8)); c = mix(c, np.array([.62, 1., 1.]), (A * B) ** 2 * .75) * [.5, .74, .86]; picture(np.clip(c, 0, 1), d + '/core.exr')
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=.982, location=(0, 0, 1)); o = bpy.context.object; o.name = 'core'; o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); m = bpy.data.materials.new('core'); m.use_nodes = True; t = m.node_tree; new, link = t.nodes.new, t.links.new; t.nodes.remove(t.nodes['Principled BSDF'])
    x, i, e, p, s = new('ShaderNodeTexCoord'), new('ShaderNodeTexEnvironment'), new('ShaderNodeEmission'), new('ShaderNodeLightPath'), new('ShaderNodeMapRange'); i.image = bpy.data.images.load(d + '/core.exr'); i.image.colorspace_settings.name = 'Non-Color'; link(x.outputs['Object'], i.inputs[0]); link(i.outputs[0], e.inputs[0]); s.inputs['To Min'].default_value, s.inputs['To Max'].default_value = GLOW, 1.12; link(p.outputs['Is Camera Ray'], s.inputs[0]); link(s.outputs[0], e.inputs[1]); link(e.outputs[0], t.nodes['Material Output'].inputs[0]); o.data.materials.append(m)      # the eye sees its true color, the walls of the cracks get more light


GLOW, EYE, CLEAR = 7., (0, -3.35, .22), .075                                   # EYE is the front view that the cracks are laid out for
CAMERA, SHIFT, SPIN = EYE, 0., (0, 0, 0)                                         # everything at zero: camera in front, globe not turned. SPIN is the turn of the globe in degrees round X, Y and Z
if __name__ == '__main__':
    cb.CRACKS = cracks()
    maps = cb.maps()
    import bpy, cardboard
    from mathutils import Euler, Matrix, Vector
    d = os.path.abspath(sys.argv[1]); os.makedirs(d, exist_ok=True); s = cb.studio(*maps, int(sys.argv[3]), int(sys.argv[4])); s.cycles.shading_system = True; cardboard.DEEP, cardboard.BEVEL = DEEP, EDGE; cardboard.blocks(d, wrap); core(d)
    turn = Euler(np.radians(SPIN)).to_matrix(); T = np.array(turn); low = min((((np.array([v.co for v in o.data.vertices]) - [0, 0, 1]) @ T.T)[:, 2].min() + 1 for o in bpy.data.objects if o.name[:2] in ('A_', 'B_', 'C_') and o.type == 'MESH')); bpy.data.objects['studio'].location.z = min(low, 0)      # the globe stands on the lower ends of the logo
    look = lambda o, at, to: (setattr(o, 'location', at), setattr(o, 'rotation_euler', (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()))
    k = bpy.data.objects['key']; look(k, (-4.4, -4.6, 5.4), (0, 0, 1)); k.data.size = k.data.size_y = .8; k.data.energy = 560; bpy.data.objects['fill'].data.energy = 45; bpy.data.objects['rim'].data.energy = 45
    s.world.node_tree.nodes['Background'].inputs[1].default_value = .20
    look(s.camera, CAMERA, (0, 0, 1.0)); s.camera.data.lens = 48; s.camera.data.shift_x = SHIFT                                     # close and low, so the ball looks huge
    bpy.context.view_layer.update(); at = Matrix.Translation((0, 0, 1)); room = at @ turn.inverted().to_4x4() @ at.inverted()
    for o in [bpy.data.objects[n] for n in ('studio', 'key', 'fill', 'rim')] + [s.camera]: o.matrix_world = room @ o.matrix_world      # the room turns the other way round the globe, because the berry shader works in the directions of the unturned globe
    s.render.filepath = os.path.abspath(sys.argv[2]); bpy.ops.render.render(write_still=True)
