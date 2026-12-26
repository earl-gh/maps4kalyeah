# KALYEAH in eight manners of jeepney lettering, painted flat with visible strokes. python wordmark_styles.py FOLDER [WIDTH] [names]
# Four follow what sources tell of the craft: rekta, cut_in, boxy and squeezed. Playbill follows a note that jeepney lettering comes from old circus bills. Slant, split and arch are own ideas in the same spirit.
import sys, os, numpy as np
import wordmark as W
from shapely import Polygon, affinity, unary_union, box
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, zoom


def boxed(w, cuts=(), c=.07, holes=()):
    """A letter cut from a block with chamfered corners."""
    b = Polygon([(c, 0), (w - c, 0), (w, c), (w, 1 - c), (w - c, 1), (c, 1), (0, 1 - c), (0, c)]); return b.difference(unary_union([Polygon(q) if len(q) != 4 or isinstance(q[0], tuple) else box(*q) for q in cuts])) if cuts else b
def boxy():
    s, w, g = .20, .54, .036; k = [(-.1, .47), (.20, .47), (.345, 1.1), (.60, 1.1), (.60, 1.0), (.38, .36), (.30, .27), (-.1, .27)]
    arm = Polygon([(0, .30), (.24, .30), (.36, .42), (.55, .86), (.55, 1), (.36, 1), (.20, .56), (.13, .50), (0, .50)]); low = box(0, .03, s, .40).union(Polygon([(.03, 0), (s, 0), (s, .1), (0, .1), (0, .03)])); y = unary_union([arm, low]); cut = y.buffer(g, join_style='mitre')
    top = W.biggest(Polygon([(.05, 1), (s, 1), (s, .4), (0, .4), (0, .95)]).difference(cut), lambda G: G.centroid.y); leg = W.biggest(Polygon([(.36, 0), (.55, 0), (.55, .16), (.41, .60), (.20, .60)]).difference(cut)); K = unary_union([top, y, leg])
    A = lambda h: boxed(w, [(s, -.1, w - s, h), (s, h + .15, w - s, .80)], .11).difference(box(0, -.1, w, 0)).union(box(0, 0, s, .2)).union(box(w - s, 0, w, .2))
    L = boxed(.45, [(s, .19, 1, 1.1)], .05); E = boxed(.48, [(s, .19, 1, .41), (s, .59, 1, .81)], .05); H = boxed(w, [(s, -.1, w - s, .41), (s, .59, w - s, 1.1)], .05)
    Y = Polygon([(.05, 1), (s, 1), (s, .60), (w / 2, .54), (w - s, .60), (w - s, 1), (w - .05, 1), (w, .95), (w, .50), (w - .17, .36), (w - .17, 0), (.17, 0), (.17, .36), (0, .50), (0, .95)])
    return [K, A(.24), L, Y, E, A(.24), H]


def gothic(S=.222, slim=.075, kick=1.):
    """The letters of wordmark.py with another brush."""
    old, S0 = W.brush, W.S; W.S = S
    def brush(p, q, w0, w1=None, slim=slim, flare=(.016, .016)):
        w1 = w1 or w0; p, q = np.array(p, float), np.array(q, float); t = np.linspace(0, 1, 160); c = p + (q - p) * t[:, None]; w = (w0 + (w1 - w0) * t) * (1 - slim * np.sin(np.pi * t)) + 2 * kick * (flare[0] * np.exp(-t / .07) + flare[1] * np.exp(-(1 - t) / .07)); o = np.array((1, 0)); return Polygon(np.r_[c - o * w[:, None] / 2, (c + o * w[:, None] / 2)[::-1]]).buffer(0)
    W.brush = brush
    try: return [W.K(), W.A(), W.L(), W.Y(), W.E(), W.A(.60, .205), W.H()]
    finally: W.brush, W.S = old, S0


def setting(G, gap, lean=0., wide=1., tall=None):
    """Place the letters one even gap apart. tall gives the height of every letter, all hang from the top."""
    out = []
    for i, g in enumerate(G):
        g = affinity.scale(g, wide, 1, origin=(0, 0))
        if tall: g = affinity.scale(g, tall[i][0], tall[i][1], origin=(0, 1))
        g = affinity.skew(g, lean, origin=(0, 0)) if lean else g; g = affinity.translate(g, -g.bounds[0])
        if out:
            a, b = out[-1].bounds[0], out[-1].bounds[2] + gap
            for _ in range(30): m = (a + b) / 2; a, b = (a, m) if affinity.translate(g, m).distance(out[-1]) >= gap else (m, b)
            g = affinity.translate(g, b)
        out.append(g)
    x0, _, x1, _ = unary_union(out).bounds; return [affinity.translate(g, -(x0 + x1) / 2, -.5) for g in out]


