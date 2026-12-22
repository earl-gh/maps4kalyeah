"""The street itself: tram and track, trodden earth, trees, posts with their cables, lamps, and the props that people trade from.

Every part answers one question: what holds it up, and where does it lead? A rail ends at a buffer, a cable at an insulator,
a pot on a shelf. Solid shapes stay inside the approved covers of the layout spec.
"""
import math
import random

import kit as K
import sculpt as C
import signs as N
import smart
from mathutils import Vector
from kit import G, Wall, piece

TAU = 2 * math.pi


class Spot:
    """Local axes on a turned prop: x across, l along, y up."""

    def __init__(self, c):
        a = math.radians(c.get("yaw", 0))
        self.c, self.s, self.o = math.cos(a), math.sin(a), c["center"]

    def at(self, x, l):
        return (self.o[0] + x * self.c + l * self.s, self.o[1] - x * self.s + l * self.c)

    def p(self, x, l, y):
        return (*self.at(x, l), y)

    def way(self, x, l):
        return (x * self.c + l * self.s, -x * self.s + l * self.c)

    def wall(self, x0, l0, x1, l1, out):
        return Wall(self.at(x0, l0), self.at(x1, l1), outward=self.way(*out))

    def box(self, m, x0, x1, l0, l1, y0, y1, c=0.012):
        K.prism(m, [self.at(x0, l0), self.at(x1, l0), self.at(x1, l1), self.at(x0, l1)], y0, y1, c)


def sheet(m, line, prof, both=False, fold=None):
    """A thin skin along a plan line. prof is (d outward, y). fold(k, r) adds depth, so cloth can hang in folds."""
    n = len(line)
    out = []
    for i in range(n):
        a, b = line[max(i - 1, 0)], line[min(i + 1, n - 1)]
        k = math.dist(a, b) or 1
        out.append(((b[1] - a[1]) / k, -(b[0] - a[0]) / k))
    v = []
    for r, (d, y) in enumerate(prof):
        for i in range(n):
            e = d + (fold(i, r) if fold else 0)
            v.append((line[i][0] + out[i][0] * e, line[i][1] + out[i][1] * e, y))
    f = [(r * n + i, r * n + i + 1, (r + 1) * n + i + 1, (r + 1) * n + i) for r in range(len(prof) - 1) for i in range(n - 1)]
    a, b, c = (Vector(v[i]) for i in f[0][:3])
    if (b - a).cross(c - b).dot(Vector((*out[0], 0))) < 0:
        f = [q[::-1] for q in f]
    K.stone()
    K.put(m, v, f)
    if both:
        K.stone()
        K.put(m, v, [q[::-1] for q in f])


