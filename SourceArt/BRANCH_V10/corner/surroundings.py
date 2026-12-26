"""Everything around the finished corner: closed openings, blocking props, city blocks, landmarks, vehicles and the vista.

Nothing here changes where a player may walk. Every doorway that is not a route is shut, boarded, walled up or stacked with goods.
"""
import math
import random

import bpy

import bridge as R
import fronts as F
import kit as K
import sculpt as C
import signs as N
import street
import vehicles
from mathutils import Vector
import look as L
from kit import G, Wall, piece



# Closed openings -------------------------------------------------------------
def shutters(w, line, d, rng):
    """Two louvred leaves shut across a window."""
    u0, u1 = min(q[0] for q in line), max(q[0] for q in line)
    y0 = min(q[1] for q in line)
    mid = (u0 + u1) / 2
    w.panel("shutter", line, [], d)
    for a, b in ((u0 + 0.02, mid - 0.015), (mid + 0.015, u1 - 0.02)):
        top = min(K.top_at(line, a + 0.02), K.top_at(line, b - 0.02)) - 0.03
        for x0, x1, h0, h1 in ((a, a + 0.07, y0, top), (b - 0.07, b, y0, top), (a + 0.07, b - 0.07, y0, y0 + 0.09), (a + 0.07, b - 0.07, top - 0.08, top)):
            w.block("shutter", x0, x1, h0, h1, d, d + 0.045, 0.01)
        n = max(3, round((top - y0) / 0.16))
        for k in range(1, n):
            y = y0 + 0.09 + (top - y0 - 0.17) * k / n
            K.face("shutter", [w.p(a + 0.07, y, d + 0.035), w.p(b - 0.07, y, d + 0.035), w.p(b - 0.07, y + 0.1, d + 0.004), w.p(a + 0.07, y + 0.1, d + 0.004)], w.dir(0, 0.4, 1))


def sack(w, u, y, back, r=0.32, h=0.2, m="jute", deep=0.27):
    """A full rice sack lying flat: round in the middle, pinched and tied at both ends. back is what it leans on."""
    K.stone()
    half, n = deep / 2, 8
    rows = []
    for t, q in ((-1.0, 0.25), (-0.93, 0.62), (-0.6, 0.96), (0.0, 1.0), (0.6, 0.96), (0.93, 0.62), (1.0, 0.25)):
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n
            c, e = math.cos(a), math.sin(a)
            sq = lambda v: math.copysign(abs(v) ** 0.7, v)  # flatter than a circle, because the next sack presses on it
            ring.append(w.p(u + t * r, y + h * 0.5 + sq(e) * h * 0.52 * q, back + half + 0.006 + sq(c) * half * q))
        rows.append(ring)
    for p, q in zip(rows, rows[1:]):
        for k in range(n):
            a = 2 * math.pi * (k + 0.5) / n
            K.face(m, [p[k], p[(k + 1) % n], q[(k + 1) % n], q[k]], w.dir(0, math.sin(a), math.cos(a)))
    K.face(m, rows[0], w.dir(-1, 0, 0))
    K.face(m, rows[-1], w.dir(1, 0, 0))


def barrel(w, u, d, r=0.24, h=0.78, y=0.0):
    c = w.at(u, d)
    K.turned("crate", c, [(r * 0.82, y), (r, y + h * 0.35), (r, y + h * 0.65), (r * 0.82, y + h)], 10)
    for t in (0.1, 0.3, 0.7, 0.9):
        q = r * (0.82 + 0.18 * min(1, min(t, 1 - t) / 0.35)) + 0.008
        K.turned("iron", c, [(q, y + h * t - 0.02), (q, y + h * t + 0.02)], 10, cap=False)


def box(w, u0, u1, y0, y1, d0, d1):
    """A nailed packing case."""
    w.block("crate", u0, u1, y0, y1, d0, d1 - 0.03, 0.01)
    for a, b, c, e in ((u0, u0 + 0.08, y0, y1), (u1 - 0.08, u1, y0, y1), (u0 + 0.08, u1 - 0.08, y0, y0 + 0.08), (u0 + 0.08, u1 - 0.08, y1 - 0.08, y1)):
        w.block("crate", a, b, c, e, d1 - 0.03, d1, 0.008)


def room(w, u0, u1, d0, d1, own=None):
    """True when goods can stand here: no other building, stair, tree pit or stall takes the same ground."""
    own = own or K.zone
    taken = [(i, q) for i, q, base, _ in G.BLOCKS if base < 1.5] + [(c["id"], outline(c)) for c in G.COVERS if c.get("base", 0) < 1.5]
    for s in G.SPEC["stairs"]:
        a, b, h = Vector(s["from"]), Vector(s["to"]), s["width"] / 2 + 0.05
        n = Vector((-(b - a).y, (b - a).x)).normalized() * h
        taken.append((s["id"], [tuple(a + n), tuple(b + n), tuple(b - n), tuple(a - n)]))
    spots = [w.at(u0 - 0.10 + (u1 - u0 + 0.20) * i / 8, d) for i in range(9) for d in (d0 - 0.2, d0, d0 + 0.09, d1, d1 + 0.15)]
    return not any(G.inside(p, q) for i, q in taken if i != own for p in spots)


_taken = []


def taken(p, y, own=None):
    """True when another building, raised floor or stair fills this place at this height."""
    if not _taken:
        _taken.extend((i, q, base, high) for i, q, base, high in G.BLOCKS)
        _taken.extend((q["id"], G.ccw(q["poly"]), 0, q["y"]) for q in G.SPEC["platforms"])
        _taken.extend((q["id"], G.ccw(q["poly"]), q["y"] - q["thick"], q["y"]) for q in G.SPEC["decks"])
        for q in G.SPEC["stairs"]:
            if q["y1"] > 0:
                f, h = Wall(q["from"], q["to"]), q["width"] / 2
                _taken.append((q["id"], [f.at(0, -h), f.at(f.len, -h), f.at(f.len, h), f.at(0, h)], 0, q["y1"]))
    return any(i != own and base < y < high and G.inside(p, q) for i, q, base, high in _taken)


def parts(w, own, y, least=1.0):
    """A wall cut where neighbours stand against it at height y: (wall, free) in order. Doors, shops, windows and boards belong on the free
    parts only, laid out anew on each, so no neighbour ever cuts one in two."""
    n = max(2, round(w.len / 0.05))
    free = [not taken(w.at(min(max(w.len * k / n, 0.02), w.len - 0.02), 0.2), y, own) for k in range(n + 1)]
    cuts, start = [], 0
    for k in range(1, n + 2):
        if k > n or free[k] != free[start]:
            cuts.append([w.len * max(start - 0.5, 0) / n, w.len * min(k - 0.5, n) / n, free[start]])
            start = k
    cuts = [c for c in cuts if c[2] or c[1] - c[0] > 0.12] or cuts   # two walls that only touch at a corner
    for c in cuts:
        c[2] = c[2] and c[1] - c[0] >= min(least, w.len * 0.9)
    joined = []
    for c in cuts:
        if joined and joined[-1][2] == c[2]:
            joined[-1][1] = c[1]
        else:
            joined.append(c)
    joined[0][0], joined[-1][1] = 0, w.len
    for c, e in zip(joined, joined[1:]):
        e[0] = c[1]
    return [(w, joined[0][2])] if len(joined) == 1 else [(Wall(w.at(a, 0), w.at(b, 0), outward=w.n), ok) for a, b, ok in joined]


def nook(w, a, b):
    """True when a wall comes forward beside this bay: an awning there would hang before the neighbour's board."""
    return any(taken(w.at(u, d), 3.2) for u in (a - 0.6, b + 0.6) for d in (0.3, 0.8))


def screened(w, a, b):
    """True when a tall thing stands in the street right before this bay: a parked jeepney, a pier of the railway. A board there is money lost."""
    big = [outline(c) for c in G.COVERS if c["kind"] not in ("pole", "trunk") and c.get("base", 0) < 1.5 and c.get("top", 0) > 2.2]
    return any(G.inside(w.at(a + (b - a) * t, d), q) for q in big for t in (0.25, 0.5, 0.75) for d in (0.6, 1.2, 1.8, 2.4))


def outline(c):
    if "poly" in c:
        return c["poly"]
    if "radius" in c:
        return [(c["center"][0] + c["radius"] * math.cos(k * math.pi / 8), c["center"][1] + c["radius"] * math.sin(k * math.pi / 8)) for k in range(16)]
    return G.rect(c["center"], c["size"], c.get("yaw", 0))


def blocked(w, line, d, how, rng):
    """Fill an arch so nobody expects to walk through it. d is the back of the recess, 0 the wall face."""
    keep = K._card
    u0, u1 = min(q[0] for q in line), max(q[0] for q in line)
    y1 = max(q[1] for q in line)
    piece("blockers")
    if how in ("cargo", "sacks") and (K.zone == "Gate_E" or not room(w, u0, u1, 0.02, 0.2)):   # Gate_E is too narrow for goods
        how = "door"
    if how in ("cargo", "sacks"):   # goods stand on a dry stone sill, above the kerb and the rain
        w.block("stone", u0 + 0.01, u1 - 0.01, 0, 0.10, d, 0.13, 0.02)
    K.plank_door(w, line, d + 0.06, rng, straps=how == "door")
    lean = d + 0.13   # the face of the door rail: goods stand in front of it, never inside it
    u0, u1 = u0 + 0.05, u1 - 0.05   # and clear of the stone jambs
    if how == "boards":
        for k, y in enumerate((0.75, 1.35, 1.95)):
            t = rng.uniform(-0.1, 0.1)
            w.slab("crate", [(u0 + 0.05, y - t), (u1 - 0.05, y + t), (u1 - 0.05, y + t + 0.19), (u0 + 0.05, y - t + 0.19)], d + 0.12, d + 0.17, 0.012)
            for u in (u0 + 0.13, u1 - 0.13):
                K.turned_out(w, "iron", u, y + (t if u > (u0 + u1) / 2 else -t) + 0.095, d + 0.165, 0.022, 0.015)
    elif how == "cargo":
        m = u0 + (u1 - u0) * 0.56
        box(w, u0, m - 0.02, 0.10, 0.90, lean, min(lean + 0.46, 0.12))
        box(w, m + 0.02, u1, 0.10, 0.70, lean, min(lean + 0.38, 0.08))
        box(w, u0 + 0.14, m - 0.16, 0.905, 1.50, lean, min(lean + 0.36, 0.05))
        sack(w, (m + u1) / 2, 0.705, lean, (u1 - m) * 0.42)
    elif how == "sacks":   # a heap as porters build it: each row rests in the hollows of the row below
        r = (u1 - u0) / 6
        for row, k in enumerate((3, 3, 2, 1)):
            for i in range(k):
                u = (u0 + u1) / 2 + (i - (k - 1) / 2) * 2 * r
                sack(w, u + (rng.uniform(-0.02, 0.02) if k < 3 else 0), 0.10 + 0.2 * row, lean, r * 0.97, deep=0.27 - 0.012 * row)
    if keep:
        piece(keep)


# City blocks of 2026 ---------------------------------------------------------
def beside(w, u0, u1, reach, kinds=("pole", "trunk")):
    """Posts and trunks that stand before this part of a wall, as places along it."""
    out = []
    for c in G.COVERS:
        if c["kind"] in kinds:
            x, z = c["center"][0] - w.at(0, 0)[0], c["center"][1] - w.at(0, 0)[1]
            u, off = x * w.u[0] + z * w.u[1], x * w.n[0] + z * w.n[1]
            if -0.3 < off < reach and u0 < u < u1:
                out.append(u)
    return out


def awning(w, a, b, y, reach, rng):
    """Corrugated sheet on two struts, above head height."""
    m = rng.choice(("tin", "tarp", "tin"))
    for u in beside(w, a - 0.4, b + 0.4, reach + 0.35):   # a sheet stops short of the post or the trunk that stands before the wall
        a, b = (a, u - 0.4) if u - a > b - u else (u + 0.4, b)
    if b - a < 0.9:
        return
    n = max(6, round((b - a) / 0.16)) if m == "tin" else 4
    for k in range(n):
        u0, u1 = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
        um, up = (u0 + u1) / 2, 0.035 if m == "tin" else 0.0
        for p, q, s, t in ((u0, um, 0, up), (um, u1, up, 0)):
            quad = [w.p(p, y + s, 0), w.p(q, y + t, 0), w.p(q, y - 0.32 + t, reach), w.p(p, y - 0.32 + s, reach)]
            K.face(m, quad, w.dir((s - t) * 6, 1, 0.3))
            K.face(m, quad, w.dir((t - s) * 6, -1, -0.3))
    if m == "tarp":
        for k in range(8):
            u0, u1 = a + (b - a) * k / 8, a + (b - a) * (k + 1) / 8
            w.slab("tarp", [(u0, y - 0.31), (u0, y - 0.46), ((u0 + u1) / 2, y - 0.53), (u1, y - 0.46), (u1, y - 0.31)], reach - 0.012, reach, 0, back=True)
    for u in (a + 0.12, b - 0.12):
        w.bar("steel", (u, y - 0.62, 0.02), (u, y - 0.32, reach * 0.85), 0.016, 4)


_next, _shown = {}, set()


def trade(awning=False):
    """The next business of this building, in the order listed in signs.py. None is a shop without a board, as many small ones are.
    An awning takes the place of a board, but only once every name of the building has been on the street."""
    names = N.SIGNS.get(K.zone, N.SPARE)
    new = [q for q in names if q and (K.zone, q["text"]) not in _shown]
    if awning and not new:
        return None, True
    k = _next[K.zone] = _next.get(K.zone, -1) + 1
    spec = names[k % len(names)]
    if awning and spec not in new:
        spec = new[0]
    if spec:
        _shown.add((K.zone, spec["text"]))
    return spec, False


def board(w, a, b, y0, y1, spec, d=0.02):
    if spec:
        long = min(b - a, 3.4) // 0.5 * 0.5   # as long as its shop could pay for, not as the wall. Whole half metres: one painting serves several boards
        m = (a + b) / 2
        N.board(w, m - long / 2, m + long / 2, y0, y1, spec, d)


