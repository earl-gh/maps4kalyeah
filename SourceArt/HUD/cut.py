"""Cuts the HUD out of hud_reference.png (2400 x 1080) and draws the minimap in its line style: python cut.py FONTDIR
Everything in the picture is white or grey on one flat colour, so each pixel becomes white with its own strength. Put back on that colour it is the picture again.
FONTDIR holds barlow-condensed-{500,600,700}.ttf (Barlow Condensed, OFL). The picture sets it with 2% more space between letters; that goes into the fonts."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from skimage import measure

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "Assets/_Project/UI/Mvp"
sys.path.insert(0, str(HERE.parent / "BRANCH_V10"))
import layout_core as lc  # noqa: E402

ref = np.asarray(Image.open(HERE / "hud_reference.png").convert("L")).astype(float)
A = ((ref - 51) / 204).clip(0, 1)


def disk(cx, cy, r):
    return [cx - r, cy - r, cx + r, cy + r]


CUT = {"crouch": disk(450, 180, 66), "jump": disk(616, 180, 66), "aim": disk(1950, 180, 66), "hand": disk(2240, 425, 60), "ult": disk(2240, 656, 60),
       "skill1": [2028, 621, 2148, 757], "skill2": [1934, 743, 2054, 879], "fire": disk(2196, 861, 88), "drop": disk(1855, 957, 60), "reload": disk(2009, 957, 60),
       "stick": disk(252, 822, 124), "knob": disk(252, 822, 43), "settings": disk(2094, 51, 22), "sound": disk(2175, 51, 22), "mic": disk(2256, 51, 22), "chat": disk(2337, 51, 20),
       "top": [945, 38, 1455, 112], "bottom": [945, 950, 1455, 1026], "plus": [1082, 983, 1110, 1012], "shield": [1294, 984, 1318, 1010],
       "splitter": [1836, 923, 1874, 963], "reticle": disk(1200, 540, 18), "arcL": [1168, 566, 1199, 586], "arcR": [1201, 566, 1232, 586], "person": [68, 360, 96, 389], "friend": [2089, 113, 2118, 142],
       "feed": [58, 351, 313, 398], "row": [2074, 104, 2354, 151]}
WIPE = {"stick": [disk(252, 822, 44)], "top": [[1080, 42, 1118, 92], [1146, 42, 1254, 92], [1278, 42, 1328, 92]], "bottom": [[1080, 974, 1184, 1022], [1236, 974, 1320, 1022]],
        "feed": [[66, 358, 99, 391], [106, 358, 265, 391], [274, 358, 307, 391]], "row": [[2082, 112, 2346, 144]]}


def minimap(px=4, box=(252, 256)):
    """The walls of the real map as lines, 3.36 pixels a metre as in the picture."""
    spec = lc.load()
    w = lc.World(spec)
    open_ = np.ones(w.X.shape, bool)
    for b in spec["buildings"]:
        if b.get("base", 0) < 1 and b["top"] > 0.5:
            open_ &= ~w.mask(lc.poly_of(b))
    for c in spec["covers"]:  # the few low things the picture shows too
        if c["id"] in ("B_Kiosk", "Concourse_RailE"):
            open_ &= ~w.mask(lc.poly_of(c))
    open_ |= w.floor < -0.3  # the tunnel has a roof, but one walks in it
    lab, n = measure.label(open_, return_num=True, connectivity=1)
    spawn = w.cell(0, -31)
    open_ = lab == lab[spawn[0], spawn[1]]
    im = Image.new("L", (1024, 1024))
    d = ImageDraw.Draw(im)
    half = 40.96  # metres from the middle to the edge, so 12.5 pixels a metre
    for c in measure.find_contours(np.pad(open_, 1).astype(float), .5):
        c = measure.approximate_polygon(c, 2.2) - 1
        if len(c) < 5:
            continue
        q = [((w.x0 + (x + .5) * lc.RES + half) * 12.5, (half - (w.z0 + (z + .5) * lc.RES)) * 12.5) for z, x in c]
        d.line(q + q[1:2], fill=255, width=11, joint="curve")
    return im.resize((512, 512), Image.LANCZOS)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    W, H = 1024, 640
    atlas, x, y, tall, rects = np.zeros((H, W)), 2, 2, 0, {}
    for name, (x0, y0, x1, y1) in sorted(CUT.items(), key=lambda k: k[1][1] - k[1][3]):
        a = A[y0:y1, x0:x1].copy()
        for wx0, wy0, wx1, wy1 in WIPE.get(name, []):
            a[wy0 - y0:wy1 - y0, wx0 - x0:wx1 - x0] = A[822, 180] if name == "stick" else 0
        h, w = a.shape
        if name == "splitter":
            a = ((a - .075) / .925).clip(0, 1)  # without the gray of its button
        if name == "knob":
            yy, xx = np.mgrid[:h, :w] + .5
            a[np.hypot(xx - w / 2, yy - h / 2) > 42.6] = 0
        if x + w + 2 > W:
            x, y, tall = 2, y + tall + 4, 0
        atlas[y:y + h, x:x + w] = a
        rects[name] = [x, y, w, h, (x0 + x1) / 2, (y0 + y1) / 2]
        x, tall = x + w + 4, max(tall, h)
    yy, xx = np.mgrid[:124, :124] - 61.5
    r, turn = np.hypot(xx, yy), np.degrees(np.arctan2(xx, -yy))
    view = (60 - r).clip(0, 1) * ((31.5 - abs(turn)) * np.radians(1) * r + .5).clip(0, 1) * .38  # what the player sees, on the minimap
    yy, xx = np.mgrid[:64, :64] - 31.5
    soft = ((31 - np.hypot(xx, yy)) / 12).clip(0, 1)
    soft = soft * soft * (3 - 2 * soft)  # drawn in black behind lines, so they stay readable over a bright wall
    for name, a in (("view", view), ("soft", soft)):
        h, w = a.shape
        x0 = W - w - 10
        y0 = H - h - 10 if name == "view" else H - 124 - 10 - h - 4
        assert not atlas[y0 - 2:y0 + h + 2, x0 - 2:x0 + w + 2].any(), name
        atlas[y0:y0 + h, x0:x0 + w] = a
        rects[name] = [x0, y0, w, h, 0, 0]
    atlas[H - 6:, W - 6:] = 1  # a white corner for plain boxes and lines
    rects["white"] = [W - 4, H - 4, 2, 2, 0, 0]
    img = np.full((H, W, 4), 255, np.uint8)
    img[..., 3] = (atlas * 255).round()
    Image.fromarray(img).save(OUT / "T_MvpHud.png", optimize=True)
    m = np.full((512, 512, 4), 255, np.uint8)
    m[..., 3] = np.asarray(minimap())
    Image.fromarray(m).save(OUT / "T_MvpMinimap.png", optimize=True)
    (OUT / "MvpHud.json").write_text(json.dumps({"rects": [{"name": k, "x": v[0], "y": v[1], "w": v[2], "h": v[3], "cx": v[4], "cy": v[5]} for k, v in rects.items()]}, indent=0))
    print("atlas used to", y + tall, "of", H)
    if len(sys.argv) > 1:
        from fontTools import subset
        from fontTools.ttLib import TTFont
        for w in (500, 600, 700):
            t = TTFont(f"{sys.argv[1]}/barlow-condensed-{w}.ttf")
            s = subset.Subsetter()
            s.populate(unicodes=list(range(32, 127)) + [0xD7, 0xB7, 0x2013])
            s.subset(t)
            for g, (adv, lsb) in t["hmtx"].metrics.items():
                t["hmtx"].metrics[g] = (adv + t["head"].unitsPerEm // 50, lsb)
            for n in t["name"].names:
                if n.nameID in (1, 3, 4, 6, 16):
                    n.string = f"KalyeahHud{w}"
            t.save(OUT / f"KalyeahHud{w}.ttf")


if __name__ == "__main__":
    main()
