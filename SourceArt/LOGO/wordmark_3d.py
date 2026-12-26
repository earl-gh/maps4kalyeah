# The eight KALYEAH wordmarks as thick painted letters on a jeepney board. python wordmark_3d.py NAME OUT.png WIDTH SAMPLES [THREADS]
# The letters come from wordmark_styles.py. Here they get depth, round edges, a board with steel trim and painted bands, and light wear on the edges. The background is transparent.
import sys, os, numpy as np
import wordmark_styles as S
from shapely import Polygon, MultiPolygon, affinity, unary_union, box
from shapely.ops import transform
N = {**S.NEON, 'night': (24, 20, 44), 'wine': (150, 16, 84), 'forest': (12, 118, 48), 'brick': (196, 62, 14), 'navy': (16, 30, 96), 'gold': (255, 184, 26), 'steel': None}
# arc: the word follows a shallow arc. How far the ends drop, and how much the uprights lean inward there, both as a part of half the width. Every letter keeps its height. lean: own lean of every letter in degrees
# bend: radius of the curve of the word, 0 is straight. deep: depth of the letters. art: painted bands on the board
LOOK = dict(
    rekta=dict(bend=0, deep=.25, ink=['night'], side='yellow', board=['lime', 'green'], art=('bands', ['yellow', 'forest'])),
    cut_in=dict(bend=7.5, deep=.32, ink=['yellow', 'orange', 'pink'], side='wine', board=['night'], art=('line', ['orange', 'pink'])),
    boxy=dict(bend=0, deep=.24, ink=['night'], side='sky', board=['orange'], art=('rays', ['gold']), plate='white'),
    squeezed=dict(bend=0, deep=.26, ink=['lime', 'green'], side='forest', board=['night'], art=('line', ['lime', 'green'])),
    playbill=dict(bend=7, deep=.26, ink=['red'], side='blue', board=['cream', 'yellow'], art=('line', ['red', 'blue'])),
    slant=dict(bend=0, deep=.30, ink=['yellow', 'orange'], side='red', board=['sky', 'blue'], art=('speed', ['white', 'yellow']), plate='night'),
    split=dict(bend=6.5, deep=.32, ink=['white', 'yellow'], hard=True, side=None, board=['pink', 'purple'], art=('rays', ['pink']), plate='night'),
    arch=dict(bend=0, arc=(.135, .062), lean=(0, -2.5, -5.5, 0, 7., 2., 0), camera=(4.2, 6.6), wide=1.36, deep=.34, ink=['white', 'yellow'], side='orange', board=['red'], art=('bands', ['yellow', 'blue']), plate='night'))


# camera: how far it is under the middle of the word, and in front of the board