def tubelight(w, u, y):
    """The bare fluorescent batten under every shop board: lit all day, because the street is narrow."""
    w.block("white", u - 0.46, u + 0.46, y - 0.01, y + 0.05, 0, 0.07, 0.008)
    w.block("tubeglow", u - 0.42, u + 0.42, y - 0.045, y - 0.005, 0.015, 0.055, 0.008)
    for e in (-0.44, 0.44):
        w.block("white", u + e - 0.02, u + e + 0.02, y - 0.055, y, 0.005, 0.065, 0)
    x, z = w.at(u, 0.35)
    K.LAMPS.append(((x, y - 0.12, z), "CFE8FF", 3.6, 0.9))


def shop(bid, spec):
    """Concrete shophouse, matte and lived in: shutters down below, framed windows and window units above."""
    K.zone = bid
    rng = random.Random(sum(map(ord, bid)))
    poly, top, base = G.ccw(spec["poly"]), spec["top"], spec.get("base", 0)
    flags = G.exposed(poly, bid)
    piece("shop_2026")
    row = F.Row(rng)
    first = min(3.5, top - 0.9)
    n = len(poly)
    edge = [Wall(poly[i], poly[(i + 1) % n]) for i in range(n)]
    # The core stands back behind the fronts. Where a house is half a metre thin it must leave room for a front on either side.
    long = [k for k in range(n) if flags[k] and edge[k].len > 1.5]
    thin = min([R.away(edge[k].at(edge[k].len * t / 20, 0), poly[m], poly[(m + 1) % n]) for k in long for m in long if (k - m) % n not in (0, 1, n - 1) for t in range(1, 20)
                if (poly[m][0] - poly[k][0]) * edge[k].n[0] + (poly[m][1] - poly[k][1]) * edge[k].n[1] < -0.1] + [9])
    core = min(0.34, thin * 0.45)
    K.prism("concrete", G.offset(poly, [-core if f else 0 for f in flags]), base, first)
    K.band("concrete", poly, flags, [(-0.34, first - 0.32), (0.0, first - 0.32), (0.06, first - 0.26), (0.06, first - 0.04), (0.12, first), (-0.34, first)])
    out = 0.4 if top > 6 else 0.0
    # Where a post stands hard against the wall the upper floor does not oversail: nobody builds a room round a live pole
    body = G.offset(poly, [(0.0 if beside(edge[i], -0.45, edge[i].len + 0.45, 0.5, ("pole",)) else out) if f else 0 for i, f in enumerate(flags)])
    K.prism("paint", body, first, top)
    K.band("concrete", body, flags, [(-0.05, top - 0.15), (0.12, top - 0.1), (0.12, top + 0.02), (0.05, top + 0.06), (0.05, top + 0.5), (0.1, top + 0.54), (0.1, top + 0.62), (-0.14, top + 0.62), (-0.14, top)])
    floors = [first + 3.1 * k for k in range(4) if first + 3.1 * k + 2.3 < top]
    for y in floors[1:]:
        K.band("concrete", body, flags, [(-0.02, y - 0.16), (0.14, y - 0.12), (0.14, y + 0.04), (0.08, y + 0.08), (-0.02, y + 0.08)])
    for i in range(n):
        if not flags[i]:
            continue
        for w, ok in parts(Wall(poly[i], poly[(i + 1) % n]), bid, 1.2):
            if not ok:
                w.panel("paint", [(0, base), (w.len, base), (w.len, first - 0.3), (0, first - 0.3)], [], 0)
                continue
            k = max(1, round(w.len / 3.3))
            high, u = [], 0
            for v, open_ in parts(w, bid, 3.3, 0.3):
                high += [(u + (0.25 if taken(w.at(u - 0.2, 0.3), 3.3) else 0), u + v.len - (0.25 if taken(w.at(u + v.len + 0.2, 0.3), 3.3) else 0))] if open_ else []
                u += v.len
            for q in range(k + 1):
                u = min(max(w.len * q / k, 0.17), max(w.len - 0.17, 0.17))
                w.block("paint", u - 0.17, u + 0.17, max(base, 1.0) if base < 0.1 else base, first - 0.3, -core, 0.07, 0.025)
                if base < 0.1:   # two-tone walls, the way Manila paints: a dark base takes the dirt, a thin line ends it
                    w.block("dado", u - 0.17, u + 0.17, 0, 1.0, -core, 0.075, 0.025)
                    w.block("concrete", u - 0.2, u + 0.2, 0, 0.16, -0.02, 0.1, 0.02)
                    w.block("white", u - 0.175, u + 0.175, 0.99, 1.04, -0.02, 0.082, 0)
            for q in range(k):
                a, b = w.len * q / k + 0.17, w.len * (q + 1) / k - 0.17
                h1 = min(2.55, first - 0.55)
                if b - a < 0.9 or base > 0.1:
                    w.panel("paint", [(a, base), (b, base), (b, first - 0.3), (a, first - 0.3)], [], 0)
                    continue
                w.panel("paint", [(a, h1), (b, h1), (b, first - 0.3), (a, first - 0.3)], [], 0)
                sheet, spec = first >= 3.4 and rng.random() < 0.5 and not nook(w, a, b), None   # an awning or a board: both do not fit
                clear = max((c for c in high if c[1] > a and c[0] < b), key=lambda c: min(c[1], b) - max(c[0], a), default=(a, a))
                a1, b1 = max(a, clear[0]), min(b, clear[1])   # a beam over the street may cross the place of the board
                if screened(w, a, b):
                    a1 = b1
                if first >= 3.4 and b1 - a1 > 1.6:
                    spec, sheet = trade(sheet)
                kind = row.next(spec, b - a > 1.9)
                stock = kind in ("rolap", "band", "boards") and core == 0.34 and rng.random() < 0.6
                w.block("concrete", a, b, 0, 0.09, -core, 0.10 if stock else 0.04, 0.02)
                F.build(kind, w, a, b, 0.09, h1, 0.07 - core, rng)
                if stock:  # goods left against the shutter
                    piece("blockers")
                    sacks = kind == "boards"
                    u = max(a, 0.37) + 0.40   # clear of the shutter rail and the corner pier
                    while u < min(b, w.len - 0.37) - 0.38:
                        if not room(w, u - 0.28, u + 0.28, 0.02, 0.2, bid):
                            u += 0.6
                            continue
                        if sacks:
                            for r in range(rng.randint(2, 3)):
                                sack(w, u, 0.09 + 0.2 * r, -0.13, 0.28, deep=0.245)
                        else:
                            for r in range(rng.randint(1, 4)):
                                w.block("plastic", u - 0.26, u + 0.26, 0.09 + 0.3 * r, 0.385 + 0.3 * r, -0.13, 0.12 - rng.uniform(0, 0.03), 0.03)
                        u += 0.6
                    piece("shop_2026")
                if sheet:
                    awning(w, a, b, 3.42, rng.uniform(0.7, 1.0), rng)
                elif first >= 3.4 and b1 - a1 > 1.6:
                    if (q + i) % 2 == 0:
                        tubelight(w, (a + b) / 2, 2.60)
                    board(w, a1 + 0.15, b1 - 0.15, 2.68, 3.4, spec)
        if not floors:
            continue
        v = Wall(body[i], body[(i + 1) % n])
        holes, pipes = [], []
        for y in floors:
            u0 = 0
            for x, ok in parts(v, bid, y + 1.5):
                k = max(1, round(x.len / 2.8))
                for q in range(k if ok else 0):
                    a, b = x.len * q / k, x.len * (q + 1) / k
                    if b - a >= 1.3:
                        window(x, a + 0.42, b - 0.42, y + 0.85, y + 2.2, rng)
                        holes.append((u0 + a + 0.25, u0 + b - 0.25))
                    pipes.append(u0 + b + 0.02 if q + 1 < k else u0 + b - 0.35)
                u0 += x.len
        for u in (0.12, v.len - 0.12):
            v.block("concrete", u - 0.12, u + 0.12, first, top - 0.1, -0.02, 0.06, 0.02)
        u = next((u for u in pipes if not any(a < u < b for a, b in holes)), None)
        if u:
            v.bar("steel", (u, first, 0.07), (u, top, 0.07), 0.045, 6)  # rain pipe
    cx, cz = sum(p[0] for p in poly) / n, sum(p[1] for p in poly) / n
    if top > 6 and any(flags):
        with K.whole():
            K.turned("steel", (cx + 1, cz), [(0.8, top + 0.5), (0.84, top + 1.1), (0.8, top + 1.2), (0.84, top + 1.8), (0.8, top + 2.2), (0.25, top + 2.5)], 14)
            for s in ((-0.6, -0.6), (0.6, -0.6), (0.6, 0.6), (-0.6, 0.6)):
                K.tube("steel", (cx + 1 + s[0], cz + s[1], top), (cx + 1 + s[0], cz + s[1], top + 0.55), 0.05, 4)
        sx = cx - 1.8   # the stair hut stays clear of posts and their arms
        while any(c["kind"] == "pole" and math.dist(c["center"], (sx, cz + 0.6)) < 3.4 for c in G.COVERS):
            sx -= 0.5
        K.prism("paint", G.rect((sx, cz + 0.6), (2.4, 2.0)), top, top + 2.2)
        K.prism("tin", G.rect((sx, cz + 0.6), (2.9, 2.5)), top + 2.2, top + 2.3)


def window(v, a, b, y0, y1, rng):
    """Aluminium sliding window behind bars, with a sill, a hood and sometimes a window unit. The glass is solid."""
    tight = bool(beside(v, a - 0.35, b + 0.35, 0.75))   # next to a post: a short hood, and no window unit
    v.panel("glass", [(a, y0), (b, y0), (b, y1), (a, y1)], [], 0.015)
    m = (a + b) / 2
    for x0, x1, h0, h1 in ((a - 0.05, a + 0.02, y0, y1), (b - 0.02, b + 0.05, y0, y1), (a, b, y0 - 0.02, y0 + 0.05), (a, b, y1 - 0.05, y1 + 0.02), (m - 0.03, m + 0.03, y0, y1)):
        v.block("white", x0, x1, h0, h1, 0, 0.06, 0)
    v.block("concrete", a - 0.12, b + 0.12, y0 - 0.12, y0 - 0.02, 0, 0.05 if tight else 0.16, 0.02)
    v.block("concrete", a - 0.12, b + 0.12, y1 + 0.06, y1 + 0.16, 0, 0.14 if tight else 0.42, 0.025)
    t = rng.random()
    if t < 0.4 and not tight:  # window unit on a bracket
        v.block("white", a + 0.08, a + 0.72, y0 + 0.02, y0 + 0.46, 0, 0.42, 0.03)
        for k in range(5):
            v.strip("steel", a + 0.13, a + 0.67, y0 + 0.08 + 0.075 * k, y0 + 0.105 + 0.075 * k, 0.424)
    if t > 0.3:
        n = max(4, round((b - a) / 0.2))
        for k in range(n + 1):
            u = a + (b - a) * k / n
            v.strip("steel", u - 0.011, u + 0.011, y0, y1, 0.13 if t > 0.4 else 0.08)
        for y in (y0 + 0.1, (y0 + y1) / 2, y1 - 0.1):
            v.block("steel", a, b, y - 0.013, y + 0.013, 0.1 if t > 0.4 else 0.05, 0.14 if t > 0.4 else 0.09, 0)


# The seam between eras ---------------------------------------------------------
def civic_wall(w, top, up, prow, rng):
    """One free stretch of a civic front: shut doors on the street, or the tall windows above."""
    k = 1 if prow else max(1, round(w.len / 3.1))
    for q in range(k + 1):
        u = min(max(w.len * q / k, 0.26), max(w.len - 0.26, 0.26))
        if not up:
            w.block("stone", u - 0.26, u + 0.26, 0, 0.62, -0.05, 0.12, 0.03)
            w.block("stone", u - 0.24, u + 0.24, 0.62, 3.55, -0.05, 0.07, 0.025)
            continue
        w.block("stone", u - 0.24, u + 0.24, 3.98, top - 0.75, -0.05, 0.07, 0.025)
        for e in (-0.12, 0.0, 0.12):  # flutes stop at a stepped head
            w.block("stone", u + e - 0.04, u + e + 0.04, 4.15, top - 0.85, 0.06, 0.12, 0.018)
        w.block("stone", u - 0.17, u + 0.17, top + 0.06, top + 0.55, -0.3, 0.1, 0.04)
    for q in range(k):
        a, b = w.len * q / k + 0.26, w.len * (q + 1) / k - 0.26
        m, r = (a + b) / 2, min((b - a) * 0.38, 1.05)
        if not up:
            if b - a < 1.2:
                w.panel("plaster", [(a, 0), (b, 0), (b, 3.52), (a, 3.52)], [], 0)
                continue
            line = K.arch_line(m - r, m + r, 0, 3.0, rise=r * 0.8)
            arch = line[1:] + line[:1]
            w.panel("plaster", [(a, 0)] + arch[::-1] + [(b, 0), (b, 3.52), (a, 3.52)], [], 0)
            w.reveal("stone", arch, 0, -0.32, closed=False)
            K.surround(w, m - r, m + r, 0, 3.0, r * 0.8, rng, width=0.18)
            blocked(w, line, -0.32, "door" if prow else rng.choice(("door", "door", "boards", "sacks", "cargo")), rng)
            continue
        y0, y1 = 4.45, top - 1.05
        if b - a < 1.2 or y1 - y0 < 0.9:
            continue
        tall = [(m - r, y0), (m + r, y0), (m + r, y1), (m - r, y1)]
        shutters(w, tall, 0.02, rng)
        for x0, x1, h0, h1 in ((m - r - 0.12, m - r, y0 - 0.1, y1 + 0.12), (m + r, m + r + 0.12, y0 - 0.1, y1 + 0.12), (m - r, m + r, y1, y1 + 0.12)):
            w.block("stone", x0, x1, h0, h1, 0, 0.12, 0.02)
        w.run("stone", m - r - 0.2, m + r + 0.2, [(0, y0 - 0.16), (0.12, y0 - 0.16), (0.2, y0 - 0.06), (0.2, y0), (0, y0)])
        for t in range(3):  # sunburst panel over the window
            h = 0.34 - 0.09 * t
            w.block("stone", m - r * (0.7 - 0.2 * t), m + r * (0.7 - 0.2 * t), y1 + 0.16, y1 + 0.2 + h * 0.4, 0, 0.05 + 0.03 * t, 0.012)


