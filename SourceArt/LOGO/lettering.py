# KALYEAH! as hand lettering, no font. Every stroke is one curve with its own swelling width, like a brush or a sign painter's cut. python lettering.py FOLDER
# Heavy strokes have one waist width in every letter. The ends flare, the joins are soft, the outer corners are sharp. Letters slide together until the gap is the same everywhere.
import sys, os, numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.ndimage import gaussian_filter1d
from shapely import Polygon, MultiPolygon, affinity, unary_union, box
from wordmark_flat import picture, svg
W, N, GAP = .37, .17, .058                                                               # heavy waist, thin waist, gap. The letters are about 1 high
polys = lambda q: list(q.geoms) if hasattr(q, 'geoms') else [q]


def S(pts, w, a=(0, .04), b=(0, .04), n=160):
    """A stroke through the points with a width at each. a and b shape the two ends: slant and how far the end is hollow."""
    p = np.array(pts, float); k = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.linspace(0, k[-1], n)
    c = CubicSpline(k, p)(t) if len(p) > 2 else p[0] + (t / k[-1])[:, None] * (p[1] - p[0]); d = np.gradient(c, axis=0); d /= np.hypot(*d.T)[:, None]; o = np.c_[-d[:, 1], d[:, 0]]; h = PchipInterpolator(k, w)(t)[:, None] / 2; l, r = c + o * h, c - o * h
    s = np.linspace(-1, 1, 24)[1:-1, None]
    def end(i, sign, sh): v = d[i] * sign; m = h[i]; return c[i] + o[i] * s * m + v * (sh[0] * s * m - sh[1] * (1 - s ** 2))
    l[-1] += d[-1] * b[0] * h[-1]; r[-1] -= d[-1] * b[0] * h[-1]; l[0] -= d[0] * a[0] * h[0]; r[0] += d[0] * a[0] * h[0]
    return Polygon(np.r_[l, end(-1, 1, b)[::-1], r[::-1], end(0, -1, a)]).buffer(0)