# The horse tram ----------------------------------------------------------------
def tranvia(c):
    """A mule car of the Compania de los Tranvias de Filipinas, 1896: no wire above, a clerestory roof and two open platforms.

    It waits at the end of the line with louvres shut and storm canvas down, so nobody sees through it."""
    piece("tranvia")
    K.zone = ""
    s = Spot(c)
    a, b = -2.12, 1.52       # the closed saloon
    ends = (-3.12, 2.52)     # the bowed platforms
    mid = (a + b) / 2
    # Truck: two axles, leaf springs, side beams, brake shoes. Daylight under the car makes it a vehicle.
    for x in (-0.60, 0.60):
        s.box("iron", x - 0.045, x + 0.045, mid - 1.45, mid + 1.45, 0.40, 0.50)
    s.box("iron", -0.36, 0.36, mid - 0.55, mid + 0.55, 0.08, 0.60)
    for l in (mid - 0.92, mid + 0.92):
        K.tube("iron", s.p(-0.72, l, 0.36), s.p(0.72, l, 0.36), 0.05, 8)
        for sx in (-1, 1):
            w = s.wall(sx * 0.53, l - 0.5, sx * 0.53, l + 0.5, (sx, 0))
            spoked(w, 0.5, 0.36, 0.33, 0.0)
            w.block("iron", 0.36, 0.64, 0.28, 0.46, 0.16, 0.26, 0.02)
            C.pipe("iron", [w.p(0.5 + 0.42 * t, 0.50 - 0.09 * (1 - t * t), 0.21) for t in (-1, -0.6, -0.2, 0.2, 0.6, 1)], 0.022, 6)
            C.pipe("iron", [w.p(0.5 + 0.30 * t, 0.475 - 0.08 * (1 - t * t), 0.21) for t in (-1, -0.4, 0.4, 1)], 0.02, 6)
            w.block("joinery", 0.88, 0.96, 0.18, 0.46, 0.0, 0.09, 0.015)
    # Sills and floor
    s.box("hardwood", -0.90, 0.90, a, b, 0.52, 0.62)
    for sx in (-1, 1):
        w = s.wall(sx * 1.0, a, sx * 1.0, b, (sx, 0))
        L = w.len
        # The lower side curves in towards the wheels, the way coach builders shaped it.
        w.run("tram", 0, L, [(-0.4, 0.58), (-0.10, 0.58), (-0.065, 0.70), (-0.02, 0.86), (0.012, 1.02), (0.02, 1.14), (0.02, 1.30), (-0.4, 1.30)])
        n = 5
        for k in range(n):
            u0, u1 = L * k / n + 0.07, L * (k + 1) / n - 0.07
            prof = lambda e: [(-0.02 + e, 0.90), (0.012 + e, 1.02), (0.02 + e, 1.14), (0.02 + e, 1.24)]
            w.run("tram_red", u0, u1, prof(0.008) + [(0.0, 1.24), (-0.05, 0.90)])
            for x in (u0, u1):
                C.pipe("gilt", [w.p(x, y, d) for d, y in prof(0.012)], 0.007, 5)
            for d, y in (prof(0.012)[0], prof(0.012)[-1]):
                w.bar("gilt", (u0, y, d), (u1, y, d), 0.007, 5)
        w.run("hardwood", -0.02, L + 0.02, [(-0.2, 1.29), (0.05, 1.29), (0.065, 1.315), (0.05, 1.345), (-0.2, 1.36)])
        w.run("hardwood", -0.01, L + 0.01, [(-0.2, 0.555), (-0.05, 0.555), (-0.045, 0.60), (-0.2, 0.60)])
        holes = []
        for k in range(n):
            u0, u1 = L * k / n + 0.075, L * (k + 1) / n - 0.075
            holes.append(K.arch_line(u0, u1, 1.40, 2.20, rise=0.13, steps=8))
        w.panel("tram", [(0, 1.35), (L, 1.35), (L, 2.36), (0, 2.36)], holes, 0.0)
        for line in holes:
            w.reveal("hardwood", line, 0.0, -0.075)
            u0, u1 = line[0][0], line[1][0]
            w.panel("hardwood", line, [], -0.075)
            for x0, x1, y0, y1 in ((u0, u0 + 0.045, 1.40, 2.10), (u1 - 0.045, u1, 1.40, 2.10), (u0, u1, 1.40, 1.45)):
                w.block("shutter", x0, x1, y0, y1, -0.075, -0.03, 0.008)
            for q in range(9):
                y = 1.46 + 0.073 * q
                K.stone()
                K.face("shutter", [w.p(u0 + 0.045, y, -0.034), w.p(u1 - 0.045, y, -0.034), w.p(u1 - 0.045, y + 0.062, -0.066), w.p(u0 + 0.045, y + 0.062, -0.066)], w.dir(0, 0.4, 1))
            C.pipe("gilt", [w.p(x, y, 0.004) for x, y in line[2:]], 0.008, 5)
        for k in range(n + 1):
            u = min(max(L * k / n, 0.05), L - 0.05)
            w.block("hardwood", u - 0.035, u + 0.035, 1.35, 2.30, 0.0, 0.022, 0.008)
        w.run("tram_red", 0, L, [(-0.05, 2.30), (0.035, 2.30), (0.035, 2.44), (-0.05, 2.44)])
        w.bar("bronze", (0.2, 2.265, 0.03), (L - 0.2, 2.265, 0.03), 0.009, 5)
        K.piece("signs")
        N.art(w, [(0.28, 0.655), (L - 0.28, 0.655), (L - 0.28, 0.845), (0.28, 0.845)], N.ONES["tram"], 0.28, L - 0.28, 0.655, 0.845, -0.012)
        K.piece("tranvia")
    # Bulkheads with a shut sliding door
    for l, out in ((a, -1), (b, 1)):
        w = s.wall(-1.0, l, 1.0, l, (0, out))
        w.panel("tram", [(0.06, 0.6), (1.94, 0.6), (1.98, 1.2), (1.98, 2.5), (0.02, 2.5), (0.02, 1.2)], [], 0)
        w.block("joinery", 0.68, 1.32, 0.64, 2.24, 0.0, 0.035, 0.012)
    s.box("tram_red", -0.93, 0.93, a + 0.1, b - 0.1, 0.62, 2.40)   # keeps the saloon dark and solid
    for l0, l1 in ((a, ends[0]), (b, ends[1])):
        g = 1 if l1 > l0 else -1
        s.box("hardwood", -0.86, 0.86, min(l0, l1 - g * 0.36), max(l0, l1 - g * 0.36), 0.50, 0.58)
        half = [(0.98 * math.cos(t), l1 - g * 0.40 + g * 0.40 * math.sin(t)) for t in [math.pi * k / 14 for k in range(15)]]
        line = [s.at(*q) for q in (half if g > 0 else half[::-1])]
        if G.ccw(line + [s.at(0, l0)])[0] != line[0]:
            line = line[::-1]
        sheet("tram", line, [(-0.10, 0.52), (-0.05, 0.60), (0.0, 0.86), (0.015, 1.10), (0.0, 1.30)], both=True)
        sheet("tram_red", line[3:12], [(-0.012, 0.80), (0.006, 0.86), (0.024, 1.08), (0.018, 1.20), (-0.01, 1.21)])
        fr = lambda d, y: [(q[0], q[1], y) for q in G_shift(line[3:12], d)]
        for d, y in ((-0.006, 0.80), (0.022, 1.21)):
            C.pipe("gilt", fr(d, y), 0.008, 5)
        C.sweep("hardwood", [(*q, 1.31) for q in line], [(-0.04, -0.02), (0.04, -0.02), (0.045, 0.012), (0.0, 0.035), (-0.045, 0.012)])
        C.sweep("hardwood", [(*q, 0.52) for q in line], [(-0.04, -0.05), (0.03, -0.05), (0.03, 0.05), (-0.04, 0.05)])
        # Storm canvas, laced to the rail and rolled at the foot
        cloth = [s.at(q[0] * 0.975, q[1] - g * 0.02) for q in (half if g > 0 else half[::-1])]
        cloth = cloth if math.dist(cloth[0], line[0]) < 0.3 else cloth[::-1]
        side = [s.at(math.copysign(0.955, x), l0 + g * e) for x, e in ()]
        fine = C.curve(cloth, 4)
        sheet("curtain", fine, [(0, 1.33), (0, 1.60), (0, 2.0), (0, 2.42)], fold=lambda i, r: 0.018 * math.sin(i * 1.05) * (1.0, 1.0, 0.7, 0.25)[r])
        C.sweep("curtain", [(*q, 1.375) for q in fine], [(0.035 * math.cos(TAU * k / 7), 0.035 * math.sin(TAU * k / 7)) for k in range(7)])
        for sx in (-1, 1):  # the entrance side: canvas, a grab rail and two iron steps
            w = s.wall(sx * 0.955, l0, sx * 0.955, l1 - g * 0.40, (sx, 0))
            m = 13
            row = [w.at(w.len * k / m, 0) for k in range(m + 1)]
            row = row if (row[1][1] - row[0][1]) * w.n[0] - (row[1][0] - row[0][0]) * w.n[1] > 0 else row[::-1]
            sheet("curtain", row, [(0, 0.60), (0, 1.2), (0, 2.42)], both=True, fold=lambda i, r: 0.02 * math.sin(i * 1.5) * (1, 0.8, 0.2)[r])
            for u in (0.05, w.len - 0.03):
                C.pipe("bronze", [w.p(u, 0.62, 0.03), w.p(u, 0.72, 0.06), w.p(u, 1.75, 0.06), w.p(u, 1.86, 0.03)], 0.015, 7)
            w.block("joinery", 0.05, w.len - 0.04, 0.25, 0.285, -0.18, 0.06, 0.008, back=True)
            for u in (0.09, w.len - 0.09):
                C.pipe("iron", [w.p(u, 0.56, -0.12), w.p(u, 0.27, -0.10), w.p(u, 0.25, 0.04)], 0.012, 5)
        for x in (-0.80, 0.80):
            C.post("hardwood", *s.at(x, l1 - g * 0.17), 1.32, 2.44, 0.03)
        # Brake staff, headlamp, coupling
        q = s.p(0.42, l1 - g * 0.10, 0)
        K.tube("bronze", (q[0], q[1], 1.30), (q[0], q[1], 1.46), 0.018, 8)
        lampc = s.at(0, l1 - g * 0.02)
        K.turned("bronze", lampc, [(0.05, 1.34), (0.085, 1.37), (0.085, 1.40), (0.07, 1.41), (0.07, 1.57), (0.10, 1.585), (0.05, 1.65), (0.05, 1.69), (0.0, 1.70)], 14)
        w = s.wall(-0.3, l1, 0.3, l1, (0, g))
        K.turned_out(w, "capiz", 0.3, 1.49, 0.04, 0.055, 0.015, 14)
        w.block("iron", 0.23, 0.37, 0.40, 0.50, -0.4, 0.03, 0.02, back=True)
    # Roof: painted canvas over boards. The ends droop and round off like a coach.
    def shell(m, stations, rise, dip, n=12):
        rings = []
        for l, w, y, r in stations:
            rings.append([s.p(w * math.cos(math.pi * k / n), l, y + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
                         + [s.p(-w * 0.96, l, y - dip), s.p(w * 0.96, l, y - dip)])
        C.skin(m, rings)
    e0, e1 = ends[0] - 0.05, ends[1] + 0.05
    shell("teal", [(e0, 0.62, 2.43, 0.05), (e0 + 0.06, 0.82, 2.445, 0.09), (e0 + 0.24, 1.02, 2.46, 0.14), (a, 1.13, 2.47, 0.19), (mid, 1.14, 2.475, 0.20),
                   (b, 1.13, 2.47, 0.19), (e1 - 0.24, 1.02, 2.46, 0.14), (e1 - 0.06, 0.82, 2.445, 0.09), (e1, 0.62, 2.43, 0.05)], 0.2, 0.035)
    for sx in (-1, 1):
        w = s.wall(sx * 0.52, a + 0.25, sx * 0.52, b - 0.25, (sx, 0))
        w.block("tram", 0, w.len, 2.60, 2.90, -0.3, 0.0, 0.01)
        for k in range(8):
            u0, u1 = w.len * k / 8 + 0.05, w.len * (k + 1) / 8 - 0.05
            w.block("capiz", u0, u1, 2.715, 2.855, 0.0, 0.012, 0.004)
            for x in (u0 - 0.018, u1):
                w.block("hardwood", x, x + 0.018, 2.70, 2.87, 0.0, 0.024, 0.004)
    shell("teal", [(a - 0.42, 0.20, 2.64, 0.02), (a - 0.20, 0.42, 2.77, 0.05), (a + 0.12, 0.58, 2.885, 0.10), (mid, 0.60, 2.90, 0.125),
                   (b - 0.12, 0.58, 2.885, 0.10), (b + 0.20, 0.42, 2.77, 0.05), (b + 0.42, 0.20, 2.64, 0.02)], 0.1, 0.03)
    # The swingletree rests on its hook: the mules have been led away.
    C.pipe("hardwood", [s.p(x, ends[0] - 0.045, 0.43 - 0.03 * abs(x)) for x in (-0.46, -0.2, 0, 0.2, 0.46)], 0.026, 8)
    buffer_stop(s, 2.64, 3.18)


def G_shift(line, d):
    return [(p[0] + n[0] * d, p[1] + n[1] * d) for p, n in zip(line, normals(line))]


def spoked(w, u, y, r, d):
    """An iron tram wheel: flanged tyre, eight spokes, hub."""
    n = 20
    ring = lambda q, e: [w.p(u + q * math.cos(TAU * k / n), y + q * math.sin(TAU * k / n), e) for k in range(n)]
    C.skin("iron", [ring(r - 0.05, d - 0.02), ring(r + 0.03, d - 0.02), ring(r + 0.03, d + 0.0), ring(r, d + 0.012), ring(r, d + 0.09), ring(r - 0.05, d + 0.09), ring(r - 0.05, d - 0.02)], caps=(False, False))
    for k in range(8):
        a = TAU * (k + 0.5) / 8
        w.bar("iron", (u + 0.04 * math.cos(a), y + 0.04 * math.sin(a), d + 0.045), (u + (r - 0.04) * math.cos(a), y + (r - 0.04) * math.sin(a), d + 0.04), 0.02, 5)
    K.turned_out(w, "iron", u, y, d + 0.02, 0.075, 0.12, 12)


def buffer_stop(s, l0, l1):
    """The end of the line: two squared posts, a sprung beam, rakers down to a granite block, and boards that close the gap."""
    s.box("adobe", -1.02, 1.02, l0 + 0.10, l1, 0.0, 0.26, 0.03)
    for x in (-0.62, 0.62):
        s.box("hardwood", x - 0.11, x + 0.11, l0 + 0.14, l0 + 0.36, 0.0, 1.86, 0.018)
        C.sweep("hardwood", [s.p(x, l0 + 0.30, 1.52), s.p(x, l1 - 0.07, 0.24)], [(-0.08, -0.07), (0.08, -0.07), (0.08, 0.07), (-0.08, 0.07)], up=(*s.way(0, 1), 0.3))
        for y in (0.62, 0.98):
            s.box("iron", x - 0.13, x + 0.13, l0 + 0.10, l0 + 0.38, y - 0.03, y + 0.03, 0.006)
    s.box("tram_red", -1.06, 1.06, l0 + 0.0, l0 + 0.15, 0.62, 0.96, 0.03)   # the beam that takes the blow, at the height of the coupling
    front = s.wall(-1.06, l0, 1.06, l0, (0, -1))
    back = s.wall(-1.06, l0 + 0.36, 1.06, l0 + 0.36, (0, 1))
    for x in (0.52, 1.60):
        K.turned_out(front, "iron", x, 0.79, 0.0, 0.10, 0.03, 14)
    rng = random.Random(5)
    for k, y in enumerate((1.06, 1.30, 1.54, 1.78, 2.0)):  # boards, nailed by hand and a little uneven
        j = rng.uniform(-0.012, 0.012)
        for w in ((front, back) if k else (back,)):
            d = -0.14 if w is front else 0.0
            w.slab("joinery", [(0.03 + abs(j), y + j), (2.09, y - j), (2.09 - abs(j), y + 0.20 - j), (0.03, y + 0.20 + j)], d, d + 0.035, 0.008, back=True)
            for x in (0.44, 1.68):
                K.turned_out(w, "iron", x, y + 0.1, d + 0.03, 0.016, 0.01, 6)
    p = s.at(0, l0 + 0.25)
    s.box("hardwood", -0.05, 0.05, l0 + 0.20, l0 + 0.30, 2.12, 2.3, 0.01)
    K.turned("iron", p, [(0.05, 2.28), (0.085, 2.30), (0.085, 2.33), (0.075, 2.34), (0.075, 2.50), (0.10, 2.52), (0.04, 2.58), (0.0, 2.60)], 12)
    for w, m in ((front, 0.02), (back, 0.02)):
        K.turned_out(w, "tram_red", 1.06, 2.42, -0.18 if w is front else -0.05, 0.055, 0.02, 12)


# Track and street ------------------------------------------------------------------
# The car leaves its cochera inside the bodega, swings into Calle Escolta and stops at the buffer.
LINE = C.curve([(-18.75, -25.45), (-18.95, -24.1), (-20.15, -22.0), (-22.5, -18.6), (-25.7, -13.6), (-28.45, -8.9), (-29.25, -5.8), (-28.95, -2.6), (-28.60, 0.40)], 8)
# Wheel ruts of carts and calesas, where drivers keep clear of the rails.
CARTS = [C.curve([(-9.0, -22.6), (-14.0, -22.4), (-18.0, -23.2), (-22.8, -21.6), (-27.6, -14.8), (-30.9, -8.4), (-31.6, -2.5), (-30.6, 2.6), (-28.6, 6.2)], 6),
         C.curve([(-10.8, -23.6), (-13.8, -17.0), (-13.6, -9.0), (-13.2, -1.0), (-14.0, 6.5)], 6)]
EARTH = ((-36, -10.2, -26, 8.2), (-10.2, -5, -7, -2), (-35.6, -14, 27, 32), (-35.6, -31, 25, 27))


def normals(p):
    out = []
    for i in range(len(p)):
        a, b = p[max(i - 1, 0)], p[min(i + 1, len(p) - 1)]
        k = math.dist(a, b)
        out.append(((b[1] - a[1]) / k, -(b[0] - a[0]) / k))
    return out


def walk(p, step):
    """Points at even distances along a line."""
    out, left = [p[0]], step
    for a, b in zip(p, p[1:]):
        k = math.dist(a, b)
        while left <= k:
            t = left / k
            a = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            out.append(a)
            k, left = math.dist(a, b), step
        left -= k
    return out


def rails():
    """Grooved rail on metre gauge, laid flush. Granite setts hold it, because hooves would dig earth out between the rails."""
    piece("tram_track")
    K.zone = ""
    p = walk(LINE, 0.36)
    n = normals(p)
    at = lambda i, o, y: (p[i][0] + n[i][0] * o, p[i][1] + n[i][1] * o, y)
    rng = random.Random(8)
    for sx in (-1, 1):
        for lo, hi, y, m in ((-0.052, -0.004, 0.024, "iron"), (-0.004, 0.026, 0.012, "groove"), (0.026, 0.044, 0.022, "iron")):
            K.stone()
            for i in range(len(p) - 1):
                a, b = sorted((sx * 0.535 - sx * lo, sx * 0.535 - sx * hi))
                K.face(m, [at(i, a, y), at(i + 1, a, y), at(i + 1, b, y), at(i, b, y)], (0, 0, 1))
    free = lambda v: not any(G.inside(v[:2], q) for _, q, base, _ in G.BLOCKS if base < 1)
    for i in range(len(p) - 1):
        cuts = [-0.47, -0.24 + rng.uniform(-0.03, 0.03), 0.0 + rng.uniform(-0.03, 0.03), 0.24 + rng.uniform(-0.03, 0.03), 0.47]
        cells = list(zip(cuts, cuts[1:])) + [(-0.60 - rng.uniform(0.24, 0.34), -0.60), (0.60, 0.60 + rng.uniform(0.24, 0.34))]
        for lo, hi in cells:
            g, h = 0.012, 0.018 + rng.uniform(-0.005, 0.003)
            j = rng.uniform(-0.02, 0.02) if i else 0.02
            q = [at(i, lo + g, 0), at(i, hi - g, 0), at(i + 1, hi - g, 0), at(i + 1, lo + g, 0)]
            if not all(free(v) for v in q):
                continue
            c = [sum(v[k] for v in q) / 4 for k in (0, 1)]
            top = [(v[0] + (c[0] - v[0]) * 0.17, v[1] + (c[1] - v[1]) * 0.13, h) for v in q]
            low = [(v[0], v[1], 0.002) for v in q]
            K.stone()
            K.put("granite", low + top, [f if G.area(q) > 0 else f[::-1] for f in [(4, 5, 6, 7)] + [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)]])


def near_line(p, line):
    best = 9e9
    for a, b in zip(line, line[1:]):
        L = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
        t = max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L))
        best = min(best, math.dist(p, (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))))
    return best