def civic(bid, spec):
    """Escolta art deco: stepped piers, tall windows with closed louvres, shut bronze-studded doors."""
    K.zone = bid
    rng = random.Random(sum(map(ord, bid)) + 5)
    poly, top = G.ccw(spec["poly"]), spec["top"]
    flags = G.exposed(poly, bid)
    piece("civic")
    n = len(poly)
    K.prism("plaster", G.offset(poly, [-0.32 if f else 0 for f in flags]), 0, 3.6)
    K.prism("plaster", poly, 3.6, top)
    K.prism("plaster", G.offset(poly, [-0.7] * n), top, top + 0.8)
    K.band("stone", poly, flags, [(-0.32, 3.5), (0.05, 3.5), (0.05, 3.6), (0.2, 3.72), (0.32, 3.76), (0.32, 3.94), (0.1, 4.02), (-0.05, 4.02)])
    K.band("stone", poly, flags, [(-0.05, top - 0.75), (0.08, top - 0.75), (0.08, top - 0.55), (0.18, top - 0.45), (0.18, top - 0.25), (0.34, top - 0.12), (0.34, top + 0.06), (-0.1, top + 0.06)])
    for i in range(n):
        if not flags[i]:
            continue
        w = Wall(poly[i], poly[(i + 1) % n])
        prow = bid == "S_Teatro" and 4.1 < w.len < 4.3 and poly[i][1] < -29
        for up in (False, True):   # the street and the floors above it: a lower neighbour hides only the first
            for x, ok in parts(w, bid, 5.0 if up else 1.2):
                if ok:
                    civic_wall(x, top, up, prow, rng)
                elif not up:
                    x.panel("plaster", [(0, 0), (x.len, 0), (x.len, 3.52), (0, 3.52)], [], 0)
        if prow:  # the theatre fin, seen first from the attackers' spawn
            c = w.len / 2
            w.block("signboard", -0.3, w.len + 0.3, 3.5, 4.35, 0.1, 1.35, 0.05, back=True)
            w.block("steel", -0.4, w.len + 0.4, 3.32, 3.5, 0.05, 1.45, 0.03, back=True)
            f = Wall(w.at(-0.3, 1.35), w.at(w.len + 0.3, 1.35), outward=w.n)
            if abs(w.n[0]) < 0.1:
                N.write(f, "TEATRO", "Limelight", f.len / 2, 3.67, 0.54, 0, "gilt", "ink_black", 0.05)
            for s, h in ((0.5, 1.6), (0.34, 2.6), (0.18, 3.5)):
                w.block("stone", c - s, c + s, 4.6, top + h, 0, 0.5 + (0.5 - s) * 1.8, 0.04)


