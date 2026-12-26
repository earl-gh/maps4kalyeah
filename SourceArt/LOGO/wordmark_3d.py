# The eight KALYEAH wordmarks as thick painted letters on a jeepney board. python wordmark_3d.py NAME OUT.png WIDTH SAMPLES [THREADS]
# The letters come from wordmark_styles.py. Here they get depth, round edges, a board with steel trim and painted bands, and light wear on the edges. The background is transparent.
import sys, os, numpy as np
import wordmark_styles as S
from shapely import LineString, MultiPolygon, Polygon, affinity, unary_union, box
from shapely.ops import transform
N = {**S.NEON, 'night': (24, 20, 44), 'wine': (150, 16, 84), 'forest': (12, 118, 48), 'brick': (196, 62, 14), 'navy': (16, 30, 96), 'gold': (255, 184, 26), 'steel': None, 'berry': (20, 190, 232), 'stone': (243, 238, 229), 'sun': (255, 194, 12)}
# arc: how far the ends of the word drop, and how much the uprights lean inward there, both as a part of half the width. grow: how much taller the word is at its ends than in the middle.
# The height changes in one smooth curve through every letter, so the lower edge is one clean arch. even: the stroke of every letter, the same for small and big ones. card: the board is corrugated cardboard
# bend: radius of the curve of the word, 0 is straight. deep: depth of the letters. art: painted bands on the board
LOOK = dict(
    rekta=dict(bend=0, deep=.25, ink=['night'], side='yellow', board=['lime', 'green'], art=('bands', ['yellow', 'forest'])),
    cut_in=dict(bend=7.5, deep=.32, ink=['yellow', 'orange', 'pink'], side='wine', board=['night'], art=('line', ['orange', 'pink'])),
    boxy=dict(bend=0, deep=.24, ink=['night'], side='sky', board=['orange'], art=('rays', ['gold']), plate='white'),
    squeezed=dict(bend=0, deep=.26, ink=['lime', 'green'], side='forest', board=['night'], art=('line', ['lime', 'green'])),
    playbill=dict(bend=7, deep=.26, ink=['red'], side='blue', board=['cream', 'yellow'], art=('line', ['red', 'blue'])),
    slant=dict(bend=0, deep=.30, ink=['yellow', 'orange'], side='red', board=['sky', 'blue'], art=('speed', ['white', 'yellow']), plate='night'),
    split=dict(bend=6.5, deep=.32, ink=['white', 'yellow'], hard=True, side=None, board=['pink', 'purple'], art=('rays', ['pink']), plate='night'),
    arch=dict(bend=0, arc=(0, 0), grow=.46, even=.40, camera=(4.2, 6.6), round=.040, deep=.38, inks=['stone'] * 3 + ['sun'] * 5, ink=['stone'], side='berry', card=True))
LOOK['arch_up'] = {**LOOK['arch'], 'arc': (.088, .055), 'grow': .30, 'rise': 0}      # the same word on one arc that rises in the middle, both edges curve the same way
LOOK['locked'] = {**LOOK['arch_up'], 'locked': True, 'dark': .42}      # the same arc with the letters locked into one block


# camera: how far it is under the middle of the word, and in front of the board


