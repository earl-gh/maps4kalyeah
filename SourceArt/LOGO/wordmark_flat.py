# KALYEAH! as a flat wordmark of one ink: letters locked into one block on a rising arc. python wordmark_flat.py FOLDER
# clean has straight knife cuts, cut has the uneven edges of a stencil cut by hand. A and H share one stem. Writes an SVG and a white on black PNG of each.
import sys, os, numpy as np
from PIL import Image, ImageDraw
from shapely import Polygon, MultiPolygon, affinity, unary_union, box, transform
import wordmark_3d as M


def word(g=.050, T=.40):
    """The locked letters. H moves onto the right leg of A, so the two become one piece."""
    K, A, L, Y, E, A2, H, mark = M.locked(g, T); step = T + g + .005; H, mark = (affinity.translate(q, -step) for q in (H, mark)); out = [K, A, L, Y, E, unary_union([A2, H]), mark]
    x0, _, x1, _ = unary_union(out).bounds; return [affinity.translate(q, -(x0 + x1) / 2) for q in out]


def arc(G, drop=.088, grow=.30, inward=.055):
    """The word rises in the middle. K and the mark are the tallest, Y is the shortest."""
    half = G[-1].bounds[2]; mid = G[3].centroid.x
    def f(p): x, y = p.T; t = np.abs(np.where(x < mid, (mid - x) / (mid + half), (x - mid) / (half - mid))) ** 1.8; return np.c_[x * (1 - inward / half * y), .5 - drop * half * (x / half) ** 2 - (.5 - y) * (1 + grow * t)]
    return [transform(q.segmentize(.02), f) for q in G]


def hand(G, seed=4, amp=.0026):
    """Cut by hand: the edges stay nearly straight, with a few nicks and small holes where the paint did not take."""
    r = np.random.default_rng(seed); ph = r.uniform(0, 6.28, (2, 7)); fr = r.uniform(4, 26, (7, 2)) * r.choice([-1, 1], (7, 2)); w = 1 / np.arange(1.5, 8.5) ** .5; w /= w.sum()
    def f(p): return p + amp * 2 * np.c_[(np.sin(p @ fr.T + ph[0]) * w).sum(1), (np.sin(p @ fr.T * 1.13 + ph[1]) * w).sum(1)]
    out = []
    for q in G:
        q = transform(q.segmentize(.012), f); cuts = []
        for p in M.polys(q):
            for _ in range(max(2, int(p.exterior.length * .55))):
                c = p.exterior.interpolate(r.uniform(0, 1), normalized=True); n = 7; a = np.sort(r.uniform(0, 6.28, n)); s = r.uniform(.010, .024); cuts.append(affinity.rotate(affinity.scale(Polygon(np.c_[c.x + s * np.cos(a), c.y + s * np.sin(a)]).buffer(0), r.uniform(1, 2.4), .8), r.uniform(0, 180)))
            x0, y0, x1, y1 = p.bounds
            for _ in range(int(p.area * 3.2)):
                c = r.uniform((x0, y0), (x1, y1)); a = np.sort(r.uniform(0, 6.28, 7)); s = r.uniform(.006, .014); cuts.append(Polygon(np.c_[c[0] + s * np.cos(a), c[1] + s * np.sin(a)]).buffer(.002))
        out.append(MultiPolygon([p for p in M.polys(q.difference(unary_union(cuts))) if p.area > .002]))
    return out


def picture(G, width, ink=((255, 255, 255),), ground=(0, 0, 0), pad=.05):
    x0, y0, x1, y1 = unary_union(G).bounds; k = width * 4 * (1 - 2 * pad) / (x1 - x0); e = width * 4 * pad; o = Image.new('RGB', (width * 4, int((y1 - y0) * k + 2 * e)), ground); d = ImageDraw.Draw(o)
    for i, g in enumerate(G):
        for p in M.polys(g):
            for j, l in enumerate((p.exterior, *p.interiors)): d.polygon([((x - x0) * k + e, (y1 - y) * k + e) for x, y in l.coords], fill=ground if j else ink[min(i // 3, len(ink) - 1)])
    return o.resize((width, o.height // 4), 3)


def svg(G, f):
    x0, y0, x1, y1 = unary_union(G).bounds; s = ''.join('M' + 'L'.join('%.2f %.2f' % ((x - x0) * 400, (y1 - y) * 400) for x, y in l.simplify(.00005).coords[:-1]) + 'Z' for g in G for p in M.polys(g) for l in (p.exterior, *p.interiors)); open(f, 'w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %.0f %.0f"><path fill-rule="evenodd" d="%s"/></svg>' % ((x1 - x0) * 400, (y1 - y0) * 400, s))


if __name__ == '__main__':
    d = sys.argv[1]; os.makedirs(d, exist_ok=True); clean = arc(word())
    for n, G in (('clean', clean), ('cut', hand(clean))): svg(G, d + '/kalyeah_%s.svg' % n); picture(G, 2400).save(d + '/kalyeah_%s.png' % n)