# Landmarks -------------------------------------------------------------------
def church():
    """The baroque front that leads to A, with a bell tower. Seen over the arcade, so relief is deep and simple."""
    piece("church")
    K.zone = ""
    rng = random.Random(1)
    x, z = -25.5, 40.0
    K.prism("plaster", G.rect((x, z + 6.2), (13, 11.6)), -1, 11.4)
    piece("roof_1896")
    K.teja_roof(G.rect((x, z + 6.2), (13, 11.6)), 11.4, 3.4, [0.4] * 4, step=0.55)
    piece("church")
    f = Wall((x - 7.2, z), (x + 7.2, z), outward=(0, -1))
    f.block("plaster", 0, 14.4, -1, 11.6, -0.6, 0.3, 0.04)
    d = 0.3
    ent = lambda y: [(0.2, y), (d + 0.1, y), (d + 0.1, y + 0.16), (d + 0.18, y + 0.2), (d + 0.18, y + 0.42), (d + 0.5, y + 0.56), (d + 0.5, y + 0.68), (0.2, y + 0.72)]
    for y in (6.0, 11.0):
        f.run("stone", -0.1, 14.5, ent(y))
        for k in range(36):  # dentils
            u = 0.2 + 14.0 * k / 35
            f.block("stone", u - 0.09, u + 0.09, y + 0.24, y + 0.42, d + 0.15, d + 0.34, 0)
    f.block("stone", -0.1, 14.5, -1, 0.7, 0, d + 0.3, 0.06)
    for u in (0.8, 4.35, 10.05, 13.6):
        for y0, y1 in ((0.7, 6.0), (6.72, 11.0)):
            for s in (-0.37, 0.37):
                h = y1 - y0
                K.turned("stone", f.at(u + s, d + 0.3), [(0.36, y0), (0.36, y0 + 0.16), (0.29, y0 + 0.26), (0.31, y0 + 0.36), (0.25, y0 + 0.44), (0.265, y0 + h * 0.4), (0.22, y1 - 0.62),
                                                          (0.27, y1 - 0.58), (0.24, y1 - 0.5), (0.36, y1 - 0.18), (0.4, y1 - 0.14), (0.4, y1)], 10)
            f.block("stone", u - 0.78, u + 0.78, y0, y0 + 0.14, d, d + 0.72, 0.03)

    def opening(m, r, y0, y1, door):
        line = K.arch_line(m - r, m + r, y0, y1)
        if door:
            K.plank_door(f, line, d + 0.03, rng)
        else:
            shutters(f, line, d + 0.02, rng)
        K.surround(f, m - r, m + r, y0, y1, r, rng, width=0.28, d=d + 0.16, stones=9)
        f.run("stone", m - r - 0.4, m + r + 0.4, [(d, y1 + 0.5), (d + 0.2, y1 + 0.5), (d + 0.34, y1 + 0.64), (d + 0.34, y1 + 0.74), (d, y1 + 0.78)])
    opening(7.2, 1.35, 0.7, 4.9, True)
    opening(7.2, 1.05, 7.5, 10.1, False)
    for u in (2.6, 11.8):
        opening(u, 0.72, 7.6, 9.8, False)
        opening(u, 0.72, 1.4, 4.4, False)
    y = 8.0
    for u in (5.5, 8.9):  # saints in shell niches
        K.turned("stone", f.at(u, d + 0.16), [(0.22, y), (0.24, y + 0.1), (0.2, y + 0.5), (0.2, y + 0.95), (0.23, y + 1.1), (0.08, y + 1.25), (0.13, y + 1.38), (0.1, y + 1.52), (0.02, y + 1.58)], 8)
        f.block("stone", u - 0.3, u + 0.3, y - 0.2, y, d, d + 0.4, 0.04)
    gable = [(1.2, 11.7), (13.2, 11.7), (12.9, 12.5), (12.0, 12.9), (11.0, 13.2), (10.5, 14.1), (9.9, 15.0), (8.7, 15.9), (7.2, 16.4), (5.7, 15.9), (4.5, 15.0), (3.9, 14.1), (3.4, 13.2), (2.4, 12.9), (1.5, 12.5)]
    f.slab("plaster", gable, -0.5, d, 0.05, back=True)
    for a, b in zip(gable[2:-1], gable[3:]):
        k = math.dist(a, b)
        nx, ny = -(b[1] - a[1]) / k * 0.17, (b[0] - a[0]) / k * 0.17
        f.slab("stone", [(a[0] + nx, a[1] + ny), (a[0] - nx, a[1] - ny), (b[0] - nx, b[1] - ny), (b[0] + nx, b[1] + ny)], -0.55, d + 0.16, 0.04, back=True)
    rose = lambda r, n: [(7.2 + r * math.cos(2 * math.pi * k / n), 13.5 + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    f.panel("capiz", rose(0.85, 16), [], d + 0.03)
    for k in range(16):
        a, b = rose(0.85, 16)[k], rose(0.85, 16)[(k + 1) % 16]
        c, e = rose(1.12, 16)[(k + 1) % 16], rose(1.12, 16)[k]
        f.slab("stone", [a, b, c, e], d, d + 0.17, 0.03)
    for k in range(8):
        t = math.pi * k / 4
        f.slab("stone", [(7.2 + 0.2 * math.cos(t) - 0.04 * math.sin(t), 13.5 + 0.2 * math.sin(t) + 0.04 * math.cos(t)), (7.2 + 0.2 * math.cos(t) + 0.04 * math.sin(t), 13.5 + 0.2 * math.sin(t) - 0.04 * math.cos(t)),
                         (7.2 + 0.86 * math.cos(t) + 0.04 * math.sin(t), 13.5 + 0.86 * math.sin(t) - 0.04 * math.cos(t)), (7.2 + 0.86 * math.cos(t) - 0.04 * math.sin(t), 13.5 + 0.86 * math.sin(t) + 0.04 * math.cos(t))], d + 0.03, d + 0.1, 0.01)
    f.block("iron", 7.11, 7.29, 16.3, 18.3, -0.2, -0.02, 0.02, back=True)
    f.block("iron", 6.55, 7.85, 17.4, 17.58, -0.2, -0.02, 0.02, back=True)
    for u in (0.5, 13.9):
        K.turned("stone", f.at(u, 0), [(0.36, 11.7), (0.36, 12.1), (0.16, 12.2), (0.34, 12.6), (0.36, 12.9), (0.14, 13.2), (0.2, 13.4), (0.02, 13.8)], 10)
    tx, tz, y = x + 10.6, z + 2.4, -1.0
    for k, (r, h) in enumerate(((3.3, 8.6), (3.0, 5.0), (2.7, 4.4), (2.3, 3.6))):
        p = G.ring((tx, tz), r, 8)
        K.prism("plaster", p, y, y + h)
        K.band("stone", p, [True] * 8, [(-0.02, y + h - 0.6), (0.1, y + h - 0.6), (0.1, y + h - 0.42), (0.34, y + h - 0.24), (0.34, y + h - 0.06), (0.1, y + h), (-0.02, y + h)])
        for i in range(8):
            g = Wall(p[i], p[(i + 1) % 8])
            for u, s in ((0, 1), (g.len, -1)):
                g.block("stone", min(u, u + s * 0.26), max(u, u + s * 0.26), y, y + h - 0.6, -0.02, 0.1, 0.02)
            m = g.len / 2
            line = K.arch_line(m - 0.52, m + 0.52, y + h * 0.3, y + h * 0.8, steps=6)
            shutters(g, line, 0.01, rng)
            K.surround(g, m - 0.52, m + 0.52, y + h * 0.3, y + h * 0.8, 0.52, rng, width=0.17, d=0.1, stones=5)
            if k in (1, 2) and g.n[1] < 0.5:
                b = g.at(m, 0.12)
                q = y + h * 0.42
                K.turned("bronze", b, [(0.36, q), (0.33, q + 0.08), (0.24, q + 0.3), (0.2, q + 0.55), (0.08, q + 0.68)], 10)
        y += h
    K.turned("teja", (tx, tz), [(2.62, y), (2.5, y + 0.7), (2.05, y + 1.5), (1.3, y + 2.15), (0.7, y + 2.4)], 16, lambda a, k, r: r * (1 + 0.03 * abs(math.cos(a * 4))))
    K.turned("stone", (tx, tz), [(0.62, y + 2.35), (0.62, y + 3.1), (0.78, y + 3.2), (0.5, y + 3.5), (0.12, y + 4.0)], 8)
    K.tube("iron", (tx, tz, y + 3.9), (tx, tz, y + 5.3), 0.05, 4)
    K.tube("iron", (tx - 0.4, tz, y + 4.8), (tx + 0.4, tz, y + 4.8), 0.05, 4)


def viaduct():
    """The LRT line: box girder, sound walls in panels, a train on the track and the ribbed station canopy."""
    piece("lrt")
    K.zone = ""
    v = next(r for r in G.SPEC["roofs"] if r["id"] == "LRT_Viaduct")
    (x0, z0), (x1, _), (_, z1), _ = v["poly"]
    c = (x0 + x1) / 2
    for s in range(11):  # one span each, so far ones can be skipped
        K.zone = f"span{s}"
        a, b = z0 + (z1 - z0) * s / 11, z0 + (z1 - z0) * (s + 1) / 11
        w = Wall((c, b), (c, a), outward=(-1, 0))
        w.run("concrete", 0.02, w.len - 0.02, [(-1.5, 6.0), (1.5, 6.0), (1.9, 6.75), (3.2, 6.95), (3.2, 7.3), (-3.2, 7.3), (-3.2, 6.95), (-1.9, 6.75)])
        for side in (1, -1):
            g = Wall((x0, b), (x0, a)) if side > 0 else Wall((x1, a), (x1, b))
            for k in range(4):
                p, q = g.len * k / 4, g.len * (k + 1) / 4
                g.block("concrete", p + 0.02, q - 0.02, 7.0, 8.2, -0.22, 0.04, 0.03, back=True)
                g.block("lrtblue", p + 0.14, q - 0.14, 7.62, 7.86, 0.03, 0.06, 0.01)
            g.run("concrete", 0, g.len, [(-0.28, 8.2), (0.1, 8.2), (0.1, 8.28), (-0.28, 8.28)])
            g.bar("steel", (0, 6.82, 0.05), (g.len, 6.82, 0.05), 0.05, 6)
        for x in (c - 1.55, c - 0.45, c + 0.55, c + 1.65):
            K.prism("steel", [(x, a), (x + 0.09, a), (x + 0.09, b), (x, b)], 7.3, 7.44)
        if b < 11:
            K.prism("steel", G.rect((x0 + 0.1, b - 0.4), (0.2, 0.2)), 7.3, 11.4)
            K.prism("steel", G.rect((c - 1, b - 0.4), (4.4, 0.1)), 11.0, 11.12)
            K.tube("steel", (x0 + 0.1, b - 0.4, 10.0), (c - 1, b - 0.4, 11.0), 0.035, 4)
    K.zone = "canopy"
    a, b, s = 11.0, 36.0, 14
    arc = lambda r: [(c + (4.9 + r) * math.cos(math.pi * k / s), 9.6 + (2.45 + r) * math.sin(math.pi * k / s)) for k in range(s + 1)]
    n = 10
    for k in range(n):
        p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
        for lift, hint in ((0.0, -1), (0.12, 1)):
            pts = arc(lift)
            K.stone()
            for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
                mid = ((xa + xb) / 2 - c, (ya + yb) / 2 - 9.6)
                K.face("lrtblue" if lift else "white", [(xa, p, ya), (xb, p, yb), (xb, q, yb), (xa, q, ya)], (mid[0] * hint, 0, mid[1] * hint * 3))
        inner, outer = arc(-0.16), arc(0.0)
        for j in range(s):  # ribs
            K.face("steel", [(*inner[j][:1], p, inner[j][1]), (*inner[j + 1][:1], p, inner[j + 1][1]), (*outer[j + 1][:1], p, outer[j + 1][1]), (*outer[j][:1], p, outer[j][1])], (0, -1, 0))
            K.face("steel", [(inner[j][0], p, inner[j][1]), (inner[j + 1][0], p, inner[j + 1][1]), (inner[j + 1][0], p + 0.14, inner[j + 1][1]), (inner[j][0], p + 0.14, inner[j][1])], (c - inner[j][0], 0, -1))
        for sx in (-1, 1):
            K.tube("steel", (c + sx * 3.05, p, 7.3), (c + sx * 4.7, p, 9.75), 0.09, 6)
    f = Wall((c - 4.9, a), (c + 4.9, a), outward=(0, -1))
    out, inn = arc(0.14), arc(-0.75)
    for j in range(s):
        f.slab("lrtyellow", [(p[0] - c + 4.9, p[1]) for p in (out[j], out[j + 1], inn[j + 1], inn[j])], 0, 0.28, 0, back=True)
    K.zone = "train"
    for k in range(3):
        train(c - 1.0, -36.5 + 10.6 * k, 10.2, first=k == 2)


def train(x, z, length, first):
    y, w2 = 7.55, 1.22
    for s, w in ((1, Wall((x - w2, z + length), (x - w2, z))), (-1, Wall((x + w2, z), (x + w2, z + length)))):
        w.run("silver", 0, w.len, [(-w2, y), (0.0, y), (0.05, y + 0.5), (0.05, y + 1.9), (-0.12, y + 2.45), (-0.5, y + 2.7), (-w2, y + 2.76)])
        w.block("lrtblue", 0.02, w.len - 0.02, y + 0.42, y + 0.66, 0.04, 0.06, 0)
        w.block("lrtyellow", 0.02, w.len - 0.02, y + 0.7, y + 0.78, 0.04, 0.06, 0)
        for k in range(6):
            a = 0.4 + (w.len - 0.8) * k / 6
            b = a + (w.len - 0.8) / 6 - 0.2
            w.block("glass", a, b, y + (0.2 if k % 2 else 1.0), y + 1.8, 0.03, 0.065, 0.02)
    for zz, out in ((z, (0, -1)), (z + length, (0, 1))):
        e = Wall((x - w2, zz), (x + w2, zz), outward=out)
        e.slab("silver", [(0, y), (2 * w2, y), (2 * w2, y + 1.9), (2 * w2 - 0.17, y + 2.45), (2 * w2 - 0.5, y + 2.7), (0.5, y + 2.7), (0.17, y + 2.45), (0, y + 1.9)], -0.02, 0.1 if not first else 0.3, 0.08)
        e.block("glass", 0.25, 2 * w2 - 0.25, y + 1.05, y + 1.95, 0.0, 0.32 if first else 0.12, 0.05)


# Vehicles --------------------------------------------------------------------
def sides(ctr, size, yaw, grow=0.0):
    """Walls round a turned box: front (local -v), right, back, left."""
    q = G.ccw(G.rect(ctr, (size[0] + grow, size[1] + grow), yaw))
    return [Wall(q[i], q[(i + 1) % 4]) for i in range(4)]


jeepney = vehicles.jeepney


# Cover on the new side ---------------------------------------------------------
def booth(c):
    """LRT ticket booth, closed for the day: one rounded steel shell, tiled base, shutters down, a bent canopy and a sign box."""
    piece("booth")
    K.zone = "booth"
    top = c["top"]
    p = G.ccw(G.rect(c["center"], c["size"]))
    q = C.round_poly(p, 0.34, 6)
    n = len(q)
    every = [True] * n
    ring = lambda poly, y: [(x, z, y) for x, z in poly]
    K.prism("concrete", G.offset(p, [-0.16] * 4), 0, 2.7)
    K.band("concrete", q, every, [(-0.14, 0), (0.05, 0), (0.05, 0.10), (0.02, 0.15), (-0.02, 0.17)])
    K.band("tile", q, every, [(-0.14, 0.15), (0.0, 0.15), (0.0, 0.92), (-0.14, 0.92)])
    K.band("steel", q, every, [(-0.14, 0.90), (0.05, 0.90), (0.10, 0.93), (0.115, 0.97), (0.10, 1.01), (0.05, 1.03), (-0.14, 1.04)])
    for i in range(4):  # corner posts: quarter-round pressed steel
        a = Wall(p[i], p[(i + 1) % 4])
        x, z = p[i]
        cx, cz = [sum(v[k] for v in p) / 4 for k in (0, 1)]
        sx, sz = math.copysign(0.30, cx - x), math.copysign(0.30, cz - z)
        K.turned("lrtblue", (x + sx, z + sz), [(0.29, 1.03), (0.29, 2.42)], 24, cap=False)
        m = 2 if a.len > 3 else 1
        for k in range(m):
            u0, u1 = 0.36 + (a.len - 0.72) * k / m, 0.36 + (a.len - 0.72) * (k + 1) / m
            F.rolap(a, u0 + 0.05, u1 - 0.05, 1.04, 2.1, -0.10, hood=0.3)
            N.rim(a, N.outline(u0 + 0.03, u1 - 0.03, 1.05, 2.36, "round"), "steel", -0.12, 0.0, 0.06)
    K.band("lrtblue", q, every, [(-0.2, 2.36), (0.02, 2.36), (0.06, 2.40), (0.06, 2.66), (0.02, 2.70), (-0.2, 2.70)])
    K.band("lrtyellow", q, every, [(0.05, 2.45), (0.075, 2.46), (0.075, 2.52), (0.05, 2.53)])
    # Canopy: one bent sheet with a soft nose, thicker in the middle
    C.skin("white", [ring(G.offset(q, [o] * n), y) for o, y in ((-0.25, 2.70), (0.10, 2.70), (0.40, 2.76), (0.47, 2.81), (0.47, 2.86), (0.42, 2.90), (0.10, 2.96), (-0.40, 3.02))])
    a, b = c["center"][0] - 1.6, c["center"][0] + 1.6
    for z, out in ((c["center"][1] - 0.24, (0, -1)), (c["center"][1] + 0.24, (0, 1))):
        w = Wall((a, z), (b, z), outward=out)
        low, high = 3.40, top + 0.26  # clear of the roof lip for a player who stands close
        line = N.outline(0, w.len, low, high, "round")
        w.slab("lrtblue", line, -0.24, 0.0, 0.0)
        N.rim(w, line, "lrtblue", -0.05, 0.03, 0.06)
        K.piece("signs")
        N.art(w, K.inset(line, 0.04), N.ONES["ticket"], 0, w.len, low, high, 0.012)
        K.piece("booth")
        for u in (0.4, w.len - 0.4):
            w.bar("steel", (u, 2.92, -0.12), (u, low + 0.04, -0.12), 0.05, 10)


def newsstand(c):
    """Mid kiosk: a shut newspaper stand with turned posts and a sagging cloth roof, high enough to hide a player."""
    piece("newsstand")
    K.zone = "newsstand"
    wall = c["center"][0] - c["size"][0] / 2   # its back stands to the house; nothing of it may pass this line
    c = {**c, "center": (c["center"][0] + 0.06, c["center"][1]), "size": (c["size"][0] - 0.24, c["size"][1])}
    p = G.ccw(G.rect(c["center"], c["size"], c.get("yaw", 0)))
    rng = random.Random(12)
    K.prism("joinery", G.offset(p, [-0.09] * 4), 0, 2.45)
    K.band("hardwood", p, [True] * 4, [(-0.09, 0), (0.03, 0), (0.03, 0.10), (0.0, 0.15), (-0.03, 0.18), (-0.09, 0.19)])
    K.band("hardwood", p, [True] * 4, [(-0.09, 0.90), (0.02, 0.92), (0.06, 0.95), (0.07, 0.985), (0.05, 1.02), (-0.09, 1.03)])
    K.band("hardwood", p, [True] * 4, [(-0.09, 2.14), (0.0, 2.16), (0.04, 2.22), (0.04, 2.27), (0.09, 2.33), (0.09, 2.38), (-0.09, 2.40)])
    for i in range(4):
        w = Wall(p[i], p[(i + 1) % 4])
        C.post("hardwood", *w.at(0.05, -0.05), 0.19, 0.91, 0.052)
        C.post("hardwood", *w.at(0.05, -0.05), 1.03, 2.16, 0.052)
        shutters(w, [(0.14, 1.06), (w.len - 0.14, 1.06), (w.len - 0.14, 2.12), (0.14, 2.12)], -0.05, rng)
        for k in range(3):  # raised and fielded panels
            a, b = 0.14 + (w.len - 0.28) * k / 3 + 0.03, 0.14 + (w.len - 0.28) * (k + 1) / 3 - 0.03
            N.rim(w, [(a, 0.25), (b, 0.25), (b, 0.85), (a, 0.85)], "joinery", -0.09, -0.02, 0.05)
            w.block("joinery", a + 0.06, b - 0.06, 0.31, 0.79, -0.09, -0.035, 0.03)
    put = K.put
    K.put = lambda m, v, f: put(m, [(max(q[0], wall + 0.13 + 0.012 * (q[2] - 2.2)), q[1], q[2]) for q in v], f)   # the cloth is tied flat to the house on that side
    C.canopy(p, 2.40, 0.62, 0.45, 0.45, ["tarp"], 5)
    K.put = put
    street.cap(c, 3.02, 0.45)
    K.piece("signs")
    w = max((Wall(p[i], p[(i + 1) % 4]) for i in range(4)), key=lambda q: q.n[0])
    N.board(w, 0.12, w.len - 0.12, 2.42, 2.80, N.ONES["diyaryo"], 0.47)


def guard(c):
    """Footbridge and concourse guards: painted posts, a round handrail and closed sheet panels."""
    piece("booth")
    K.zone = "guards"
    p = G.ccw(c["poly"])
    base, top = c["base"], c["top"]
    i = max(range(len(p)), key=lambda q: math.dist(p[q], p[(q + 1) % len(p)]))
    f, g = Wall(p[i], p[(i + 1) % len(p)]), Wall(p[(i + 2) % len(p)], p[(i + 3) % len(p)])
    d = math.dist(p[(i + 1) % len(p)], p[(i + 2) % len(p)])
    n = max(1, round(f.len / 1.5))
    f.block("concrete", 0, f.len, base, base + 0.12, -d, 0, 0.02, back=True)
    for w in (f, g):
        for k in range(n + 1):
            u = min(max(w.len * k / n, 0.05), w.len - 0.05)
            w.block("steel", u - 0.05, u + 0.05, base + 0.12, top - 0.04, -d / 2, -0.03, 0.012)
        for k in range(n):
            a, b = w.len * k / n + 0.07, w.len * (k + 1) / n - 0.07
            if b - a < 0.2:
                continue
            w.block("lrtblue", a, b, base + 0.18, top - 0.13, -d / 2, -0.09, 0.02)
            w.block("steel", a, b, base + 0.4, base + 0.43, -0.09, -0.07, 0)
            if top - base > 1.5:  # tall screens carry one yellow band above eye level
                w.block("lrtyellow", a, b, top - 0.5, top - 0.3, -0.09, -0.07, 0)
        w.block("steel", 0, w.len, top - 0.13, top - 0.06, -d / 2, -0.03, 0.01)
    f.bar("steel", (0, top - 0.04, -d / 2), (f.len, top - 0.04, -d / 2), 0.045, 8)


def aljibe(c):
    """The rain cistern of the terrace: tuff courses, a stone cornice, a lime vault on top and a plank hatch on both long sides."""
    piece("azotea")
    K.zone = "aljibe"
    p = G.ccw(G.rect(c["center"], c["size"]))
    rng = random.Random(1896)
    y, top, every = c["base"], c["top"], [True] * 4
    K.prism("adobe", G.offset(p, [-0.05] * 4), y, top - 0.1)
    K.band("stone", p, every, [(-0.05, y), (0.05, y), (0.05, y + 0.14), (0.0, y + 0.2), (-0.05, y + 0.2)])
    K.band("stone", p, every, [(-0.05, top - 0.34), (0.02, top - 0.32), (0.03, top - 0.24), (0.09, top - 0.18), (0.11, top - 0.10), (0.11, top - 0.04), (0.04, top), (-0.14, top)])
    step = (top - y - 0.54) / 6
    for i in range(4):
        w = Wall(p[i], p[(i + 1) % 4])
        door = w.len > 1.6
        a, b = w.len / 2 - 0.42, w.len / 2 + 0.42
        for r in range(6):
            y0, u = y + 0.2 + step * r, -(0.28 if (r + i) % 2 else 0)
            while u < w.len - 0.01:
                e = u + rng.uniform(0.5, 0.78)
                for s, t in ([(max(u, 0), min(e, w.len))] if not door or r == 5 else [(max(u, 0), min(e, a - 0.12)), (max(u, b + 0.12), min(e, w.len))]):
                    if t - s > 0.07:
                        w.block("adobe", s + 0.005, t - 0.005, y0 + 0.005, y0 + step - 0.005, -0.06, rng.uniform(-0.004, 0.018), 0.022)
                u = e
        if not door:
            continue
        head = y + 0.2 + step * 5
        for k in range(5):   # dressed jambs and one lintel
            for s, t in ((a - 0.12, a), (b, b + 0.12)):
                w.block("stone", s + 0.003, t - 0.003, y + 0.2 + step * k + 0.004, y + 0.2 + step * (k + 1) - 0.004 - (0.2 if k == 4 else 0), -0.06, 0.04, 0.016)
        w.block("stone", a - 0.12, b + 0.12, head - 0.2, head - 0.005, -0.06, 0.055, 0.02)
        piece("house_upper")
        for k in range(5):
            u0, u1 = a + (b - a) * k / 5, a + (b - a) * (k + 1) / 5
            w.block("joinery", u0 + 0.004, u1 - 0.004, y + 0.2, head - 0.2, -0.05, -0.012, 0.01)
        for v in (y + 0.45, head - 0.5):
            w.block("iron", a + 0.02, b - 0.14, v, v + 0.05, -0.012, 0.0, 0.004)
        K.turned_out(w, "iron", b - 0.12, (y + head) / 2, -0.012, 0.045, 0.02, 12)
        piece("azotea")
    ring = lambda o, h: [(x, z, top + h) for x, z in C.round_poly(G.offset(p, [o] * 4), 0.10, 4)]
    C.skin("plaster", [ring(-0.10, -0.05), ring(-0.10, 0.03), ring(-0.16, 0.12), ring(-0.30, 0.21), ring(-0.48, 0.265), ring(-0.62, 0.28)])
    K.zone = ""


def machines(c):
    """Four ticket machines of the station, back to back in one pressed steel shell: dead screens, coin slots, a line map on each end."""
    piece("booth")
    K.zone = "machines"
    p = G.ccw(G.rect(c["center"], c["size"]))
    q = C.round_poly(p, 0.12, 4)
    y, top, every = c["base"], c["top"], [True] * len(q)
    K.band("concrete", q, every, [(-0.14, y), (0.04, y), (0.04, y + 0.09), (0.0, y + 0.13), (-0.14, y + 0.14)])
    K.prism("steel", G.offset(p, [-0.13] * 4), y, top - 0.05)
    K.band("white", q, every, [(-0.14, y + 0.13), (0.0, y + 0.13), (0.0, top - 0.44), (-0.14, top - 0.44)])
    K.band("lrtblue", q, every, [(-0.2, top - 0.46), (0.03, top - 0.46), (0.06, top - 0.42), (0.06, top - 0.06), (0.02, top), (-0.2, top)])
    K.band("lrtyellow", q, every, [(0.05, top - 0.39), (0.075, top - 0.38), (0.075, top - 0.32), (0.05, top - 0.31)])
    K.prism("steel", G.offset(p, [-0.18] * 4), top - 0.03, top + 0.03, 0.02)
    for i in range(4):
        w = Wall(p[i], p[(i + 1) % 4])
        if w.len < 1.6:
            a, b = 0.2, w.len - 0.2
            line = N.outline(a, b, y + 0.34, top - 0.56, "round")
            N.rim(w, line, "steel", -0.01, 0.03, 0.05)
            street.linemap(w, a + 0.07, b - 0.07, y + 0.42, top - 0.64, 0.006)
            continue
        for k in range(2):
            a, b = 0.14 + (w.len - 0.28) * k / 2 + 0.03, 0.14 + (w.len - 0.28) * (k + 1) / 2 - 0.03
            m = (a + b) / 2
            N.rim(w, N.outline(a, b, y + 0.24, top - 0.52, "round"), "lrtblue", -0.01, 0.03, 0.05)
            w.slab("steel", N.outline(a + 0.1, b - 0.1, y + 1.12, y + 1.66, "round"), -0.01, 0.022, 0.01)
            w.slab("rubber", N.outline(a + 0.14, b - 0.14, y + 1.16, y + 1.62, "round"), 0.022, 0.026, 0.0)   # a dead screen: only cracks glow
            w.block("lrtyellow", a + 0.1, b - 0.1, y + 1.74, y + 1.86, -0.01, 0.012, 0.006)
            w.block("steel", a + 0.1, m - 0.05, y + 0.84, y + 1.04, -0.01, 0.02, 0.01)
            for r in range(3):
                for s in range(3):
                    w.block("iron", a + 0.13 + 0.075 * s, a + 0.185 + 0.075 * s, y + 0.862 + 0.055 * r, y + 0.902 + 0.055 * r, 0.02, 0.028, 0.0)
            w.block("silver", m + 0.06, b - 0.1, y + 0.84, y + 1.04, -0.01, 0.02, 0.01)
            w.block("iron", m + 0.12, b - 0.16, y + 0.93, y + 0.95, 0.02, 0.024, 0.0)
            w.block("steel", a + 0.1, b - 0.1, y + 0.40, y + 0.68, -0.01, 0.02, 0.012)   # the tray where tickets fall
            w.block("iron", a + 0.15, b - 0.15, y + 0.45, y + 0.62, 0.02, 0.024, 0.0)
            w.block("steel", a + 0.13, b - 0.13, y + 0.42, y + 0.46, 0.02, 0.09, 0.012, back=True)
    K.zone = ""


def stair_screen(c):
    """A wind screen on the rail of the station stair, in the sheet and posts of the deck guards. Its foot climbs with the coping."""
    piece("booth")
    K.zone = "St_ConcourseScreen"
    (x0, z0), (x1, _), (_, z1), _ = c["poly"]
    q = next(s for s in G.SPEC["stairs"] if s["id"] == "St_ConcourseSite")
    foot = lambda z: (z - q["from"][1] - 0.25) / (q["to"][1] - q["from"][1] - 0.25) * q["y1"] + 0.92   # the cheek of stairs()
    x, top = (x0 + x1) / 2, c["top"]
    for z in (z0 + 0.05, (z0 + z1) / 2, z1 - 0.05):
        K.prism("steel", G.rect((x, z), (0.10, 0.10)), foot(z) - 0.1, top - 0.04, 0.012)
    for a, b in ((z0 + 0.12, (z0 + z1) / 2 - 0.07), ((z0 + z1) / 2 + 0.07, z1 - 0.12)):
        for side in (-1, 1):
            w = Wall((x, a), (x, b), outward=(side, 0))
            at = lambda u: a + u if w.u[1] > 0 else b - u
            line = [(0, foot(at(0)) + 0.32), (w.len, foot(at(w.len)) + 0.32), (w.len, top - 0.13), (0, top - 0.13)]
            w.slab("lrtblue", line, 0, 0.02, 0.012)
            w.block("lrtyellow", 0, w.len, top - 0.5, top - 0.3, 0.02, 0.03, 0)
    K.tube("steel", (x, z0, top - 0.04), (x, z1, top - 0.04), 0.045, 8)
    K.zone = ""


def undercroft():
    """Faces below the raised floors. They were blank; now each one is a closed shop or a tuff wall of its own year."""
    bridges_ = [G.ccw(q["poly"]) for q in G.SPEC["decks"]]  # thin floors on beams: players walk below, so the wall there shows
    solid = [G.ccw(q["poly"]) for q in G.SPEC["platforms"]] + [q for _, q, base, _ in G.BLOCKS if base < 1]
    for q in G.SPEC["platforms"]:
        old, K.zone = q["era"] == "1896", q["id"]
        rng = random.Random(sum(map(ord, q["id"])))
        row = F.Row(rng)
        p = G.ccw(q["poly"])
        for a, b in zip(p, p[1:] + p[:1]):
            w = Wall(a, b)
            cut = parts(w, q["id"], 1.2)
            if w.len < 1 or not any(ok for _, ok in cut) or (old and (max(a[0], b[0]) < -11.4 or any(G.inside(w.at(w.len * t, 0.3), s) for t in (0.3, 0.7) for s in solid))):
                continue
            under = any(G.inside(w.at(w.len * t, 0.3), s) for t in (0.3, 0.7) for s in bridges_)
            if old:
                piece("azotea")
                for r in range(4):
                    u = -(0.3 if r % 2 else 0)
                    while u < w.len - 0.01:
                        e = u + rng.uniform(0.55, 0.85)
                        if min(e, w.len) - max(u, 0) > 0.06:
                            w.block("adobe", max(u, 0) + 0.005, min(e, w.len) - 0.005, 0.33 * r + 0.005, 0.33 * (r + 1) - 0.005, -0.02, 0.035 + rng.uniform(-0.01, 0.012), 0.022)
                        u = e
                w.run("stone", 0, w.len, [(-0.02, 1.32), (0.07, 1.32), (0.07, 1.39), (0.0, 1.46), (-0.02, 1.46)])
                for x in (x for x, ok in cut if ok):
                    n = max(1, round(x.len / 2.6))
                    for k in range(n):
                        m = x.len * (k + 0.5) / n
                        line = K.arch_line(m - 0.7, m + 0.7, 1.5, 3.0, rise=0.7)
                        x.panel("adobe", line, [], 0.01)
                        K.surround(x, m - 0.7, m + 0.7, 1.5, 3.0, 0.7, rng, width=0.17, d=0.075)
                if not under:
                    w.run("stone", 0, w.len, [(-0.05, 3.4), (0.06, 3.4), (0.1, 3.5), (0.2, 3.58), (0.2, 3.7), (0.12, 3.78), (-0.05, 3.78)])
                continue
            piece("shop_2026")
            w.panel("paint", [(0, 0), (w.len, 0), (w.len, 3.79 if under else 3.42), (0, 3.79 if under else 3.42)], [], 0.008)   # the raised floor behind is a bare block
            for x in (x for x, ok in cut if ok):
                n = max(1, round(x.len / 3.0))
                for k in range(n + 1):
                    u = min(max(x.len * k / n, 0.16), x.len - 0.16)
                    x.block("paint", u - 0.16, u + 0.16, 1.0, 3.4, -0.02, 0.1, 0.025)
                    x.block("dado", u - 0.16, u + 0.16, 0, 1.0, -0.02, 0.105, 0.025)
                    x.block("white", u - 0.165, u + 0.165, 0.99, 1.04, -0.02, 0.112, 0)
                for k in range(n):
                    u0, u1 = x.len * k / n + 0.18, x.len * (k + 1) / n - 0.18
                    if u1 - u0 < 0.8:
                        continue
                    spec = trade()[0] if u1 - u0 > 1.5 else None
                    F.build(row.next(spec, u1 - u0 > 1.9), x, u0, u1, 0.06, 2.4, 0.015, rng)   # in front of the block, never inside it
                    if u1 - u0 > 1.5:
                        board(x, u0 + 0.05, u1 - 0.05, 2.76, 3.34, spec, 0.02)
                        if k % 2 == 0:
                            tubelight(x, (u0 + u1) / 2, 2.62)
            if not under:
                w.run("concrete", 0, w.len, [(-0.05, 3.4), (0.12, 3.4), (0.12, 3.7), (0.05, 3.78), (-0.05, 3.78)])
    K.zone = ""


def stairs():
    """Cheeks for the plain stair blocks: tuff courses on the old side, poured panels and a round rail on the new side."""
    for q in G.SPEC["stairs"]:
        if q["y1"] < q["y0"]:
            continue
        old, half = q["era"] == "1896", q["width"] / 2
        f = Wall(q["from"], q["to"])
        rng = random.Random(q["id"])
        rear = q["id"].endswith("Rear")
        n = max(3, round(q["y1"] / 0.17))
        K.zone = q["id"]
        for side in (-1, 1):
            w = Wall(f.at(0, side * half), f.at(f.len, side * half), outward=(f.n[0] * side, f.n[1] * side))
            lift = 0.12 if rear else 0.92
            top = lambda u: max(0.0, u - 0.25) / (f.len - 0.25) * q["y1"] + lift
            piece("azotea" if old else "booth")
            start = 0.0 if rear else 0.25
            if old:
                for r in range(16):
                    y0, y1 = 0.33 * r, 0.33 * (r + 1)
                    u = start - (0.3 if r % 2 else 0)
                    while u < w.len - 0.02:
                        e = u + rng.uniform(0.55, 0.85)
                        a, b = max(u, start) + 0.005, min(e, w.len) - 0.005
                        u = e
                        t0, t1 = min(y1, top(a)) - 0.005, min(y1, top(b)) - 0.005
                        if b - a < 0.08 or t1 < y0 + 0.05:
                            continue
                        line = [(a, y0 + 0.005), (b, y0 + 0.005), (b, t1), (a, max(t0, y0 + 0.02))]
                        if t0 < y0 + 0.02:
                            c = a + (b - a) * (y0 + 0.02 - t0) / (t1 - t0)
                            line = [(c, y0 + 0.005), (b, y0 + 0.005), (b, t1)]
                        w.slab("adobe", line, -0.02, 0.03 + rng.uniform(-0.008, 0.01), 0.018)
            else:
                k = round(w.len / 1.4)
                for i in range(k):
                    a, b = max(start, w.len * i / k) + 0.012, w.len * (i + 1) / k - 0.012
                    w.slab("concrete", [(a, 0.01), (b, 0.01), (b, top(b) - 0.02), (a, top(a) - 0.02)], -0.02, 0.03, 0.02)
                    for u, y in ((a + 0.2, 0.24), (b - 0.2, 0.24), (b - 0.2, top(b) - 0.42)):  # form ties
                        K.turned_out(w, "iron", u, y, 0.028, 0.022, 0.004, 10)
                    # the colours of the station climb with the steps: they point players to the deck
                    for h0, h1, m in ((0.0, 0.62, "lrtblue"), (0.66, 0.74, "lrtyellow")):
                        ha, hb = top(a) - 1.0 + h0, top(b) - 1.0 + h0
                        up = h1 - h0
                        if min(ha, hb) > 0.06 and not rear:
                            K.face(m, [w.p(a + 0.03, ha, 0.0315), w.p(b - 0.03, hb, 0.0315), w.p(b - 0.03, hb + up, 0.0315), w.p(a + 0.03, ha + up, 0.0315)], (*w.n, 0))
            if rear:
                continue
            a, b, d0 = start - 0.03, w.len, -0.17
            m = "stone" if old else "concrete"   # coping
            sec = [(d0, 0.0), (0.06, 0.0), (0.075, 0.03), (0.06, 0.08), (0.0, 0.10), (d0 + 0.03, 0.10), (d0 - 0.03, 0.05)]
            C.skin(m, [[w.p(u, top(u) + h - 0.03, d) for d, h in sec] for u in (a, b)])
            if not old:
                C.pipe("steel", [w.p(a + 0.1, top(a), -0.07), w.p(a + 0.1, top(a) + 0.2, -0.07), w.p(b - 0.1, top(b - 0.1) + 0.2, -0.07), w.p(b - 0.1, top(b - 0.1), -0.07)], 0.028, 8)
        if q["id"] == "St_MidBridge":  # players pass behind this stair, so its back is the bridge storeroom
            e = Wall(f.at(f.len, -half), f.at(f.len, half), outward=f.u)
            piece("shop_2026")
            for u in (0.17, e.len - 0.17):
                e.block("concrete", u - 0.17, u + 0.17, 0, 3.3, -0.02, 0.1, 0.025)
            e.block("concrete", 0, e.len, 2.36, 2.62, -0.02, 0.08, 0.025)
            F.gate(e, 0.36, 1.98, 0.04, 2.34, 0.02)
            F.walled(e, 2.0, e.len - 0.35, 0, 2.36, 0.02, rng)
            N.card_on(e, 2.55, 1.35, 0.09, N.CARDS[0])
            for u in (0.9, 1.7, 2.5):  # three air slots over the beam
                e.block("steel", u - 0.26, u + 0.26, 2.82, 3.02, -0.02, 0.03, 0.01)
        if not old:   # yellow edge on every step: safer, and it leads the eye up
            piece("booth")
            for i in range(n):
                u, y = f.len * i / n, q["y1"] * (i + 1) / n + 0.0055
                K.face("lrtyellow", [f.p(u, y, -half + 0.16), f.p(u + 0.045, y, -half + 0.16), f.p(u + 0.045, y, half - 0.16), f.p(u, y, half - 0.16)], (0, 0, 1))
    K.zone = ""


def eatery_sign():
    """The carinderia sign over the way into B Short."""
    piece("shop_2026")
    K.zone = "Karinderya"
    w = Wall((19.2, -5.1), (23.8, -5.1), outward=(0, -1))
    N.board(w, 0.5, 4.1, 4.35, 5.25, N.ONES["karinderya"], 0.0)
    awning(w, 0.05, 2.28, 3.8, 1.2, random.Random(3))
    awning(w, 2.32, 4.55, 3.8, 1.2, random.Random(3))
    K.zone = ""


def leaf_blade(tip, base, wide, up, m="leaf"):
    """One folded leaf, seen from both sides."""
    a, b = Vector(base), Vector(tip)
    side = (b - a).cross(up).normalized() * wide
    mid = a.lerp(b, 0.45)
    lift = up * wide * 0.35
    for s in (1, -1):
        K.face(m, [a, mid + side + lift, b], up * s)
        K.face(m, [a, b, mid - side + lift], up * s)


def palm(x, z, h, seed):
    """Coconut palm: ringed leaning trunk, a crown shaft, nuts and feathered fronds."""
    piece("tree")
    rng = random.Random(seed)
    rings = []
    for k in range(int(h / 0.45) + 1):
        y = -1 + (h + 1) * k / int(h / 0.45)
        q = 0.13 + 0.1 * max(0, 1 - (y + 1) / 1.6) ** 2
        rings += [(q, y), (q * 1.13, y + 0.06)]
    K.turned("hardwood", (x, z), rings, 12, lambda a, k, q: q)
    for i in range(6):
        a = 6.28 * i / 6
        K.turned("hardwood", (x + 0.2 * math.cos(a), z + 0.2 * math.sin(a)), [(0.02, h - 0.34), (0.11, h - 0.25), (0.11, h - 0.13), (0.02, h - 0.05)], 8)
    count = 15
    for i in range(count):
        a, L = 2 * math.pi * i / count * 2 + rng.uniform(-0.15, 0.15), rng.uniform(2.0, 2.7)
        rise = rng.uniform(0.15, 1.15) if i % 2 else rng.uniform(-0.35, 0.3)
        flat = Vector((math.cos(a), math.sin(a), 0))
        rib = lambda t: Vector((x, z, h)) + flat * L * (t - 0.12 * t * t) + Vector((0, 0, rise * t - (0.75 + rise * 0.8) * t * t * L * 0.5))
        K.stone()
        while L > 0.9 and any(street.into(rib(t), 0.05) for t in (0.5, 0.8, 1.0)):   # a frond that would touch a wall is cut short
            L -= 0.3
        cross = Vector((-flat.y, flat.x, 0))
        n = 13
        for k in range(n):
            t = 0.12 + 0.86 * k / n
            p, ahead = rib(t), (rib(t + 0.05) - rib(t)).normalized()
            size = 0.62 * math.sin(math.pi * min(1, t * 0.85 + 0.18)) + 0.1
            for s in (-1, 1):
                tip = p + (cross * s * 0.9 + ahead * 0.65 + Vector((0, 0, -0.42))).normalized() * size
                leaf_blade(tip, p, 0.055, Vector((0, 0, 1)))
        for k in range(5):
            K.tube("leaf", rib(k / 5), rib((k + 1) / 5), 0.032 * (1 - k / 7), 4, 0.032 * (1 - (k + 1) / 7))


# The bridge ------------------------------------------------------------------
def bridges():
    """The rift below each plant site, and the panels that hold it."""
    R.build()
    K.zone = ""


# Vista -----------------------------------------------------------------------
def vista():
    """Three layers behind the map. Near roofs carry real windows, landmarks tell each side's story, far shapes only make a skyline."""
    piece("vista")
    rng = random.Random(42)
    for i in range(46):
        a = 2 * math.pi * i / 46
        K.zone = f"near{i // 3}"
        r = rng.uniform(62, 74)
        c = (r * math.cos(a), r * math.sin(a) + 2)
        old = c[0] < 4
        yaw = math.degrees(-a) + rng.uniform(-6, 6)
        if old:
            far_house(c, (rng.uniform(9, 13), rng.uniform(8, 10)), yaw, rng)
        else:
            far_block(c, (rng.uniform(8, 13), rng.uniform(8, 11)), yaw, rng.uniform(8, 20), rng)
    K.zone = "mid"
    for k in range(12):  # second row, looser and taller, so roofs overlap
        a = math.radians(rng.uniform(100, 260))
        K.zone = f"midw{int(math.degrees(a)) // 40}"
        far_house((rng.uniform(84, 100) * math.cos(a), 92 * math.sin(a)), (12, 10), math.degrees(-a), rng, lift=rng.uniform(1.5, 4))
    for k in range(12):
        a = math.radians(rng.uniform(-75, 80))
        K.zone = f"mide{int(math.degrees(a) + 90) // 40}"
        far_block((rng.uniform(84, 104) * math.cos(a), 94 * math.sin(a)), (rng.uniform(10, 15), 12), math.degrees(-a), rng.uniform(20, 38), rng)
    K.zone = "landmarks"
    dome((-84, 34), 1.7)
    dome((-70, -72), 0.8)
    for x, z, s in ((-92, 8, 1.5), (-104, -8, 1.9), (-90, -26, 1.35)):
        masts(x, z, s)
    crane((78, 52), 42, 215)
    crane((96, -30), 50, 150)
    billboard((58, 30), 13, 100)
    billboard((55, -28), 12, 70)
    for x, z, t in ((-40, 35.1, 4), (-27, 35.4, -7), (-19.5, 34.9, 10)):
        banca(x, z, t)
    K.zone = "birds"
    for x, z, y in ((-70, 34, 40), (-66, 37, 43), (-62, 33, 41), (-74, 30, 45), (-58, 38, 44), (52, 66, 46), (57, 63, 49), (61, 68, 47), (12, 96, 52), (17, 99, 55), (8, 101, 50), (-24, -84, 48), (-19, -87, 51)):
        t, s_ = rng.uniform(0, 6.28), rng.uniform(0.8, 1.1)
        f, r_ = Vector((math.cos(t), math.sin(t), 0)), Vector((-math.sin(t), math.cos(t), 0))
        c, lift = Vector((x, z, y)), rng.uniform(0.15, 0.55)
        K.stone()
        for g in (-1, 1):   # a wing bends once, like a gull's
            elbow = c + r_ * g * 0.55 * s_ + Vector((0, 0, lift * s_)) + f * 0.12
            tip = c + r_ * g * 1.25 * s_ + Vector((0, 0, lift * 0.55 * s_)) - f * 0.28
            for n_ in (1, -1):
                K.face("hardwood", [tuple(c + f * 0.30), tuple(elbow + f * 0.1), tuple(elbow - f * 0.26), tuple(c - f * 0.30)], (0, 0, n_))
                K.face("hardwood", [tuple(elbow + f * 0.1), tuple(tip), tuple(elbow - f * 0.26)], (0, 0, n_))
    K.zone = "sky"
    for i in range(64):
        a = 2 * math.pi * i / 64 + rng.uniform(-0.04, 0.04)
        r, w = rng.uniform(125, 170), rng.uniform(8, 15)
        new = math.cos(a) > -0.05
        h = rng.uniform(16, 30) + (rng.uniform(5, 38) if new else 0)
        c, yaw = (r * math.cos(a), r * math.sin(a)), rng.uniform(0, 90)
        if new:
            tower(c, w, yaw, h, rng)
        else:
            K.prism("far", G.rect(c, (w * 1.3, w), yaw), -2, h * 0.4)
    ridge([(-215, -120, 14), (-205, -80, 26), (-212, -45, 40), (-205, -20, 30), (-210, 10, 22), (-205, 45, 34), (-212, 80, 24), (-200, 120, 12)])
    ridge([(-110, 205, 14), (-70, 212, 27), (-30, 205, 46), (-5, 210, 58), (18, 206, 40), (60, 212, 24), (110, 204, 12)])
    K.zone = ""


def ridge(pts):
    """Bataan across the bay and Arayat inland: one soft line each."""
    fine = []
    for (a, b, h), (c, d, k) in zip(pts, pts[1:]):
        for t in range(4):
            s = t / 4
            e = s * s * (3 - 2 * s)
            fine.append((a + (c - a) * s, b + (d - b) * s, h + (k - h) * e + 1.6 * math.sin(a + 9 * s)))
    fine.append(pts[-1])
    for p, q in zip(fine, fine[1:]):
        K.face("haze", [(p[0], p[1], -3), (q[0], q[1], -3), (q[0], q[1], q[2]), (p[0], p[1], p[2])], (-p[0], -p[1], 0))


def rod(m, a, b, r):
    """A square bar without ends: the cheapest honest strut for things sixty metres away."""
    a, b = Vector(a), Vector(b)
    ax = (b - a).normalized()
    s = ax.cross(Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))).normalized() * r
    t = ax.cross(s)
    K.stone()
    q = [s + t, t - s, -s - t, s - t]
    for i in range(4):
        n = q[i] + q[(i + 1) % 4]
        K.face(m, [tuple(a + q[i]), tuple(a + q[(i + 1) % 4]), tuple(b + q[(i + 1) % 4]), tuple(b + q[i])], tuple(n))


