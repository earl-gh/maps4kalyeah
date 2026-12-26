# The logo of KALYEAH! as a set of four: primary, secondary, simplified, submark. python logo_set.py FOLDER
# Everything grows from the K + Y: stem and leg of a K, with half of a slingshot between them. That mark is the K of the word. The Y of the word is the same slingshot, whole: the half and its mirror.
# The word stands still: every letter runs from 0 to 1, every stem is upright, every end is flat. Life comes from the waist of the strokes, the curve of the slingshot and one slant for all cut ends.
import sys, os, numpy as np
from shapely import Polygon, MultiPolygon, affinity, unary_union, box
from lockup import ribbon, disc, polys
from wordmark_flat import picture, svg
W, F, BAR, GAP, CUT = .37, .05, .125, .058, .24                                         # thick and thin on purpose: stems and slingshot are three times a bar. Waist of a stem, flare on each side, bar, gap, slant of the cut ends (sideways per unit of height)
P = lambda *p: Polygon(p)
flare = lambda v, k=3.2: np.abs(2 * np.asarray(v) - 1) ** k
V = np.linspace(0, 1, 90)


def bar_between(x0, x1, w0=W, w1=None, f=F, head=1., lo=0., hi=1.):
    """A stroke from the foot at x0 to the head at x1, flat at both ends, with a waist."""
    w1 = w0 if w1 is None else w1; c = x0 + (x1 - x0) * V; h = (w0 + (w1 - w0) * V) / 2 + f * flare(V) * np.where(V > .5, head, 1); y = lo + (hi - lo) * V; return Polygon(np.r_[np.c_[c - h, y], np.c_[c + h, y][::-1]])


stem = lambda x: bar_between(x, x)
C = W / 2 + F                                                                            # middle of the first stem


def arm(x0, x1, y, sign=0, w=BAR, grow=.17):
    """A bar with a wedge end. sign says on which side it grows: 1 up, -1 down, 0 both. Every end has the same slant."""
    t = np.linspace(0, 1, 40); g = grow * t ** 2.4; up, dn = w / 2 + g * (sign >= 0) * (1 if sign else .5), w / 2 + g * (sign <= 0) * (1 if sign else .5); x = lambda k, v: x0 + t * (x1 + CUT * (v - y) - x0)
    return Polygon(np.r_[np.c_[x(1, y + up), y + up], np.c_[x(-1, y - dn), y - dn][::-1]]).buffer(0)


def half():
    """Half of a slingshot: the handle and one arm of the fork. Returns the piece and everything below its upper edge."""
    hi, lo = ribbon(((0., .395), (.34, .43), (.515, .58), (.715, 1.16)), .24, .37); n = len(hi); s = np.linspace(0, 1, n)[:, None] ** 5 * .075; d = (hi - lo) / np.hypot(*(hi - lo).T)[:, None]; hi, lo = hi + d * s, lo - d * s
    a = Polygon(np.r_[hi, lo[::-1]]).buffer(0); under = Polygon(np.r_[hi, [(6, hi[-1, 1]), (6, -3), (-3, -3), (-3, hi[0, 1])]]).buffer(0)
    left = stem(C); b = unary_union([a, left.intersection(box(-1, 0, 3, .45))]).intersection(under).intersection(box(0, 0, 3, 1)); b = unary_union([b.intersection(box(-1, .0, 3, 1)).difference(box(-1, 0, C, 1)), left.intersection(under)]).buffer(.0005).buffer(-.0005)
    return max(polys(b), key=lambda p: p.area), under


def soft(q, r=.045):                                                                      # inner corners get a small bracket, outer corners stay sharp
    return q.buffer(r, quad_segs=24, join_style='round').buffer(-r, quad_segs=24, join_style='round').intersection(box(-9, 0, 9, 1))


def K(g=GAP):
    b, under = half(); b = soft(b); top = stem(C).difference(under.buffer(g, quad_segs=32)); leg = bar_between(.90, .37, W, W - .08).difference(b.buffer(g, quad_segs=32))
    return MultiPolygon([max(polys(top), key=lambda p: p.area), b, min(polys(leg), key=lambda p: p.centroid.y)])


def Y():
    b = half()[0]; return soft(unary_union([b, affinity.scale(b, -1, 1, origin=(C, 0))]))


def A():
    out = unary_union([bar_between(.17, .51, .13, .13, f=.085, head=0), bar_between(.93, .54, W, W - .02, f=.045, head=.3)]).intersection(box(-1, 0, 2, 1)); return soft(unary_union([out, box(.28, .20, .80, .20 + BAR)]), .028)


def L(): return soft(unary_union([stem(C), arm(C, .84, BAR / 2, 1, grow=.25)]))
def E(): return soft(unary_union([stem(C), arm(C, .85, BAR / 2, 1), arm(C, .68, .50, 0, w=BAR, grow=.13), arm(C, .81, 1 - BAR / 2, -1, grow=.13)]))
def H(): return soft(unary_union([stem(C), stem(C + .64), box(C, .5 - BAR / 2, C + .64, .5 + BAR / 2)]))


def bang():
    a = np.linspace(0, 1, 60); h = .085 + .165 * a ** 1.3; y = .325 + .675 * a; dot = P((-.15, 0), (.15, 0), (.15 + CUT * .24, .24), (-.15 + CUT * .24, .24)); return affinity.translate(MultiPolygon([Polygon(np.r_[np.c_[-h + CUT * y * .3, y], np.c_[h + CUT * y * .3, y][::-1]]), affinity.translate(dot, 0)]), 0)


def word(mark=True, gap=GAP):
    """Letters slide together until the gap is the same as the cut in the K."""
    out = []
    for q in [K(gap), A(), L(), Y(), E(), A(), H()] + [bang()] * mark:
        if out:
            r = out[-1]; a, b = r.bounds[0], r.bounds[2] + .8
            for _ in range(34): m = (a + b) / 2; a, b = (a, m) if affinity.translate(q, m).distance(r) > gap else (m, b)
            q = affinity.translate(q, b)
        out.append(q)
    x0, _, x1, _ = unary_union(out).bounds; return [affinity.translate(q, -(x0 + x1) / 2) for q in out]


def coin(size=1.1):
    """The old coin with the K + Y cut out. It sits by eye: halfway between the middle of its box and the middle of its weight."""
    k = K(.07); x0, _, x1, _ = k.bounds; c = k.centroid; return disc().difference(affinity.scale(affinity.translate(k, -((x0 + x1) / 2 + c.x) / 2, -(.5 + c.y) / 2), size, size, origin=(0, 0)))


def primary(r=1.12, space=.34): return [affinity.translate(affinity.scale(coin(), r, r, origin=(0, 0)), 0, 1 + space + r * .975)] + word()
def secondary(): return word()
def simplified(): return word(False, .085)                                                # no mark at the end and wider cuts, for small sizes
def submark(): return [K(.07)]


if __name__ == '__main__':
    d = sys.argv[1]; os.makedirs(d, exist_ok=True)
    for q in (primary, secondary, simplified, submark): n = q.__name__; svg(q(), d + '/kalyeah_%s.svg' % n); picture(q(), 1000 if n == 'submark' else 2400).save(d + '/kalyeah_%s.png' % n)