def rut(p):
    """0 on open ground, 1 in the middle of a wheel rut."""
    d = min(abs(near_line(p, q) - 0.68) for q in CARTS)
    return math.exp(-(d / 0.24) ** 2)


def earth(free):
    """Packed earth from wall to wall. Carts press two ruts in it; feet and brooms keep the rest nearly level."""
    piece("street_1896")
    for x0, x1, z0, z1 in EARTH:
        nx, nz = round((x1 - x0) / 0.5), round((z1 - z0) / 0.5)
        K.zone = f"{x0}_{z0}"
        K.stone()
        pt = lambda i, j: (x0 + (x1 - x0) * i / nx, z0 + (z1 - z0) * j / nz)
        ok = {(i, j): free(pt(i, j)) for i in range(nx + 1) for j in range(nz + 1)}
        high = {}
        for i in range(nx + 1):
            for j in range(nz + 1):
                x, z = pt(i, j)
                high[i, j] = 0.012 + 0.004 * math.sin(x * 1.3 + z * 0.4) * math.sin(z * 1.1 - x * 0.3) - 0.009 * rut((x, z))
        v = [(*pt(i, j), max(high[i, j], 0.003)) for i in range(nx + 1) for j in range(nz + 1)]
        w = nz + 1
        f = []
        for i in range(nx):
            for j in range(nz):
                mid = pt(i + 0.5, j + 0.5)
                if -30.8 < mid[0] < -26.2 and mid[1] > 4.6 and z0 < 5:
                    continue
                if any((ok[i, j], ok[i + 1, j], ok[i, j + 1], ok[i + 1, j + 1], free(mid))):
                    f.append((i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1))
        used = sorted({k for q in f for k in q})
        back = {k: n for n, k in enumerate(used)}
        K.put("earth", [v[k] for k in used], [tuple(back[k] for k in q) for q in f])
    K.zone = "edge"
    rng = random.Random(17)
    inside = lambda v: any(x0 < v[0] < x1 and z0 < v[1] < z1 for x0, x1, z0, z1 in EARTH)
    for bid, poly, base, _ in G.BLOCKS:  # one row of granite kerb stones along the houses keeps rain off the wall foot
        if base > 0.1:
            continue
        q = G.ccw(poly)
        flags = G.exposed(q, bid)
        for i in range(len(q)):
            w = Wall(q[i], q[(i + 1) % len(q)])
            if not flags[i] or w.len < 1.2 or not inside(w.at(w.len / 2, 0.5)):
                continue
            u = 0.0
            while u < w.len - 0.05:
                e = min(u + rng.uniform(0.7, 1.15), w.len)
                m = (u + e) / 2
                gate = min(math.dist(w.at(m, 0.3), v) for v in LINE[:3]) < 1.15
                if free(w.at(m, 0.6)) and inside(w.at(m, 0.6)) and not gate:
                    h = 0.024 + rng.uniform(-0.004, 0.004)
                    d = 0.62 + rng.uniform(-0.04, 0.05)
                    w.run("granite", u + 0.008, e - 0.008, [(0, 0), (d, 0), (d - 0.02, h - 0.008), (d - 0.05, h), (0, h)])
                    if rng.random() < 0.30:  # weeds root in the joint, against the wall
                        tuft(w.at(e, 0.07), rng)
                u = e
    K.zone = ""


def tuft(c, rng):
    K.stone()
    for _ in range(rng.randint(4, 7)):
        a, r = rng.uniform(0, TAU), rng.uniform(0.03, 0.065)
        h = rng.uniform(0.07, 0.17)
        b = Vector((c[0], c[1], 0.0))
        tip = b + Vector((r * math.cos(a), r * math.sin(a), h))
        side = Vector((-math.sin(a), math.cos(a), 0)) * 0.012
        for g in (1, -1):
            K.face("leaf", [b - side, b + side, tip], Vector((math.cos(a), math.sin(a), 0.3)) * -g)


def ground_tint(p):
    """Dry crown, damp ruts, pale dust blown against the houses. Multipliers for the painted ground."""
    import numpy as np
    out = np.ones((len(p), 3))
    seen = {}
    for i, q in enumerate(p):
        k = (round(float(q[0]), 2), round(float(q[1]), 2))
        if k not in seen:
            r = rut(k)
            t = near_line(k, LINE)
            wash = 0.5 + 0.5 * math.sin(k[0] * 0.53 + 1.3 * math.sin(k[1] * 0.31)) * math.sin(k[1] * 0.47 + 0.6)
            hoof = math.exp(-(t / 1.3) ** 2)
            seen[k] = (1.06 - 0.34 * r - 0.09 * hoof + 0.07 * wash, 1.03 - 0.36 * r - 0.09 * hoof + 0.05 * wash, 1.0 - 0.36 * r - 0.07 * hoof + 0.01 * wash)
        out[i] = seen[k]
    return out


smart.TINTS.append(("V10_street_1896", "__earth", ground_tint))


# Trees ----------------------------------------------------------------------------
def prune(spots):
    """Linemen cut a street tree back from the posts, so no crown swallows one."""
    posts = [c["center"] for c in G.SPEC["covers"] if c["kind"] == "pole"]
    out = []
    for px, pz, py, q in spots:
        for a, b in posts:
            d = math.hypot(px - a, pz - b)
            want = q * 1.25 + 0.35
            if d < want:
                q = max(q * 0.72, 0.6)
                want = q * 1.25 + 0.35
                k = max(want - d, 0) / max(d, 0.05)
                px, pz = px + (px - a) * k, pz + (pz - b) * k
        out.append((px, pz, py, q))
    return out


def crown(c, q, flat, kind, rng, cards=30, size=1.15):
    """One leaf mass: a dark heart and leafy branch ends that lie over it like shingles."""
    c = Vector(c)
    n, m = 9, 5
    turn = rng.uniform(0, 6)
    v = [tuple(c + Vector((math.cos(TAU * u / n) * math.cos(e), math.sin(TAU * u / n) * math.cos(e), math.sin(e) * flat)) * q * (0.56 + 0.06 * math.sin(2 * TAU * u / n + turn)))
         for e in [-math.pi / 2 + math.pi * w / m for w in range(m + 1)] for u in range(n)]
    K.stone()
    K.put("leafcore", v, [(w * n + u, w * n + (u + 1) % n, (w + 1) * n + (u + 1) % n, (w + 1) * n + u) for w in range(m) for u in range(n)])
    K.stone()
    for k in range(cards):
        z = 1 - 1.72 * (k + 0.5) / cards
        a = k * 2.39996 + turn + rng.uniform(-0.25, 0.25)
        r = math.sqrt(max(0, 1 - z * z))
        o = Vector((r * math.cos(a), r * math.sin(a), z))
        p = c + Vector((o.x, o.y, o.z * flat)) * q * rng.uniform(0.80, 0.98)
        face = (Vector((o.x, o.y, o.z + 0.25)) + Vector([rng.uniform(-0.42, 0.42) for _ in range(3)])).normalized()
        grow = Vector((o.x, o.y, 0.35 - 0.6 * (1 - abs(z)))) + Vector([rng.uniform(-0.5, 0.5) for _ in range(3)])
        grow = (grow - face * grow.dot(face)).normalized()
        side = grow.cross(face)
        h = size * rng.uniform(0.42, 0.60)
        quad = [tuple(p + side * h * x + grow * h * y) for x, y in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
        K.put(kind, quad, [(0, 1, 2, 3)])
        K.put(kind, quad, [(3, 2, 1, 0)])


def limb(m, a, b, r0, r1, rng, bow=0.18):
    a, b = Vector(a), Vector(b)
    k = (b - a).length
    j = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0.4)) * bow * k
    pts = C.curve([tuple(a), tuple(a.lerp(b, 0.36) + j), tuple(a.lerp(b, 0.72) + j * 0.7), tuple(b)], 3)
    n = 8
    C.sweep(m, pts, [(math.cos(TAU * i / n), math.sin(TAU * i / n)) for i in range(n)], up=(0.3, 0.2, 1), scale=lambda t: r0 + (r1 - r0) * t)