def seen(w, c):
    """Only walls that look towards the map carry detail."""
    return w.n[0] * c[0] + w.n[1] * c[1] < 0


def tiled(A, B, C, D, y0, y1, rng, step=0.62):
    """One slope of barrel tiles as folded rows, with two course lines. Corners run eave, eave, ridge, ridge."""
    A, B, C, D = (Vector((*p, y)) for p, y in ((A, y0), (B, y0), (C, y1), (D, y1)))
    n = max(3, round((B - A).length / step))
    up = (B - A).cross(D - A if (D - A).length > 0.01 else C - A).normalized()
    up = up if up.z > 0 else -up
    for band_ in range(3):
        v0, v1 = band_ / 3, (band_ + 1) / 3
        K.stone()
        lift = lambda v: 0.05 if v == v0 else 0.0
        for k in range(n):
            def at(u, v, h):
                return tuple(A.lerp(B, u).lerp(D.lerp(C, u), v) + up * (h + lift(v)))
            u0, u1 = k / n, (k + 1) / n
            m0, m1 = u0 + 0.22 / n, u1 - 0.22 / n
            for p, q, h, g, lean in ((u0, m0, 0.0, 0.13, -1), (m0, m1, 0.13, 0.13, 0), (m1, u1, 0.13, 0.0, 1)):
                side = (B - A).normalized() * lean
                K.face("teja", [at(p, v0, h), at(q, v0, g), at(q, v1, g), at(p, v1, h)], tuple(up + side))


