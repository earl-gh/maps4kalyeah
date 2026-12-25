# The flat outline of the logo, drawn on a grid with straight lines and circle arcs only. python3 outline.py FOLDER   writes logo_flat.svg, logo_grid.svg and logo_small.svg
# One grid step is 20 units. x to the right, y UP, zero at the lower left foot. The stem stands upright.
import sys, numpy as np
from types import SimpleNamespace as NS
from shapely.geometry import Polygon, LineString

U = 20.
SET = dict(high=36, stem=7, gap=3, shoulder=18, bend=7, top=26.5, foot=27, round=.85, inner=.5, berry=2.9, air=2.2,      # in grid steps. berry: its radius, air: its distance to both prongs of the fork
           rise=22., arm=68., leg=68., thin=.97)      # degrees. The shoulder stands square to the leg. thin: a slanted stroke of the same width looks heavier than an upright one, so arm and leg are 3 percent thinner
SMALL = dict(gap=4, berry=2.5, air=3.)             # for 32 pixels and less: wider gaps, a smaller berry
HEIGHT, STEM = SET['high'] * U, SET['stem'] * U
rad = np.radians; vec = lambda a: np.array([np.cos(rad(a)), np.sin(rad(a))]); left = lambda d: np.array([-d[1], d[0]])


class Line:
    def __init__(s, p, a): s.p, s.d = np.array(p, float), vec(a)
    def off(s, k): o = Line(s.p + left(s.d) * k, 0); o.d = s.d; return o
    def foot(s, c): return s.p + s.d * ((c - s.p) @ s.d)
class Arc:
    """turn is 1 when the edge runs counterclockwise round the center, else -1."""
    def __init__(s, c, r, turn): s.c, s.r, s.turn = np.array(c, float), r, turn
    def off(s, k): return Arc(s.c, s.r - s.turn * k, s.turn)
    def foot(s, c): v = c - s.c; return s.c + v / np.linalg.norm(v) * s.r


def meet(a, b, near):
    if isinstance(a, Arc): a, b = b, a
    if isinstance(b, Line): t = np.linalg.solve(np.stack([a.d, -b.d], 1), b.p - a.p); return a.p + a.d * t[0]
    m = a.p - b.c; h = m @ a.d; k = np.sqrt(h * h - m @ m + b.r ** 2); return min((a.p + a.d * (-h + s * k) for s in (1, -1)), key=lambda q: np.linalg.norm(q - near))


def contour(parts, corners):
    """parts run counterclockwise. corners[i] joins part i to the next one: None for a tangent join, else (rough place, radius, outside corner or not). Every join is computed, nothing is traced."""
    out = []; n = len(parts); J = []
    for i in range(n):
        a, b, c = parts[i], parts[(i + 1) % n], corners[i]
        if c is None: l, k = (a, b) if isinstance(a, Line) else (b, a); q = l.foot(k.c); J.append((q, q, None))
        else: v = meet(a, b, np.array(c[0], float)); r = c[1] * (1 if c[2] else -1); o = meet(a.off(r), b.off(r), v); J.append((a.foot(o), b.foot(o), NS(c=o, r=abs(r), turn=1 if c[2] else -1)))
    for i in range(n): out.append((J[i - 1][1], J[i][0], parts[i] if isinstance(parts[i], Arc) else None)); out += [(J[i][0], J[i][1], J[i][2])] if J[i][2] else []
    return out                                                  # start, end, None for a line or the circle of the arc