def tree(x, z, h, r, seed, kind="foliage_fine", y0=0.0, thick=0.19):
    """Rain tree or mango. The root flare grips the ground, limbs carry every leaf mass, and the crown has gaps for the sky."""
    piece("tree")
    keep = K.zone
    K.zone = f"t{seed}"
    rng = random.Random(seed)
    fork = max(2.2, h * 0.36)
    lean = (rng.uniform(-0.10, 0.10), rng.uniform(-0.10, 0.10))
    n = 14
    rings = []
    for t, q in ((-0.03, 1.75), (0.03, 1.38), (0.10, 1.12), (0.25, 1.0), (0.55, 0.93), (0.85, 0.92), (1.0, 1.02)):
        ring = []
        for i in range(n):
            a = TAU * i / n
            flare = 1 + (0.20 * max(0, 1 - t * 7) + 0.045) * math.cos(5 * a + seed)
            ring.append((x + lean[0] * t + thick * q * flare * math.cos(a), z + lean[1] * t + thick * q * flare * math.sin(a), y0 + (fork - y0) * t))
        rings.append(ring)
    C.skin("bark", rings)
    top = (x + lean[0], z + lean[1], fork - 0.08)
    count = 5 if r > 2.4 else 4
    spots = []
    for i in range(count):
        a = TAU * i / count + rng.uniform(-0.35, 0.35)
        d = r * rng.uniform(0.50, 0.68)
        spots.append((x + d * math.cos(a), z + d * math.sin(a), h * rng.uniform(0.74, 0.88), r * rng.uniform(0.42, 0.52)))
    spots.append((x + rng.uniform(-0.3, 0.3), z + rng.uniform(-0.3, 0.3), h * 0.95, r * 0.50))
    spots = prune(spots)
    for px, pz, py, q in spots:
        limb("bark", top, (px, pz, py - q * 0.12), thick * 0.62, thick * 0.20, rng)
        crown((px, pz, py), q, 0.52, kind, rng, 40 if r > 2.4 else 34, 1.05 if kind == "foliage_fine" else 0.95)
    for px, pz, py, q in spots[:count]:  # a smaller mass steps down from each large one
        a = math.atan2(pz - z, px - x) + rng.uniform(-0.6, 0.6)
        for sx, sz, sy, sq in prune([(px + q * 0.85 * math.cos(a), pz + q * 0.85 * math.sin(a), py - q * 0.22, q * 0.58)]):
            crown((sx, sz, sy), sq, 0.55, kind, rng, 22, 0.85)
    K.zone = keep


def soil_box(c):
    """A tree pit that the street built: cut tuff in 1896, cast concrete in 2026. A low rail or a tiled lip, real soil inside."""
    piece("planter")
    K.zone = c["id"]
    old = c["center"][0] < -5
    p = G.ccw(G.rect(c["center"], c["size"], c.get("yaw", 0)))
    top = c["top"]
    rng = random.Random(sum(map(ord, c["id"])))
    if old:
        K.prism("adobe", G.offset(p, [-0.05] * 4), 0, top - 0.14)
        for i in range(4):
            w = Wall(p[i], p[(i + 1) % 4])
            n = max(2, round(w.len / 0.5))
            for k in range(n):
                w.block("adobe", w.len * k / n + 0.005, w.len * (k + 1) / n - 0.005, 0.0, top - 0.12, -0.08, rng.uniform(-0.012, 0.012), 0.022)
        K.band("stone", p, [True] * 4, [(-0.05, top - 0.13), (0.03, top - 0.13), (0.045, top - 0.09), (0.045, top - 0.03), (0.02, top), (-0.16, top), (-0.18, top - 0.04), (-0.18, top - 0.13)])
    else:
        K.prism("concrete", G.offset(p, [-0.05] * 4), 0, top - 0.14)
        K.band("concrete", p, [True] * 4, [(-0.06, 0), (0.02, 0), (0.0, 0.03), (-0.02, top - 0.12), (0.03, top - 0.10), (0.03, top - 0.02), (0.01, top), (-0.13, top), (-0.15, top - 0.02), (-0.15, top - 0.13)])
        K.band("tile", p, [True] * 4, [(0.004, 0.13), (0.012, 0.135), (-0.004, 0.36), (-0.012, 0.365)])
    q = G.offset(p, [-0.16] * 4)
    ctr = c["center"]
    K.stone()
    K.put("earth", [(*v, top - 0.09) for v in q] + [(*ctr, top - 0.02)], [(i, (i + 1) % 4, 4) for i in range(4)])
    for k in range(5):
        a = TAU * k / 5 + 0.4
        bush((ctr[0] + 0.44 * math.cos(a), ctr[1] + 0.44 * math.sin(a)), top - 0.07, 0.16, rng, flowers=0)
    h = {"Tree_Plaza": 7.4, "Tree_Aduana": 7.0, "Tree_YardW": 6.8, "Tree_BSite": 6.4, "Tree_Hardware": 6.6}[c["id"]]
    tree(*ctr, h, {"Tree_Plaza": 2.9, "Tree_BSite": 2.4}.get(c["id"], 2.6), seed=sum(map(ord, c["id"])) % 97, kind="foliage_fine" if old else "foliage_broad", y0=top - 0.10)
    K.zone = ""


def blossom(m, c, up, r, eye="petal_yellow", petals=5):
    """Five cupped petals round a small heart."""
    c, up = Vector(c), Vector(up).normalized()
    s = up.cross(Vector((0.31, 0.95, 0.1))).normalized()
    t = up.cross(s)
    K.stone()
    for k in range(petals):
        a = TAU * k / petals
        d = lambda e: s * math.cos(a + e) + t * math.sin(a + e)
        q = [c, c + d(-0.52) * r * 0.72 + up * r * 0.30, c + d(0) * r * 1.05 + up * r * 0.20, c + d(0.52) * r * 0.72 + up * r * 0.30]
        K.face(m, [tuple(v) for v in q], up)
        K.face(m, [tuple(v) for v in q], -up)
    K.stone()
    e = r * 0.26
    K.put(eye, [tuple(c + (s * math.cos(TAU * k / 5) + t * math.sin(TAU * k / 5)) * e + up * r * 0.14) for k in range(5)] + [tuple(c + up * r * 0.42)], [(k, (k + 1) % 5, 5) for k in range(5)])


def leaf(base, tip, wide, up, m="leaf"):
    """A folded blade with a mid rib: four faces a side."""
    a, b = Vector(base), Vector(tip)
    side = (b - a).cross(Vector(up)).normalized() * wide
    n = side.cross(b - a).normalized()
    if n.dot(Vector(up)) < 0:
        n = -n
    p, q = a.lerp(b, 0.34) + n * wide * 0.5, a.lerp(b, 0.70) + n * wide * 0.3
    for g in (1, -1):
        for s in (1, -1):
            e, f = p + side * s + n * wide * 0.35, q + side * s * 0.78 + n * wide * 0.3
            K.face(m, [tuple(v) for v in (a, e, p)], n * g)
            K.face(m, [tuple(v) for v in (p, e, f, q)], n * g)
            K.face(m, [tuple(v) for v in (q, f, b)], n * g)


def bush(c, y, r, rng, flowers=3, m="petal_red"):
    """Leaves spring from the root in two whorls. Flowers sit on the tips, never in the air."""
    K.stone()
    for ring, n, rise in ((1.0, 7, 0.75), (0.62, 5, 1.35)):
        for k in range(n):
            a = TAU * k / n + ring * 3 + rng.uniform(-0.25, 0.25)
            d = Vector((math.cos(a), math.sin(a), 0))
            L = r * ring * rng.uniform(0.88, 1.1)
            leaf(Vector((c[0], c[1], y + 0.02)) + d * r * 0.10, Vector((c[0], c[1], y + r * rise * rng.uniform(0.85, 1.1))) + d * L, r * 0.24, (0, 0, 1))
    for k in range(flowers):
        a = TAU * k / max(flowers, 1) + rng.uniform(-0.4, 0.4)
        d = Vector((math.cos(a), math.sin(a), 0))
        p = Vector((c[0], c[1], y + r * rng.uniform(1.25, 1.55))) + d * r * 0.42
        K.tube("leaf", (c[0], c[1], y + r * 0.3), tuple(p), 0.007, 4)
        blossom(m, p, d * 0.7 + Vector((0, 0, 1)), r * 0.34)


def planter(c):
    """Tuff trough on Calle Escolta: a kalachuchi grows out of it, gumamela fills the foot."""
    piece("planter")
    K.zone = ""
    p = G.ccw(G.rect(c["center"], c["size"], c.get("yaw", 0)))
    rng = random.Random(9)
    top = c["top"]
    K.prism("adobe", G.offset(p, [-0.05] * 4), 0, top - 0.2)
    K.band("stone", p, [True] * 4, [(-0.05, 0), (0.03, 0), (0.03, 0.12), (-0.04, 0.18), (-0.05, 0.18)])
    K.band("stone", p, [True] * 4, [(-0.05, top - 0.25), (0.0, top - 0.23), (0.05, top - 0.15), (0.05, top - 0.05), (0.0, top), (-0.12, top), (-0.13, top - 0.05), (-0.13, top - 0.2)])
    for i in range(4):
        w = Wall(p[i], p[(i + 1) % 4])
        n = max(2, round(w.len / 0.45))
        for r in range(2):
            off = 0.5 if r else 0.0
            for k in range(n + (1 if r else 0)):
                u0, u1 = max(0, w.len * (k - off) / n), min(w.len, w.len * (k + 1 - off) / n)
                w.block("adobe", u0 + 0.004, u1 - 0.004, 0.18 + 0.21 * r, 0.385 + 0.21 * r, -0.06, rng.uniform(-0.01, 0.01), 0.02)
    q = G.offset(p, [-0.12] * 4)
    K.stone()
    K.put("earth", [(*v, top - 0.10) for v in q] + [(*c["center"], top - 0.05)], [(i, (i + 1) % 4, 4) for i in range(4)])
    w = max((Wall(p[i], p[(i + 1) % 4]) for i in range(4)), key=lambda e: e.len)
    for k in range(6):
        if k in (2, 3):
            continue
        bush(w.at(w.len * (k + 0.5) / 6, -c["size"][0] / 2 + (0.10 if k % 2 else -0.10)), top - 0.09, 0.21, rng, 2)
    for e in (0.36, 0.64):
        for d in (0.24, c["size"][0] - 0.24):
            bush(w.at(w.len * e, -d), top - 0.09, 0.17, rng, 1)
    kalachuchi(c["center"], top - 0.08, rng)


