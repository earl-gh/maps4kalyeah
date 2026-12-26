# The logo globe in pure black and white, from the same angle as logo_ball.py. python globe_flat.py FOLDER     writes SVG and PNG, white on black and black on white
# The pieces of the logo are solid. The globe is drawn with the lines of the cardboard, and the cracks are cut out of those lines, from the edge of the logo outward.
import sys, os, numpy as np
import logo_ball as lb, cardboard_ball as cb, outline
from shapely import Polygon, Point, LineString, box, unary_union, affinity
from shapely.geometry.polygon import orient
N, LINES, FILL, GAP, WIDE = 2048, 56, .45, 26., 2.6                            # size, number of lines from pole to pole, how thick a line is, the clear space round the logo, how much wider than in the picture a crack is


def turn():
    a, b, c = np.radians(lb.SPIN); X = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]); Y = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]]); Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]]); return Z @ Y @ X


T = turn(); EYE = np.array(lb.CAMERA) - [0, 0, 1.]; F = -cb.unit(EYE); R = cb.unit(np.cross(F, (0, 0, 1))); U = np.cross(R, F); K = 48 / 36 * N


def see(P):
    """Places on the unturned globe, as places in the picture, and whether they face the camera."""
    q = np.atleast_2d(P) @ T.T; d = q - EYE; return np.c_[N / 2 + K * (d @ R) / (d @ F), N / 2 - K * (d @ U) / (d @ F)], ((EYE - q) * q).sum(1) > 0


def join(L): return unary_union([p.buffer(.6) for p in L]).buffer(-.6)


def piece(p):
    out = []; x0, y0, x1, y1 = p.bounds; s = 2.5
    for x in np.arange(x0, x1, s):
        for y in np.arange(y0, y1, s):
            c = p.intersection(box(x, y, x + s, y + s))
            for g in getattr(c, 'geoms', [c]):
                if g.geom_type != 'Polygon' or g.area < 1e-6: continue
                V = np.array(g.exterior.coords)[:-1]; q, ok = see(lb.wrap(np.c_[V, np.full(len(V), lb.DEEP)])[0] - [0, 0, 1])
                if ok.all(): out.append(Polygon(q).buffer(0))
    return join(out).buffer(-9, 32).buffer(18, 32).buffer(-9, 32).simplify(.04)                       # small round corners, no hooks where a piece runs over the horizon


def crack():
    t, w = lb.cracks(); P = t.data; cut = np.flatnonzero(np.linalg.norm(np.diff(P, axis=0), axis=1) > .02) + 1; out = []
    for I in np.split(np.arange(len(P)), cut):
        q, ok = see(P[I]); h = w[I] * K / 3.3 * WIDE
        out += [unary_union([Point(q[i]).buffer(h[i]), Point(q[i + 1]).buffer(h[i + 1])]).convex_hull for i in range(len(I) - 1) if ok[i] and ok[i + 1]]
    return unary_union(out).simplify(.1)


def lines():
    A = cb.unit(cb.AXIS); a = cb.unit(np.cross(A, (.3, .5, .8))); b = np.cross(A, a); out = []; g = np.linspace(0, 2 * np.pi, 1441); step = np.pi / LINES
    for la in (np.arange(LINES) + .5) * step - np.pi / 2:
        ring = lambda l: see(np.cos(l) * (np.cos(g)[:, None] * a + np.sin(g)[:, None] * b) + np.sin(l) * A); (p, i), (q, j) = ring(la - step * FILL / 2), ring(la + step * FILL / 2)
        out += [Polygon([p[k], p[k + 1], q[k + 1], q[k]]).buffer(0) for k in range(1440) if i[k] and i[k + 1] and j[k] and j[k + 1]]
    return join(out)


def path(g): return ' '.join('M' + 'L'.join('%.2f %.2f' % c for c in r.coords[:-1]) + 'Z' for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon' and p.area > 30 for p in [orient(p)] for r in [p.exterior, *p.interiors])


if __name__ == '__main__':
    from PIL import Image, ImageDraw
    d = sys.argv[1]; os.makedirs(d, exist_ok=True); logo = unary_union([piece(p) for p in outline.pieces().values()]); globe = lines().difference(logo.buffer(GAP, 32)).difference(crack()).buffer(-1.3).buffer(1.3).simplify(.04); globe = unary_union([p for p in globe.geoms if p.area > 160]); x0, y0, x1, y1 = unary_union([logo, globe]).bounds
    put = lambda g: affinity.translate(g, N / 2 - (x0 + x1) / 2, N / 2 - (y0 + y1) / 2)                       # the whole mark stands in the middle
    logo, globe = put(logo), put(globe); s = 3; m = Image.new('L', (N * s, N * s)); w = ImageDraw.Draw(m)
    for G in (globe, logo):
        for p in getattr(G, 'geoms', [G]):
            if p.geom_type != "Polygon" or p.area <= 30: continue
            w.polygon([(x * s, y * s) for x, y in p.exterior.coords], fill=255); [w.polygon([(x * s, y * s) for x, y in r.coords], fill=0) for r in p.interiors]
    m = m.resize((N, N), Image.LANCZOS)
    for name, back, ink in (('white_on_black', '#000', '#fff'), ('black_on_white', '#fff', '#000')):
        (m if ink == '#fff' else m.point(lambda v: 255 - v)).save(f'{d}/kalyeah_globe_{name}.png')
        open(f'{d}/kalyeah_globe_{name}.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {N} {N}"><path fill="{back}" d="M0 0H{N}V{N}H0Z"/><path fill="{ink}" fill-rule="evenodd" d="{path(globe)} {path(logo)}"/></svg>')