NEON = dict(yellow=(255, 226, 20), orange=(255, 116, 22), pink=(255, 52, 128), green=(92, 236, 60), white=(250, 246, 232), black=(20, 18, 30), red=(226, 36, 40), sky=(38, 178, 236), blue=(24, 62, 168), cream=(255, 238, 190), purple=(140, 60, 210), lime=(200, 246, 40))
STYLES = dict(      # letters, board colors from top to bottom, letter colors from top to bottom, then: line round the letters, painted shadow, second color of the lower half
    rekta=dict(g=lambda: setting(gothic(.20, .10, 1.1), .060), board=['lime', 'green'], ink=['black']),
    cut_in=dict(g=lambda: setting(gothic(.232, .05, .9), .034), board=['black'], ink=['yellow', 'orange', 'pink'], pad=.05),
    boxy=dict(g=lambda: setting(boxy(), .055), board=['orange'], ink=['black']),
    squeezed=dict(g=lambda: setting(gothic(.215, .04, .7), .062, wide=.50), board=['black'], ink=['lime', 'green']),
    playbill=dict(g=lambda: setting(gothic(.215, .24, 2.3), .050), board=['cream', 'yellow'], ink=['red'], shadow=('blue', .032), pad=.15),
    slant=dict(g=lambda: setting(gothic(.225, .05, .8), .060, lean=12), board=['sky', 'blue'], ink=['yellow', 'orange'], line=('black', .030), shadow=('black', .045), pad=.17),
    split=dict(g=lambda: setting(boxy(), .080), board=['pink', 'purple'], ink=['white'], half='yellow', line=('black', .032)),
    arch=dict(g=lambda: setting(gothic(.225, .06, .9), .046, tall=[(1.06, 1.36), (1.02, 1.17), (1, 1.05), (1, 1), (1, 1.05), (1.02, 1.17), (1.06, 1.36)]), board=['red'], ink=['white', 'yellow'], shadow=('black', .040), pad=.15))


def paint(name, width, back=(28, 44, 52)):
    s = STYLES[name]; G = unary_union(s['g']()); x0, y0, x1, y1 = G.bounds; pad = s.get('pad', .11); X = x1 + pad; T, B = y1 + pad, y0 - pad; m = .07; k = width / (2 * X + 2 * m); w, h = width, int(k * (T - B + 2 * m)); r = np.random.default_rng(len(name) * 7 + ord(name[0])); q = lambda p: ((p[0] + X + m) * k * 3, (T + m - p[1]) * k * 3)
    def mask(g):
        im = Image.new('L', (w * 3, h * 3)); d = ImageDraw.Draw(im)
        for p in getattr(g, 'geoms', [g]):
            d.polygon([q(c) for c in p.exterior.coords], fill=255); [d.polygon([q(c) for c in i.coords], fill=0) for i in p.interiors]
        return np.asarray(im.resize((w, h), Image.BOX), float)[..., None] / 255
    def cloud(ny, nx): z = zoom(r.normal(size=(ny + 3, nx + 3)), (h / ny, w / nx), order=1)[:h, :w]; z = gaussian_filter(z, .6); return z / z.std()
    def strokes(up): a = cloud(5, 26) + .6 * cloud(9, 60) if up else cloud(16, 5) + .6 * cloud(34, 9); return np.round(np.clip(a, -2, 2) * 1.6) / 1.6      # a few clear steps of light, like passes of a wide brush
    def coat(colors, top, low, up):
        y = np.linspace(T + m, B - m, h)[:, None] + .028 * strokes(up) * (len(colors) > 1); t = np.clip((top - y) / (top - low), 0, 1) * (len(colors) - 1) if len(colors) > 1 else 0 * y + 0 * strokes(up); c = np.array([NEON[v] for v in colors], float); f = np.arange(len(colors)); c = np.stack([np.interp(t, f, c[:, i]) for i in range(3)], -1) if len(colors) > 1 else np.broadcast_to(c[0], (h, w, 3)).copy()
        light = gaussian_filter(strokes(up), .7)[..., None]; dark = c.mean() < 60; return np.clip(c + light * (3.2 if dark else 1) * (1 if dark else 5.) + (np.linspace(6, -8, h)[:, None, None]) * (0 if dark else 1), 0, 255)
    # a board that is cut by hand is never a perfect box
    j = lambda: r.uniform(-.010, .010); P = Polygon([(-X + j(), B + j()), (X + j(), B + j()), (X + j(), T + j()), (-X + j(), T + j())]); im = np.ones((h, w, 3)) * np.array(back, float)
    def lay(im, M, c): return im * (1 - M) + c * M
    im = lay(im, gaussian_filter(mask(affinity.translate(P, .012, -.026)), (k * .012, k * .012, 0)) * .55, np.array((8., 12, 18))); side = np.array(NEON[s['board'][-1]], float) * .42 + 6; im = lay(im, mask(affinity.translate(P, .004, -.016)), side); M = mask(P); im = lay(im, M, coat(s['board'], T, B, False)); all_ = G
    im = lay(im, M * (1 - mask(affinity.translate(P, .005, -.007))) * .5, np.array((255., 255, 255)))
    if 'line' in s: all_ = G.buffer(s['line'][1], join_style='mitre', mitre_limit=2.2)
    if 'shadow' in s: n, d = s['shadow']; im = lay(im, mask(unary_union([affinity.translate(all_, d * f, -d * f) for f in np.linspace(0, 1, 14)])), coat([n], T, B, False))
    if 'line' in s: im = lay(im, mask(all_), coat([s['line'][0]], T, B, True))
    L = mask(G); c = coat(s['ink'], y1, y0, True)
    if 'half' in s: y = (y0 + y1) / 2 - .02 + .010 * strokes(True); c = np.where((np.linspace(T + m, B - m, h)[:, None] < y)[..., None], coat([s['half']], T, B, True), c)
    im = lay(im, L, c); rim = L * (1 - mask(affinity.translate(G, .006, -.006))); bright = np.array([NEON[v] for v in s['ink']]).mean() > 60; im = lay(im, rim * (.55 if bright else .16), np.array((255., 255, 240)))      # the thick edge of the paint catches light
    return Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))


if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True); w = int(sys.argv[2]) if len(sys.argv) > 2 else 1600
    for n in sys.argv[3:] or STYLES: paint(n, w).save(f'{sys.argv[1]}/{n}.png')
