# The name as a piko court (hopscotch). One square, two, one, two, one: K, AL, Y, EA, H.
# python piko.py FOLDER writes the SVG files and the PNG pictures. Needs shapely and pillow.
import sys
from shapely.affinity import translate
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
from PIL import Image, ImageDraw

ROWS = ('K', 'AL', 'Y', 'EA', 'H')
S, GAP, PAD, T, R = 200., 16., 30., 32., 12.          # square, gap, border around a letter, stroke, corner of a square
N, F = S - 2 * PAD, .97                               # letter size. Slanted strokes are 3 percent thinner, because they look heavier
INK, WHITE, CREAM, CYAN = '#0d1b20', '#ffffff', '#f4ecda', '#1fc4ea'


def slant(a, b, w=T * F):
    """A stroke of width w. Its left edge runs from a to b and on."""
    dx, dy = b[0] - a[0], b[1] - a[1]; l = (dx * dx + dy * dy) ** .5; dx, dy = dx / l, dy / l; n = dy * w / 2, -dx * w / 2
    return LineString([(a[0] - dx * N + n[0], a[1] - dy * N + n[1]), (b[0] + dx * N + n[0], b[1] + dy * N + n[1])]).buffer(w / 2, cap_style='flat')


def letter(c):
    """One letter in a square of size N, y up."""
    h = N / 2; full = box(0, 0, N, N); up = lambda x: box(x, 0, x + T, N); bar = lambda y, w=T: box(0, y, N, y + w)
    if c == 'L': g = [up(0), bar(0)]
    if c == 'E': g = [up(0), bar(0), bar(h - T / 2), bar(N - T)]
    if c == 'H': g = [up(0), up(N - T), bar(h - T / 2)]
    if c == 'K':
        arm = slant((N, N), (T * 1.25, h)).intersection(box(T / 2, h, N, N))
        g = [up(0), arm, Polygon([(x, N - y) for x, y in arm.exterior.coords])]
    if c == 'Y':
        j = N * .42; a = slant((h - T / 2, j), (0, N)).intersection(box(0, j, h, N)); g = [box(h - T / 2, 0, h + T / 2, j + T * .45), a, Polygon([(N - x, y) for x, y in a.exterior.coords])]
    if c == 'A':
        f = T * .56; a = slant((0, 0), (h - f, N)).intersection(box(0, 0, h, N)); g = [a, Polygon([(N - x, y) for x, y in a.exterior.coords]), bar(N * .17, T * F).intersection(Polygon([(0, 0), (h - f, N), (h + f, N), (N, 0)]))]
    return unary_union(g).buffer(.01).intersection(full)


def court(line=False):
    """All seven squares with the letters cut out: shape, letter. As a court, or in one line for wide places."""
    out = []; at = lambda x, y, c: out.append([translate(p, x, y) for p in (box(0, 0, S, S).buffer(-R).buffer(R, quad_segs=32).difference(translate(letter(c), PAD, PAD)), translate(letter(c), PAD, PAD))])
    for r, row in enumerate(ROWS):
        for i, c in enumerate(row): at(*((len(out) * (S + GAP), 0) if line else (0 if len(row) == 1 else (i - .5) * (S + GAP), -r * (S + GAP))), c)
    return out


def layers(o, kal, yeah, inside=None):
    """Shapes with their color: KAL, then YEAH. inside colors the letters of YEAH, or they stay open."""
    return [(p, kal if k < 3 else yeah) for k, (p, _) in enumerate(o)] + [(l.buffer(.4), inside) for _, l in o[3:] if inside]


def bounds(o): return unary_union([p for p, _ in o]).bounds


def svg(o):
    x0, y0, x1, y1 = bounds(o); ring = lambda r: 'M' + 'L'.join(f'{x - x0:.2f} {y1 - y:.2f}' for x, y in r.coords[:-1]) + 'Z'
    d = lambda p: ''.join(ring(r) for q in getattr(p, 'geoms', [p]) for r in (q.exterior, *q.interiors))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {x1 - x0:.0f} {y1 - y0:.0f}">\n' + ''.join(f'  <path fill="{c}" fill-rule="evenodd" d="{d(p)}"/>\n' for p, c in o) + '</svg>\n'


def png(o, ground, w, h, part=.8):
    """Draw at three times the size, then scale down for clean edges."""
    x0, y0, x1, y1 = bounds(o); z = 3; s = min(w * part / (x1 - x0), h * part / (y1 - y0)) * z; m = Image.new('RGB', (w * z, h * z), ground)
    at = lambda r: [(w * z / 2 + (x - (x0 + x1) / 2) * s, h * z / 2 - (y - (y0 + y1) / 2) * s) for x, y in r.coords]
    for p, c in o:
        k = Image.new('L', m.size); d = ImageDraw.Draw(k)
        for q in sorted(getattr(p, 'geoms', [p]), key=lambda q: -Polygon(q.exterior).area):     # large first: the inside of an A is an island in its square
            d.polygon(at(q.exterior), fill=255)
            for r in q.interiors: d.polygon(at(r), fill=0)
        m.paste(c, (0, 0), k)
    return m.resize((w, h), Image.LANCZOS)


if __name__ == '__main__':
    out = sys.argv[1]; up, line = court(), court(True)
    for n, o in (('court', up), ('line', line)): open(f'{out}/piko_{n}.svg', 'w').write(svg(layers(o, INK, INK))); open(f'{out}/piko_{n}_color.svg', 'w').write(svg(layers(o, INK, CYAN, INK)))
    for n, o, g, w, h in (('1_color', layers(up, INK, CYAN, INK), CREAM, 2560, 2560), ('2_black_on_white', layers(up, 'black', 'black'), WHITE, 2560, 2560),
                          ('3_white_on_black', layers(up, WHITE, WHITE), 'black', 2560, 2560), ('4_one_line', layers(line, INK, CYAN, INK), CREAM, 2560, 720)):
        png(o, g, w, h).save(f'{out}/kalyeah_piko_{n}.png')
