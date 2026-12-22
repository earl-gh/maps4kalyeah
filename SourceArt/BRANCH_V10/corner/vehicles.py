"""The jeepney, modelled from photographs of working Manila jeepneys: round hood, one-piece fenders, chrome, painted flanks, a visor board."""
import math

from kit import G
import kit as K
import sculpt as C
import signs as N
from kit import Wall
from mathutils import Vector


def jeepney(c):
    K.piece("jeepney")
    K.zone = "jeepney"
    ctr, (W, D), yaw = (c["center"][0] + 0.10, c["center"][1] + 0.03), c["size"], c["yaw"] - 0.9   # parked a hand off the shop wall
    s, co = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    half = D / 2

    def P(x, f, z):  # x across, f forward from the middle, z up
        x *= 0.965   # the body is a little slimmer than its parking place, so the mirrors clear the wall
        return (ctr[0] - f * s + x * co, ctr[1] - f * co - x * s, z)
    flat = lambda x, f: P(x, f, 0)[:2]
    n_front, n_side = (-s, -co), (co, -s)

    def loft(m, rows, power=4.0, n=24, foot=None, **kw):  # rows: f, half width, low, high
        C.skin(m, [[P(x, f, z) for x, z in C.oval(w, (hi - lo) / 2, power, n, (hi + lo) / 2, foot)] for f, w, lo, hi in rows], **kw)
    side = lambda t, x=0.0: Wall(flat(t * (W / 2 - 0.05 + x), -half if t > 0 else half), flat(t * (W / 2 - 0.05 + x), half if t > 0 else -half), outward=(n_side[0] * t, n_side[1] * t))
    U = lambda t, f: half + f if t > 0 else half - f   # place on a side wall from a place along the body

    # Chassis and passenger body: one pressed tub with a rolled sill
    loft("iron", [(-2.5, 0.55, 0.32, 0.5), (2.45, 0.42, 0.32, 0.5)], 6, 12)
    loft("red", [(-2.74, 0.90, 0.56, 1.30), (-2.70, 0.965, 0.50, 1.335), (-2.55, 0.985, 0.48, 1.345), (0.10, 0.985, 0.48, 1.345), (0.14, 0.97, 0.50, 1.33)], 9, 32)
    loft("red", [(0.12, 0.965, 0.50, 1.06), (1.02, 0.955, 0.50, 1.06), (1.16, 0.90, 0.56, 1.05)], 9, 32)   # the driver sits lower, behind a scooped sill
    loft("glass", [(-2.66, 0.90, 1.3, 2.06), (0.08, 0.90, 1.3, 2.06)], 10, 20)
    loft("glass", [(0.06, 0.60, 1.0, 2.06), (1.12, 0.60, 1.0, 2.06)], 10, 20)
    loft("red", [(1.03, 0.93, 1.0, 1.32), (1.13, 0.93, 1.0, 1.32)], 8, 20)   # dashboard and firewall
    for t in (-1, 1):   # seat, and the big thin wheel on the driver's side
        loft_ = [[P(t * 0.77 + x, f, z) for x, z in C.oval(0.17, 0.05 if f < 0.7 else 0.04, 4, 12, 1.13)] for f in (0.22, 0.30, 0.62, 0.70)]
        C.skin("blue", loft_)
        C.skin("blue", [[P(t * 0.77 + x, 0.20 - (y - 1.15) * 0.14 + d, y) for x, d in ((-0.16, 0), (0.16, 0), (0.16, 0.07), (-0.16, 0.07))] for y in (1.12, 1.30, 1.55, 1.62)])
    hub = Vector(P(-0.76, 0.80, 1.43))
    ax = (hub - Vector(P(-0.76, 0.40, 1.60))).normalized()
    u_, v_ = Vector(P(1, 0, 0)) - Vector(P(0, 0, 0)), None
    v_ = ax.cross(u_)
    C.pipe("iron", [tuple(hub + u_ * 0.165 * math.cos(math.pi * k / 10) + v_ * 0.165 * math.sin(math.pi * k / 10)) for k in range(21)], 0.013, 6)
    for k in range(3):
        K.tube("silver", tuple(hub), tuple(hub + u_ * 0.16 * math.cos(2.09 * k + 0.5) + v_ * 0.16 * math.sin(2.09 * k + 0.5)), 0.008, 5)
    K.tube("iron", tuple(hub), tuple(hub + ax * 0.32), 0.016, 6)
    # Roof: crowned sheet, rolled gutter, luggage rail
    loft("silver", [(-2.86, 0.92, 2.07, 2.16), (-2.78, 1.0, 2.04, 2.22), (-2.4, 1.03, 2.03, 2.27), (0.6, 1.03, 2.03, 2.27), (1.25, 1.02, 2.04, 2.24), (1.36, 0.95, 2.07, 2.17)], 3.0, 28, 9)
    for t in (-1, 1):
        C.pipe("silver", [P(t * 1.045, f, 2.075) for f in (-2.75, -1.4, 0.0, 1.25)], 0.028, 8)
        C.pipe("silver", C.curve([P(t * 0.80, -2.45, 2.2), P(t * 0.80, -2.45, 2.36), P(t * 0.80, -2.3, 2.42), P(t * 0.80, 0.55, 2.42), P(t * 0.80, 0.75, 2.36), P(t * 0.80, 0.78, 2.2)], 5), 0.019, 8)
        for f in (-1.6, -0.8, 0.0):
            K.tube("silver", P(t * 0.80, f, 2.22), P(t * 0.80, f, 2.42), 0.013, 6)
    for f in (-2.2, -1.5, -0.8, -0.1, 0.55):
        K.tube("silver", P(-0.80, f, 2.42), P(0.80, f, 2.42), 0.012, 6)

    for t in (1, -1):
        w = side(t)
        # One pressed side. The openings are drawn from photographs: the driver's doorway sweeps down into a low scoop and leans with the
        # windscreen, a narrow quarter window follows that lean, and two long openings serve the benches.
        place = lambda pts: [(U(t, f), y) for f, y in (pts if t > 0 else pts[::-1])]
        door = C.curve([(0.17, 1.985), (0.135, 1.80), (0.14, 1.56), (0.21, 1.33), (0.36, 1.17), (0.58, 1.115), (0.80, 1.14), (0.945, 1.25), (0.985, 1.42), (0.945, 1.68), (0.89, 1.90), (0.83, 1.985)], 3)
        door = [tuple(q) for q in door]
        quarter = C.round_poly([(-0.27, 1.43), (0.015, 1.43), (0.055, 1.965), (-0.27, 1.965)], 0.06, 4)
        bench = lambda a, b: C.round_poly([(a, 1.40), (b, 1.42), (b, 1.965), (a, 1.965)], 0.085, 5)
        holes = [place([tuple(q)[:2] for q in h]) for h in (door, quarter, bench(-1.39, -0.36), bench(-2.52, -1.48))]
        f0, f1 = -2.58, 1.02
        u0, u1 = sorted((U(t, f0 - 0.08), U(t, f1 + 0.08)))
        w.panel("red", [(u0, 0.50), (u1, 0.50), (u1, 2.09), (u0, 2.09)], holes, 0.0)
        for h in holes:
            w.reveal("silver", h, 0.0, -0.09)
            N.rim(w, h, "silver", -0.005, 0.022, 0.035)
        for a, b in ((-1.39, -0.36), (-2.52, -1.48)):   # grab rods inside, and the rain curtain rolled at the head
            for k in (1, 2):
                f = a + (b - a) * k / 3
                w.bar("silver", (U(t, f), 1.40, -0.07), (U(t, f), 1.97, -0.07), 0.011, 6)
            K.tube("blue", w.p(U(t, a + 0.06), 1.925, -0.03), w.p(U(t, b - 0.06), 1.925, -0.03), 0.034, 8)
            for k in range(3):
                w.block("yellow", U(t, a + (b - a) * (k + 0.5) / 3) - 0.012, U(t, a + (b - a) * (k + 0.5) / 3) + 0.012, 1.885, 1.965, -0.03, 0.008, 0)
        # The livery covers the whole flank, from the tail to the driver's scoop, and is cut round the rear wheel
        A, B, Y0, Y1 = -2.64, 1.06, 0.56, 1.30
        sill = lambda f: Y1 if f < 0.05 else 1.30 - 0.235 * math.sin(min((f - 0.05) / 0.45, 1) * math.pi / 2) if f < 0.72 else 1.065 + 0.10 * ((f - 0.72) / 0.34) ** 2
        foot = lambda f: max(Y0, 0.42 + math.sqrt(max(0.60 ** 2 - (f + 1.85) ** 2, 0)))
        K.piece("signs")
        a, b = sorted((U(t, A), U(t, B)))
        cuts = [A + (B - A) * k / 44 for k in range(45)]
        for k, (f, g) in enumerate(zip(cuts, cuts[1:])):
            N.art(w, [(U(t, f), foot(f)), (U(t, g), foot(g)), (U(t, g), sill(g)), (U(t, f), sill(f))], N.ONES["flank2" if t > 0 else "flank"], a, b, Y0, Y1, 0.012, same=k > 0)
        K.piece("jeepney")
        C.pipe("silver", [w.p(U(t, f), sill(f) + 0.012, 0.022) for f in cuts[::2]], 0.015, 8)
        for f in [A + 0.10 + 0.185 * k for k in range(20)]:   # chrome studs along the foot of the panel
            if foot(f) < Y0 + 0.001:
                K.turned_out(w, "silver", U(t, f), 0.527, 0.0, 0.017, 0.014, 8)
        # Front fender flows into the running board in one sheet
        line = C.curve([(2.62, 0.60), (2.60, 0.80), (2.42, 0.955), (2.05, 1.0), (1.66, 0.95), (1.40, 0.76), (1.24, 0.53), (1.0, 0.455), (0.2, 0.45), (-0.95, 0.45)], 5)
        sec = [(0.44, 0.03), (0.60, 0.045), (0.85, 0.04), (0.98, 0.005), (1.035, -0.05), (1.03, -0.085), (0.97, -0.035), (0.84, 0.0), (0.60, 0.005), (0.44, -0.01)]
        rings = []
        for i, (f, z) in enumerate(line):
            p, q = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
            l = math.dist(p, q) or 1
            nf, nz = (p[1] - q[1]) / l * -1, (p[0] - q[0]) / l
            nz, nf = abs(nz), nf if nz > 0 else -nf
            inner = 0.0 if f > 1.15 else 0.40
            rings.append([P(t * max(x, 0.44 + inner), f + nf * d, z + nz * d) for x, d in sec])
        C.skin("silver", rings)
        # Rear arch: a pressed eyebrow over the wheel
        arc = [(-1.85 + 0.50 * math.cos(math.pi * k / 14), 0.42 + 0.52 * math.sin(math.pi * k / 14)) for k in range(15)]
        C.sweep("silver", [P(t * 1.0, f, z) for f, z in arc], [(-0.05, -0.03), (0.0, -0.045), (0.05, -0.02), (0.05, 0.02), (0.0, 0.03), (-0.05, 0.02)], up=(n_side[0] * t, n_side[1] * t, 0))
        w.slab("iron", [(U(t, f), z) for f, z in (arc if t > 0 else arc[::-1])], -0.10, 0.036, 0)
        # Wheels: treaded tyre, dished rim, hub and nuts
        for f in (1.98, -1.85):
            tyre(w, U(t, f), 0.385, 0.02 if f > 0 else 0.055)
            u = U(t, f - 0.52)
            w.slab("rubber", [(u - 0.16, 0.14), (u + 0.16, 0.14), (u + 0.15, 0.5), (u - 0.15, 0.5)], -0.10, -0.085, 0.004, back=True)
        # Mirror, side lamps, step
        C.pipe("silver", C.curve([P(t * 0.93, 1.2, 1.5), P(t * 0.98, 1.36, 1.56), P(t * 0.99, 1.40, 1.72)], 4), 0.012, 6)
        C.skin("silver", [[P(t * 0.98 + x, 1.40 + d, 1.80 + z) for x, z in C.oval(0.06 * q, 0.11 * q, 3, 12)] for d, q in ((-0.02, 0.7), (0.0, 1.0), (0.03, 0.8), (0.05, 0.3))])
        for f in (-2.55, -1.435, -0.315):
            K.turned_out(w, "yellow", U(t, f), 1.355, 0.02, 0.028, 0.03, 10)
    # Hood: narrow, high, rounded over, with a centre crease
    loft("red", [(1.05, 0.80, 0.62, 1.36), (1.32, 0.68, 0.64, 1.365), (1.7, 0.60, 0.66, 1.35), (2.2, 0.52, 0.68, 1.31), (2.46, 0.475, 0.70, 1.27)], 3.6, 28, 8)
    C.pipe("silver", C.curve([P(0, 1.35, 1.375), P(0, 1.9, 1.35), P(0, 2.45, 1.285)], 4), 0.014, 6)
    for t in (1, -1):
        for k in range(6):  # pressed louvres
            f = 1.52 + 0.12 * k
            x = 0.665 - (f - 1.4) * 0.17
            C.pipe("silver", [P(t * (x - 0.012), f, 0.99), P(t * (x + 0.008), f + 0.02, 1.08), P(t * (x - 0.012), f, 1.17)], 0.017, 6)
    # Radiator shell with bars, crest and badge
    loft("silver", [(2.44, 0.49, 0.56, 1.30), (2.50, 0.515, 0.54, 1.335), (2.58, 0.50, 0.55, 1.32), (2.60, 0.45, 0.60, 1.27)], 4.0, 28)
    loft("iron", [(2.59, 0.41, 0.63, 1.22), (2.608, 0.41, 0.63, 1.22)], 4.0, 24)
    for k in range(11):
        x = -0.35 + 0.07 * k
        top = 1.20 - 0.05 * abs(x / 0.35) ** 3
        C.pipe("silver", [P(x, 2.612, 0.66), P(x, 2.632, 0.92), P(x, 2.612, top)], 0.013, 6)
    front = Wall(flat(-W / 2, half), flat(W / 2, half), outward=n_front)
    if front.p(0, 0, 0)[0] == 0:
        raise ValueError("front")
    for k, (r, m) in enumerate(((0.085, "silver"), (0.062, "blue"), (0.036, "yellow"))):
        K.turned_out(front, m, W / 2, 1.24, -0.175 + 0.012 * k, r, 0.012, 16)
    for t in (-1, 1):  # head lamps in round pods, fog lamps, parking lamps on the fenders
        pod(P, t * 0.63, 2.36, 1.05, 0.145, 0.30)
        pod(P, t * 0.33, 2.70, 0.60, 0.075, 0.10, "yellow")
        pod(P, t * 0.80, 2.18, 1.09, 0.055, 0.12, "yellow")
    # Bumper: a curved plate with two horns
    rows = [(x, 2.74 - 0.10 * (x / 1.0) ** 2) for x in (-1.02, -0.8, -0.5, -0.2, 0.2, 0.5, 0.8, 1.02)]
    C.skin("silver", [[P(x, f + d, z) for d, z in ((-0.05, 0.34), (0.02, 0.33), (0.055, 0.38), (0.045, 0.43), (0.055, 0.48), (0.02, 0.53), (-0.05, 0.52))] for x, f in rows])
    for x in (-0.55, 0.55):
        C.skin("silver", [[P(x + a, 2.74 + b, z) for a, b in ((-0.04 * q, -0.04), (-0.03 * q, 0.06 * q), (0.03 * q, 0.06 * q), (0.04 * q, -0.04))] for z, q in ((0.30, 0.8), (0.36, 1.2), (0.55, 1.1), (0.62, 0.7))])
    plate = Wall(front.at(W / 2 - 0.2, 0.0), front.at(W / 2 + 0.2, 0.0), outward=n_front)
    plate.block("yellow", 0, 0.4, 0.38, 0.49, -0.015, 0.012, 0.006)
    # Windscreen, two panes in a chrome frame, wipers
    wind = Wall(front.at(0.1, -1.6), front.at(W - 0.1, -1.6), outward=n_front)
    L = wind.len
    holes = [N.outline(0.07, L / 2 - 0.03, 1.46, 1.98, "round"), N.outline(L / 2 + 0.03, L - 0.07, 1.46, 1.98, "round")]
    wind.panel("red", [(0, 1.30), (L, 1.30), (L, 2.08), (0, 2.08)], holes, 0.0)
    wind.panel("glass", [(0.03, 1.40), (L - 0.03, 1.40), (L - 0.03, 2.02), (0.03, 2.02)], [], -0.035)
    for h in holes:
        wind.reveal("silver", h, 0, -0.04)
        N.rim(wind, h, "silver", -0.005, 0.025, 0.04)
    for t in (-1, 1):
        K.tube("iron", wind.p(L / 2 + t * 0.32, 1.44, 0.03), wind.p(L / 2 + t * 0.14, 1.72, 0.012), 0.008, 5)
    K.piece("signs")
    N.art(wind, [(0.12, 1.325), (L - 0.12, 1.325), (L - 0.12, 1.425), (0.12, 1.425)], N.ONES["route"], 0.12, L - 0.12, 1.325, 1.425, 0.012)
    # Visor: a tilted board that leans over the windscreen
    a, b, y0, y1 = -0.08, L + 0.08, 2.09, 2.50
    lean = lambda u, y: 0.16 + (y - y0) * 0.30 - 0.05 * ((u - L / 2) / (L / 2)) ** 2
    line = [(a, y0 + 0.02), (a + 0.05, y0), (L / 2, y0 - 0.02), (b - 0.05, y0), (b, y0 + 0.02), (b, y1 - 0.09)] + [(L / 2 + (L / 2 + 0.02) * math.cos(math.pi * k / 12), y1 - 0.08 + 0.08 * math.sin(math.pi * k / 12)) for k in range(1, 12)] + [(a, y1 - 0.09)]
    for k in range(8):   # follow the curve in eight strips
        u0, u1 = a + (b - a) * k / 8, a + (b - a) * (k + 1) / 8
        top = lambda u: K.top_at(line, u)
        N.art(wind, [(u0, y0), (u1, y0), (u1, top(u1)), ((u0 + u1) / 2, top((u0 + u1) / 2)), (u0, top(u0))], N.ONES["visor"], a, b, y0, y1, lambda u, y: lean(u, y) + 0.012, same=k > 0)
    K.piece("jeepney")
    back = [[wind.p(u, y, lean(u, y) + d) for y, d in ((y0, -0.012), (K.top_at(line, u), -0.012), (K.top_at(line, u) + 0.018, 0.0), (K.top_at(line, u), 0.022), (K.top_at(line, u) - 0.012, 0.004), (y0 + 0.02, 0.004), (y0, 0.022), (y0 - 0.02, 0.0))] for u in [a + 0.001 + (b - a - 0.002) * k / 16 for k in range(17)]]
    C.skin("silver", back)
    for u in (0.25, L - 0.25):
        C.pipe("silver", [wind.p(u, 2.06, 0.02), wind.p(u, 2.12, 0.14)], 0.014, 6)
    # Chrome horses on the hood, horns on the roof edge, aerials with tassels
    for x, f in ((-0.30, 2.12), (0.30, 2.12), (0.0, 2.38)):
        horse(P, x, f, 1.29 if x else 1.27)
    for t in (-1, 1):
        C.pipe("silver", C.curve([P(t * 0.86, 2.32, 0.98), P(t * 0.90, 2.28, 1.15), P(t * 0.94, 2.20, 1.36)], 4), 0.007, 5)
    # Tail: open step with a grab rail, a ladder and the spare wheel
    rear = Wall(flat(W / 2, -half), flat(-W / 2, -half), outward=(s, co))
    N.rim(rear, N.outline(W / 2 - 0.36, W / 2 + 0.36, 0.62, 1.96, "round"), "silver", -0.08, -0.03, 0.05)
    rear.panel("glass", N.outline(W / 2 - 0.34, W / 2 + 0.34, 0.64, 1.94, "round"), [], -0.055)
    rear.panel("red", [(0.12, 1.28), (W - 0.12, 1.28), (W - 0.12, 2.09), (0.12, 2.09)], [N.outline(W / 2 - 0.36, W / 2 + 0.36, 1.285, 1.96, "round")], -0.075)
    C.skin("silver", [[rear.p(u, y, d) for d, y in ((-0.10, 0.30), (0.02, 0.29), (0.05, 0.34), (0.05, 0.40), (0.02, 0.45), (-0.10, 0.45))] for u in (0.08, 0.5, 1.0, 1.6, W - 0.08)])
    for u in (0.30, 0.52):
        C.pipe("silver", [rear.p(u, 0.5, 0.0), rear.p(u, 2.2, 0.0), rear.p(u, 2.36, -0.2)], 0.014, 6)
    for k in range(7):
        K.tube("silver", rear.p(0.30, 0.66 + 0.24 * k, 0.0), rear.p(0.52, 0.66 + 0.24 * k, 0.0), 0.011, 6)
    for u in (0.2, W - 0.2):
        K.turned_out(rear, "red", u, 0.60, -0.07, 0.05, 0.03, 12)
    K.zone = ""