def far_house(c, size, yaw, rng, lift=0.0):
    """A house of the old city, finished like the ones in the street: dressed corners, corbels, sliding capiz, balusters, tiled hips."""
    p = G.ccw(G.rect(c, size, yaw))
    s, t = 3.4 + lift, 6.4 + lift + rng.uniform(0, 1.2)
    K.prism("plaster", p, -2, s)
    q = G.offset(p, [0.5] * 4)
    K.prism("hardwood", q, s, t)
    K.band("stone", p, [True] * 4, [(0, s - 0.55), (0.10, s - 0.50), (0.10, s - 0.36), (0, s - 0.30)])
    K.band("hardwood", q, [True] * 4, [(0, s - 0.05), (0.14, s), (0.14, s + 0.2), (0.04, s + 0.26), (0, s + 0.3)])
    K.band("hardwood", q, [True] * 4, [(0, t - 0.42), (0.10, t - 0.40), (0.10, t - 0.30), (0, t - 0.26)])
    for i in range(4):
        w = Wall(q[i], q[(i + 1) % 4])
        if not seen(w, c):
            continue
        n = max(2, round(w.len / 1.9))
        y0, y1 = s + 1.05, t - 0.52
        for k in range(n):
            a, b = w.len * k / n + 0.12, w.len * (k + 1) / n - 0.12
            w.block("hardwood", a - 0.24, a, s + 0.3, t - 0.42, 0, 0.10, 0)
            w.block("hardwood", a, b, y0 - 0.12, y0, 0, 0.12, 0)
            h = (b - a) / 2
            open_ = rng.random() < 0.35     # sliding leaves: one half stands open behind the other
            for j, m in ((0, "capiz"), (1, "joinery" if open_ else "capiz")):
                x0, x1 = a + h * j, a + h * (j + 1)
                w.strip(m, x0, x1, y0, y1, 0.03)
                if m == "capiz":
                    for g in (1, 2):
                        w.strip("hardwood", x0 + h * g / 3 - 0.02, x0 + h * g / 3 + 0.02, y0, y1, 0.05)
                    for g in (1, 2, 3):
                        w.strip("hardwood", x0, x1, y0 + (y1 - y0) * g / 4 - 0.02, y0 + (y1 - y0) * g / 4 + 0.02, 0.05)
                else:
                    for g in range(7):
                        w.strip("hardwood", x0 + 0.06, x1 - 0.06, y0 + (y1 - y0) * (g + 0.25) / 7, y0 + (y1 - y0) * (g + 0.6) / 7, 0.05)
            w.strip("hardwood", a + h - 0.04, a + h + 0.04, y0, y1, 0.07)
            for g in range(max(4, round((b - a) / 0.24))):   # ventanilla balusters below the sill
                u = a + (b - a) * (g + 0.5) / max(4, round((b - a) / 0.24))
                w.strip("stone" if lift else "hardwood", u - 0.04, u + 0.04, s + 0.34, y0 - 0.14, 0.06)
            for g in range(3):       # pierced frieze under the eave
                u = a + (b - a) * (g + 0.5) / 3
                w.strip("joinery", u - 0.16, u + 0.16, t - 0.24, t - 0.06, 0.02)
        for k in range(round(w.len / 1.3) + 1):   # corbels
            u = min(max(w.len * k / round(w.len / 1.3), 0.1), w.len - 0.1)
            w.slab("hardwood", [(u - 0.08, s - 0.42), (u + 0.08, s - 0.42), (u + 0.08, s - 0.04), (u - 0.08, s - 0.04)], -0.5, -0.06, 0)
        g = Wall(p[i], p[(i + 1) % 4])
        for u0, u1 in ((0, 0.55), (g.len - 0.55, g.len)):   # long and short corner stones
            for k in range(int((s + 0.4) / 0.5)):
                e = 0.55 if k % 2 else 0.36
                g.block("stone", u0 if u0 == 0 else u1 - e, e if u0 == 0 else u1, 0.5 * k - 0.4, 0.5 * k + 0.08, 0, 0.05, 0)
        n = max(1, round(g.len / 3.4))
        for k in range(n):
            m = g.len * (k + 0.5) / n
            g.panel("stone", K.arch_line(m - 0.95, m + 0.95, -1, 2.55 + lift * 0.9, steps=8), [], 0.05)
            g.panel("joinery", K.arch_line(m - 0.72, m + 0.72, -1, 2.32 + lift * 0.9, steps=8), [], 0.07)
    e = G.offset(q, [0.85] * 4)
    a, b, d, f = e
    mid = lambda u, v, t: (u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t)
    long = math.dist(a, b) > math.dist(b, d)
    r0, r1 = (mid(mid(a, f, 0.5), mid(b, d, 0.5), k) for k in (0.28, 0.72)) if long else (mid(mid(a, b, 0.5), mid(f, d, 0.5), k) for k in (0.28, 0.72))
    R = t + 2.6
    slopes = [(a, b, r1, r0), (b, d, r1, r1), (d, f, r0, r1), (f, a, r0, r0)] if long else [(a, b, r0, r0), (b, d, r1, r0), (d, f, r1, r1), (f, a, r0, r1)]
    for A, B, C, D in slopes:
        w = Wall(A, B)
        out = Vector((B[1] - A[1], A[0] - B[0]))
        if out.x * c[0] + out.y * c[1] > 0 and (C != D):
            K.face("teja", [(*A, t), (*B, t), (*C, R), (*D, R)], (0, 0, 1))   # the far slope only shows as an edge
        else:
            tiled(A, B, C, D, t, R, rng)
    for u, v in ((a, r0), (b, r1 if long else r0), (d, r1), (f, r0 if long else r1)):
        rod("teja", (*u, t + 0.10), (*v, R + 0.10), 0.15)
    rod("teja", (*r0, R + 0.12), (*r1, R + 0.12), 0.19)
    for v in (r0, r1):
        K.turned("stone", v, [(0.16, R + 0.2), (0.22, R + 0.5), (0.09, R + 0.75), (0.02, R + 1.15)], 6)
    K.face("hardwood", [(*v, t - 0.02) for v in e], (0, 0, -1))
    K.band("hardwood", e, [True] * 4, [(0, t - 0.10), (0.03, t - 0.10), (0.03, t + 0.03), (0, t + 0.05)])


