# The flat logo of KALYEAH!: a straight wordmark, a mark, and both together. One ink, no depth. python lockup.py FOLDER
# One idea holds it: the K has half of a slingshot inside, the Y is the whole slingshot. Both use the same curve. Y is the one letter that leaves the line.
import sys, os, numpy as np
from shapely import Polygon, MultiPolygon, affinity, unary_union, box
import coin
from wordmark_flat import picture, svg
P = lambda *p: Polygon(p)
G, T = .055, .38                                                                         # the gap between pieces and the width of a stem. The letters are 1 high
polys = lambda q: list(q.geoms) if hasattr(q, 'geoms') else [q]
cut = lambda q, *h: q.difference(unary_union(h))


def ribbon(pts, w0, w1, n=120):
    """A stroke along one smooth curve with four control points. It runs straight on past both ends."""
    t = np.linspace(0, 1, n)[:, None]; a, b, c, d = map(np.array, pts); m = (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t ** 2 * (1 - t) * c + t ** 3 * d
    u, v = (b - a) / np.hypot(*(b - a)), (d - c) / np.hypot(*(d - c)); m = np.r_[[a - u * .8], m, [d + v * .8]]; k = np.gradient(m, axis=0); k[0], k[-1] = u, v; k /= np.hypot(*k.T)[:, None]; w = np.r_[w0, np.linspace(w0, w1, n), w1][:, None] / 2; o = np.c_[-k[:, 1], k[:, 0]] * w
    return m + o, m - o


def letter_k(g=G, foot=.95, tip=(.665, .66)):
    hi, lo = ribbon(((0., .40), (.36, .47), (.50, .64), (.70, 1.)), .30, .37); page = box(0, 0, 3, 1)
    under = Polygon(np.r_[hi, [(6, hi[-1, 1]), (6, -3), (-3, -3), (-3, hi[0, 1])]]).buffer(0); arm = Polygon(np.r_[hi, lo[::-1]]).buffer(0)
    body = max(polys(unary_union([arm, box(0, 0, T, .5)]).intersection(under).intersection(page)), key=lambda p: p.area)
    top = max(polys(box(0, 0, T, 1).difference(under.buffer(g, join_style='mitre'))), key=lambda p: p.area)
    leg = min(polys(P((T + g, 0), (foot, 0), tip, (T + g, .9)).difference(body.buffer(g, join_style='mitre'))), key=lambda p: p.centroid.y)
    return [top, body, leg]


def letter_y(drop, reach=.40):
    """The whole slingshot: the arm of the K, mirrored, on one handle."""
    hi, lo = ribbon(((0., .22), (.0, .52), (.21, .62), (reach, 1.)), T, .35); a = Polygon(np.r_[hi, lo[::-1]]).buffer(0)
    y = unary_union([a, affinity.scale(a, -1, 1, origin=(0, 0)), box(-T / 2, -.6, T / 2, .3)]).intersection(box(-2, -drop, 2, 1)); return max(polys(y), key=lambda p: p.area).buffer(0)


def word(drop=.24):
    """Neighbors share an edge, G apart. The horizontal bars all have the same height."""
    s = .20; bar = .245; h = G / 2; A0 = lambda: cut(P((s, 1), (.80, 1), (1.0, 0), (0, 0)), P((T + .015, 0), (T + .045, .15), (.575, .15), (.605, 0)), P((.435, .15 + bar - .04), (.565, .15 + bar - .04), (.50, .66)))
    K = letter_k(); x = .95 + G; A = affinity.translate(A0(), x); q = x + .80 + G; b = x + 1. + G
    c = b + .72 + G + T / 2; y = letter_y(drop); L = cut(P((q, 1), (q + T, 1), (b + T - s * bar, bar), (c - T / 2 - G, bar), (c - T / 2 - G, 0), (b, 0)), affinity.translate(y, c).buffer(G, join_style='mitre'))
    e = max(affinity.translate(y, c).bounds[2] + G, 0); at = lambda v: e - s * (1 - v)                                        # left edge of E
    w = .80; E = cut(P((at(1), 1), (at(1) + w, 1), (at(0) + w, 0), (at(0), 0)), *(P((at(v) + T, v), (e + 3, v), (e + 3, u), (at(u) + T, u)) for v, u in ((bar, .3775), (.6225, .755)))); z = at(0) + w + G
    a = affinity.translate(A0(), z); r = z + .80; H1 = r + .84                                                             # A gives its right leg to H
    AH = unary_union([a, box(H1 - T, 0, H1, 1), P((r - .1, .36), (H1, .36), (H1, .36 + bar), (r - .1, .36 + bar))]); m = H1 + G
    mark = [P((m, 1), (m + T + .08, 1), (m + T + .01, bar + G), (m, bar + G)), P((m, bar), (m + T, bar), (m + T, 0), (m, 0))]
    out = [MultiPolygon(K), A, max(polys(L), key=lambda p: p.area), affinity.translate(y, c), E, AH, MultiPolygon(mark)]; x1 = unary_union(out).bounds[2]; return [affinity.translate(p, -x1 / 2, -.5) for p in out]


def disc(r=1.):
    f = coin.field(); x0, y0, x1, y1 = f.bounds; k = 2 * r / (x1 - x0); return affinity.scale(affinity.translate(f, -(x0 + x1) / 2, -(y0 + y1) / 2), k, k, origin=(0, 0))


def mark(rim=.125, high=1.9, g=1e-4):
    """The coin with the K of the word cut out. The inner edge of the coin ends every stroke, and stem, arm and leg each run into a corner of it. Rim and gaps have the same width."""
    f = disc(1 - rim); c = np.array(f.exterior.coords); X, Y = min(c[(c[:, 0] > 0) & (c[:, 1] > .4)], key=lambda p: abs(p[0] - p[1])); lo = .5 + Y / high
    def side(q, y): return q.intersection(box(-9, y - 1e-4, 9, y + 1e-4)).bounds[2]                       # the right edge at a height
    k = letter_k(g=g); s = 2 * X / side(k[1], lo); a, b = .80, 1.2
    for _ in range(40): m = (a + b) / 2; a, b = (m, b) if side(letter_k(g=g, foot=m)[2], 1 - lo) * s < 2 * X else (a, m)
    top, arm, leg = (affinity.translate(affinity.scale(p, s, high, origin=(0, 0)), -X, -high / 2) for p in letter_k(g=g, foot=m)); near = arm.buffer(rim, join_style='mitre')      # the gaps are cut last, so that they keep the width of the rim
    k = unary_union([q.intersection(f) for q in (top.difference(near), arm, leg.difference(near))])
    return disc().difference(MultiPolygon([p.buffer(-.002, join_style='mitre').buffer(.002, join_style='mitre') for p in polys(k) if p.area > .01]))


def lockup(stacked=False, drop=.24):
    """Mark and word. The stem of the mark and the word stand on shared lines."""
    w = word(drop); x0, y0, x1, y1 = unary_union(w).bounds; m = mark()
    if stacked: return [affinity.translate(affinity.scale(m, 1.25, 1.25, origin=(0, 0)), 0, .5 + .42 + 1.25)] + w
    k = .93; return [affinity.translate(affinity.scale(m, k, k, origin=(0, 0)), x0 - .42 - k, 0)] + w


if __name__ == '__main__':
    d = sys.argv[1]; os.makedirs(d, exist_ok=True)
    for n, q in (('mark', [mark()]), ('word', word()), ('side', lockup()), ('stacked', lockup(True))): svg(q, d + '/kalyeah_flat_%s.svg' % n); picture(q, 1000 if n == 'mark' else 2400).save(d + '/kalyeah_flat_%s.png' % n)
