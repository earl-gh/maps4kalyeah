"""Shop signs. Every business has its own name, lettering, colours and make.

Fonts are open licence (corner/fonts, licence beside each file). Letters are turned into real shapes here, so no font ships in the game.
A sign is a list: text, font, letter colour, outline colour, board colour.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

import kit as K

FONTS = Path(__file__).resolve().parent / "fonts"
_shape = {}

# What the signs say, and how they are made, is in sign_specs.py. sign_art.py paints them.
from sign_specs import CARDS, FACADES, FIGURES, ONES, POSTS, SIGNS, SPARE, TRADES  # noqa: E402,F401

RECTS = {}
if (Path(__file__).resolve().parent / "sign_rects.json").exists():
    RECTS = json.loads((Path(__file__).resolve().parent / "sign_rects.json").read_text(encoding="utf-8"))
SIZES = set()   # every painted face this build needs, for the painter
WHERE = {}      # stone number -> where that face sits on its sheet


def art(w, pts, spec, a, b, y0, y1, d, hint=(0, 0, 1), same=False):
    """A flat face of any outline (u, y) that shows its part of the painted sign."""
    W, H = round(b - a, 1), round(y1 - y0, 2)
    SIZES.add((spec["make"], spec["text"], W, H))
    r = RECTS.get(f"{spec['make']}|{spec['text']}|{W}|{H}")
    if not same:  # a curved face is one sheet in several strips
        K.stone()
    out = w.dir(*hint)
    right = (out[1] * -1, out[0], 0)  # reading direction as the viewer sees it
    flip = right[0] * w.u[0] + right[1] * w.u[1] < 0
    o = w.p(b if flip else a, y0, 0)
    if r:
        WHERE[K._stone] = (o, tuple(-c if flip else c for c in (w.u[0], w.u[1])), b - a, y0, y1 - y0, r[1:])
    d = d if callable(d) else (lambda u, y, d=d: d)
    K.face(f"sign_{'AB'[r[0]] if r else 'A'}", [w.p(u, y, d(u, y)) for u, y in pts], out)


def uv(stone, p):
    """Place of a point on the sheet. Used by look.py."""
    if stone not in WHERE:
        return 0.0, 0.0
    o, u, W, y0, H, r = WHERE[stone]
    s = ((p[0] - o[0]) * u[0] + (p[1] - o[1]) * u[1]) / W
    return r[0] + min(max(s, 0), 1) * r[2], r[1] + min(max((p[2] - y0) / H, 0), 1) * r[3]


def shape(text, font, sides, grow=0.0):
    """Letters as (points, faces) with capital height 1, starting at x 0. Kept, because names repeat."""
    key = (text, font, sides, grow)
    if key in _shape:
        return _shape[key]
    c = bpy.data.curves.new("sign", "FONT")
    c.font = bpy.data.fonts.load(str(FONTS / f"{font}.ttf"), check_existing=True)
    c.resolution_u, c.offset, c.fill_mode = 2, grow, "FRONT"
    c.extrude = 0.5 if sides else 0.0
    ob = bpy.data.objects.new("sign", c)
    bpy.context.scene.collection.objects.link(ob)

    def mesh(body):
        c.body = body
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bm = bmesh.new()  # drop outline points that the eye cannot see at sign size
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.dissolve_limit(bm, angle_limit=0.21, use_dissolve_boundaries=False, verts=bm.verts, edges=bm.edges)
        bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 4])
        bm.to_mesh(me)
        bm.free()
        got = [tuple(v.co) for v in me.vertices], [tuple(q.vertices) for q in me.polygons]
        bpy.data.meshes.remove(me)
        return got
    cap = max(p[1] for p in mesh("H")[0]) - grow
    v, f = mesh(text)
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(c)
    x0 = min(p[0] for p in v) + grow
    v = [((p[0] - x0) / cap, p[1] / cap, p[2]) for p in v]
    _shape[key] = v, f
    return v, f


def width(text, font):
    return max(p[0] for p in shape(text, font, False)[0])


def write(w, text, font, mid, y, h, d, m, outline=None, deep=0.03, most=None):
    """Put raised letters on a wall frame, centred at mid. Shrinks to fit 'most' metres."""
    size = width(text, font)
    if most and size * h > most:
        y, h = y + (h - most / size) / 2, most / size
    a = mid - size * h / 2
    card, K._card = K._card, "signs"
    if outline:
        v, f = shape(text, font, False, 0.035)
        K.stone()
        K.put(outline, *facing_out(w, [w.p(a + p[0] * h, y + p[1] * h, d + 0.006) for p in v], f))
    v, f = shape(text, font, True)
    K.stone()
    K.put(m, *facing_out(w, [w.p(a + p[0] * h, y + p[1] * h, d + (deep if p[2] > 0 else 0.0)) for p in v], f, sides=True))
    K._card = card


def facing_out(w, pts, faces, sides=False):
    """The wall frame may mirror the letters, so turn faces outward again."""
    from mathutils import Vector
    out = Vector(w.dir(0, 0, 1))
    a, b = Vector(w.dir(1, 0, 0)), Vector((0, 0, 1))
    flip = a.cross(b).dot(out) < 0
    return pts, [q[::-1] for q in faces] if flip else faces


def outline(a, b, y0, y1, make):
    """Real boards are cut to a shape. The painting keeps clear of the corners."""
    h, r = y1 - y0, (y1 - y0) * 0.11
    if make in ("carved",):  # shoulders and a low crown
        c, m, k = h * 0.13, (a + b) / 2, h * 0.07
        crown = [(m + (b - a) * 0.36 * math.cos(math.pi * i / 10), y1 - k + k * math.sin(math.pi * i / 10)) for i in range(11)]
        return [(a, y0 + c), (a + c * 0.5, y0 + c * 0.5), (a + c, y0), (b - c, y0), (b - c * 0.5, y0 + c * 0.5), (b, y0 + c), (b, y1 - c - k), (b - c * 0.5, y1 - k - c * 0.5), (b - c, y1 - k)] + crown + [(a + c, y1 - k), (a + c * 0.5, y1 - k - c * 0.5), (a, y1 - c - k)]
    pts = []
    for cx, cy, s in ((b - r, y0 + r, -1), (b - r, y1 - r, 0), (a + r, y1 - r, 1), (a + r, y0 + r, 2)):
        pts += [(cx + r * math.cos(math.pi / 2 * (s + t / 4)), cy + r * math.sin(math.pi / 2 * (s + t / 4))) for t in range(5)]
    return pts


def rim(w, line, m, d0, d1, wide):
    """A rounded moulding round any outline."""
    K.stone()
    inn, out = K.inset(line, wide * 0.6), K.inset(line, -wide * 0.4)
    top, mid = K.inset(line, wide * 0.28), K.inset(line, -wide * 0.2)
    n = len(line)
    rows = [(out, d0), (out, d1 - wide * 0.35), (mid, d1), (top, d1), (inn, d1 - wide * 0.4)]
    cu, cy = sum(q[0] for q in line) / n, sum(q[1] for q in line) / n
    for (p, e), (q, g), t in zip(rows, rows[1:], (0.0, 0.7, 1.0, 0.6)):
        for i in range(n):
            j = (i + 1) % n
            mu, my = (line[i][0] + line[j][0]) / 2 - cu, (line[i][1] + line[j][1]) / 2 - cy
            s = -1 if rows.index((p, e)) == 3 else 1
            K.face(m, [w.p(*p[i], e), w.p(*p[j], e), w.p(*q[j], g), w.p(*q[i], g)], w.dir(mu * s * (1 - t) / (abs(mu) + abs(my) + 1e-6), my * s * (1 - t) / (abs(mu) + abs(my) + 1e-6), t + 0.02))


def lamp(w, u, y, d):
    """A gooseneck lamp that looks down at the board."""
    p = [(d, y), (d + 0.16, y + 0.20), (d + 0.34, y + 0.24), (d + 0.46, y + 0.14)]
    for (e, h), (g, i) in zip(p, p[1:]):
        w.bar("iron", (u, h, e), (u, i, g), 0.014, 6)
    c = w.at(u, d + 0.46)
    K.turned("steel", c, [(0.10, y + 0.04), (0.085, y + 0.09), (0.04, y + 0.14), (0.02, y + 0.17)], 12)
    K.turned("ink_cream", c, [(0.012, y + 0.02), (0.045, y + 0.05), (0.04, y + 0.08)], 8)


PLACES = []   # every board made: its house, its words, middle, way it looks, half length, heights. check_footprint.py looks at each from the street


def board(w, a, b, y0, y1, spec, d=0.02):
    """A sign made the way its shop would order it: painted board, light box, printed trapal, gilt fascia or station panel."""
    PLACES.append([K.zone, spec["text"], *w.at((a + b) / 2, d), *w.n, (b - a) / 2, y0, y1])
    card, K._card = K._card, "signs"
    make, H = spec["make"], y1 - y0
    line = outline(a, b, y0, y1, make)
    if make == "light":  # acrylic face in a pressed steel box, on two arms
        w.slab("steel", line, d + 0.03, d + 0.19, 0.0)
        rim(w, line, "steel", d + 0.12, d + 0.215, 0.05)
        art(w, K.inset(line, 0.012), spec, a, b, y0, y1, d + 0.197)
        for u in (a + H * 0.4, b - H * 0.4):
            w.block("iron", u - 0.03, u + 0.03, y0 + H * 0.3, y1 - H * 0.3, d - 0.02, d + 0.04, 0.008)
    elif make == "tarp":  # cloth tied to a pipe frame: it bellies out a little and pulls in at every eyelet
        for p, q in (((a, y0), (b, y0)), ((b, y0), (b, y1)), ((b, y1), (a, y1)), ((a, y1), (a, y0))):
            w.bar("steel", (*p, d + 0.05), (*q, d + 0.05), 0.022, 8)
        n, k, g = max(6, round((b - a) / 0.22)), 4, 0.035
        x0, x1, h0, h1 = a + g, b - g, y0 + g, y1 - g

        def belly(u, y):
            s, t = (u - x0) / (x1 - x0), (y - h0) / (h1 - h0)
            return d + 0.075 + 0.035 * math.sin(math.pi * min(max(s, 0), 1)) * math.sin(math.pi * min(max(t, 0), 1)) + 0.008 * math.sin(s * n * 3.14) * (abs(t - 0.5) * 2) ** 3
        for i in range(n):
            for j in range(k):
                u0, u1 = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
                v0, v1 = h0 + (h1 - h0) * j / k, h0 + (h1 - h0) * (j + 1) / k
                art(w, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], spec, a, b, y0, y1, belly, same=i + j > 0)
        for i in range(n // 2 + 1):  # eyelets and cord
            u = x0 + 0.03 + (x1 - x0 - 0.06) * i / (n // 2)
            for y, s in ((h0 + 0.025, -1), (h1 - 0.025, 1)):
                K.turned_out(w, "silver", u, y, d + 0.078, 0.014, 0.006, 6)
                w.bar("ink_cream", (u, y, d + 0.082), (u + 0.012, y + s * 0.06, d + 0.06), 0.005, 4)
    else:
        timber = make in ("painted", "carved")
        m = "hardwood" if timber else "steel"
        w.slab(m, line, d, d + 0.055, 0.0)
        rim(w, line, m, d + 0.02, d + 0.10, 0.055 if timber else 0.04)
        art(w, K.inset(line, 0.012), spec, a, b, y0, y1, d + 0.058)
        if make == "painted" and b - a > 1.7 and len(spec["text"]) % 3 == 0:
            for u in (a + (b - a) * 0.25, a + (b - a) * 0.75):
                lamp(w, u, y1 + 0.02, d)
    K._card = card


def mural(w, a, b, y0, y1, spec):
    """Lime-wash lettering straight on the wall."""
    card, K._card = K._card, "signs"
    art(w, [(a, y0), (b, y0), (b, y1), (a, y1)], spec, a, b, y0, y1, 0.006)
    K._card = card


def card_on(w, u, y, d, spec):
    """A cardboard notice, taped up a little crooked and curling at the foot."""
    card, K._card = K._card, "signs"
    a, b = u - 0.25, u + 0.25
    curl = lambda x, h: d + 0.004 + 0.03 * max(0, (y + 0.10 - h) / 0.10) ** 2
    for k, (h0, h1) in enumerate(((y, y + 0.05), (y + 0.05, y + 0.12), (y + 0.12, y + 0.36))):
        art(w, [(a, h0), (b, h0), (b, h1), (a, h1)], spec, a, b, y, y + 0.36, curl, same=k > 0)
    K._card = card


def arm(w, u, top, reach):
    """A wrought bracket with a scroll."""
    w.bar("iron", (u, top, 0.0), (u, top, reach + 0.1), 0.019, 8)
    curl = [(reach * 0.72 - 0.30 * math.cos(t) * (1 - t / 9), top + 0.04 + 0.30 * math.sin(t) * (1 - t / 9)) for t in [k * 0.42 for k in range(13)]]
    line = [(0.0, top + 0.44), (0.12, top + 0.42)] + curl
    for (d0, h0), (d1, h1) in zip(line, line[1:]):
        w.bar("iron", (u, h0, d0), (u, h1, d1), 0.013, 6)
    K.turned("iron", w.at(u, reach + 0.12), [(0.012, top - 0.05), (0.034, top - 0.01), (0.034, top + 0.02), (0.008, top + 0.09)], 8)
    w.block("iron", u - 0.035, u + 0.035, top - 0.14, top + 0.5, 0.0, 0.025, 0.008)


def figure(w, u, y, kind):
    """The thing the shop sells, big, in carved and gilded wood. Nobody had to read it."""
    card, K._card = K._card, "signs"
    reach, top = 0.85, y + 0.98
    arm(w, u, top, reach)
    x, z = c = w.at(u, 0.62)
    ax = w.n                                   # figures face along the street
    P = lambda a, h, s=0.0: (x + ax[0] * a + w.u[0] * s, z + ax[1] * a + w.u[1] * s, y + h)
    ring = lambda q, s, n=24, cy=0.42: [P(q * math.cos(2 * math.pi * i / n), cy + q * math.sin(2 * math.pi * i / n), s) for i in range(n)]
    K.tube("iron", (x, z, y + 0.80), (x, z, top), 0.010, 6)
    import sculpt as C
    if kind == "watch":
        C.skin("gilt", [ring(0.27, -0.05), ring(0.33, -0.045), ring(0.35, 0.0), ring(0.33, 0.045), ring(0.27, 0.05)])
        for s in (1, -1):
            C.skin("ink_cream", [ring(0.27, s * 0.045), ring(0.268, s * 0.054), ring(0.02, s * 0.056)])
            for k in range(12):
                t = math.pi * k / 6
                K.tube("ink_black", P(0.21 * math.cos(t), 0.42 + 0.21 * math.sin(t), s * 0.058), P(0.245 * math.cos(t), 0.42 + 0.245 * math.sin(t), s * 0.058), 0.007 if k % 3 else 0.012, 4)
            for t, q in ((2.45, 0.13), (0.5, 0.19)):
                K.tube("ink_black", P(0, 0.42, s * 0.062), P(q * math.cos(t), 0.42 + q * math.sin(t), s * 0.062), 0.009, 5)
        C.pipe("gilt", [P(0.07 * math.cos(t), 0.83 + 0.07 * math.sin(t)) for t in [math.pi * k / 6 for k in range(13)]], 0.013, 6)
    elif kind == "scissors":
        for s in (1, -1):
            C.skin("steel", [[P(s * a + e, h, 0.012 * s + t) for e, t in ((-q, 0.0), (0.0, 0.014), (q, 0.0), (0.0, -0.014))] for a, h, q in ((-0.16, 0.02, 0.006), (-0.08, 0.20, 0.035), (0.0, 0.40, 0.038), (0.055, 0.50, 0.024), (0.10, 0.58, 0.02))])
            C.pipe("gilt", [P(s * 0.13 + 0.085 * math.cos(t), 0.68 + 0.115 * math.sin(t), 0.012 * s) for t in [math.pi * k / 8 for k in range(17)]], 0.021, 8)
        K.tube("gilt", P(0, 0.40, -0.03), P(0, 0.40, 0.03), 0.022, 10)
    elif kind == "mortar":
        K.turned("gilt", c, [(0.13, y + 0.10), (0.14, y + 0.14), (0.07, y + 0.19), (0.10, y + 0.24), (0.19, y + 0.42), (0.23, y + 0.56), (0.25, y + 0.58), (0.25, y + 0.62), (0.20, y + 0.62), (0.17, y + 0.50)], 24)
        C.skin("gilt", [[P(a + q * math.cos(2 * math.pi * i / 10), h, q * math.sin(2 * math.pi * i / 10)) for i in range(10)] for a, h, q in ((-0.04, 0.5, 0.045), (0.04, 0.68, 0.03), (0.10, 0.80, 0.028), (0.13, 0.86, 0.045), (0.15, 0.90, 0.025))])
    elif kind == "hat":
        brim = lambda q, h: [(x + q * math.cos(2 * math.pi * i / 28), z + q * math.sin(2 * math.pi * i / 28), y + h + 0.05 * math.cos(4 * math.pi * i / 28) * q / 0.42) for i in range(28)]
        C.skin("bd_tan", [brim(0.17, 0.36), brim(0.36, 0.34), brim(0.42, 0.37), brim(0.42, 0.39), brim(0.24, 0.385), brim(0.215, 0.42), brim(0.21, 0.58), brim(0.19, 0.68), brim(0.12, 0.72), brim(0.03, 0.69)])
        C.skin("bd_brown", [brim(0.218, 0.40), brim(0.228, 0.41), brim(0.222, 0.47), brim(0.212, 0.475)])
    K._card = card


def hanging(w, u, y, spec, reach=1.15):
    """A trade board on a scrolled wrought bracket, square to the street, painted on both sides."""
    root, tip = w.at(u, 0.1), w.at(u, reach)
    card, K._card = K._card, "signs"
    H = {"enamel": 0.5}.get(spec["make"], 0.6)
    top = y + H + 0.16
    arm(w, u, top, reach)
    for turn in (1, -1):
        q = K.Wall(root, tip, outward=(w.u[0] * turn, w.u[1] * turn))
        L, c = q.len, 0.10
        line = []
        for cx, cy, s in ((L, y, 1), (L, y + H, 2), (0, y + H, 3), (0, y, 0)):  # corners bite inward
            line += [(cx + c * math.cos(math.pi / 2 * (s + 1 - t / 4)), cy + c * math.sin(math.pi / 2 * (s + 1 - t / 4))) for t in range(5)]
        q.slab("hardwood", line, 0.0, 0.03, 0.0)
        rim(q, line, "steel" if spec["make"] == "enamel" else "hardwood", 0.01, 0.055, 0.045)
        art(q, K.inset(line, 0.012), spec, 0, L, y, y + H, 0.033)
        for e in (0.2, L - 0.2):
            q.bar("iron", (e, y + H, 0.0), (e, top, 0.0), 0.009, 6)
    K._card = card


def front(w, y, spec):
    """1896 house fronts. w is the face of the upper floor, y the height of its sill beam."""
    card, K._card = K._card, "signs"
    L = w.len
    if spec["make"] == "fascia":  # one long board, held to the balcony by iron cramps
        n = min(L * 0.62, 5.2)
        a, b, y0, y1 = L / 2 - n / 2, L / 2 + n / 2, y + 0.10, y + 0.50
        line = [(a, y0), (b, y0), (b, y1), (a, y1)]
        w.slab("hardwood", line, 0.05, 0.09, 0.0)
        rim(w, line, "hardwood", 0.07, 0.115, 0.035)
        art(w, K.inset(line, 0.008), spec, a, b, y0, y1, 0.092)
        for u in (a + 0.3, L / 2, b - 0.3):
            for e0, e1 in ((y0 - 0.05, y0 + 0.03), (y1 - 0.03, y1 + 0.05)):   # the cramps grip the rim, never the letters
                w.block("iron", u - 0.018, u + 0.018, e0, e1, 0.0, 0.125, 0.004)
    elif spec["make"] == "stack":
        u, y0, y1 = L * 0.5, y + 0.05, y + 2.25
        line = [(u - 0.24, y0), (u + 0.24, y0), (u + 0.24, y1), (u - 0.24, y1)]
        w.slab("hardwood", line, 0.06, 0.10, 0.0)
        rim(w, line, "hardwood", 0.08, 0.125, 0.035)
        art(w, K.inset(line, 0.008), spec, u - 0.24, u + 0.24, y0, y1, 0.102)
        for h in (y0 + 0.2, y1 - 0.2):
            w.block("iron", u - 0.29, u + 0.29, h - 0.018, h + 0.018, 0.0, 0.135, 0.004)
    else:  # a cloth laced to a bamboo pole under the balcony
        a, b, y1 = L * 0.5 - 0.95, L * 0.5 + 0.95, y - 0.30
        y0 = max(y1 - 0.62, 2.62)
        w.bar("bd_tan", (a - 0.12, y1, -0.05), (b + 0.12, y1, -0.05), 0.022, 8)
        for u in (a + 0.1, b - 0.1):
            w.bar("ink_cream", (u, y1, -0.05), (u, y + 0.02, -0.08), 0.007, 5)
        n = 10
        wave = lambda u, h: -0.05 + 0.03 * math.sin((u - a) * 6.5) * (y1 - h) / (y1 - y0)
        for i in range(n):
            u0, u1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            for j in range(3):
                h0, h1 = y0 + (y1 - y0) * j / 3, y0 + (y1 - y0) * (j + 1) / 3
                art(w, [(u0, h0), (u1, h0), (u1, h1), (u0, h1)], spec, a, b, y0, y1, wave, same=i + j > 0)
                K.stone()
                K.face("bd_tan", [w.p(u0, h0, wave(u0, h0) - 0.006), w.p(u1, h0, wave(u1, h0) - 0.006), w.p(u1, h1, wave(u1, h1) - 0.006), w.p(u0, h1, wave(u0, h1) - 0.006)], w.dir(0, 0, -1))
    K._card = card