def rooftop(c, yaw, h, size, rng):
    """What Manila puts on a flat roof: tank on a stand, stair room, sheds, aerials, a dish, washing, a rail."""
    a = math.radians(yaw)
    at = lambda u, v: (c[0] + u * math.cos(a) + v * math.sin(a), c[1] - u * math.sin(a) + v * math.cos(a))
    W, D = size[0] / 2 - 1.4, size[1] / 2 - 1.4
    room_ = at(-W * 0.55, D * 0.3)
    q = G.ccw(G.rect(room_, (3.0, 2.6), yaw))
    K.prism("paint", q, h, h + 2.7)
    K.prism("concrete", G.offset(q, [0.25] * 4), h + 2.7, h + 2.9)
    for i in range(4):
        w = Wall(q[i], q[(i + 1) % 4])
        if seen(w, c):
            w.strip("steel", w.len / 2 - 0.45, w.len / 2 + 0.45, h + 0.1, h + 2.1, 0.03)
            w.strip("glass", w.len / 2 + 0.65, w.len / 2 + 1.05, h + 1.3, h + 2.0, 0.03)
    k = at(W * 0.6, -D * 0.2)
    for u, v in ((-0.7, -0.7), (0.7, -0.7), (0.7, 0.7), (-0.7, 0.7)):
        rod("steel", (k[0] + u, k[1] + v, h), (k[0] + u, k[1] + v, h + 1.9), 0.06)
    rod("steel", (k[0] - 0.7, k[1] - 0.7, h + 0.2), (k[0] + 0.7, k[1] + 0.7, h + 1.8), 0.04)
    rod("steel", (k[0] + 0.7, k[1] - 0.7, h + 0.2), (k[0] - 0.7, k[1] + 0.7, h + 1.8), 0.04)
    K.turned("steel" if rng.random() < 0.6 else "lrtblue", k, [(1.05, h + 1.9), (1.0, h + 2.4), (1.05, h + 2.5), (1.0, h + 3.1), (1.05, h + 3.2), (1.0, h + 3.8), (0.7, h + 4.1), (0.2, h + 4.25)], 12)
    if rng.random() < 0.6:   # tin shed with a folded roof
        s = at(0, D * 0.5)
        q = G.ccw(G.rect(s, (3.6, 2.2), yaw))
        K.prism("tin", q, h, h + 2.0)
        e = G.offset(q, [0.35] * 4)
        n = 9
        for j in range(n):
            u0, um, u1 = j / n, (j + 0.5) / n, (j + 1) / n
            lerp = lambda t, y0: ((e[0][0] + (e[1][0] - e[0][0]) * t, e[0][1] + (e[1][1] - e[0][1]) * t, h + 2.0 + y0), (e[3][0] + (e[2][0] - e[3][0]) * t, e[3][1] + (e[2][1] - e[3][1]) * t, h + 2.7 + y0))
            for x, y, s_ in ((u0, um, -1), (um, u1, 1)):
                p0, p1 = lerp(x, 0.0 if s_ < 0 else 0.10)
                q0, q1 = lerp(y, 0.10 if s_ < 0 else 0.0)
                K.face("tin", [p0, q0, q1, p1], (0.2 * s_, 0, 1))
    m = at(-W * 0.1, -D * 0.4)   # aerial with elements
    top = h + rng.uniform(3.2, 5.0)
    rod("iron", (*m, h), (*m, top), 0.035)
    for j in range(5):
        y = top - 0.14 * j
        L = 0.75 - 0.07 * j
        rod("iron", (m[0] - L * math.cos(a), m[1] + L * math.sin(a), y), (m[0] + L * math.cos(a), m[1] - L * math.sin(a), y), 0.02)
    if rng.random() < 0.7:   # washing on a line
        p0, p1 = at(-W * 0.9, -D * 0.8), at(W * 0.35, -D * 0.8)
        for q in (p0, p1):
            rod("steel", (*q, h), (*q, h + 1.9), 0.04)
        rod("iron", (*p0, h + 1.8), (*p1, h + 1.8), 0.012)
        w = Wall(p0, p1, outward=(-c[0], -c[1]))
        u = 0.3
        while u < w.len - 0.9:
            L = rng.uniform(0.45, 0.85)
            w.strip(rng.choice(("white", "lrtblue", "canvas", "lrtyellow", "paint")), u, u + L, h + 1.8 - rng.uniform(0.6, 1.1), h + 1.8, 0)
            u += L + rng.uniform(0.08, 0.3)