def pod(P, x, f, z, r, long, glass="white"):
    ring = lambda q, d, m=0: [P(x + q * math.cos(2 * math.pi * i / 16), f + d, z + q * math.sin(2 * math.pi * i / 16)) for i in range(16)]
    C.skin("silver", [ring(r * 0.35, -long * 0.75), ring(r * 0.72, -long * 0.5), ring(r * 0.95, -long * 0.15), ring(r * 1.02, 0.0), ring(r * 1.08, 0.015), ring(r * 1.04, 0.035), ring(r * 0.9, 0.03)])
    C.skin(glass, [ring(r * 0.9, 0.0), ring(r * 0.88, 0.032), ring(r * 0.6, 0.052), ring(r * 0.2, 0.06)])


def tyre(w, u, r, d):
    n = 28
    ring = lambda q, e, wave=0.0: [w.p(u + (q - wave * (i % 2)) * math.cos(2 * math.pi * i / n), r + (q - wave * (i % 2)) * math.sin(2 * math.pi * i / n), d + e) for i in range(n)]
    C.skin("rubber", [ring(r * 0.62, -0.20), ring(r * 0.93, -0.215), ring(r, -0.185, 0.012), ring(r, -0.10), ring(r, -0.03, 0.012), ring(r * 0.94, 0.0), ring(r * 0.78, 0.012), ring(r * 0.62, 0.0)])
    C.skin("silver", [ring(r * 0.62, -0.02), ring(r * 0.64, 0.008), ring(r * 0.58, 0.012), ring(r * 0.52, -0.03), ring(r * 0.30, -0.012), ring(r * 0.26, 0.02), ring(r * 0.16, 0.045), ring(r * 0.05, 0.05)])
    for k in range(6):
        a = math.pi * k / 3
        K.turned_out(w, "iron", u + r * 0.41 * math.cos(a), r + r * 0.41 * math.sin(a), d - 0.022, 0.016, 0.018, 6)