def fair(ring, step=.004, reach=.034, turn=42, smooth=.045):
    """One clean outline: find the real corners, then calm the line between them. Corners stay where they are."""
    n = max(40, int(ring.length / step)); p = np.array([ring.interpolate(t, normalized=True).coords[0] for t in np.arange(n) / n]); k = max(2, int(reach / step))
    a, b = p - np.roll(p, k, 0), np.roll(p, -k, 0) - p; ang = np.abs(np.degrees(np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1))))
    c = [i for i in range(n) if ang[i] > turn and ang[i] >= max(ang[(i + q) % n] for q in range(-k, k + 1))]; c = [i for q, i in enumerate(c) if q == 0 or i - c[q - 1] > k // 2]
    if len(c) < 2: return gaussian_filter1d(p, smooth / step, axis=0, mode='wrap')
    out = []
    for i, j in zip(c, c[1:] + [c[0] + n]):
        q = p[np.arange(i, j + 1) % n]; m = len(q); base = np.linspace(q[0], q[-1], m); d = q - base; sg = min(smooth / step, m / 7)      # the ends are held, the middle is calmed
        e = np.r_[-d[::-1][:-1], d, -d[::-1][1:]]; out.append((base + gaussian_filter1d(e, sg, axis=0)[m - 1:2 * m - 1])[:-1])
    return np.concatenate(out)


def join(*q, r=.022, soft=.022):
    """Strokes become one letter with a calm outline. Inner corners get a small bracket, outer corners lose their needle point."""
    u = unary_union(q).buffer(-.012).buffer(.012, join_style='mitre'); u = max(polys(u), key=lambda p: p.area); u = Polygon(fair(u.exterior), [fair(h) for h in u.interiors if Polygon(h).area > .003]).buffer(0)
    return u.buffer(r, quad_segs=24).buffer(-r - soft, quad_segs=24).buffer(soft, quad_segs=24)


def stem(x, lo=0., hi=1., f=.49, g=.47, a=(0, .012), b=(.10, -.02), w=W):
    h = hi - lo; return S([(x, v) for v in (lo, lo + .15 * h, lo + .5 * h, hi - .15 * h, hi)], [f, w * 1.07, w, w * 1.07, g], a=a, b=b)


def K():
    return join(stem(.24, -.03, 1.14, f=.54, g=.56, b=(.12, -.02)),
        S([(.34, .50), (.55, .62), (.74, .86), (.96, 1.15)], [.16, .22, .31, .46], b=(-.30, -.03)),                 # the arm, half a slingshot
        S([(.46, .60), (.66, .42), (.86, .13), (1.14, -.13), (1.52, -.10)], [.20, .34, .38, .27, .0]))                # the leg kicks out under A


def A(second=False):
    left = S([(.14, -.01), (.20, .14), (.32, .50), (.47, .92)], [.38, .22, N, .17], a=(.06, .0))
    if second:      # the second A has a cut top, not a flag, so that no letter is a copy
        return join(left, S([(.40, 1.07), (.51, .86), (.66, .48), (.78, .13), (.83, -.01)], [.52, .43, W, W * 1.05, .50], a=(-.22, -.03), b=(0, .01)), S([(.24, .27), (.42, .275), (.66, .31)], [.15, .15, .15]))
    return join(left, S([(.10, .90), (.30, 1.00), (.52, .86), (.68, .48), (.80, .13), (.85, -.01)], [.0, .22, .37, W, W * 1.05, .50], b=(0, .01)), S([(.20, .29), (.40, .275), (.66, .30)], [.15, .15, .15]))      # the heavy side starts as a flag over the top


def L():
    return join(stem(.24, f=.42), S([(.06, .115), (.36, .105), (.62, .12), (.88, .36)], [.23, .21, .27, .0], a=(0, -.02)))


def Y():
    return join(S([(.05, 1.04), (.17, .84), (.32, .62), (.54, .42)], [.50, .40, W, .30], a=(-.30, -.03)),
        S([(1.12, 1.06), (.97, .84), (.82, .62), (.58, .40)], [.42, .30, .25, .30], a=(.30, -.03)),
        S([(.56, .50), (.57, .22), (.51, -.09), (.30, -.32), (-.12, -.33)], [.32, W, W, .28, .0]))                      # the handle ends in a tail


def E():
    return join(S([(.80, .84), (.66, .925), (.45, .93), (.24, .76), (.18, .48), (.27, .20), (.48, .075), (.70, .09), (.90, .25)], [.33, .22, .20, .34, W, .35, .22, .23, .0], a=(-.1, -.03)),
        S([(.26, .50), (.48, .50), (.70, .53)], [.13, .14, .27], b=(-.1, -.03)))


def H():
    return join(stem(.24, f=.49, g=.48), S([(.94, 1.12), (.92, .92), (.91, .5), (.93, .14), (1.03, -.13), (1.30, -.20)], [.54, W * 1.07, W, W, .28, .0], a=(-.12, -.02)),
        S([(.24, .50), (.56, .47), (.90, .54)], [.17, .165, .17]))


def bang():
    return MultiPolygon([join(S([(.34, 1.17), (.30, .92), (.24, .62), (.20, .36)], [.50, .43, .30, .14], a=(-.12, -.04), b=(0, -.03))), join(S([(.0, .13), (.17, .13), (.36, .15)], [.20, .29, .22], a=(0, -.05), b=(0, -.05)), soft=.05)])


def word():
    out = []
    for q in (K(), A(), L(), Y(), E(), A(True), H(), bang()):
        if out:
            rest = out[-1] if len(out) < 2 else unary_union(out[-2:]); a, b = rest.bounds[0], rest.bounds[2] + .5
            for _ in range(34): m = (a + b) / 2; a, b = (a, m) if affinity.translate(q, m).distance(rest) > GAP else (m, b)
            q = affinity.translate(q, b)
        out.append(q)
    x0, _, x1, _ = unary_union(out).bounds; return [affinity.translate(q, -(x0 + x1) / 2) for q in out]


def mark(size=1.0, at=(.13, -.04)):
    """The old coin with the K of the word cut out. Only the leg kicks through the edge."""
    from lockup import disc
    k = K(); x0, y0, x1, y1 = k.bounds; return disc().difference(affinity.translate(affinity.scale(affinity.translate(k, -(x0 + x1) / 2, -(y0 + y1) / 2), size, size, origin=(0, 0)), *at))


def lockup():
    """Mark, then word. The coin runs from the tail of the Y to the top of the mark."""
    w = word(); x0, y0, _, y1 = unary_union(w).bounds; k = (y1 - y0) / 2 * .98; return [affinity.translate(affinity.scale(mark(), k, k, origin=(0, 0)), x0 - .30 - k, (y0 + y1) / 2)] + w


if __name__ == '__main__':
    d = sys.argv[1]; os.makedirs(d, exist_ok=True)
    for n, q in (('word', word()), ('mark', [mark()]), ('side', lockup())): svg(q, d + '/kalyeah_lettering_%s.svg' % n); picture(q, 1000 if n == 'mark' else 2400).save(d + '/kalyeah_lettering_%s.png' % n)
