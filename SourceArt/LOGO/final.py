# The five final pictures, 2560 pixels square. python3 final.py FOLDER   needs FOLDER/mixed.png and FOLDER/loaded.png (0,0,wood) from render.py and FOLDER/broken.png from broken.py
import sys, os
from PIL import Image, ImageDraw
from outline import build, points, HEIGHT
N, CREAM = 2560, (244, 236, 218)
VIEW, MID = 850., (261., HEIGHT / 2)      # units across the picture and its middle, the same framing as render.py


def flat(ink, ground, k=4):
    s = N * k / VIEW; m = Image.new('L', (N * k, N * k), 0); d = ImageDraw.Draw(m)
    for c in build()[0].values(): d.polygon([((x - MID[0]) * s + N * k / 2, N * k / 2 - (y - MID[1]) * s) for x, y in points(c, .2)], fill=255)
    m = m.resize((N, N), Image.BOX); o = Image.new('RGB', (N, N), ground); o.paste(ink, (0, 0, N, N), m); return o
def over(top, ground): g = ground.convert('RGBA'); g.alpha_composite(Image.open(top).convert('RGBA')); return g.convert('RGB')


if __name__ == '__main__':
    d = sys.argv[1]; over(d + '/mixed.png', Image.new('RGB', (N, N), CREAM)).save(d + '/kalyeah_logo_1_slingshot_berry_cream.png')
    over(d + '/loaded.png', Image.new('RGB', (N, N), CREAM)).save(d + '/kalyeah_logo_5_loaded_slingshot.png')
    if os.path.exists(d + '/broken.png'): Image.open(d + '/broken.png').convert('RGB').save(d + '/kalyeah_logo_2_broken_wood_berry.png')
    flat((255, 255, 255), (0, 0, 0)).save(d + '/kalyeah_logo_3_white_on_black.png'); flat((0, 0, 0), (255, 255, 255)).save(d + '/kalyeah_logo_4_black_on_white.png')
