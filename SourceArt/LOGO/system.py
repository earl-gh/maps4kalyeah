# KALYEAH! built from the K + Y. The mark has three parts: a stem, one curve, a cut that keeps the pieces apart. The word uses only those. python system.py FOLDER
import sys, os, numpy as np
from shapely import Polygon, MultiPolygon, LineString, affinity, unary_union, box
from wordmark_flat import picture, svg
V, H, G, R, r = .27, .205, .062, .165, .018                                               # stem, bar, cut, the curve (inner radius), the small corner
ARM, RISE = np.radians(68), np.radians(10)                                                # the two angles of the mark
polys = lambda q: list(q.geoms) if hasattr(q, 'geoms') else [q]
page = box(-9, 0, 9, 1)
crisp = lambda q: q.buffer(-r, join_style='mitre').buffer(r, quad_segs=16).buffer(r * .6, quad_segs=16).buffer(-r * .6, join_style='mitre')


def rr(x0, y0, x1, y1, tl=0, tr=0, bl=0, br=0):
    """A box with its own radius at every corner."""
    p = []
    for cx, cy, a, k in ((x1 - tr, y1 - tr, 0, tr), (x0 + tl, y1 - tl, 90, tl), (x0 + bl, y0 + bl, 180, bl), (x1 - br, y0 + br, 270, br)):
        t = np.radians(np.linspace(a, a + 90, 60 if k else 1)); p += list(np.c_[cx + k * np.cos(t), cy + k * np.sin(t)])
    return Polygon(p)


def curve(y0=.47, d=.15, w=V):
    """The curve of the mark: it leaves the stem at 10 degrees and turns into the arm at 68, on one circle."""
    c = R + w / 2; q = np.array([d, y0 + d * np.tan(RISE)]); t = np.linspace(RISE, ARM, 90); m = q + c * np.array([-np.sin(RISE), np.cos(RISE)]); a = np.c_[m[0] + c * np.sin(t), m[1] - c * np.cos(t)]
    return LineString(np.r_[[q - 2 * np.array([np.cos(RISE), np.sin(RISE)])], a, [a[-1] + 2 * np.array([np.cos(ARM), np.sin(ARM)])]]).buffer(w / 2, cap_style='flat', join_style='mitre', quad_segs=32)


def half(): return unary_union([curve().intersection(box(0, 0, 9, 1)), box(0, 0, V, .47)])      # half of a slingshot: handle and one arm


def K():
    b = half(); near = b.buffer(G, quad_segs=32, join_style='mitre'); top = max(polys(box(0, 0, V, 1).difference(near)), key=lambda p: p.centroid.y)
    foot = .74; leg = Polygon([(foot - V * 1.06, 0), (foot, 0), (foot - 1 / np.tan(ARM), 1), (foot - V * 1.06 - 1 / np.tan(ARM), 1)]).difference(near); leg = min(polys(leg), key=lambda p: p.centroid.y); return MultiPolygon([crisp(top), crisp(b), crisp(leg)])


def Y():
    b = half(); q = unary_union([b, affinity.scale(b, -1, 1, origin=(V / 2, 0))]); fork = q.buffer(.13, quad_segs=48).buffer(-.13, quad_segs=48).intersection(box(-2, .55, 2, 1)); return crisp(unary_union([q, fork]))      # one round fork, no point in the middle


W = V * 2 + .185                                                                         # width of A and H
O = R + V                                                                                # outer radius of the curve


def A(): return crisp(rr(0, 0, W, 1, tl=O).difference(unary_union([rr(V, .52, W - V, 1 - H, tl=.10), box(V, -1, W - V, .52 - H)])))
def L(): return crisp(rr(0, 0, .60, 1, bl=O).difference(rr(V, H, 2, 2, bl=.10)))
def E(): return crisp(rr(0, 0, .61, 1, bl=O).difference(unary_union([rr(V, H, 2, .5 - H / 2 + .02, bl=.10), box(V, .5 + H / 2 + .02, 2, 1 - H)])))


def Hh():
    """The cut of the K again: the top of the left stem stands free, and the bar turns up into the right stem on the curve."""
    y = .60; line = Polygon([(-1, y - np.tan(RISE) * (1 + V)), (V, y), (V, -1), (-1, -1)]); c = .10; q = box(V, y - H, W - V, y); fill = box(W - V - c, y, W - V, y + c).difference(rr(-1, y, W - V, 3, br=c))
    low = unary_union([box(0, 0, V, 1).intersection(line), q, fill, box(W - V, 0, W, 1)]); top = box(0, 0, V, 1).difference(line.buffer(G, join_style='mitre')); return MultiPolygon([crisp(low), crisp(top)])


def bang():
    """The cut of the K, once more. The stroke narrows on its way down."""
    n = .055; y = .235; t = np.tan(RISE); body = Polygon([(-.02, 1), (V + .02, 1), (V - n, 0), (n, 0)]); low = Polygon([(-1, -1), (2, -1), (2, y + 2 * t), (-1, y - t)]); dot = box(.02, 0, V - .02, 1).intersection(low)
    return MultiPolygon([crisp(body.difference(low.buffer(G, join_style='mitre'))), crisp(dot)])


def word(mark=True, gap=.075):
    out = []
    for q in [K(), A(), L(), Y(), E(), A(), Hh()] + [bang()] * mark:
        if out:
            p = out[-1]; a, b = p.bounds[0], p.bounds[2] + .8
            for _ in range(34): m = (a + b) / 2; a, b = (a, m) if affinity.translate(q, m).distance(p) > gap else (m, b)
            q = affinity.translate(q, b)
        out.append(q)
    x0, _, x1, _ = unary_union(out).bounds; return [affinity.translate(q, -(x0 + x1) / 2) for q in out]


def stacked(gap=.12):
    """KAL over YEAH!, both lines equally wide."""
    w = word(); a, b = w[:3], w[3:]; f = lambda g, y, k: [affinity.translate(affinity.scale(q, k, k, origin=(0, 0)), -k * (unary_union(g).bounds[0] + unary_union(g).bounds[2]) / 2, y) for q in g]
    wide = lambda g: unary_union(g).bounds[2] - unary_union(g).bounds[0]; return f(a, 1 + gap, wide(b) / wide(a)) + f(b, 0, 1)


if __name__ == '__main__':
    d = sys.argv[1]; os.makedirs(d, exist_ok=True)
    for n, q in (('word', word()), ('stacked', stacked()), ('simple', word(False, .085)), ('mark', [K()])): svg(q, d + '/kalyeah_%s.svg' % n); picture(q, 1000 if n == 'mark' else 2400).save(d + '/kalyeah_%s.png' % n)