def far_block(c, size, yaw, h, rng):
    """A block of today, finished like the ones in the street. Three builds: walk-up flats, a 1960s office with sun fins, a shop row."""
    p = G.ccw(G.rect(c, size, yaw))
    kind = rng.choice(("flats", "office", "flats", "deco"))
    m = rng.choice(("concrete", "paint", "paint2", "paint")) if kind != "deco" else "plaster"
    K.prism(m, p, -2, h)
    K.band("concrete", p, [True] * 4, [(0, h - 0.35), (0.22, h - 0.25), (0.22, h + 0.05), (0.10, h + 0.10), (0.10, h + 0.95), (0.18, h + 1.0), (0.18, h + 1.12), (-0.15, h + 1.12), (-0.15, h)])
    floors = int((h - 1) // 3.1)
    first = max(0, int((3.5 - 1.2) // 3.1))   # nothing below the near roofs can be seen
    for i in range(4):
        w = Wall(p[i], p[(i + 1) % 4])
        if not seen(w, c):
            continue
        n = max(2, round(w.len / 2.7))
        for f in range(first, floors):
            y = 1.2 + 3.1 * f
            w.block("concrete", 0, w.len, y - 0.62, y - 0.36, 0, 0.16, 0)
            for k in range(n):
                a, b = w.len * k / n + 0.34, w.len * (k + 1) / n - 0.34
                mid = (a + b) / 2
                if kind == "office":     # ribbon glass behind upright fins
                    w.strip("glass", a - 0.34, b + 0.34, y - 0.05, y + 1.65, 0.02)
                    for u in (a - 0.3, a + 0.38, mid, b - 0.38):
                        w.block("concrete", u - 0.05, u + 0.05, y - 0.36, y + 1.95, 0, 0.42, 0)
                    w.strip("white", a - 0.34, b + 0.34, y + 0.95, y + 1.02, 0.04)
                    continue
                balcony = kind == "flats" and (k + f // 3) % 3 == 0
                w.strip("glass", a, b, y - (0.35 if balcony else 0), y + 1.55, 0.03)
                for u in (a, mid, b):
                    w.strip("white", u - 0.045, u + 0.045, y - (0.35 if balcony else 0), y + 1.55, 0.06)
                for v in (y, y + 1.5):
                    w.strip("white", a, b, v - 0.045, v + 0.045, 0.06)
                if rng.random() < 0.3:
                    w.strip("capiz", a + 0.05, mid - 0.05, y + 0.05, y + 1.45, 0.04)   # a lamp or a curtain
                w.block("concrete", a - 0.15, b + 0.15, y + 1.62, y + 1.75, 0, 0.5, 0)
                if balcony:
                    w.block("concrete", a - 0.2, b + 0.2, y - 0.5, y - 0.36, 0, 1.1, 0)
                    for v in (y - 0.30, y + 0.5):
                        w.strip("steel", a - 0.2, b + 0.2, v, v + 0.06, 1.08)
                    for g in range(9):
                        u = a - 0.18 + (b - a + 0.36) * g / 8
                        w.strip("steel", u - 0.02, u + 0.02, y - 0.36, y + 0.5, 1.08)
                    if rng.random() < 0.6:
                        for g in range(3):
                            u = a + 0.1 + 0.5 * g
                            w.strip(rng.choice(("white", "canvas", "lrtblue", "lrtyellow")), u, u + 0.4, y - 0.15, y + 0.48, 1.10)
                    continue
                r = rng.random()
                w.block("concrete", a - 0.12, b + 0.12, y - 0.16, y - 0.03, 0, 0.18, 0)
                if r < 0.45:     # window unit and the pipe that drains it
                    w.block("white", a + 0.05, a + 0.8, y - 0.02, y + 0.5, 0, 0.45, 0)
                    for g in range(3):
                        w.strip("steel", a + 0.12, a + 0.73, y + 0.08 + 0.13 * g, y + 0.13 + 0.13 * g, 0.455)
                elif r < 0.75:   # bars
                    for g in range(1, 7):
                        u = a + (b - a) * g / 7
                        w.strip("steel", u - 0.02, u + 0.02, y, y + 1.5, 0.16)
                    w.strip("steel", a, b, y + 0.7, y + 0.75, 0.17)
        for u in ((0.25, w.len - 0.25) if kind != "deco" else [w.len * k / n for k in range(1, n)]):
            w.block("concrete" if kind != "deco" else "stone", u - 0.17, u + 0.17, 2, h - 0.35, 0, 0.20, 0)
        rod("steel", w.p(w.len * 0.5 / n + 1.35, 2, 0.12), w.p(w.len * 0.5 / n + 1.35, h, 0.12), 0.07)
    rooftop(c, yaw, h, size, rng)


def dome(c, s):
    """Another parish on the horizon: nave with buttresses, a windowed drum, a ribbed dome and two belfries."""
    face = (-c[0], -c[1])
    nave = G.ccw(G.rect(c, (18 * s, 14 * s)))
    K.prism("plaster", nave, -2, 11 * s)
    K.band("stone", nave, [True] * 4, [(0, 10.1 * s), (0.35 * s, 10.3 * s), (0.55 * s, 11 * s), (0, 11.2 * s)])
    for i in range(4):
        w = Wall(nave[i], nave[(i + 1) % 4])
        if w.n[0] * face[0] + w.n[1] * face[1] < 0:
            continue
        n = round(w.len / (3.4 * s))
        for k in range(n + 1):
            u = min(max(w.len * k / n, 0.4 * s), w.len - 0.4 * s)
            w.block("stone", u - 0.4 * s, u + 0.4 * s, -1, 10.1 * s, 0, 0.45 * s, 0)
        for k in range(n):
            m = w.len * (k + 0.5) / n
            w.panel("joinery", K.arch_line(m - 0.7 * s, m + 0.7 * s, 5.2 * s, 8.6 * s, rise=0.7 * s, steps=8), [], 0.05)
    K.turned("plaster", c, [(5.4 * s, 11 * s), (5.4 * s, 14 * s), (5.9 * s, 14.1 * s), (5.9 * s, 14.5 * s), (5.4 * s, 14.6 * s)], 24)
    for k in range(12):
        a = 2 * math.pi * k / 12
        q = lambda b, d: (c[0] + d * math.cos(b), c[1] + d * math.sin(b))
        K.tube("stone", (*q(a, 5.45 * s), 11 * s), (*q(a, 5.45 * s), 14 * s), 0.28 * s, 6)
        b = a + math.pi / 12
        w = Wall(q(b - 0.11, 5.42 * s), q(b + 0.11, 5.42 * s), outward=(math.cos(b), math.sin(b)))
        w.strip("joinery", 0, w.len, 11.7 * s, 13.4 * s, 0.03)
    bell = [(5.5, 14.6), (5.45, 15.6), (5.0, 17.0), (4.2, 18.4), (3.0, 19.7), (1.6, 20.5), (0.9, 20.8)]
    K.turned("teja", c, [(r * s, y * s) for r, y in bell], 32)
    for k in range(8):
        a = 2 * math.pi * k / 8 + 0.39
        rib = [(c[0] + (r + 0.05) * s * math.cos(a), c[1] + (r + 0.05) * s * math.sin(a), y * s) for r, y in bell]
        for u, v in zip(rib, rib[1:]):
            K.tube("stone", u, v, 0.13 * s, 5)
    K.turned("stone", c, [(1.0 * s, 20.6 * s), (0.8 * s, 20.9 * s), (0.7 * s, 22.4 * s), (1.0 * s, 22.6 * s), (0.5 * s, 23.4 * s), (0.05, 25.2 * s)], 12)
    for k in (-1, 1):
        t = (c[0] + 8 * s * k, c[1] - 7 * s)
        for lo, hi, half in ((-2, 11.4, 2.1), (11.4, 14.4, 1.85), (14.4, 17.0, 1.55)):
            q = G.ccw(G.rect(t, (2 * half * s, 2 * half * s)))
            K.prism("plaster", q, lo * s, hi * s)
            K.band("stone", q, [True] * 4, [(0, (hi - 0.4) * s), (0.3 * s, (hi - 0.25) * s), (0.3 * s, hi * s), (0, (hi + 0.1) * s)])
            for i in range(4) if hi > 12 else ():
                w = Wall(q[i], q[(i + 1) % 4])
                m = w.len / 2
                w.panel("joinery", K.arch_line(m - 0.62 * s, m + 0.62 * s, (lo + 0.5) * s, (hi - 0.75) * s, rise=0.62 * s, steps=8), [], 0.05)
        K.turned("teja", t, [(1.75 * s, 17 * s), (1.6 * s, 17.7 * s), (1.0 * s, 18.8 * s), (0.35 * s, 19.6 * s), (0.05, 21 * s)], 16)


def masts(x, z, s):
    """An inter-island schooner at the river mouth: hull, three masts, yards with furled sails, and stays that hold them."""
    keel = [(-13, 0.05, 3.4), (-10.5, 1.5, 2.5), (-5, 2.5, 1.9), (3, 2.6, 1.9), (9, 1.9, 2.4), (12.5, 0.9, 3.0)]
    def ring(k, wide, y):
        return [(x + k[1] * wide * s, z + k[0] * s, y), (x - k[1] * wide * s, z + k[0] * s, y)]
    for m, lo, hi, a, b in (("hardwood", -1.5, 0.0, 0.7, 0.95), ("plaster", 0.0, 0.28, 0.95, 1.0), ("hardwood", 0.28, 1.0, 1.0, 1.04)):
        for p, q in zip(keel, keel[1:]):
            low, high = ([ring(k, w, (k[2] * t if t > 0 else t) * s) for k in (p, q)] for t, w in ((lo, a), (hi, b)))
            for side, out in ((0, 1), (1, -1)):
                K.face(m, [low[0][side], low[1][side], high[1][side], high[0][side]], (out, 0, 0))
    tops = []
    for k, h in ((-7, 21), (0, 26), (6.5, 19)):
        a = (x, z + k * s)
        K.tube("hardwood", (*a, 0), (*a, h * s), 0.26 * s, 6, 0.08 * s)
        tops.append((*a, h * s * 0.94))
        for t, w in ((0.45, 5.4), (0.66, 4.2), (0.84, 2.8)):
            y = h * s * t
            along = lambda f: (a[0] + 0.45 * w * s * f, a[1] + w * s * 0.86 * f)
            K.tube("hardwood", (*along(-1), y), (*along(1), y), 0.13 * s, 5)
            n = 5  # the sail is lashed to its yard and swells between the lashings
            for i in range(n):
                f0, f1 = -0.88 + 1.76 * i / n, -0.88 + 1.76 * (i + 1) / n
                fm = (f0 + f1) / 2
                for u, v, r0, r1 in ((f0, fm, 0.13, 0.30), (fm, f1, 0.30, 0.13)):
                    K.tube("plaster", (*along(u), y - 0.24 * s), (*along(v), y - 0.24 * s), r0 * s, 6, r1 * s)
    line = [(x, z - 15.5 * s, 4.2 * s)] + tops + [(x, z + 12.4 * s, 3.2 * s)]
    K.tube("hardwood", (x, z - 12 * s, 3.2 * s), line[0], 0.16 * s, 5, 0.07 * s)  # bowsprit
    for p, q in zip(line, line[1:]):
        K.tube("iron", p, q, 0.045 * s, 3)
    for t in tops:
        for e in (-1, 1):
            K.tube("iron", (t[0], t[1], t[2] * 0.84), (x + 2.5 * s * e, t[1] + 1.4 * s, 2.0 * s), 0.045 * s, 3)


def lattice(m, a, b, side, bays, r=0.07):
    """A braced steel mast or jib between two points: four chords, one diagonal and one ring per bay."""
    a, b = Vector(a), Vector(b)
    ax = (b - a).normalized()
    s = ax.cross(Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))).normalized() * side / 2
    t = ax.cross(s).normalized() * side / 2
    q = [s + t, t - s, -s - t, s - t]
    for v in q:
        rod(m, a + v, b + v, r)
    for k in range(bays):
        p0, p1 = a.lerp(b, k / bays), a.lerp(b, (k + 1) / bays)
        for i in range(4):
            u, v = q[i], q[(i + 1) % 4]
            rod(m, p0 + (u if k % 2 else v), p1 + (v if k % 2 else u), r * 0.55)
            rod(m, p1 + u, p1 + v, r * 0.5)


def crane(c, h, turn):
    """A hammerhead tower crane: braced mast, slewing ring, cab, jib, counterweights, tie bars and hook."""
    a = math.radians(turn)
    u = Vector((math.cos(a), math.sin(a), 0))
    o = Vector((*c, 0))
    up = lambda y: Vector((0, 0, y))
    lattice("yellow", o + up(6), o + up(h), 1.7, 11, 0.10)
    K.turned("steel", c, [(1.3, h), (1.35, h + 0.5), (1.1, h + 0.6)], 12)
    lattice("yellow", o + up(h + 0.6), o + up(h + 6.2), 1.1, 3, 0.09)
    lattice("yellow", o + up(h + 1.2) + u * 1.0, o + up(h + 1.2) + u * 30, 1.25, 14, 0.08)
    lattice("yellow", o + up(h + 1.2) - u * 1.0, o + up(h + 1.2) - u * 10, 1.25, 4, 0.08)
    side = Vector((-u.y, u.x, 0))
    for k in range(3):
        K.prism("concrete", G.rect(tuple((o - u * (7.0 + 1.1 * k)).to_2d()), (0.9, 1.9), -turn), h - 1.5, h + 0.9)
    q = G.ccw(G.rect(tuple((o + u * 1.4 + side * 1.6).to_2d()), (1.8, 1.4), -turn))
    K.prism("white", q, h - 1.4, h + 0.5)
    for i in range(4):
        w = Wall(q[i], q[(i + 1) % 4])
        w.strip("glass", 0.12, w.len - 0.12, h - 0.7, h + 0.35, 0.02)
    for t in (-9, 13, 25):
        rod("iron", o + up(h + 6.0), o + up(h + 1.8) + u * t, 0.07)
    for e in (-0.25, 0.25):
        rod("iron", o + u * (19 + e) + up(h + 0.6), o + u * (19 + e * 0.5) + up(h - 13), 0.03)
    K.prism("yellow", G.rect(tuple((o + u * 19).to_2d()), (0.7, 0.4), -turn), h - 14.2, h - 13)
    K.prism("steel", G.rect(tuple((o + u * 19).to_2d()), (3.4, 1.0), -turn), h - 16.4, h - 15.9)
    for e in (-1.4, 1.4):
        rod("iron", o + u * 19 + up(h - 14.2), o + u * (19 + e) + up(h - 15.9), 0.03)


def billboard(c, y, turn):
    """The frame over every Manila avenue: a braced truss, a catwalk, lamps on arms. Its face is a calm picture of sea and sun."""
    a = math.radians(turn)
    w = Wall((c[0] - 5 * math.sin(a), c[1] + 5 * math.cos(a)), (c[0] + 5 * math.sin(a), c[1] - 5 * math.cos(a)), outward=(-math.copysign(1, c[0]), 0))
    w.block("white", 0, w.len, y, y + 6, -0.2, 0, 0.05)
    w.strip("lrtblue", 0.3, w.len - 0.3, y + 0.3, y + 2.5, 0.03)
    w.strip("lrtyellow", 0.3, w.len - 0.3, y + 2.5, y + 5.7, 0.03)
    n = 16   # a white sun, half set
    m, r = w.len * 0.62, 1.7
    for k in range(n):
        q0, q1 = math.pi * k / n, math.pi * (k + 1) / n
        K.face("white", [w.p(m, y + 2.5, 0.05), w.p(m + r * math.cos(q0), y + 2.5 + r * math.sin(q0), 0.05), w.p(m + r * math.cos(q1), y + 2.5 + r * math.sin(q1), 0.05)], w.dir(0, 0, 1))
    for k in range(5):
        L = 1.6 - 0.26 * k
        w.strip("white", m - L, m + L, y + 2.1 - 0.36 * k, y + 2.22 - 0.36 * k, 0.05)
    for u in [w.len * k / 5 for k in range(6)]:
        rod("steel", w.p(u, -1, -0.45), w.p(u, y + 6, -0.45), 0.10)
        rod("steel", w.p(u, -1, -2.6), w.p(u, y + 3.4, -2.6), 0.09)
        for k in range(4):
            v = y - 3.4 + 2.1 * k
            rod("steel", w.p(u, v, -0.45 if k % 2 else -2.6), w.p(u, v + 2.1, -2.6 if k % 2 else -0.45), 0.05)
    for k in range(5):
        u0, u1 = w.len * k / 5, w.len * (k + 1) / 5
        rod("steel", w.p(u0, y - 3.4, -0.45), w.p(u1, y - 0.1, -0.45), 0.05)
        rod("steel", w.p(u1, y - 3.4, -0.45), w.p(u0, y - 0.1, -0.45), 0.05)
    w.block("steel", 0, w.len, y - 0.42, y - 0.34, -0.2, 0.9, 0)
    w.strip("steel", 0, w.len, y + 0.35, y + 0.40, 0.88)
    for k in range(6):
        u = w.len * (k + 0.5) / 6
        rod("steel", w.p(u, y - 0.36, 0.88), w.p(u, y + 0.38, 0.88), 0.03)
        rod("iron", w.p(u, y - 0.3, 0.2), w.p(u, y - 0.1, 1.5), 0.04)
        w.block("white", u - 0.2, u + 0.2, y - 0.16, y + 0.04, 1.4, 1.7, 0)


def tower(c, w, yaw, h, rng):
    """A condominium on the horizon: stacked balconies between piers, a set-back crown, a mast. Two tones only, softened by haze."""
    kind = rng.choice(("slab", "stepped", "twin"))
    parts = {"slab": [((0, 0), (w, w * 0.7), h)], "stepped": [((0, 0), (w, w * 0.8), h * 0.72), ((0, 0), (w * 0.7, w * 0.56), h)],
             "twin": [((-w * 0.36, 0), (w * 0.6, w * 0.62), h), ((w * 0.36, 0), (w * 0.6, w * 0.62), h * 0.84)]}[kind]
    a = math.radians(yaw)
    base = -2
    for (u, v), size, top in parts:
        o = (c[0] + u * math.cos(a) + v * math.sin(a), c[1] - u * math.sin(a) + v * math.cos(a))
        q = G.ccw(G.rect(o, size, yaw))
        K.prism("far", q, base, top)
        K.prism("haze", G.offset(q, [0.35] * 4), top, top + 0.7)
        K.prism("far", G.rect(o, (size[0] * 0.4, size[1] * 0.45), yaw), top + 0.7, top + rng.uniform(2.5, 4.5))
        for i in range(4):
            f = Wall(q[i], q[(i + 1) % 4])
            if not seen(f, c):
                continue
            n = max(2, round(f.len / 3.6))
            y = max(7, base)
            while y < top - 2:
                for k in range(n):
                    a0, b0 = f.len * k / n, f.len * (k + 1) / n
                    if k % 2 == 0:
                        f.block("haze", a0 + 0.25, b0 - 0.25, y, y + 0.9, 0, 0.55, 0)      # balcony fronts
                    else:
                        f.strip("haze", a0 + 0.5, b0 - 0.5, y + 0.2, y + 1.7, 0.05)         # windows
                y += 3.2
        if kind == "stepped":
            base = top - 0.1
    rod("far", (*c, h), (*c, h + rng.uniform(5, 11)), 0.22)


def banca(x, z, turn):
    """A river boat tied up in the estero, with bamboo outriggers."""
    a = math.radians(turn)
    at = lambda u, v, y: (x + u * math.cos(a) - v * math.sin(a), z + u * math.sin(a) + v * math.cos(a), y)
    st = [(-3.0, 0.03, 0.55), (-2.1, 0.3, 0.12), (0, 0.44, 0.0), (2.1, 0.3, 0.12), (3.0, 0.03, 0.6)]
    y = -1.36
    for p, q in zip(st, st[1:]):
        for s in (-1, 1):
            K.face("joinery", [at(p[0], 0, y + p[2]), at(q[0], 0, y + q[2]), at(q[0], s * q[1], y + 0.42 + q[2] * 0.5), at(p[0], s * p[1], y + 0.42 + p[2] * 0.5)], (-s * math.sin(a), s * math.cos(a), -0.4))
        K.face("hardwood", [at(p[0], -p[1], y + 0.34 + p[2] * 0.5), at(q[0], -q[1], y + 0.34 + q[2] * 0.5), at(q[0], q[1], y + 0.34 + q[2] * 0.5), at(p[0], p[1], y + 0.34 + p[2] * 0.5)], (0, 0, 1))
    for s in (-1, 1):
        K.tube("crate", at(-1.9, s * 1.25, y + 0.1), at(1.9, s * 1.25, y + 0.1), 0.05, 5)
        for u in (-1.2, 1.2):
            K.tube("crate", at(u, 0, y + 0.5), at(u, s * 1.25, y + 0.12), 0.035, 4)


COVERS = {"kiosk": booth, **street.COVERS}
GUARDS = {"Bridge_RailS", "Bridge_ScreenS", "Bridge_RailN", "Azotea_ScreenE", "Concourse_RailW", "Concourse_RailS", "Concourse_RailE", "Concourse_RailE2"}