def horse(P, x, f, z):
    """A small prancing horse, the badge of a proud owner."""
    k = 0.085
    body = [(-1.0, 0.75, 0.16), (-0.7, 0.95, 0.30), (-0.1, 1.0, 0.27), (0.45, 1.15, 0.30), (0.75, 1.5, 0.22), (0.95, 1.95, 0.15), (1.25, 1.95, 0.12), (1.5, 1.72, 0.07)]
    C.skin("silver", [[P(x + r * k * math.cos(2 * math.pi * i / 8), f + a * k, z + (h + r * math.sin(2 * math.pi * i / 8)) * k) for i in range(8)] for a, h, r in body])
    for a, h, b, g, t in ((-0.75, 0.8, -0.95, 0.0, 0.10), (-0.55, 0.8, -0.35, 0.0, 0.10), (0.5, 1.0, 1.05, 0.72, 0.09), (1.05, 0.72, 0.95, 0.35, 0.07), (0.35, 0.95, 0.85, 0.5, 0.09), (-1.0, 0.9, -1.4, 0.35, 0.07)):
        K.tube("silver", P(x, f + a * k, z + h * k), P(x, f + b * k, z + g * k), t * k, 5)
    K.tube("silver", P(x, f, z - 0.02), P(x, f, z + 0.9 * k), 0.008, 5)