def build(**k):
    """The four pieces, the circles and the guide lines."""
    s = NS(**{**SET, **k}); s.legin = s.foot - s.stem * s.thin / np.sin(rad(s.leg)); H, W, g, h = s.high * U, s.stem * U, s.gap * U, s.shoulder * U; w = W * s.thin; ri = s.bend * U; ro = ri + w; R, q = s.round * U, s.inner * U; da, db = vec(s.rise), vec(s.arm)
    up = Line((0, h), s.rise); inn = Line((s.top * U - w / np.sin(rad(s.arm)), H), s.arm); O = meet(up.off(ri), inn.off(ri), np.zeros(2)); low, out = up.off(-w), inn.off(-w); back = lambda l: Line(l.p, np.degrees(np.arctan2(-l.d[1], -l.d[0]))); base, topl, l0, l1 = Line((0, 0), 0), Line((0, H), 180), Line((0, 0), -90), Line((W, 0), 90)
    t = int(low.foot(O)[0] > W + q); o = lambda *p: (p, R, True)
    A = [base, l1] + [low] * t + [Arc(O, ro, 1), out, topl, back(inn), Arc(O, ri, -1), back(up), l0]; ca = [o(W, 0), ((W, h - w), q, False)] + [None] * t + [None, o(s.top * U, H), o(s.top * U - w, H), None, None, o(0, h), o(0, 0)]
    e = up.off(g); t = int(e.foot(O)[0] < W - 1.3 * R); B = [e, Arc(O, ri - g, 1), l1, topl, l0] if t else [e, l1, topl, l0]; cb = [None] * t + [((W, h + g + 20), R, True), o(W, H), o(0, H), o(0, h + g)]
    legr = Line((s.foot * U, 0), 180 - s.leg); legl = Line((s.legin * U, 0), -s.leg); C = [base, legr, Arc(O, ro + g, -1), legl]; cc = [o(s.foot * U, 0), o(s.foot * U - 90, 270), o(s.legin * U - 40, 220), o(s.legin * U, 0)]
    r, f = s.berry * U, (s.berry + s.air) * U; b = Line((W + f, 0), 90); M = meet(b, inn.off(f), np.zeros(2)); ring = lambda k: NS(c=M, r=r, turn=1); e0, e1 = M + [0, r], M - [0, r]      # the berry in the fork, the same distance from both prongs
    return dict(A=contour(A, ca), B=contour(B, cb), C=contour(C, cc), O=[(e0, e1, ring(0)), (e1, e0, ring(1))]), NS(M=M, f=f, O=O, ri=ri, ro=ro, g=g, H=H, W=W, h=h, w=w, s=s)


def arm_path(step=.5):
    """Middle line of the slingshot arm and its direction: line, arc, line."""
    m = build()[1]; r = (m.ri + m.ro) / 2; a, b = rad(m.s.rise), rad(m.s.arm); t = np.linspace(a, b, int(r * (b - a) / step)); q = m.O + r * np.stack([np.sin(t), -np.cos(t)], 1); k = np.arange(step, 420, step)[:, None]
    return np.concatenate([q[0] - k[::-1] * vec(m.s.rise), q, q[-1] + k * vec(m.s.arm)]), np.r_[np.full(len(k), a), t, np.full(len(k), b)]


def points(c, step=1.):
    P = []
    for a, b, k in c:
        if k is None: n = max(int(np.linalg.norm(b - a) / step), 1); P += [a + (b - a) * i / n for i in range(n)]
        else:
            a0, a1 = (np.arctan2(*(v - k.c)[::-1]) for v in (a, b)); d = (a1 - a0) % (2 * np.pi) if k.turn > 0 else -((a0 - a1) % (2 * np.pi)); n = max(int(abs(d) * k.r / step), 6); P += [k.c + k.r * np.array([np.cos(a0 + d * i / n), np.sin(a0 + d * i / n)]) for i in range(n)]
    return np.array(P)
def pieces(**k): return {n: Polygon(points(c, .25)) for n, c in build(**k)[0].items()}
def even(p, step=1.):
    """Points at an even distance along the closed edge, counterclockwise."""
    r = LineString(p.exterior.coords); r = r if p.exterior.is_ccw else LineString(list(r.coords)[::-1]); n = int(r.length / step); return np.array([r.interpolate(i / n, normalized=True).coords[0] for i in range(n)])


def path(c, H):
    f = lambda v: f'{round(v, 3):g}'; g = lambda q: f(q[0]) + ' ' + f(H - q[1]); d = ['M' + g(c[0][0])]
    for a, b, k in c: d.append('L' + g(b) if k is None else f'A{f(k.r)} {f(k.r)} 0 0 {int(k.turn < 0)} {g(b)}')
    return ' '.join(d) + 'Z'