def kalachuchi(c, y, rng):
    """Frangipani: grey elbows that fork in twos, a rosette of long leaves and white flowers at every tip."""
    piece("tree")
    limb("bark", (*c, y - 0.1), (c[0] + 0.05, c[1] - 0.04, 2.15), 0.105, 0.085, rng, 0.03)
    tips = []
    for i in range(3):
        a = TAU * i / 3 + 0.5
        e = Vector((c[0] + 0.05 + 0.48 * math.cos(a), c[1] - 0.04 + 0.48 * math.sin(a), 2.80 + 0.12 * i))
        limb("bark", (c[0] + 0.05, c[1] - 0.04, 2.10), e, 0.08, 0.055, rng, 0.06)
        for j in (-0.55, 0.55):
            t = e + Vector((0.42 * math.cos(a + j), 0.42 * math.sin(a + j), 0.52 + 0.08 * i))
            limb("bark", e - Vector((0, 0, 0.03)), t, 0.052, 0.035, rng, 0.05)
            tips.append(t)
    for t in tips:
        K.stone()
        for k in range(9):
            a = TAU * k / 9 + rng.uniform(-0.2, 0.2)
            d = Vector((math.cos(a), math.sin(a), rng.uniform(0.15, 0.75)))
            leaf(t, t + d * rng.uniform(0.30, 0.42), 0.055, (0, 0, 1))
        for k in range(4):
            a = TAU * k / 4 + rng.uniform(-0.3, 0.3)
            blossom("petal", t + Vector((0.09 * math.cos(a), 0.09 * math.sin(a), 0.12)), (math.cos(a) * 0.5, math.sin(a) * 0.5, 1), 0.075)
    piece("planter")


# Posts, cables and lamps --------------------------------------------------------------
def droop(m, a, b, sag, r=0.014, n=10, sides=4):
    a, b = Vector(a), Vector(b)
    C.pipe(m, [tuple(a.lerp(b, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n)))) for i in range(n + 1)], r, sides)


ARMS = {}


def pole(c, turn=0.0):
    """A concrete Meralco post with everything it carries: crossarm, insulators, transformer, secondary rack, meters and a coil of spare cable."""
    piece("pole")
    K.zone = c["id"]
    rng = random.Random(sum(map(ord, c["id"])))
    x, z = c["center"]
    h = c["top"]
    ctr = (x, z)
    K.turned("concrete", ctr, [(0.17, 0), (0.17, 0.05), (0.165, 1.0), (0.105, h - 0.05), (0.09, h), (0.0, h + 0.02)], 14)
    along = Vector((math.cos(turn), math.sin(turn), 0))
    side = Vector((-along.y, along.x, 0))
    o = lambda a, s, y: (x + along.x * a + side.x * s, z + along.y * a + side.y * s, y)
    for y in (0.55, 0.78):
        K.turned("lrtyellow" if y < 0.6 else "iron", ctr, [(0.172, y), (0.170, y + 0.20)], 14, cap=False)
    for k in range(9):  # climbing irons start above a child's reach
        y, s = 2.75 + 0.42 * k, 1 if k % 2 else -1
        C.pipe("steel", [o(0.10 * s, 0, y), o(0.27 * s, 0, y), o(0.28 * s, 0, y + 0.03)], 0.009, 5)
    w = Wall(o(0.11, -1.05, 0)[:2], o(0.11, 1.05, 0)[:2], outward=(along.x, along.y))
    arms = []
    for y, half in ((h - 0.42, 1.0), (h - 1.25, 0.72)):
        w.block("wood", 1.05 - half, 1.05 + half, y - 0.055, y + 0.055, -0.045, 0.045, 0.012, back=True)
        for s in (-1, 1):
            w.bar("steel", (1.05 + s * half * 0.62, y - 0.05, 0.0), (1.05, y - 0.46, -0.02), 0.014, 5)
        K.turned("steel", ctr, [(0.125, y - 0.10), (0.135, y - 0.08), (0.135, y - 0.02), (0.125, y)], 12, cap=False)
        row = []
        for s in (-0.88, -0.30, 0.88) if half > 0.9 else (-0.84, 0.84):
            p = o(0.11, s * half, 0)
            K.turned("ceramic", p[:2], [(0.018, y + 0.05), (0.018, y + 0.10), (0.055, y + 0.105), (0.040, y + 0.145), (0.060, y + 0.15), (0.030, y + 0.20), (0.035, y + 0.225), (0.0, y + 0.235)], 10)
            row.append((p[0], p[1], y + 0.215))
        arms.append(row)
    if c["id"] in ("Post_Lotto_W", "Post_Tip", "Post_BSite", "Post_Mid"):  # the transformer hangs on two brackets
        t = o(-0.42, 0, 0)[:2]
        y = h - 2.75
        K.turned("steel", t, [(0.19, y), (0.235, y + 0.03), (0.235, y + 0.74), (0.25, y + 0.76), (0.25, y + 0.80), (0.17, y + 0.87), (0.0, y + 0.89)], 18)
        for k in range(10):
            a = TAU * k / 10
            f = Wall((t[0], t[1]), (t[0] + math.cos(a), t[1] + math.sin(a)))
            f.block("steel", 0.22, 0.285, y + 0.10, y + 0.62, -0.006, 0.006, 0, back=True)
        for a in (0.6, 2.2):
            q = (t[0] + 0.10 * math.cos(a), t[1] + 0.10 * math.sin(a))
            K.turned("ceramic", q, [(0.03, y + 0.86), (0.05, y + 0.90), (0.03, y + 0.93), (0.05, y + 0.97), (0.03, y + 1.0), (0.045, y + 1.04), (0.012, y + 1.10)], 9)
            C.pipe("iron", [(*q, y + 1.09), (q[0], q[1], y + 1.30), arms[1][0 if a < 1 else 1]], 0.009, 4)
        for yy in (y + 0.16, y + 0.62):
            K.tube("steel", o(-0.08, 0, yy), o(-0.24, 0, yy), 0.03, 6)
    # The secondary rack and the famous knot
    rack = h - 3.35 if h > 8 else h - 2.6
    g = Wall(o(0.12, -0.05, 0)[:2], o(0.12, 0.05, 0)[:2], outward=(along.x, along.y))
    g.block("steel", 0.02, 0.08, rack - 0.55, rack + 0.12, 0.0, 0.03, 0.005)
    low = []
    for k in range(4):
        yy = rack - 0.48 + 0.17 * k
        K.turned("ceramic", o(0.20, 0, 0)[:2], [(0.022, yy - 0.04), (0.042, yy - 0.035), (0.026, yy), (0.042, yy + 0.035), (0.0, yy + 0.04)], 9)
        low.append((*o(0.235, 0, 0)[:2], yy))
    for k in range(3):  # spare cable, coiled and tied
        r, yy = 0.17 + 0.035 * k, rack - 0.95 - 0.05 * k
        C.pipe("cable", [o(0.17 + 0.02 * math.sin(3 * a), r * math.cos(a), yy + r * 1.15 * math.sin(a)) for a in [TAU * i / 14 for i in range(15)]], 0.011, 4)
    # Meters: a plywood board with three glass domes, above head height
    m = Wall(o(0, -0.30, 0)[:2], o(0, 0.30, 0)[:2], outward=(-along.x, -along.y)) if c["id"] in ("Post_Lotto_E", "Post_Hardware", "Post_BSpawn") else None
    if m:
        m.block("wood", 0.0, 0.6, 3.0, 3.62, 0.15, 0.18, 0.006, back=True)
        for u in (0.12, 0.30, 0.48):
            m.block("steel", u - 0.07, u + 0.07, 3.10, 3.28, 0.18, 0.25, 0.012)
            K.turned_out(m, "glass", u, 3.42, 0.18, 0.075, 0.09, 14)
            C.pipe("cable", [m.p(u, 3.48, 0.20), m.p(u, 3.75, 0.16), m.p(0.30, 4.2, 0.14)], 0.009, 4)
    ARMS[c["id"]] = (arms, low, (x, z))
    K.zone = ""


def clear(a, b):
    """True when a sagging cable passes above every roof on its way."""
    for i in range(1, 24):
        t = i / 24
        p, y = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), a[2] + (b[2] - a[2]) * t - 0.45
        if any(G.inside(p, q) and base + top > y for _, q, base, top in G.BLOCKS):
            return False
    return True


FAR_POSTS = [(-0.5, -41.5, 9.5), (41.0, -21.5, 9.5), (41.5, 26.0, 9.5), (20.5, 43.5, 9.5), (-3.5, 42.5, 9.5)]