def lin(c): c = np.array(c, float) / 255; return (*np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4), 1)
def polys(g): return [p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon' and p.area > 1e-4]


def even(T):
    """KALYEAH! with one stroke for all. T is the width of every stem, whatever the size of the letter. The level bars get thinner numbers in tall letters, because the height is stretched later."""
    import wordmark as W
    from functools import partial
    brush, join, bar = partial(W.brush, slim=.05), W.join, W.bar
    def A(w, y, b): legs = [brush((q, 0), (v, 1), T, T * .88, flare=(.012, .006)) for q, v in ((T * .54, w / 2 - .045), (w - T * .54, w / 2 + .045))]; return join(unary_union([*legs, Polygon([(w * .28, y), (w * .72, y + .006), (w * .66, y + b), (w * .34, y + b - .006)])]), .010)
    def stem(x): return brush((x + T / 2, 0), (x + T / 2, 1), T, flare=(.010, .010))
    L = join(unary_union([stem(0), bar(.2, .74, 0, .265, low=False)])); c = .545
    Y = join(unary_union([brush((c, 0), (c, .44), T, flare=(.012, 0), slim=.02), *[brush((c, .30), (v, 1), T * 1.04, T, flare=(0, .010), slim=.03) for v in (T * .5, 2 * c - T * .5)]]), .016)
    E = join(unary_union([stem(0), bar(.2, .75, .765, 1, up=False), bar(.2, .70, .392, .608), bar(.2, .77, 0, .235, low=False)]), .010)
    H = join(unary_union([stem(0), stem(T + .20), box(.2, .40, T + .3, .605)]), .012)
    old, S0, st0 = W.brush, W.S, W.stem; W.S = T * 1.03 / 1.58; W.stem = lambda x: W.brush((x + W.S / 2, 0), (x + W.S / 2, 1), W.S); W.brush = lambda p, q, w0, w1=None, slim=.05, flare=(.010, .010): old(p, q, w0, w1, slim, flare)
    try: K = affinity.scale(W.K(), 1.58, 1, origin=(0, 0))
    finally: W.S, W.brush, W.stem = S0, old, st0
    t = np.linspace(0, 1, 60); w = T * (.60 - .16 * t) - .012 * np.sin(np.pi * t); y = 1 - .665 * t; mark = MultiPolygon([Polygon(np.r_[np.c_[-w, y], np.c_[w, y][::-1]]), Polygon([(-T * .49, .245), (T * .49, .245), (T * .52, 0), (-T * .52, 0)])])
    return [K, A(1.07, .155, .195), L, Y, E, A(1.07, .155, .195), H, mark]


def locked(g=.050, T=.40):
    """KALYEAH! as one locked block. Neighbors share one slanted edge, so the same narrow gap runs between all of them. Only straight cuts, no flares: one idea, few shapes."""
    P = lambda *p: Polygon(p); foot = .93; x = foot + g / 2
    # K of the coin with clean cuts: the half slingshot is one curve, the stem and the leg keep one gap from it
    t = np.linspace(0, 1, 90)[:, None]; a, b, c, d = (np.array(v) for v in ((0., .37), (.38, .45), (.53, .60), (.75, 1.))); m = (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t ** 2 * (1 - t) * c + t ** 3 * d; n = np.gradient(m, axis=0); n = np.r_[[n[0]], n, [n[-1]]]; m = np.r_[[m[0] - n[0] / np.hypot(*n[0]) * .5], m, [m[-1] + n[-1] / np.hypot(*n[-1]) * .5]]
    v = np.c_[-n[:, 1], n[:, 0]] / np.hypot(*n.T)[:, None] * np.linspace(.125, .185, len(m))[:, None]; hi, lo = m + v, m - v; under = Polygon(np.r_[hi, [(4, hi[-1, 1]), (4, -2), (-2, -2), (-2, hi[0, 1])]]).buffer(0); page = box(0, 0, 4, 1); body = unary_union([Polygon(np.r_[hi, lo[::-1]]).buffer(0), box(0, 0, T, .5)]).intersection(under).intersection(page)
    leg = P((T, 0), (foot, 0), (.70, .66), (T, .8)).difference(body.buffer(g, join_style='mitre')); K = MultiPolygon([max(polys(q), key=lambda p: p.area) for q in (box(0, 0, T, 1).difference(under.buffer(g, join_style='mitre')), body, max(polys(leg), key=lambda p: -p.centroid.y))])
    A = lambda: P((.20, 1), (.80, 1), (1.02, 0), (0, 0)).difference(unary_union([P((.41, 0), (.445, .15), (.575, .15), (.61, 0)), P((.455, .36), (.565, .36), (.51, .60))]))
    a = affinity.translate(A(), x); q = x + .80; b = x + 1.02                                                     # the right edge of A is the left edge of L
    L = P((q, 1), (q + .41, 1), (b + .335, .275), (b + .72, .275), (b + .72, 0), (b, 0)); y = b + .72; c = y + T / 2 + .005
    Y = P((c - .56, 1), (c - .13, 1), (c, .655), (c + .13, 1), (c + .56, 1), (c + T / 2, .40), (c + T / 2, 0), (c - T / 2, 0), (c - T / 2, .40)); e = c + .56; w = .82
    edge = lambda v, h: (e + v + (w - v) * .0 + (-.17 + (.17) * h), h)
    E = P((e, 1), (e + w, 1), (e + w - .22, 0), (e - .17, 0)).difference(unary_union([P((e + .41 - .17 * (1 - v), v), (e + 2, v), (e + 2, u), (e + .41 - .17 * (1 - u), u)) for v, u in ((.245, .385), (.615, .755))])); z = e + w - .22 + 0
    a2 = affinity.translate(A(), e + w - .20 - .02); z = e + w - .22; r_ = z + .80; v = z + 1.02
    H = P((r_, 1), (r_ + 1.10, 1), (r_ + 1.10, 0), (v, 0)).difference(unary_union([P((r_ + .41, 2), (r_ + .70, 2), (r_ + .70, .61), (r_ + .41 + .22 * .39, .61), (r_ + .41, 1)), P((v + .37, -1), (r_ + .70, -1), (r_ + .70, .39), (r_ + .41 + .22 * .61, .39), (v + .37, 0))])); m = r_ + 1.10
    mark = MultiPolygon([P((m, 1), (m + .50, 1), (m + .43, .315), (m, .315)), P((m, .265), (m + .425, .265), (m + .40, 0), (m, 0))])
    out = [K] + [p.buffer(-g / 2, join_style='mitre') for p in (a, L, Y, E, a2, H)] + [MultiPolygon([p.buffer(-g / 2 * .5, join_style='mitre') for p in mark.geoms])]
    out[-1] = affinity.translate(out[-1], g / 4); x0, _, x1, _ = unary_union(out).bounds; return [affinity.translate(p, -(x0 + x1) / 2, -.5) for p in out]


def render(name, out, width, samples, threads=0):
    import bpy; from mathutils import Vector
    L = LOOK[name]; R = L['bend']; flat = locked() if L.get('locked') else S.setting(even(L['even']), .038) if 'even' in L else S.STYLES[name]['g'](); DROP, DIST = L.get('camera', (2.75, 4.35)); r = np.random.default_rng(3)
    low, half, high = [unary_union(flat).bounds[i] for i in (1, 2, 3)]; drop, inward = L.get('arc', (0, 0)); grow = L.get('grow', 0)
    k_ = half / 2.75 if L.get('card') else 1.; DROP, DIST = DROP * k_, DIST * k_; mid = flat[3].centroid.x                      # Y is the smallest letter, the size grows from there to both ends
    def top(x): return high - drop * half * (x / half) ** 2 + (tall(x) - 1) * (high - low) * L.get('rise', .5) + .30      # the letters share one middle line and grow up and down from it
    def tall(x): return 1 + grow * np.abs(np.where(x < mid, (mid - x) / (mid + half), (x - mid) / (half - mid))) ** 1.8
    def bend(g):
        if grow: return transform(lambda x, y: (np.asarray(x) * (1 - inward / half * np.asarray(y)), top(np.asarray(x)) - (high - np.asarray(y)) * np.where(np.asarray(y) > high, 1, tall(np.asarray(x)))), g.segmentize(.03))
        return transform(lambda x, y: ((R + np.asarray(y)) * np.sin(np.asarray(x) / R), (R + np.asarray(y)) * np.cos(np.asarray(x) / R) - R), g.segmentize(.03)) if R else g
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; k = s.cycles; k.samples = samples; k.use_denoising = True; k.denoiser = 'OPENIMAGEDENOISE'; k.max_bounces = 5; s.view_settings.view_transform = 'Standard'; s.render.film_transparent = True
    if threads: s.render.threads_mode = 'FIXED'; s.render.threads = threads

    def slab(g, z0, z1, round_, mat, tag):
        """A thick piece with round edges from a flat shape."""
        for p in polys(g.buffer(-round_, join_style='mitre', mitre_limit=1.6)):
            c = bpy.data.curves.new(tag, 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = (z1 - z0) / 2 - round_; c.bevel_depth = round_; c.bevel_resolution = 4
            for l in (p.exterior, *p.interiors): q = np.array(l.simplify(.0015).coords)[:-1]; sp = c.splines.new('POLY'); sp.points.add(len(q) - 1); sp.points.foreach_set('co', np.c_[q, 0 * q[:, 0], 1 + 0 * q[:, 0]].ravel()); sp.use_cyclic_u = True
            o = bpy.data.objects.new(tag, c); s.collection.objects.link(o); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.set_sharp_from_angle(angle=np.radians(40)); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
            a = me.attributes.new('up', 'FLOAT', 'POINT'); a.data.foreach_set('value', (np.hypot(v[:, 0], v[:, 1] + R) - R if R else high - (top(v[:, 0]) - v[:, 1]) / tall(v[:, 0]) if grow else v[:, 1]).astype(np.float32)); me.materials.clear(); me.materials.append(mat); o = bpy.data.objects.new(tag, me); o.location.z = (z0 + z1) / 2; s.collection.objects.link(o)

    def coat(front, side=None, hard=False, lo=-.5, hi=.5, wear=.75, rough=.42):
        """Thick sign paint: a clean fade on the face, one darker color on the side, broad strokes, a light worn edge."""
        m = bpy.data.materials.new('paint'); m.use_nodes = True; T = m.node_tree; b = T.nodes['Principled BSDF']; new = T.nodes.new; link = T.links.new
        def math(op, a, c=None, clamp=False): n = new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp; [link(v, n.inputs[i]) if hasattr(v, 'node') else setattr(n.inputs[i], 'default_value', v) for i, v in enumerate((a, c)) if v is not None]; return n.outputs[0]
        def mix(f, a, c, kind='MIX'): n = new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = kind; [link(v, n.inputs[i]) if hasattr(v, 'node') else setattr(n.inputs[i], 'default_value', v) for i, v in ((0, f), (6, a), (7, c))]; return n.outputs[2]
        def noise(scale, stretch, detail=2.): n = new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; p = new('ShaderNodeMapping'); p.inputs['Scale'].default_value = stretch; link(tc.outputs['Object'], p.inputs[0]); link(p.outputs[0], n.inputs['Vector']); return n.outputs['Fac']
        tc = new('ShaderNodeTexCoord'); at = new('ShaderNodeAttribute'); at.attribute_name = 'up'; stroke = noise(2.2, (1.4, .55, 1.)); t = math('DIVIDE', math('SUBTRACT', at.outputs['Fac'], lo), hi - lo); t = math('ADD', t, math('MULTIPLY', math('SUBTRACT', stroke, .5), .05)); ramp = new('ShaderNodeValToRGB'); e = ramp.color_ramp.elements; F = [lin(N[c]) for c in front[::-1]]
        while len(e) < len(F): e.new(.5)
        if len(F) == 1: e[0].color = e[1].color = F[0]
        else:
            for i, c in enumerate(F): e[i].position = (0, .49)[i] if hard else .08 + .84 * i / (len(F) - 1); e[i].color = c
        ramp.color_ramp.interpolation = 'CONSTANT' if hard else 'EASE'; link(t, ramp.inputs[0]); col = ramp.outputs[0]; geo = new('ShaderNodeNewGeometry'); z = new('ShaderNodeSeparateXYZ'); link(geo.outputs['Normal'], z.inputs[0]); face = math('MULTIPLY', math('SUBTRACT', z.outputs['Z'], .35), 4., True)
        bv = new('ShaderNodeBevel'); bv.samples = 4; bv.inputs['Radius'].default_value = .030; d = new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; link(bv.outputs[0], d.inputs[0]); link(geo.outputs['Normal'], d.inputs[1]); turn = math('MULTIPLY', math('MULTIPLY', z.outputs['Z'], math('SUBTRACT', 1.0, z.outputs['Z'])), 3.4, True)
        step = new('ShaderNodeValToRGB'); step.color_ramp.interpolation = 'LINEAR'; q = step.color_ramp.elements; q[0].position, q[1].position = .40, .60; q[0].color = (.95, .95, .955, 1); q[1].color = (1.02, 1.02, 1.01, 1); link(noise(3.1, (.7, 1.6, 1.)), step.inputs[0])
        if front[0] in ('stone', 'sun'):      # painted stone: one color, a few broad worn patches, soft uneven surface
            white = front[0] == 'stone'; patch = new('ShaderNodeMapRange'); patch.interpolation_type = 'SMOOTHSTEP'; link(noise(1.9, (1, 1.2, 1), 3.), patch.inputs[0]); patch.inputs[1].default_value = .52; patch.inputs[2].default_value = .70; col = mix(math('MULTIPLY', patch.outputs[0], .55), col, lin((226, 216, 200) if white else (246, 172, 6)))
            rub = math('MULTIPLY', math('SUBTRACT', math('MULTIPLY', noise(1.3, (1, 1, 1), 2.), noise(9., (1, 1.3, 1), 4.)), .372), 14., True); col = mix(math('MULTIPLY', rub, .50), col, lin((204, 190, 168) if white else (255, 222, 120)))
            bump = new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .22; bump.inputs['Distance'].default_value = .03; link(noise(5., (1, 1, 1), 3.), bump.inputs['Height']); link(bump.outputs[0], b.inputs['Normal'])
        under = mix(1., col, (.62, .42, .30, 1), 'MULTIPLY') if side is None else lin(N[side]) if N[side] else (.62, .66, .72, 1); body = mix(face, under, col); body = mix(1., body, step.outputs[0], 'MULTIPLY'); body = mix(math('MULTIPLY', turn, .42), body, (1, .80, .28, 1) if front[0] == 'sun' else (1, .97, .88, 1))
        if wear: spot = math('MULTIPLY', math('SUBTRACT', math('ADD', noise(5.5, (1, 1, 1), 5.), math('MULTIPLY', turn, .20)), .69 if L.get('card') else .675), 40., True); body = mix(math('MULTIPLY', math('MULTIPLY', spot, wear), face if side == 'berry' else 1.), body, (.88, .76, .52, 1) if front[0] == 'sun' else (.60, .55, .48, 1))
        link(body, b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
        if side == 'berry':      # the sides are the rift berry: clear cyan liquid with soft silk folds and pale glowing hearts. The eye sees its true color, the cardboard gets more light from it
            def blur(scale, stretch, bend_): n = new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 1.; n.inputs['Distortion'].default_value = bend_; p = new('ShaderNodeMapping'); p.inputs['Scale'].default_value = stretch; link(tc.outputs['Object'], p.inputs[0]); link(p.outputs[0], n.inputs['Vector']); return n.outputs['Fac']
            def soft(v, a, c): n = new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; link(v, n.inputs[0]); n.inputs[1].default_value = a; n.inputs[2].default_value = c; return n.outputs[0]
            xyz = new('ShaderNodeSeparateXYZ'); link(tc.outputs['Object'], xyz.inputs[0])
            silk = soft(blur(1.9, (.8, 1.5, 2.6), 1.6), .30, .70); down = math('SUBTRACT', .5, math('DIVIDE', xyz.outputs['Z'], L['deep']))              # 0 at the face, 1 at the cardboard
            down = math('ADD', down, math('MULTIPLY', math('MULTIPLY', math('SUBTRACT', silk, .5), .34), soft(down, .05, .5)))                          # the folds of the berry reach up into the color of the text, so there is no straight line between them
            blend = new('ShaderNodeValToRGB'); blend.color_ramp.interpolation = 'B_SPLINE'; q = blend.color_ramp.elements; stops = [(0, (176, 166, 154)), (.18, (190, 184, 174)), (.36, (178, 208, 208)), (.54, (130, 218, 228)), (.74, (44, 200, 230)), (1, (16, 184, 222))] if front[0] == 'stone' else [(0, (196, 118, 0)), (.18, (216, 142, 10)), (.36, (232, 190, 96)), (.54, (166, 226, 212)), (.74, (48, 204, 230)), (1, (16, 184, 222))]
            while len(q) < len(stops): q.new(.5)
            for e_, (p, c) in zip(q, stops): e_.position = p; e_.color = lin(c)
            link(down, blend.inputs[0]); deep_ = soft(down, .30, .95); lit = mix(math('MULTIPLY', math('MULTIPLY', silk, deep_), .60), blend.outputs[0], lin((150, 246, 252)))
            path = new('ShaderNodeLightPath'); power = math('ADD', math('MULTIPLY', path.outputs['Is Camera Ray'], .20), .60); off = math('SUBTRACT', 1., face); link(lit, b.inputs['Emission Color']); link(math('MULTIPLY', off, math('ADD', .26, math('MULTIPLY', deep_, math('SUBTRACT', power, .26)))), b.inputs['Emission Strength']); body = mix(off, body, lit); link(body, b.inputs['Base Color'])
        if side and N[side] is None: g = math('SUBTRACT', 1., face); link(g, b.inputs['Metallic']); link(math('SUBTRACT', rough, math('MULTIPLY', g, .18)), b.inputs['Roughness'])
        return m
    def card(inside=False, pale=False):
        """Painted cardboard: warm brown in clean broad tones, faint stripes of the wave, a few creases and pale worn edges."""
        m = bpy.data.materials.new('card'); m.use_nodes = True; T = m.node_tree; b = T.nodes['Principled BSDF']; new = T.nodes.new; link = T.links.new; tc = new('ShaderNodeTexCoord'); xyz = new('ShaderNodeSeparateXYZ'); link(tc.outputs['Object'], xyz.inputs[0]); geo = new('ShaderNodeNewGeometry'); up = new('ShaderNodeSeparateXYZ'); link(geo.outputs['Normal'], up.inputs[0])
        def math(op, *v): n = new('ShaderNodeMath'); n.operation = op; [link(c, n.inputs[i]) if hasattr(c, 'node') else setattr(n.inputs[i], 'default_value', c) for i, c in enumerate(v)]; return n.outputs[0]
        def noise(scale, stretch, detail=2.): n = new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; p = new('ShaderNodeMapping'); p.inputs['Scale'].default_value = stretch; link(tc.outputs['Object'], p.inputs[0]); link(p.outputs[0], n.inputs['Vector']); return n.outputs['Fac']
        def tint(f, a, c): n = new('ShaderNodeMix'); n.data_type = 'RGBA'; [link(v, n.inputs[i]) if hasattr(v, 'node') else setattr(n.inputs[i], 'default_value', v) for i, v in ((0, f), (6, a), (7, c))]; return n.outputs[2]
        def soft(v, a, c): n = new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; link(v, n.inputs[0]); n.inputs[1].default_value = a; n.inputs[2].default_value = c; return n.outputs[0]
        base, dark, light = (lin(v) for v in ((196, 126, 66), (172, 104, 50), (232, 176, 112)))
        if pale: base, dark = light, lin((206, 150, 94))
        if L.get('dark'): base, dark, light = ((*(v * L['dark'] for v in c[:3]), 1) for c in (base, dark, light))
        if inside: base, dark = lin((178, 116, 66)), lin((150, 90, 48))
        col = tint(soft(noise(1.1, (1, 1.3, 1)), .40, .62), dark, base)
        if not inside and not pale:
            rib = math('MULTIPLY', soft(math('SINE', math('MULTIPLY', xyz.outputs['X'], 2 * np.pi / .150)), -.2, 1), .05); col = tint(rib, col, light); wob = math('MULTIPLY', math('SUBTRACT', noise(1.2, (1, 1, 1)), .5), .05)
            for x, tilt in ((-1.74 * k_, .03), (1.86 * k_, -.04)):
                q = math('ADD', math('SUBTRACT', xyz.outputs['X'], x), math('ADD', wob, math('MULTIPLY', xyz.outputs['Y'], tilt))); line = math('SUBTRACT', 1., soft(math('ABSOLUTE', q), .004, .016)); glow = math('SUBTRACT', 1., soft(math('ABSOLUTE', math('SUBTRACT', q, .020)), .004, .020)); col = tint(math('MULTIPLY', glow, .55), col, light); col = tint(math('MULTIPLY', line, .60), col, lin((112, 62, 30)))
            z = up.outputs['Z']; turn = math('MULTIPLY', math('MULTIPLY', z, math('SUBTRACT', 1., z)), 3.); col = tint(math('MINIMUM', math('MAXIMUM', turn, 0.), .8), col, light)
        link(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .75; b.inputs['Specular IOR Level'].default_value = .2; return m
    def steel(): m = bpy.data.materials.new('steel'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.78, .81, .86, 1); b.inputs['Metallic'].default_value = 1.; b.inputs['Roughness'].default_value = .20; return m

    word = unary_union(flat); x0, y0, x1, y1 = word.bounds; edge = .075 if L.get('plate') else 0; pad = (.30 if name == 'rekta' else .22) + edge * .6; up = .26 if L.get('card') else .17; side = pad + (.17 if L.get('card') else 0); B = box(x0 - side, y0 - pad, x1 + side, y1 + pad + up)      # seen from below, the thick letters rise on the board, so it is taller at the top
    if L.get('card'):
        lift, deep = -.01, L['deep']; a, b, c, d = x0 - .28, y0 - .27, x1 + .28, y1 + .52                                  # cut by hand from one thick sheet, with a few steps in the outline
        B = Polygon([(a + .02, b + .20), (a + .17, b), (-1.55 * k_, b + .03), (-1.52 * k_, b - .055), (.55 * k_, b - .05), (.60 * k_, b + .02), (c - .30, b), (c, b + .17), (c - .03, .10), (c + .05, .13), (c + .02, d - .16), (c - .20, d - .02), (1.62 * k_, d + .01), (1.58 * k_, d - .07), (-.35 * k_, d - .05), (-.40 * k_, d + .05), (-1.95 * k_, d + .04), (-2.0 * k_, d - .04), (a + .12, d - .02), (a - .02, d - .20), (a + .02, -.05), (a - .05, -.08)])
        def tear(P, seed): q = np.random.default_rng(seed); l = Polygon(P).exterior.segmentize(.045); return Polygon(np.array(l.coords)[:-1] + q.normal(0, .010, (len(l.coords) - 1, 2))).buffer(0)
        paper, inside, torn = card(), card(True), card(pale=True); T = .018                                                 # one paper

        def board(g, z0, walls, wall, pitch, rip=None):
            """Corrugated cardboard: papers with a wave between them. Where the front paper is ripped off, the wave shows."""
            sheet = bend(g); face = g.difference(rip) if rip else g; slab(bend(face), z0 - T, z0, .005, paper, 'front'); slab(sheet, z0 - walls * wall - T, z0 - walls * wall, .005, paper, 'back')
            if rip: slab(bend(g.difference(rip.buffer(-.022))), z0 - T * 1.6, z0 - T, .002, torn, 'torn')
            for i in range(walls):
                if i: slab(sheet, z0 - i * wall - T, z0 - i * wall, .005, inside, 'middle')
                u = np.arange(sheet.bounds[0] + .10, sheet.bounds[2] - .10, pitch / 26); z = z0 - wall * (i + .5) - T / 2 + (wall / 2 - T * .95) * np.sin(2 * np.pi * u / pitch + 2.1 * i + .25 * np.sin(u * 3.1)); t = np.c_[np.gradient(u), np.gradient(z)]; t /= np.linalg.norm(t, axis=1)[:, None]; e = np.array([(lambda g: (g[1], g[3]))(sheet.intersection(LineString([(v, -9), (v, 9)])).bounds) for v in u]); e = e + [.006, -.006]; rows = []
                for k, w in ((1, 0), (1, 1), (-1, 1), (-1, 0)): rows.append(np.c_[u - k * t[:, 1] * T / 2, e[:, w], z + k * t[:, 0] * T / 2])
                n = len(u); I = np.arange(4 * n).reshape(4, n); F = np.concatenate([np.stack([I[q][:-1], I[q][1:], I[(q + 1) % 4][1:], I[(q + 1) % 4][:-1]], -1) for q in range(4)]); shape(np.concatenate(rows), F, inside, 'wave')

        def shape(V, F, mat, tag): me = bpy.data.meshes.new(tag); me.from_pydata(V.tolist(), [], F.tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.set_sharp_from_angle(angle=.7); me.materials.append(mat); s.collection.objects.link(bpy.data.objects.new(tag, me))

        def tape(x, y, path, wide, turn, seed):
            """A strip of tape that follows the board: path is a list of (way into the board, height). It bends round over every edge and is torn at both ends."""
            p, q = (np.array(bend(LineString([(x - .1, y), (x + .1, y)])).interpolate(v, normalized=True).coords[0]) for v in (.499, .501)); t = (q - p) / np.linalg.norm(q - p); c, w = np.cos(turn), np.sin(turn); t = np.array((c * t[0] - w * t[1], w * t[0] + c * t[1])); n = np.array((-t[1], t[0])); g = LineString(path); g = np.array(g.buffer(.0).coords if g.is_empty else [g.interpolate(v).coords[0] for v in np.linspace(0, g.length, 70)])
            for _ in range(2): g[1:-1] = (g[:-2] + 2 * g[1:-1] + g[2:]) / 4
            m = 25; v = np.linspace(-.5, .5, m); rnd = np.random.default_rng(seed); ends = rnd.normal(0, .010, (2, m)); a = np.linspace(0, 1, 70); V = []
            for k in range(70): h = g[k, 0] + ends[0] * max(0, 1 - a[k] * 9) + ends[1] * (max(0, 1 - (1 - a[k]) * 9) if abs(g[-1, 1] - g[-2, 1]) < .002 else 0); d_ = g[k, 1] + ends[1] * (max(0, 1 - (1 - a[k]) * 9) if abs(g[-1, 1] - g[-2, 1]) >= .002 else 0); V.append(np.c_[p + v[:, None] * wide * t + (h * np.ones(m))[:, None] * n, d_ * np.ones(m)])
            I = np.arange(70 * m).reshape(70, m); F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); shape(np.concatenate(V), F, sticky, 'tape')
        sticky = bpy.data.materials.new('tape'); sticky.use_nodes = True; q = sticky.node_tree.nodes['Principled BSDF']; q.inputs['Base Color'].default_value = lin((226, 190, 136)); q.inputs['Roughness'].default_value = .38; q.inputs['Alpha'].default_value = .80
        rips = unary_union([tear([(a - .3, b - .3), (a + .50, b - .3), (a + .46, b + .10), (a + .28, b + .13), (a + .20, b + .27), (a - .3, b + .34)], 1), tear([(1.72 * k_, b - .3), (2.22 * k_, b - .3), (2.16 * k_, b + .07), (1.95 * k_, b + .10), (1.78 * k_, b + .055)], 3)])
        DEPTH = .30; board(B, 0, 1, DEPTH, .215, rips)                                                                         # one single sheet with one thick wave
        # at some edges the paper is folded round the edge, so it covers the wave there. Nothing lies on the front
        for p, q in (([(-1.52 * k_, b - .13), (-.42 * k_, b - .125), (-.44 * k_, b + .07), (-1.53 * k_, b + .05)], 0), ([(-.45 * k_, b - .15), (.55 * k_, b - .13), (.56 * k_, b + .05), (-.20 * k_, b + .06), (-.24 * k_, b + .09), (-.47 * k_, b + .08)], .010),
                     ([(1.02 * k_, d - .15), (1.50 * k_, d - .12), (2.02 * k_, d - .16), (2.06 * k_, d + .02), (1.60 * k_, d + .045), (1.0 * k_, d + .03)], 0), ([(-2.28 * k_, d - .14), (-1.72 * k_, d - .17), (-1.16 * k_, d - .13), (-1.12 * k_, d + .075), (-1.70 * k_, d + .085), (-2.30 * k_, d + .02)], .006),
                     ([(a - .06, .02), (a + .13, .05), (a + .11, .34), (a + .14, .62), (a - .04, .66)], .004)):
            slab(bend(Polygon(p)), -DEPTH - T - .035 - q, .012 + q, .014, paper, 'fold')
        side = -DEPTH - T; tape(-2.02 * k_, b + .02, [(.23, .006), (-.030, .006), (-.034, side)], .30, .10, 1); tape(.60 * k_, b - .11, [(.30, .032), (-.044, .032), (-.050, side - .03)], .32, -.07, 2); tape(1.36 * k_, d + .03, [(.030, -.12), (.022, .022), (-.36, .022)], .27, .06, 3)
    else:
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
        if L.get('plate'): seen = box(x0 - .01, y0, x1 + .01, y1 + .20) if L.get('card') else word; solid = seen.buffer(edge, join_style='mitre', mitre_limit=1.8).buffer(.13, join_style='mitre', mitre_limit=1.5).buffer(-.13, join_style='mitre', mitre_limit=1.5); slab(bend(unary_union([Polygon(p.exterior) for p in polys(solid)]).buffer(-.03).buffer(.03)), .0, .085, .018, coat([L['plate']], wear=0, rough=.65), 'plate'); lift = .07
    m = coat(L['ink'], L['side'], L.get('hard', False), y0, y1, rough=.62 if L['ink'] == ['night'] else .42)
    paints = {c: coat([c], L['side'], False, y0, y1, rough=.58) for c in dict.fromkeys(L.get('inks', []))}
    for g, m in zip(flat, [paints[c] for c in L['inks']] if paints else [m] * len(flat)): slab(bend(g.buffer(-.012).buffer(.020).buffer(-.008)), lift, lift + deep, L.get('round', .024), m, 'letter')

    W = bpy.data.worlds.new('w'); s.world = W; W.use_nodes = True; T = W.node_tree; bg = T.nodes['Background']; c = T.nodes.new('ShaderNodeTexCoord'); z = T.nodes.new('ShaderNodeSeparateXYZ'); ramp = T.nodes.new('ShaderNodeValToRGB'); T.links.new(c.outputs['Generated'], z.inputs[0]); a = T.nodes.new('ShaderNodeMapRange'); a.inputs[1].default_value = -1; T.links.new(z.outputs['Y'], a.inputs[0]); T.links.new(a.outputs[0], ramp.inputs[0]); T.links.new(ramp.outputs[0], bg.inputs[0]); e = ramp.color_ramp.elements; e[0].color = (.10, .08, .10, 1); e[1].color = (.85, .95, 1, 1); q = e.new(.47); q.color = (.22, .20, .26, 1); q = e.new(.53); q.color = (.80, .72, .62, 1); bg.inputs[1].default_value = .62
    from render import lamp
    far = 1.7 * k_ if L.get('card') else 1.; lamp('key', (-3.2 * far, 4.4 * far, 5.2 * far), (0, 0, 0), (1.3 * far, 1.3 * far), 400 * far ** 2 * (.74 if far > 1 else 1), (1, .95, .86)); lamp('front', (2.5, 1.0, 8.0), (0, 0, 0), (5, 3), 125, (1, .98, .95)); lamp('low', (3.5, -4.5, 2.2), (0, 0, 0), (4, 2.4), 170, (1, .93, .88))
    # one point perspective: the camera looks straight at the wall from under the word and only the lens is shifted up. So the faces stay true, every letter shows its underside,
    # letters on the left show their right side and letters on the right their left side
    e = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(e); s.camera = e; e.location = (0, -DROP, DIST); see = []
    for g, z in ((bend(B.buffer(.04)), -.12), (bend(B.buffer(.04)), .05), (bend(word), lift + deep)): q = np.concatenate([np.array(p.exterior.coords) for p in polys(g)]); see.append(np.c_[q[:, 0], q[:, 1] + DROP] / (DIST - z))
    see = np.concatenate(see); a, b = see.min(0), see.max(0); wide = (b[0] - a[0]) * 1.05; high = (b[1] - a[1]) + (b[0] - a[0]) * .05; e.data.sensor_fit = 'HORIZONTAL'; e.data.lens = e.data.sensor_width / wide; e.data.shift_x, e.data.shift_y = (a + b) / 2 / wide; s.render.resolution_x = width; s.render.resolution_y = int(width * high / wide)
    s.render.image_settings.color_mode = 'RGBA'; s.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)


if __name__ == '__main__': render(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]) if len(sys.argv) > 5 else 0)
