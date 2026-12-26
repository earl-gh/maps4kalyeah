# KALYEAH! from two things: a slingshot and a street. K has a whole slingshot inside it, Y is the slingshot again, A is a road with its lane marks. python street.py FOLDER
import sys, os, numpy as np
from shapely import Polygon, MultiPolygon, affinity, unary_union, box
import system as M, block as B
from system import rr, polys, picture, svg
r = .016; M.r = r; crisp = M.crisp; move = affinity.translate
G, S = .068, .092                                                                        # cut between pieces, cut that ends inside a letter
R, W, C = .10, .30, .78                                                                  # slingshot fork: inner radius, thickness, height of its centre
HAND = .36                                                                               # handle


def prong(a):
    a = np.radians(a); t = np.linspace(-np.pi / 2 - .02, a - np.pi / 2, 90); u = np.array([np.cos(a), np.sin(a)]) * 3; ring = lambda q: np.c_[q * np.cos(t), C + q * np.sin(t)]; i, o = ring(R), ring(R + W)
    return Polygon(np.r_[i, [i[-1] + u], [o[-1] + u], o[::-1]]).buffer(0)


def sling(left, right, x=0.):
    q = unary_union([affinity.scale(prong(left), -1, 1, origin=(0, 0)), prong(right), box(x - HAND / 2, -1, x + HAND / 2, C - R - W * .6)]); return q.intersection(box(-9, 0, 9, 1))


def K(foot=.74, x=.0, hand=.26, right=57, g=None, mid=.70):
    """The outline is a plain K with a straight back. The cut runs round a whole slingshot inside it, so there are three pieces: slingshot, back, leg."""
    global HAND, C; old = HAND, C; HAND, C = hand, mid; g = g or G * .64
    try: s = sling(90, right, x)
    finally: HAND, C = old
    e = R + W; near = s.buffer(g, quad_segs=48, join_style='mitre'); t = 1 / np.tan(np.radians(66)); leg = box(x + hand / 2 + g, 0, 9, 1).intersection(Polygon([(-9, 0), (foot, 0), (foot - t, 1), (-9, 1)])).difference(near); back = box(-e, 0, x, 1).difference(near)
    low = lambda q: crisp(min(polys(q), key=lambda p: p.centroid.y)); return MultiPolygon([crisp(s), low(back), low(leg)])


Y = lambda finish=crisp: finish(sling(64, 64))


def A(w=.86, v=.42):
    """The round shoulder is a corner of the street, the two openings are its lane marks: near one wide, far one thin."""
    c = w / 2; mark = lambda a, b, p, q: Polygon([(c - p / 2, a), (c + p / 2, a), (c + q / 2, b), (c - q / 2, b)]); return crisp(rr(0, 0, w, 1, tl=v).difference(unary_union([mark(-.01, .28, .165, .128), mark(.50, .75, .10, .07)])))


def H(w=.84):
    v = (w - 2 * R) / 2; return crisp(box(0, 0, w, 1).difference(unary_union([rr(v, .62, w - v, 2, bl=R, br=R), Polygon([(w / 2 - .083, -.01), (w / 2 + .083, -.01), (w / 2 + .064, .28), (w / 2 - .064, .28)])])))


def bang(): B.G, B.V, M.V = G, .36, .36; return B.bang()


def row(gap=None):
    gap = gap or G; B.G, B.S, B.V = G, S, .34; y = Y(); raw = Y(lambda q: q); l, e = B.L(raw), B.E(raw, .74); k = K(); a = B.put(A(), k, gap); s = a.bounds[2] + gap - l.bounds[0]; out = [k, a, move(l, s), move(y, s), move(e, s)]
    for q in (A(), H(), bang()): out.append(B.put(q, out[-1], gap))
    return out


def middle(g): a, _, b, _ = unary_union(g).bounds; return [move(q, -(a + b) / 2) for q in g]
def word(): return middle(row())


def stacked():
    """KAL over YEAH!, equally wide, with the same cut between the lines."""
    low = middle(row()[3:]); k = K(); a = B.put(A(), k, G); l = B.put(crisp(rr(0, 0, .80, 1, bl=.40).intersection(unary_union([box(0, 0, .34, 1), box(0, 0, 2, .33)]))), a, G); top = middle([k, a, l])
    wide = lambda g: unary_union(g).bounds[2] * 2; z = wide(low) / wide(top); return [move(affinity.scale(q, z, z, origin=(0, 0)), 0, 1 + G * 1.25) for q in top] + low


def small():
    """The same word with wider cuts and no last mark, for small sizes."""
    global G, S; old = G, S; G, S = .10, .125
    try: return middle(row()[:-1])
    finally: G, S = old


def mark(): return [K()]


if __name__ == '__main__':
    d = sys.argv[1]; os.makedirs(d, exist_ok=True)
    for q in (word, stacked, small, mark): n = q.__name__; svg(q(), d + '/kalyeah_%s.svg' % n); picture(q(), 1000 if n == 'mark' else 2400).save(d + '/kalyeah_%s.png' % n)