def cables():
    """Lines run post to post along the streets and leave the map at far posts. Each house that is near one gets a drop."""
    piece("pole")
    for i, (x, z, h) in enumerate(FAR_POSTS):
        pole({"id": f"Far_{i}", "center": (x, z), "top": h}, turn=0.0)
    piece("pole")
    K.zone = "cables"
    pairs = [("Post_Lotto_W", "Post_Lotto_E"), ("Post_Lotto_E", "Post_Tip"), ("Post_Hardware", "Post_Lotto_W"), ("Post_Hardware", "Far_0"), ("Post_Tip", "Far_1"), ("Post_BSite", "Far_2"),
             ("Post_BSpawn", "Far_3"), ("Post_BSpawn", "Far_4"), ("Post_Mid", "Post_Lotto_W"), ("Post_Mid", "Post_BSite")]
    drawn = 0
    for p, q in pairs:
        (ua, la, pa), (ub, lb, pb) = ARMS[p], ARMS[q]
        d = math.dist(pa, pb)
        for ra, rb in zip(ua, ub):
            for a, b in zip(ra, rb):
                if clear(a, b):
                    droop("cable", a, b, d / 85, 0.010)
                    drawn += 1
        rng = random.Random(d)
        for a, b in zip(la, lb):
            if clear(a, b):
                droop("cable", a, b, d / rng.uniform(36, 62), rng.choice((0.011, 0.014, 0.019)))
                drawn += 1
    drops = 0
    for name, (_, low, p) in ARMS.items():
        if name.startswith("Far"):
            continue
        near = []
        for bid, poly, base, top in G.BLOCKS:
            q = G.ccw(poly)
            for a, b in zip(q, q[1:] + q[:1]):
                w = Wall(a, b)
                if base > 0.1 or w.len < 2 or top < 5:
                    continue
                u = min(max((p[0] - a[0]) * w.u[0] + (p[1] - a[1]) * w.u[1], 0.6), w.len - 0.6)
                e = w.at(u, 0.06)
                if 2.0 < math.dist(e, p) < 13 and (p[0] - a[0]) * w.n[0] + (p[1] - a[1]) * w.n[1] > 0.5:
                    near.append((math.dist(e, p), bid, w, u, min(top - 0.5, 5.6)))
        seen = set()
        for d, bid, w, u, y in sorted(near, key=lambda e: e[0]):
            if bid in seen or len(seen) > 2 or not clear((*w.at(u, 0.3), y + 0.6), low[1]):
                continue
            seen.add(bid)
            C.pipe("steel", [w.p(u, y - 0.9, 0.05), w.p(u, y, 0.05), w.p(u, y + 0.08, 0.10), w.p(u, y + 0.05, 0.17)], 0.022, 7)  # weatherhead
            droop("cable", low[len(seen)], w.p(u, y + 0.03, 0.16), d / 26, 0.011)
            drops += 1
    print("CABLES", drawn, "spans", drops, "house drops")
    K.zone = ""


def farola(c):
    """A gas lamp of the ayuntamiento: fluted foot, ringed shaft, ladder bar, six-sided lantern."""
    piece("lamp")
    K.zone = c["id"]
    x, z = c["center"]
    h = c["top"]
    ctr = (x, z)
    K.turned("iron", ctr, [(0.17, 0), (0.17, 0.06), (0.135, 0.10), (0.125, 0.16), (0.12, 0.62), (0.145, 0.68), (0.145, 0.73), (0.09, 0.80), (0.068, 0.92)], 16,
             lambda a, k, r: r * (1 - 0.09 * abs(math.cos(4 * a)) ** 3) if 3 <= k <= 4 else r)
    K.turned("iron", ctr, [(0.062, 0.9), (0.050, 1.5), (0.068, 1.54), (0.068, 1.60), (0.046, 1.64), (0.038, h - 0.72), (0.07, h - 0.68), (0.045, h - 0.62), (0.055, h - 0.56), (0.10, h - 0.50), (0.0, h - 0.49)], 12)
    K.tube("iron", (x - 0.27, z, h - 0.80), (x + 0.27, z, h - 0.80), 0.014, 6)
    for s in (-1, 1):
        K.turned("iron", (x + s * 0.27, z), [(0.0, h - 0.835), (0.028, h - 0.80), (0.0, h - 0.765)], 8)
        C.pipe("iron", [(x + s * q, z, y) for q, y in C.curve([(0.05, h - 1.05), (0.13, h - 1.02), (0.17, h - 0.92), (0.12, h - 0.82)], 4)], 0.010, 5)
    hexa = lambda r, y: [(x + r * math.cos(TAU * k / 6), z + r * math.sin(TAU * k / 6), y) for k in range(6)]
    C.skin("capiz", [hexa(0.115, h - 0.48), hexa(0.175, h - 0.06)])
    for k in range(6):
        a = TAU * k / 6
        K.tube("iron", (x + 0.12 * math.cos(a), z + 0.12 * math.sin(a), h - 0.49), (x + 0.182 * math.cos(a), z + 0.182 * math.sin(a), h - 0.05), 0.011, 5)
    C.skin("iron", [hexa(0.20, h - 0.07), hexa(0.215, h - 0.045), hexa(0.20, h - 0.025), hexa(0.10, h + 0.09), hexa(0.075, h + 0.10), hexa(0.075, h + 0.16), hexa(0.095, h + 0.17), hexa(0.03, h + 0.24)])
    K.turned("iron", ctr, [(0.018, h + 0.22), (0.032, h + 0.27), (0.006, h + 0.36), (0.0, h + 0.37)], 8)
    K.zone = ""


def dress():
    """Everything that breaks the skyline: outer trees and palms, the cables, and fiesta bunting between real hooks."""
    import surroundings as S
    for x, z, h, r, s in ((-46, 29, 10, 3.6, 1), (-46, 12, 11, 3.6, 3), (47, 20, 12, 3.6, 4), (-35.6, 42.5, 9.5, 3.2, 2), (46, -26, 11, 3.4, 6), (14, 45, 10.5, 3.3, 7), (-8, -46, 10, 3.4, 8)):
        tree(x, z, h, r, s, "foliage_fine" if x < 0 else "foliage_broad", thick=0.30)
    for x, z, h, s in ((-34.6, 38.6, 8, 1), (-33.2, 38.0, 9.5, 2), (-17.6, 38.8, 10, 3), (47, -8, 13, 5)):
        S.palm(x, z, h, s)
    cables()
    piece("bunting")
    for n, (a, b, y) in enumerate((((-26.2, -9), (-33, -11.5), 6.4), ((-27, 0), (-34.3, 0.5), 5.9), ((-16.4, -10), (-11.6, -10), 5.8), ((-16.9, -13), (-12.2, -13.5), 6.2))):
        K.zone = f"b{n}"
        L = math.dist(a, b)
        sag = L / 13
        k = round(L / 0.36)
        at = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, y - sag * 4 * t * (1 - t))
        C.pipe("cable", [at(i / 14) for i in range(15)], 0.006, 4)
        u = Vector((b[0] - a[0], b[1] - a[1], 0)).normalized()
        rng = random.Random(n)
        for i in range(1, k):  # cut-paper flags curl a little, each its own way
            p = Vector(at(i / k))
            out = Vector((-u.y, u.x, 0)) * rng.uniform(-0.09, 0.09)
            K.stone()
            q = [p - u * 0.12, p + u * 0.12, p + u * 0.10 + out * 0.6 - Vector((0, 0, 0.17)), p + out - Vector((0, 0, 0.30)), p - u * 0.10 + out * 0.6 - Vector((0, 0, 0.17))]
            for g in (1, -1):
                K.face(("bd_red", "bd_yellow", "bd_white", "bd_blue")[i % 4], [tuple(v) for v in q], (-u.y * g, u.x * g, 0))
    K.zone = ""


# Things people trade from -------------------------------------------------------------
def cup(m, w, u, y, d, r, h, n=12, lip=0.012):
    """An open pot or tub that stands on a surface."""
    K.turned(m, w.at(u, d), [(r * 0.78, y), (r * 0.95, y + h * 0.3), (r, y + h - lip), (r + lip, y + h - lip), (r + lip, y + h), (r - 0.012, y + h), (r - 0.03, y + h * 0.75), (0.0, y + h * 0.75)], n)


def cart(c):
    """A fishball kariton, parked and covered: bicycle wheels, a boarded body with a painted panel, a wok ring and sauce jars."""
    piece("cart")
    K.zone = c["id"]
    s = Spot(c)
    W, D = c["size"]
    top = c["top"]
    x, l = W / 2, D / 2
    s.box("crate", -x + 0.14, x - 0.14, -l + 0.12, l - 0.12, 0.20, top - 0.05, 0.02)
    s.box("iron", -x + 0.10, x - 0.10, -l + 0.08, l - 0.08, 0.13, 0.21, 0.01)
    for sx in (-1, 1):
        w = s.wall(sx * (x - 0.13), -l + 0.12, sx * (x - 0.13), l - 0.12, (sx, 0))
        for k in range(3):
            w.block("bd_red", 0, w.len, 0.23 + 0.185 * k, 0.405 + 0.185 * k, 0, 0.022, 0.008)
        w.block("bd_yellow", 0.62, w.len - 0.62, 0.32, 0.70, 0.022, 0.034, 0.008)
        bike_wheel(w, 0.42, 0.33, 0.32, 0.075)
        bike_wheel(w, w.len - 0.42, 0.33, 0.32, 0.075)
    for sl in (-1, 1):
        w = s.wall(-x + 0.14, sl * (l - 0.12), x - 0.14, sl * (l - 0.12), (0, sl))
        w.block("crate", 0.02, w.len - 0.02, 0.24, 0.76, 0, 0.02, 0.01)
        K.piece("signs")
        N.art(w, [(0.06, 0.30), (w.len - 0.06, 0.30), (w.len - 0.06, 0.70), (0.06, 0.70)], N.ONES["kariton"], 0.06, w.len - 0.06, 0.30, 0.70, 0.026)
        K.piece("cart")
    C.pipe("steel", [s.p(-x + 0.25, -l + 0.10, 0.70), s.p(-x + 0.25, -l + 0.02, 0.74), s.p(-x + 0.40, -l - 0.05, 0.76), s.p(x - 0.40, -l - 0.05, 0.76), s.p(x - 0.25, -l + 0.02, 0.74), s.p(x - 0.25, -l + 0.10, 0.70)], 0.018, 8)
    p = C.round_poly(G.ccw(G.rect(c["center"], (W, D), c.get("yaw", 0))), 0.06, 3)
    K.band("steel", p, [True] * len(p), [(-0.10, top - 0.06), (0.0, top - 0.055), (0.012, top - 0.04), (0.012, top - 0.012), (0.0, top), (-0.10, top)])
    K.prism("steel", G.offset(p, [-0.02] * len(p)), top - 0.03, top - 0.004)
    w = s.wall(-x, -l, -x, l, (-1, 0))
    K.turned("iron", w.at(0.62, -0.62), [(0.30, top - 0.01), (0.31, top + 0.02), (0.29, top + 0.03), (0.27, top + 0.02), (0.15, top - 0.0), (0.0, top - 0.003)], 20)
    for k, m in enumerate(("bd_brown", "bd_red", "bd_orange")):
        cup("glass", w, 1.28 + 0.20 * k, top - 0.004, -0.30, 0.07, 0.13)
        K.turned(m, w.at(1.28 + 0.20 * k, -0.30), [(0.058, top), (0.058, top + 0.085), (0.0, top + 0.09)], 12)
    K.turned("steel", w.at(1.75, -0.95), [(0.20, top - 0.004), (0.215, top + 0.09), (0.225, top + 0.10), (0.12, top + 0.135), (0.02, top + 0.14), (0.025, top + 0.148), (0.0, top + 0.15)], 18)
    cup("bd_blue", w, 1.30, top - 0.004, -1.0, 0.12, 0.13)
    K.zone = ""