def lin(c): c = np.array(c, float) / 255; return (*np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4), 1)
def polys(g): return [p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon' and p.area > 1e-4]


def render(name, out, width, samples, threads=0):
    import bpy; from mathutils import Vector
    L = LOOK[name]; R = L['bend']; flat = S.setting([affinity.skew(affinity.scale(g, L['wide'], 1, origin=(0, 0)), a, origin=(0, 0)) for g, a in zip(S.gothic(.232, .05, .8), L['lean'])], .060) if 'lean' in L else S.STYLES[name]['g'](); DROP, DIST = L.get('camera', (2.75, 4.35)); r = np.random.default_rng(3)
    half = unary_union(flat).bounds[2]; drop, inward = L.get('arc', (0, 0))
    def bend(g):
        if drop: return transform(lambda x, y: (np.asarray(x) * (1 - inward / half * np.asarray(y)), np.asarray(y) - drop * half * (np.asarray(x) / half) ** 2 + drop * half * .4), g.segmentize(.03))
        return transform(lambda x, y: ((R + np.asarray(y)) * np.sin(np.asarray(x) / R), (R + np.asarray(y)) * np.cos(np.asarray(x) / R) - R), g.segmentize(.03)) if R else g
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; k = s.cycles; k.samples = samples; k.use_denoising = True; k.denoiser = 'OPENIMAGEDENOISE'; k.max_bounces = 5; s.view_settings.view_transform = 'Standard'; s.render.film_transparent = True
    if threads: s.render.threads_mode = 'FIXED'; s.render.threads = threads

    def slab(g, z0, z1, round_, mat, tag):
        """A thick piece with round edges from a flat shape."""
        for p in polys(g.buffer(-round_, join_style='mitre', mitre_limit=1.6)):
            c = bpy.data.curves.new(tag, 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = (z1 - z0) / 2 - round_; c.bevel_depth = round_; c.bevel_resolution = 4
            for l in (p.exterior, *p.interiors): q = np.array(l.simplify(.0015).coords)[:-1]; sp = c.splines.new('POLY'); sp.points.add(len(q) - 1); sp.points.foreach_set('co', np.c_[q, 0 * q[:, 0], 1 + 0 * q[:, 0]].ravel()); sp.use_cyclic_u = True
            o = bpy.data.objects.new(tag, c); s.collection.objects.link(o); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.set_sharp_from_angle(angle=np.radians(40)); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
            a = me.attributes.new('up', 'FLOAT', 'POINT'); a.data.foreach_set('value', (np.hypot(v[:, 0], v[:, 1] + R) - R if R else v[:, 1] + (drop * half * ((v[:, 0] / half) ** 2 - .4) if drop else 0)).astype(np.float32)); me.materials.clear(); me.materials.append(mat); o = bpy.data.objects.new(tag, me); o.location.z = (z0 + z1) / 2; s.collection.objects.link(o)

    def coat(front, side=None, hard=False, lo=-.5, hi=.5, wear=.75, rough=.42):
        """Thick sign paint: a clean fade on the face, one darker color on the side, broad strokes, a light worn edge."""
        m = bpy.data.materials.new('paint'); m.use_nodes = True; T = m.node_tree; b = T.nodes['Principled BSDF']; new = T.nodes.new; link = T.links.new
        def math(op, a, c=None, clamp=False): n = new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp; [link(v, n.inputs[i]) if hasattr(v, 'node') else setattr(n.inputs[i], 'default_value', v) for i, v in enumerate((a, c)) if v is not None]; return n.outputs[0]
        def mix(f, a, c, kind='MIX'): n = new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = kind; [link(v, n.inputs[i]) if hasattr(v, 'node') else setattr(n.inputs[i], 'default_value', v) for i, v in ((0, f), (6, a), (7, c))]; return n.outputs[2]
        def noise(scale, stretch, detail=2.): n = new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; p = new('ShaderNodeMapping'); p.inputs['Scale'].default_value = stretch; link(tc.outputs['Object'], p.inputs[0]); link(p.outputs[0], n.inputs['Vector']); return n.outputs['Fac']
        tc = new('ShaderNodeTexCoord'); at = new('ShaderNodeAttribute'); at.attribute_name = 'up'; stroke = noise(2.2, (1.4, .55, 1.)); t = math('DIVIDE', math('SUBTRACT', at.outputs['Fac'], lo), hi - lo); t = math('ADD', t, math('MULTIPLY', math('SUBTRACT', stroke, .5), .05 if hard else .16)); ramp = new('ShaderNodeValToRGB'); e = ramp.color_ramp.elements; F = [lin(N[c]) for c in front[::-1]]
        while len(e) < len(F): e.new(.5)
        if len(F) == 1: e[0].color = e[1].color = F[0]
        else:
            for i, c in enumerate(F): e[i].position = (0, .49)[i] if hard else .08 + .84 * i / (len(F) - 1); e[i].color = c
        ramp.color_ramp.interpolation = 'CONSTANT' if hard else 'EASE'; link(t, ramp.inputs[0]); col = ramp.outputs[0]; geo = new('ShaderNodeNewGeometry'); z = new('ShaderNodeSeparateXYZ'); link(geo.outputs['Normal'], z.inputs[0]); face = math('MULTIPLY', math('SUBTRACT', z.outputs['Z'], .35), 4., True)
        bv = new('ShaderNodeBevel'); bv.samples = 4; bv.inputs['Radius'].default_value = .030; d = new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; link(bv.outputs[0], d.inputs[0]); link(geo.outputs['Normal'], d.inputs[1]); turn = math('MULTIPLY', math('MULTIPLY', z.outputs['Z'], math('SUBTRACT', 1.0, z.outputs['Z'])), 3.4, True)
        step = new('ShaderNodeValToRGB'); step.color_ramp.interpolation = 'LINEAR'; q = step.color_ramp.elements; q[0].position, q[1].position = .40, .60; q[0].color = (.86, .86, .88, 1); q[1].color = (1.05, 1.05, 1.03, 1); link(noise(3.1, (.7, 1.6, 1.)), step.inputs[0])
        under = mix(1., col, (.62, .42, .30, 1), 'MULTIPLY') if side is None else lin(N[side]) if N[side] else (.62, .66, .72, 1); body = mix(face, under, col); body = mix(1., body, step.outputs[0], 'MULTIPLY'); body = mix(math('MULTIPLY', turn, .42), body, (1, .97, .88, 1))
        if wear: spot = math('MULTIPLY', math('SUBTRACT', math('ADD', noise(5.5, (1, 1, 1), 5.), math('MULTIPLY', turn, .20)), .675), 40., True); body = mix(math('MULTIPLY', spot, wear), body, (.60, .55, .48, 1))
        link(body, b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
        if side and N[side] is None: g = math('SUBTRACT', 1., face); link(g, b.inputs['Metallic']); link(math('SUBTRACT', rough, math('MULTIPLY', g, .18)), b.inputs['Roughness'])
        return m
    def steel(): m = bpy.data.materials.new('steel'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.78, .81, .86, 1); b.inputs['Metallic'].default_value = 1.; b.inputs['Roughness'].default_value = .20; return m

    word = unary_union(flat); x0, y0, x1, y1 = word.bounds; edge = .075 if L.get('plate') else 0; pad = (.30 if name == 'rekta' else .22) + edge * .6; up = .26 if name == 'arch' else .17; side = pad + (.17 if name == 'arch' else 0); B = box(x0 - side, y0 - pad, x1 + side, y1 + pad + up)      # seen from below, the thick letters rise on the board, so it is taller at the top
    w = x1 + pad
    if name == 'slant': B = affinity.skew(B, 12, origin=(0, 0))
    B = B.buffer(-.09).buffer(.09); inner = B.buffer(-.055); metal = steel(); slab(bend(B), -.10, 0, .015, coat(L['board'], lo=y0 - pad, hi=y1 + pad + up, wear=.25), 'board'); kind, colors = L['art']; art = []
    if kind == 'line': art = [B.buffer(-.075 - i * .042).difference(B.buffer(-.100 - i * .042)) for i in range(len(colors))]
    elif kind == 'bands': art = [box(-9, y0 - pad + .06 + i * .085, 9, y0 - pad + .115 + i * .085).union(box(-9, y1 + pad + up - .115 - i * .085, 9, y1 + pad + up - .06 - i * .085)) for i in range(len(colors))] if name != 'arch' else [B.buffer(-.075 - i * .05).difference(B.buffer(-.11 - i * .05)) for i in range(2)]
    elif kind == 'rays': c = (0, y0 - pad - .5); a = np.radians(np.linspace(0, 180, 27)); art = [unary_union([Polygon([c, (c[0] + 9 * np.cos(p), c[1] + 9 * np.sin(p)), (c[0] + 9 * np.cos(q), c[1] + 9 * np.sin(q))]) for p, q in zip(a[1:-1:2], a[2::2])])]
    elif kind == 'speed': art = [unary_union([affinity.skew(box(-9, y, 9, y + t), 0) for y, t in v]) for v in ([(y1 + .17, .035), (y0 - .10, .035)], [(y1 + .235, .025), (y0 - .16, .025)])]
    for g, c in zip(art, colors): slab(bend(g.intersection(inner)), -.012, .012, .004, coat([c], wear=.35), 'art')
    slab(bend(B.buffer(.030).buffer(0).difference(inner)), -.12, .050, .022, metal, 'trim')
    ring = B.buffer(-.012).exterior; n = int(ring.length / .62)
    for i in range(n):
        p = ring.interpolate((i + .5) / n, normalized=True); p = bend(p.buffer(.017)).centroid; bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=.019, location=(p.x, p.y, .050)); q = bpy.context.object; q.scale.z = .6; q.data.materials.append(metal); bpy.ops.object.shade_smooth()
    lift = .02; deep = L['deep']
    if L.get('plate'): seen = unary_union([word, *[affinity.translate(word, 0, v) for v in (.07, .14, .20)]]) if name == 'arch' else word; solid = seen.buffer(edge, join_style='mitre', mitre_limit=1.8).buffer(.13, join_style='mitre', mitre_limit=1.5).buffer(-.13, join_style='mitre', mitre_limit=1.5); slab(bend(unary_union([Polygon(p.exterior) for p in polys(solid)]).buffer(-.03).buffer(.03)), .0, .085, .018, coat([L['plate']], wear=.2, rough=.65), 'plate'); lift = .07
    m = coat(L['ink'], L['side'], L.get('hard', False), y0, y1, rough=.62 if L['ink'] == ['night'] else .42)
    for g in flat: slab(bend(g.buffer(-.012).buffer(.020).buffer(-.008)), lift, lift + deep, .024, m, 'letter')

    W = bpy.data.worlds.new('w'); s.world = W; W.use_nodes = True; T = W.node_tree; bg = T.nodes['Background']; c = T.nodes.new('ShaderNodeTexCoord'); z = T.nodes.new('ShaderNodeSeparateXYZ'); ramp = T.nodes.new('ShaderNodeValToRGB'); T.links.new(c.outputs['Generated'], z.inputs[0]); a = T.nodes.new('ShaderNodeMapRange'); a.inputs[1].default_value = -1; T.links.new(z.outputs['Y'], a.inputs[0]); T.links.new(a.outputs[0], ramp.inputs[0]); T.links.new(ramp.outputs[0], bg.inputs[0]); e = ramp.color_ramp.elements; e[0].color = (.10, .08, .10, 1); e[1].color = (.85, .95, 1, 1); q = e.new(.47); q.color = (.22, .20, .26, 1); q = e.new(.53); q.color = (.80, .72, .62, 1); bg.inputs[1].default_value = .62
    from render import lamp
    far = 1.7 if name == 'arch' else 1.; lamp('key', (-3.2 * far, 4.4 * far, 5.2 * far), (0, 0, 0), (1.3 * far, 1.3 * far), 400 * far ** 2 * (.86 if far > 1 else 1), (1, .95, .86)); lamp('front', (2.5, 1.0, 8.0), (0, 0, 0), (5, 3), 125, (1, .98, .95)); lamp('low', (3.5, -4.5, 2.2), (0, 0, 0), (4, 2.4), 170, (1, .93, .88))
    # one point perspective: the camera looks straight at the wall from under the word and only the lens is shifted up. So the faces stay true, every letter shows its underside,
    # letters on the left show their right side and letters on the right their left side
    e = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(e); s.camera = e; e.location = (0, -DROP, DIST); see = []
    for g, z in ((bend(B.buffer(.04)), -.12), (bend(B.buffer(.04)), .05), (bend(word), lift + deep)): q = np.concatenate([np.array(p.exterior.coords) for p in polys(g)]); see.append(np.c_[q[:, 0], q[:, 1] + DROP] / (DIST - z))
    see = np.concatenate(see); a, b = see.min(0), see.max(0); wide = (b[0] - a[0]) * 1.05; high = (b[1] - a[1]) + (b[0] - a[0]) * .05; e.data.sensor_fit = 'HORIZONTAL'; e.data.lens = e.data.sensor_width / wide; e.data.shift_x, e.data.shift_y = (a + b) / 2 / wide; s.render.resolution_x = width; s.render.resolution_y = int(width * high / wide)
    s.render.image_settings.color_mode = 'RGBA'; s.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)


if __name__ == '__main__': render(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]) if len(sys.argv) > 5 else 0)
