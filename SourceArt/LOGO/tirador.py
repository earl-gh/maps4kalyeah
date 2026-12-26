# The logo of KALYEAH! made from a slingshot. Thick strokes are the wood: heavy, wider at the head, with soft carved corners. Thin strokes are the rubber band: they hang between two pieces of wood.
# The mark is the K + Y: stem and leg of a K, with half of a slingshot between them. The Y of the word is the whole slingshot. Every letter stands on one flat line. python tirador.py FOLDER
import sys, os, numpy as np
from shapely import Polygon, MultiPolygon, affinity, unary_union, box
from lettering import S
from lockup import ribbon
from wordmark_flat import picture, svg
HEAD, FOOT, BAND, GAP, R = .43, .36, .115, .055, .085                                     # width of the wood at head and foot, the band, the gap, the radius of a carved corner
polys = lambda q: list(q.geoms) if hasattr(q, 'geoms') else [q]
page = box(-9, 0, 9, 1)


def carve(q, r=R, inner=.03):
    """Soft outer corners, a small bracket inside. Flat ends stay on the line."""
    return q.buffer(inner, quad_segs=24).buffer(-inner - r, quad_segs=24).buffer(r, quad_segs=24)


def wood(x0, x1, foot=FOOT, head=HEAD): return S([(x0 + (x1 - x0) * v, v) for v in (-.2, .0, .5, 1., 1.2)], [foot, foot, (foot + head) / 2 - .015, head, head], a=(0, 0), b=(0, 0)).intersection(page)
def band(p, sag=.07, w=BAND): (x0, y0), (x1, y1) = p; return S([(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 - sag), (x1, y1)], [w * 1.25, w, w * 1.25], a=(0, 0), b=(0, 0))


C = HEAD / 2


def half():
    """Half of a slingshot: handle, shoulder and one arm of the fork. Returns the branch and all that lies below its upper edge."""
    hi, lo = ribbon(((0., .40), (.40, .44), (.52, .62), (.70, 1.12)), .29, .41); a = Polygon(np.r_[hi, lo[::-1]]).buffer(0); under = Polygon(np.r_[hi, [(6, hi[-1, 1]), (6, -3), (-3, -3), (-3, hi[0, 1])]]).buffer(0)
    handle = wood(C, C); b = unary_union([a.difference(box(-3, -3, C, 3)), handle]).intersection(under).intersection(page); return max(polys(b), key=lambda p: p.area), under


def tie(b, y=.765, w=BAND):
    """The rubber tied around the arm of the fork, square to the arm."""
    p = Polygon([(.30, y + .085), (1.2, y - .165), (1.2, y - .165 + w * 1.05), (.30, y + .085 + w * 1.05)]); return p.intersection(b)


# Every letter is a pair: the wood and the rubber
def K(g=GAP, r=R):
    b, under = half(); b = carve(b, r); near = b.buffer(g, quad_segs=32); stem = wood(C, C).difference(under.buffer(g, quad_segs=32)); leg = wood(.92, .40, .43, .33).difference(near)
    top = carve(max(polys(stem), key=lambda p: p.centroid.y), r * .8); leg = carve(min(polys(leg), key=lambda p: p.centroid.y), r * .8); t = tie(b); return MultiPolygon(polys(unary_union([top, leg])) + polys(b.difference(t))), t


def Y():
    b = half()[0]; m = lambda q: affinity.scale(q, -1, 1, origin=(C, 0)); y = carve(unary_union([b, m(b)])); t = tie(carve(b)).intersection(y); t = unary_union([t, m(t)]); return y.difference(t), t


def A():
    out = carve(Polygon([(-.04, -.3), (.27, 1.), (.77, 1.), (1.06, -.3)]).intersection(page), .10); hole = Polygon([(.33, -.3), (.355, .0), (.46, .72), (.575, .72), (.68, 0), (.705, -.3)]).buffer(-.04).buffer(.04)
    w = carve(out.difference(hole), .05); return w, band(((.36, .335), (.68, .335)), .045).difference(w)


def L(): return carve(unary_union([wood(C, C), S([(C, .125), (.54, .135), (.86, .17)], [.25, .27, .37], a=(0, 0), b=(-.12, 0)).intersection(page)]), .07), Polygon()


def E():
    a = lambda y, k: S([(C, y), (.54, y - k * .01), (.84, y + k * .04)], [.23, .24, .33], a=(0, 0), b=(-k * .12, 0)).intersection(page)
    return carve(unary_union([wood(C, C), a(.125, 1), a(.875, -1), S([(C, .5), (.54, .5), (.74, .5)], [.15, .15, .21], a=(0, 0), b=(0, 0))]), .06), Polygon()


def H(): w = unary_union([carve(wood(C, C)), carve(wood(C + .68, C + .68))]); return w, band(((C + .1, .56), (C + .58, .56)), .085, BAND * 1.2).difference(w)
def bang(): return MultiPolygon([carve(S([(.23, 1.2), (.23, 1.), (.23, .70), (.23, .36)], [.47, .47, .38, .23], a=(0, 0), b=(0, 0)).intersection(page), .075), affinity.translate(box(0, 0, .33, .285).buffer(-.10).buffer(.10, quad_segs=24), .065)]), Polygon()


def word(mark=True, gap=GAP):
    """Letters slide together until the gap is the same everywhere. Returns pairs."""
    out = []
    for w, t in [K(gap), A(), L(), Y(), E(), A(), H()] + [bang()] * mark:
        q = unary_union([w, t])
        if out:
            r = unary_union(out[-1]); a, b = r.bounds[0], r.bounds[2] + .8
            for _ in range(34): m = (a + b) / 2; a, b = (a, m) if affinity.translate(q, m).distance(r) > gap else (m, b)
            w, t = affinity.translate(w, b), affinity.translate(t, b)
        out.append((w, t))
    x0, _, x1, _ = unary_union([p for q in out for p in q]).bounds; return [tuple(affinity.translate(p, -(x0 + x1) / 2) for p in q) for q in out]


def shade(G, d=(.085, -.085), n=30):
    """The block shade of a jeepney sign: the letters pulled down to the right, in one flat color."""
    q = unary_union([p for g in G for p in g]).buffer(.012); return unary_union([affinity.translate(q, d[0] * t, d[1] * t) for t in np.linspace(0, 1, n)])


def one_ink(G, ties=True):
    """For a single color. The bands of A and H stay as bars. A tie becomes a thin open line on each side of the rubber, or goes away."""
    out = []
    for n, (w, t) in enumerate(G):
        q = unary_union([w, t]).buffer(.002).buffer(-.002); out.append(q.difference(t.boundary.buffer(.014).intersection(q)) if ties and n in (0, 3) and not t.is_empty else q)
    return out


# The set of four: the painted sign, the flat word, one ink for small sizes, the K + Y alone
def primary(): return word()
def simplified(): return one_ink(word(False, .07), False)


if __name__ == '__main__':
    d = sys.argv[1]; os.makedirs(d, exist_ok=True)
    for n, q in (('one_ink', one_ink(word())), ('simplified', simplified()), ('submark', one_ink([K(.06)]))): svg(q, d + '/kalyeah_%s.svg' % n); picture(q, 1000 if n == 'submark' else 2400).save(d + '/kalyeah_%s.png' % n)