def bike_wheel(w, u, y, r, d):
    n = 22
    ring = lambda q, e: [w.p(u + q * math.cos(TAU * k / n), y + q * math.sin(TAU * k / n), e) for k in range(n)]
    C.skin("rubber", [ring(r - 0.035, d - 0.018), ring(r - 0.004, d - 0.018), ring(r, d), ring(r - 0.004, d + 0.018), ring(r - 0.035, d + 0.018), ring(r - 0.035, d - 0.018)], caps=(False, False))
    for k in range(10):
        a = TAU * k / 10
        w.bar("silver", (u + 0.02 * math.cos(a + 0.6), y + 0.02 * math.sin(a + 0.6), d + (0.02 if k % 2 else -0.02)), (u + (r - 0.03) * math.cos(a), y + (r - 0.03) * math.sin(a), d), 0.0045, 4)
    K.turned_out(w, "silver", u, y, d - 0.03, 0.03, 0.06, 10)


def counter(c):
    """A carinderia counter: tiled front with a rounded steel top, and today's pots with their lids on."""
    piece("cart")
    K.zone = c["id"]
    s = Spot(c)
    W, D = c["size"]
    top = c["top"]
    x, l = W / 2, D / 2
    p = C.round_poly(G.ccw(G.rect(c["center"], (W, D), c.get("yaw", 0))), 0.10, 4)
    n = len(p)
    K.prism("concrete", G.offset(p, [-0.09] * n), 0, top - 0.05)
    K.band("concrete", p, [True] * n, [(-0.10, 0), (-0.06, 0), (-0.06, 0.09), (-0.10, 0.09)])
    K.band("tile", p, [True] * n, [(-0.08, 0.09), (-0.02, 0.09), (-0.02, top - 0.12), (-0.08, top - 0.12)])
    K.band("bd_green", p, [True] * n, [(-0.03, 0.42), (-0.012, 0.425), (-0.012, 0.515), (-0.03, 0.52)])
    K.band("steel", p, [True] * n, [(-0.09, top - 0.13), (0.015, top - 0.115), (0.03, top - 0.09), (0.03, top - 0.025), (0.015, top), (-0.09, top)])
    K.prism("steel", G.offset(p, [-0.05] * n), top - 0.03, top - 0.002)
    w = s.wall(-x, -l, x, -l, (0, -1))
    for k, (r, h) in enumerate(((0.19, 0.105), (0.155, 0.09), (0.19, 0.11), (0.155, 0.09))):
        u = 0.36 + 0.42 * k
        q = w.at(u, -D / 2 + (0.05 if k % 2 else -0.05))
        K.turned("silver", q, [(r * 0.90, top - 0.003), (r, top + 0.02), (r, top + h), (r + 0.015, top + h), (r + 0.015, top + h + 0.008), (r * 0.6, top + h + 0.03), (0.02, top + h + 0.034), (0.024, top + 0.148), (0.0, top + 0.15)], 20)
        for g in (-1, 1):
            C.pipe("silver", [(q[0] + g * (r - 0.01), q[1] - 0.05, top + h * 0.62), (q[0] + g * (r + 0.035), q[1] - 0.035, top + h * 0.66), (q[0] + g * (r + 0.035), q[1] + 0.035, top + h * 0.66), (q[0] + g * (r - 0.01), q[1] + 0.05, top + h * 0.62)], 0.008, 5)
    for k in range(6):
        K.turned("bd_white", w.at(W - 0.22, -D / 2), [(0.05, top + 0.018 * k), (0.115, top + 0.018 * k + 0.014), (0.115, top + 0.018 * k + 0.018)], 18)
    K.zone = ""


def pylon(c):
    """The B Station totem: a tiled foot with a bench lip, a steel frame, a framed line map on every wide side and a lit head."""
    piece("booth")
    K.zone = "pylon"
    top = c["top"]
    base = G.ccw(c["poly"])
    p = C.round_poly(base, 0.12, 4)
    n = len(p)
    yes = [True] * n
    K.prism("concrete", G.offset(p, [-0.14] * n), 0, 3.9)
    K.band("concrete", p, yes, [(-0.14, 0), (0.03, 0), (0.03, 0.10), (0.0, 0.14), (-0.14, 0.15)])
    K.band("tile", p, yes, [(-0.14, 0.14), (0.0, 0.14), (0.0, 0.92), (-0.14, 0.92)])
    K.band("steel", p, yes, [(-0.14, 0.90), (0.035, 0.90), (0.06, 0.93), (0.06, 0.97), (0.035, 1.0), (-0.14, 1.02)])
    K.band("lrtblue", p, yes, [(-0.14, 1.0), (-0.06, 1.02), (-0.06, 3.66), (-0.14, 3.68)])
    K.band("lrtyellow", p, yes, [(-0.07, 3.28), (-0.045, 3.29), (-0.045, 3.41), (-0.07, 3.42)])
    K.band("steel", p, yes, [(-0.14, 3.64), (0.02, 3.66), (0.06, 3.72), (0.06, 3.84), (0.0, 3.92), (-0.16, 3.94)])
    q = G.offset(p, [-0.10] * n)
    K.band("steel", q, yes, [(-0.02, 3.9), (0.0, 3.92), (0.0, 4.06), (-0.02, 4.08)])
    C.skin("lrtblue", [[(x, z, y) for x, z in G.offset(q, [o] * n)] for o, y in ((-0.05, 4.04), (0.02, 4.06), (0.045, 4.12), (0.045, top - 0.20), (0.02, top - 0.06), (-0.06, top), (-0.30, top + 0.0))])
    K.band("lrtyellow", q, yes, [(0.045, 4.24), (0.06, 4.25), (0.06, 4.36), (0.045, 4.37)])
    for i in range(len(base)):
        w = Wall(base[i], base[(i + 1) % len(base)])
        if w.len < 0.9:
            continue
        a, b = 0.17, w.len - 0.17
        frame = N.outline(a, b, 1.22, 3.12, "round")
        w.slab("steel", frame, -0.07, -0.02, 0.012)
        w.slab("white", K.inset(frame, 0.045), -0.02, -0.012, 0.0)
        linemap(w, a + 0.09, b - 0.09, 1.34, 3.0, -0.009)
        for u in (w.len / 2 - 0.2, w.len / 2 + 0.2):  # hooded lamps wash the map at night
            w.block("steel", u - 0.05, u + 0.05, 3.15, 3.20, -0.06, 0.07, 0.01, back=True)
        K.piece("signs")
        N.art(w, [(0.05, 4.52), (w.len - 0.05, 4.52), (w.len - 0.05, 5.55), (0.05, 5.55)], N.ONES["tren"], 0.05, w.len - 0.05, 4.52, 5.55, -0.045)
        K.piece("booth")
    K.zone = ""


def linemap(w, a, b, y0, y1, d):
    """The line as a diagram: one blue route with real stops, a yellow transfer, a header bar. No fake small print."""
    w.strip("lrtblue", a, b, y1 - 0.20, y1, d)
    m = (a + b) / 2
    pts = [(m - 0.16, y0 + 0.08), (m - 0.16, y0 + 0.62), (m + 0.10, y0 + 0.88), (m + 0.10, y1 - 0.32)]
    for p, q in zip(pts, pts[1:]):
        k = math.dist(p, q)
        nx, ny = -(q[1] - p[1]) / k * 0.022, (q[0] - p[0]) / k * 0.022
        K.face("lrtblue", [w.p(p[0] + nx, p[1] + ny, d), w.p(p[0] - nx, p[1] - ny, d), w.p(q[0] - nx, q[1] - ny, d), w.p(q[0] + nx, q[1] + ny, d)], w.dir(0, 0, 1))
    stops = [(pts[0][0], pts[0][1] + 0.17 * k) for k in range(4)] + [(pts[2][0], pts[2][1] + 0.13 * k) for k in range(4)]
    for k, (u, y) in enumerate(stops):
        if y > pts[3][1] + 0.02:
            continue
        K.turned_out(w, "lrtyellow" if k == 5 else "steel", u, y, d, 0.045 if k == 5 else 0.032, 0.006, 14)
        w.strip("steel", u + 0.08, u + 0.08 + (0.20 if k % 3 else 0.14), y - 0.013, y + 0.013, d)


def pier(c):
    """Cast viaduct pier: the round shaft swells into its hammerhead without a break, as formwork makes it."""
    piece("lrt")
    K.zone = c["id"]
    (x, z), r = c["center"], c["radius"]
    K.turned("concrete", (x, z), [(r, 0), (r, 0.84), (r - 0.03, 0.90), (r - 0.14, 0.95), (r - 0.14, 1.0)], 28)
    for y, m in ((0.26, "lrtyellow"), (0.46, "iron"), (0.52, "lrtyellow")):
        K.turned(m, (x, z), [(r + 0.010, y), (r + 0.010, y + (0.2 if m != "iron" else 0.06))], 28, cap=False)
    s = r - 0.14
    rings = []
    for y, hw, hd, power, mx in ((0.95, s, s, 2, x), (1.9, s, s, 2, x), (2.9, s, s, 2, x), (3.7, s, s, 2, x), (4.15, s * 1.10, s * 1.02, 2.3, x), (4.55, s * 1.42, s * 1.04, 3.0, x * 0.8 + 28.5 * 0.2),
                                 (4.95, 2.05, 0.93, 4.5, x * 0.4 + 28.5 * 0.6), (5.30, 2.78, 0.93, 7, 28.5), (5.42, 2.94, 0.93, 9, 28.5), (5.92, 2.94, 0.93, 9, 28.5), (6.0, 2.86, 0.86, 9, 28.5)):
        rings.append([(mx + u, z + v, y) for u, v in C.oval(hw, hd, power, 32)])
    C.skin("concrete", rings)
    for y in (1.9, 2.9, 3.7):  # joints of the steel form
        K.turned("concrete", (x, z), [(s + 0.002, y - 0.02), (s + 0.012, y - 0.008), (s + 0.012, y + 0.008), (s + 0.002, y + 0.02)], 28, cap=False)
    for dx in (-1.9, 1.9):  # the girders rest on bearing blocks
        K.prism("concrete", G.rect((28.5 + dx, z), (0.7, 0.9)), 5.98, 6.07, 0.02)
    out = 1 if x < 28.5 else -1
    w = Wall((x - 0.5, z - s), (x + 0.5, z - s), outward=(0, -1))
    C.pipe("steel", [w.p(0.5, 0.98, 0.04), w.p(0.5, 4.2, 0.04), w.p(0.5, 4.5, 0.08), w.p(0.5, 5.2, 0.10)], 0.05, 10)
    for y in (1.4, 2.6, 3.8):
        w.block("steel", 0.40, 0.60, y - 0.025, y + 0.025, -0.02, 0.10, 0.008)
    K.zone = ""