def svg(color='#0c1a20', pad=2 * U, guides=False, **k):
    P, m = build(**k); H = m.H; x1 = max(m.s.foot, m.s.top) * U; o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-pad:g} {-pad:g} {x1 + 2 * pad:g} {H + 2 * pad:g}">']
    if guides:
        ln = lambda a, b, c, w, y='': f'  <path d="M{a[0]:.3f} {H - a[1]:.3f}L{b[0]:.3f} {H - b[1]:.3f}" stroke="{c}" stroke-width="{w}" {y}/>'; o.append(f'  <rect x="{-pad:g}" y="{-pad:g}" width="{x1 + 2 * pad:g}" height="{H + 2 * pad:g}" fill="#ffffff"/>')
        o += [ln((i * U, -pad), (i * U, H + pad), '#d5e3ea', 1.6 if i % 4 == 0 else .7) for i in range(-2, int((x1 + pad) / U) + 1)] + [ln((-pad, i * U), (x1 + pad, i * U), '#d5e3ea', 1.6 if i % 4 == 0 else .7) for i in range(-2, int(H / U) + 3)]
    for n, name in (('B', 'stem'), ('A', 'half-slingshot'), ('C', 'leg'), ('O', 'berry')): o.append(f'  <path id="{name}" fill="{color}"' + (' fill-opacity=".82"' if guides else '') + f' d="{path(P[n], H)}"/>')
    if guides:
        r = '#e4442e'; o += [f'  <circle cx="{m.O[0]:.3f}" cy="{H - m.O[1]:.3f}" r="{q:.3f}" fill="none" stroke="{r}" stroke-width="1.6"/>' for q in (m.ri, m.ro, m.ro + m.g)] + [f'  <circle cx="{m.M[0]:.3f}" cy="{H - m.M[1]:.3f}" r="{m.f:.3f}" fill="none" stroke="#2b7fb8" stroke-width="1.6"/>']
        o += [ln((-pad, y), (x1 + pad, y), r, 1.6, 'stroke-dasharray="7 5"') for y in (0, H)] + [ln((-pad, m.h + k - pad * np.tan(rad(m.s.rise))), (x1 + pad, m.h + k + (x1 + pad) * np.tan(rad(m.s.rise))), '#2b7fb8', 1.3, 'stroke-dasharray="7 5"') for k in (0, m.g / np.cos(rad(m.s.rise)))] + [ln((x, -pad), (x, H + pad), r, 1.6, 'stroke-dasharray="7 5"') for x in (0, m.W, x1)]
        for x, a in ((m.s.foot * U, 180 - m.s.leg), (m.s.legin * U, 180 - m.s.leg), (m.s.top * U, m.s.arm), (m.s.top * U - m.w / np.sin(rad(m.s.arm)), m.s.arm)):      # the two equal strokes, 68 degrees both ways
            y = 0 if a > 90 else H; d = vec(a); o.append(ln((x - d[0] / d[1] * (y + pad), -pad), (x + d[0] / d[1] * (H + pad - y), H + pad), '#2b7fb8', 1.3, 'stroke-dasharray="7 5"'))
    return '\n'.join(o + ['</svg>\n'])


def balance(P):
    """How far the middle of the weight sits from the middle of the box, and how far the upper half leans over the lower half, in percent of the width."""
    from shapely.ops import unary_union; from shapely.geometry import box
    a = unary_union(list(P.values())); x0, y0, x1, y1 = a.bounds; m = (y0 + y1) / 2; u, l = a.intersection(box(x0, m, x1, y1)).centroid.x, a.intersection(box(x0, y0, x1, m)).centroid.x; w = (x1 - x0) / 100; return round((a.centroid.x - (x0 + x1) / 2) / w, 1), round((u - l) / w, 1)


if __name__ == '__main__':
    for f, k in (('logo_flat', {}), ('logo_grid', dict(guides=True)), ('logo_small', SMALL)): open(f'{sys.argv[1]}/{f}.svg', 'w').write(svg(**k))
    P = pieces(); print('weight off the middle, lean of the upper half, percent of the width:', balance(P)); print('gaps', round(P['A'].distance(P['B']), 2), round(P['A'].distance(P['C']), 2), 'berry', round(P['O'].distance(P['A']), 2), round(P['O'].distance(P['B']), 2), 'parts', {k: len(c) for k, c in build()[0].items()})
