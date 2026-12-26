# KALYEAH! as one heavy block. The cut of the K + Y draws every letter: all the space inside and between the letters is the same thin line. python block.py FOLDER
import sys, os, numpy as np
from shapely import Polygon, MultiPolygon, LineString, affinity, unary_union, box
import system as M
from system import rr, polys, picture, svg, ARM, RISE
V, G, r = .375, .068, .016                                                               # stem, cut, small corner
M.V, M.r = V, r
S = .092                                                                                 # a cut that ends inside a letter is a little wider, or it looks thinner than one that runs through
crisp = M.crisp
big = lambda q, n=1: sorted(polys(q), key=lambda p: -p.area)[:n]
move = affinity.translate


def half(y0=.44, d=.24): return unary_union([M.curve(y0, d, V).intersection(box(0, 0, 9, 1)), box(0, 0, V, y0)])


def K():
    b = half(); near = b.buffer(G, quad_segs=48, join_style='mitre'); foot = .915; t = 1 / np.tan(ARM); top = max(polys(box(0, 0, V, 1).difference(near)), key=lambda p: p.centroid.y)
    leg = Polygon([(V + G, 0), (foot, 0), (foot - t, 1), (V + G, 1)]).difference(near); return MultiPolygon([crisp(top), crisp(b), crisp(min(polys(leg), key=lambda p: p.centroid.y))])


def Y(finish=crisp): b = half(); q = unary_union([b, affinity.scale(b, -1, 1, origin=(V / 2, 0))]); return finish(unary_union([q, q.buffer(.07, quad_segs=48).buffer(-.07, quad_segs=48).intersection(box(-2, .5, 2, 1))]))


W, O = V * 2 + S, .40
slot = lambda x, lo, hi, a=0, b=0: rr(x - S / 2, lo, x + S / 2, hi, tl=a, tr=a, bl=b, br=b)
def A(): return crisp(rr(0, 0, W, 1, tl=O).difference(unary_union([slot(W / 2, .50, .76), slot(W / 2, -1, .27)])))


def L(y):
    """The foot of the L runs under the arm of the slingshot, one cut away from it."""
    x0 = y.bounds[0]; near = y.buffer(G, quad_segs=48, join_style='mitre'); left = x0 - G - V + .0; q = rr(left, 0, x0 + 2, 1, bl=O).intersection(unary_union([box(left, 0, left + V, 1), box(left, 0, y.centroid.x, .34 - G)])).difference(near); return crisp(max(polys(q), key=lambda p: p.area))


def E(y, w=.80):
    """The back of the E follows the other arm."""
    x1 = y.bounds[2]; near = y.buffer(G, quad_segs=48, join_style='mitre'); left = x1 + G; q = rr(left - .30, 0, left + w, 1, bl=.30).difference(near).intersection(box(y.centroid.x, 0, 9, 1)); q = max(polys(q), key=lambda p: p.area); c = left + V * .86
    return crisp(q.difference(unary_union([box(c, .645 - S / 2, 9, .645 + S / 2), box(c - .10, .33 - S / 2, 9, .33 + S / 2)])))


def H():
    y = .60; t = np.tan(RISE); low = Polygon([(-1, y - t * (1 + V)), (V, y), (V, -1), (-1, -1)]); c = S * .9; fill = box(V, y, V + S, y + c).difference(rr(-1, y, V + S, 3, br=c))
    return MultiPolygon([crisp(unary_union([box(0, 0, V, 1).intersection(low), box(V - .01, .30, V + S + .01, y), fill, box(V + S, 0, W, 1)])), crisp(box(0, 0, V, 1).difference(low.buffer(G, join_style='mitre')))])


def bang():
    n = .07; y = .25; t = np.tan(RISE); low = Polygon([(-1, -1), (2, -1), (2, y + 2 * t), (-1, y - t)]); return MultiPolygon([crisp(Polygon([(-.01, 1), (V + .01, 1), (V - n, 0), (n, 0)]).difference(low.buffer(G, join_style='mitre'))), crisp(box(.02, 0, V - .02, 1).intersection(low))])


def put(q, p, gap=G):
    a, b = p.bounds[0], p.bounds[2] + .8; q = move(q, -q.bounds[0])
    for _ in range(34): m = (a + b) / 2; a, b = (a, m) if move(q, m).distance(p) > gap else (m, b)
    return move(q, b)


def word(gap=G):
    y = Y(); sharp = Y(lambda q: q); l = L(sharp); e = E(sharp); k = K(); a = put(A(), k, gap); s = a.bounds[2] + gap - l.bounds[0]; out = [k, a, move(l, s), move(y, s), move(e, s)]
    for q in (A(), H(), bang()): out.append(put(q, out[-1], gap))
    x0, _, x1, _ = unary_union(out).bounds; return [move(q, -(x0 + x1) / 2) for q in out]


def stacked():
    """KAL over YEAH!, equally wide, with the same cut between the lines."""
    k = K(); a = put(A(), k); l = put(crisp(rr(0, 0, .86, 1, bl=O).intersection(unary_union([box(0, 0, V, 1), box(0, 0, 2, .33)]))), a); top = [k, a, l]; w = word(); low = w[3:]; sp = lambda g: unary_union(g).bounds
    a, b = sp(top), sp(low); z = (b[2] - b[0]) / (a[2] - a[0]); m = lambda g, q, z, y: move(affinity.scale(q, z, z, origin=(0, 0)), -z * (g[0] + g[2]) / 2, y); return [m(a, q, z, 1 + G * 1.25) for q in top] + [m(b, q, 1, 0) for q in low]


def small():
    """The same word with wider cuts, for small sizes."""
    global G, S; old = G, S; G, S = .098, .125
    try: return word(G)[:-1]
    finally: G, S = old


def mark(): return [K()]


if __name__ == '__main__':
    d = sys.argv[1]; os.makedirs(d, exist_ok=True)
    for q in (word, stacked, small, mark): n = q.__name__; svg(q(), d + '/kalyeah_%s.svg' % n); picture(q(), 1000 if n == 'mark' else 2400).save(d + '/kalyeah_%s.png' % n)