def barrier(c):
    """Two precast road units: lifting slots, a scupper for rain, a pinned joint and two reflectors."""
    piece("booth")
    K.zone = "barrier"
    p = G.ccw(G.rect(c["center"], c["size"], c.get("yaw", 0)))
    w = max((Wall(p[i], p[(i + 1) % 4]) for i in range(4)), key=lambda q: q.len)
    d = min(c["size"])
    top = c["top"]
    half = [(0, 0), (0, 0.075), (-0.012, 0.09), (-0.16, 0.26), (-0.175, 0.29), (-0.225, top - 0.03), (-0.245, top)]
    prof = half + [(-d - q, y) for q, y in half[::-1]]
    for k in range(2):
        a, b = w.len * k / 2 + 0.02, w.len * (k + 1) / 2 - 0.02
        rings = [[w.p(u, y * f + (0 if y < 0.01 else 0.0), -d / 2 + (q + d / 2) * f) for q, y in prof] for u, f in ((a, 0.965), (a + 0.025, 1.0), (b - 0.025, 1.0), (b, 0.965))]
        C.skin("concrete", rings)
        for t in (0.22, 0.78):
            u = a + (b - a) * t
            for back in (0, 1):
                q = (lambda y, e: w.p(u + e, y, 0.004)) if not back else (lambda y, e: w.p(u + e, y, -d - 0.004))
                K.face("iron", [q(0.0, -0.13), q(0.0, 0.13), q(0.07, 0.10), q(0.07, -0.10)], w.dir(0, 0, -1 if back else 1))
        m = (a + b) / 2
        for g, off in ((1, 0.0), (-1, -d)):
            flat = [(m - 0.62, 0.36), (m + 0.62, 0.36), (m + 0.62, 0.60), (m - 0.62, 0.60)]
            depth = lambda y: (-0.175 - 0.05 * (y - 0.29) / (top - 0.32) + 0.004)
            at = lambda u, y: w.p(u, y, depth(y) if g > 0 else -d - depth(y))
            n = 7
            for j in range(n):  # worn chevrons
                u0, u1 = m - 0.62 + 1.24 * j / n, m - 0.62 + 1.24 * (j + 1) / n
                K.face("lrtyellow" if j % 2 == 0 else "iron", [at(u0, 0.36), at(u1, 0.36), at(min(u1 + 0.10, m + 0.62), 0.60), at(min(u0 + 0.10, m + 0.62), 0.60)], w.dir(0, 0, g))
    for y in (0.34, 0.58):
        w.bar("iron", (w.len / 2 - 0.05, y, -d / 2), (w.len / 2 + 0.05, y, -d / 2), 0.03, 8)
    K.zone = ""


def flower_stall(c):
    """A sampaguita seller's stall: stepped shelves, clay pots, buckets of cut stems and garlands on a rail. Nothing floats, nothing cuts through."""
    piece("flower_stall")
    K.zone = ""
    q = G.ccw(G.rect(c["center"], c["size"], c["yaw"]))
    rng = random.Random(4)
    K.prism("joinery", G.offset(q, [-0.10] * 4), 0, 0.60)
    K.prism("hardwood", G.offset(q, [-0.52] * 4), 0.6, 2.36)          # the shut cupboard behind the flowers
    K.prism("joinery", G.offset(q, [-0.01] * 4), 0.60, 0.66, 0.012)   # wide lower shelf
    K.prism("joinery", G.offset(q, [-0.31] * 4), 0.66, 1.06)
    K.prism("joinery", G.offset(q, [-0.27] * 4), 1.06, 1.11, 0.012)   # upper shelf
    for i in range(4):
        f = Wall(q[i], q[(i + 1) % 4])
        u = 0.03
        while u < f.len - 0.04:
            e = min(u + rng.uniform(0.17, 0.24), f.len - 0.03)
            f.block("joinery", u + 0.004, e - 0.004, 0.06, 0.60, -0.10, -0.04 + rng.uniform(-0.004, 0.004), 0.012)
            u = e
        f.block("hardwood", 0.0, f.len, 0.0, 0.07, -0.12, -0.02, 0.012)
        C.post("hardwood", *f.at(0.05, -0.05), 0.66, 2.36, 0.045)
        g = Wall(f.at(0.52, -0.52), f.at(f.len - 0.52, -0.52), outward=f.n)
        for k in range(2):  # raised panels on the cupboard
            a, b = g.len * k / 2 + 0.05, g.len * (k + 1) / 2 - 0.05
            g.block("joinery", a, b, 1.55, 2.25, 0, 0.02, 0.014)
        n = max(3, int((f.len - 0.36) / 0.33))
        for k in range(n):
            u = f.len * 0.5 + (k - (n - 1) / 2) * 0.33
            ctr = f.at(u, -0.155)
            if (k + i) % 3 == 1:   # tin bucket with cut stems
                K.turned("bucket", ctr, [(0.075, 0.66), (0.105, 0.86), (0.112, 0.865), (0.112, 0.88), (0.095, 0.88), (0.09, 0.84), (0.0, 0.84)], 14)
                stems(ctr, 0.84, rng, rng.choice(("petal", "petal_yellow", "petal_red")))
            else:
                K.turned("pot", ctr, [(0.07, 0.66), (0.10, 0.80), (0.118, 0.805), (0.118, 0.85), (0.10, 0.85), (0.095, 0.825), (0.0, 0.83)], 14)
                bush(ctr, 0.82, 0.135, rng, 3, ("petal_red", "petal", "petal_yellow")[(k + 2 * i) % 3])
        n = max(2, int((f.len - 0.80) / 0.30))
        for k in range(n):
            ctr = f.at(f.len * 0.5 + (k - (n - 1) / 2) * 0.30, -0.40)
            K.turned("pot", ctr, [(0.055, 1.11), (0.08, 1.21), (0.092, 1.215), (0.092, 1.245), (0.075, 1.245), (0.0, 1.235)], 12)
            bush(ctr, 1.23, 0.115, rng, 2, ("petal", "petal_red")[k % 2])
        f.bar("bronze", (0.05, 2.12, -0.05), (f.len - 0.05, 2.12, -0.05), 0.012, 6)
        for k in range(int(f.len / 0.30)):  # sampaguita garlands: beads of buds with a knot
            garland(f, 0.24 + 0.30 * k, 2.12, -0.05, rng)
    C.canopy(q, 2.32, 0.62, 0.34, 0.55, ["canvas"], 4)
    cap(c, 2.32 + 0.62, 0.55)


def cap(c, y, inset):
    """Boards close the top of a cloth roof, so no hole shows round the finial."""
    W, D = c["size"]
    q = G.ccw(G.rect(c["center"], (W - 2 * inset + 0.10, D - 2 * inset + 0.10), c.get("yaw", 0)))
    K.prism("hardwood", q, y - 0.05, y + 0.02, 0.012)
    K.prism("hardwood", G.offset(q, [-0.10] * 4), y + 0.02, y + 0.08, 0.02)
    K.turned("hardwood", c["center"], [(0.16, y + 0.07), (0.15, y + 0.11), (0.07, y + 0.15), (0.10, y + 0.20), (0.10, y + 0.24), (0.035, y + 0.31), (0.012, y + 0.40), (0.0, y + 0.41)], 14)


def stems(c, y, rng, m):
    K.stone()
    for k in range(7):
        a = TAU * k / 7 + rng.uniform(-0.3, 0.3)
        r = 0.055 if k % 2 else 0.105
        d = Vector((math.cos(a), math.sin(a), 0))
        p = Vector((c[0], c[1], y + (0.30 if k % 2 else 0.22) + rng.uniform(-0.02, 0.03))) + d * r
        K.tube("leaf", (c[0] + d.x * 0.03, c[1] + d.y * 0.03, y), tuple(p), 0.006, 4)
        blossom(m, p, d * 0.5 + Vector((0, 0, 1)), 0.055, "petal_yellow" if m != "petal_yellow" else "hardwood")
        leaf(Vector((c[0], c[1], y)) + d * 0.05, Vector((c[0], c[1], y + 0.14)) + d * 0.125, 0.022, (0, 0, 1))


def garland(f, u, y, d, rng):
    L = rng.uniform(0.20, 0.30)
    pts = [(-0.035, 0), (-0.05, -L * 0.45), (-0.02, -L * 0.92), (0.02, -L * 0.92), (0.05, -L * 0.45), (0.035, 0)]
    line = C.curve(pts, 3)
    C.pipe("petal", [f.p(u + a, y + b, d) for a, b in line], 0.014, 5)
    K.turned("petal_yellow", f.at(u, d), [(0.0, y - L - 0.06), (0.028, y - L - 0.02), (0.022, y - L + 0.02), (0.0, y - L + 0.04)], 7)
    f.bar("petal", (u, y - L - 0.05, d), (u, y - L - 0.13, d), 0.009, 4)


COVERS = {"pole": lambda c: pole(c, {"Post_Mid": 1.57, "Post_BSite": 0.0, "Post_BSpawn": 1.57}.get(c["id"], 0.0)), "farola": farola, "treebox": soil_box, "trunk": lambda c: None,
          "pier": pier, "barrier": barrier, "pylon": pylon, "cart": cart, "counter": counter}
