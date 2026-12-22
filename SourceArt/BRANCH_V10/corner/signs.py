"""Shop signs. Every business has its own name, lettering, colours and make.

Fonts are open licence (corner/fonts, licence beside each file). Letters are turned into real shapes here, so no font ships in the game.
A sign is a list: text, font, letter colour, outline colour, board colour.
"""
from pathlib import Path

import bmesh
import bpy

import kit as K

FONTS = Path(__file__).resolve().parent / "fonts"
_shape = {}

# 2026: loud, cheap and hand-made next to factory print. 1896: engraved, painted and gilded trade boards.
SIGNS = {
    "SE_Hardware": [("HARDWARE", "AlfaSlabOne", "ink_yellow", "ink_black", "bd_red"), ("Pintura", "Lobster", "ink_white", "ink_blue", "bd_orange"), ("TUBO AT BAKAL", "BarlowBold", "ink_black", None, "bd_yellow")],
    "SE_Condo": [("Labada", "Pacifico", "ink_white", "ink_blue", "bd_cyan"), ("TUBIG", "Righteous", "ink_blue", "ink_white", "bd_white"), ("Sari-Sari", "Chango", "ink_red", "ink_white", "bd_yellow")],
    "SE_UnderLine": [("UKAY-UKAY", "Bangers", "ink_yellow", "ink_black", "bd_pink"), ("SIOMAI", "BowlbyOne", "ink_red", "ink_white", "bd_yellow"), ("LOAD DITO", "BarlowBold", "ink_white", None, "bd_green")],
    "MidW_Bank": [("BANGKO", "CinzelDeco", "gilt", None, "bd_navy"), ("PALITAN", "BarlowBold", "ink_white", None, "bd_navy")],
    "MidB_Core": [("BOTIKA", "Righteous", "ink_white", None, "bd_green"), ("Salon ni Ligaya", "Pacifico", "ink_pink", "ink_white", "bd_white"), ("PANCITAN", "Chango", "ink_yellow", "ink_red", "bd_red"), ("KOMPYUTER", "BlackOpsOne", "ink_cyan", None, "bd_black"), ("Tapsihan", "Lobster", "ink_red", "ink_yellow", "bd_white")],
    "MidS_Lotto": [("LOTTO", "BowlbyOne", "ink_yellow", "ink_red", "bd_blue"), ("LOAD", "Bangers", "ink_white", "ink_black", "bd_red")],
    "MidS_Pawnshop": [("SANGLAAN", "Ultra", "gilt", "ink_black", "bd_green"), ("ALAHAS", "Limelight", "gilt", None, "bd_black")],
    "ForkB_Tip": [("MERYENDA", "Chango", "ink_orange", "ink_white", "bd_blue"), ("Halo-Halo", "Pacifico", "ink_pink", "ink_white", "bd_cyan")],
    "ForkB_KarinderyaE": [("Lutong Bahay", "Lobster", "ink_yellow", "ink_black", "bd_green"), ("LUGAW", "BowlbyOne", "ink_white", "ink_red", "bd_orange"), ("SILOG", "Bangers", "ink_red", "ink_white", "bd_yellow")],
    "ForkB_Vulcanizing": [("VULCANIZING", "PermanentMarker", "ink_red", None, "bd_white"), ("TIRE 24 ORAS", "PermanentMarker", "ink_black", None, "bd_yellow")],
    "E_Tower": [("PRINT AT XEROX", "BarlowBold", "ink_yellow", None, "bd_blue"), ("GUPIT", "Righteous", "ink_red", "ink_white", "bd_navy")],
    "E_UnderpassOuter": [("CELLPHONE", "BlackOpsOne", "ink_white", None, "bd_orange"), ("RELO", "Limelight", "ink_black", None, "bd_white"), ("Tsinelas", "Chango", "ink_blue", "ink_white", "bd_yellow"), ("BIGASAN", "AlfaSlabOne", "ink_white", None, "bd_green"), ("BARBERO", "Rye", "ink_red", "ink_white", "bd_blue")],
    "E_Rowhouse": [("Panaderya", "Lobster", "ink_brown", None, "bd_yellow"), ("ISDAAN", "Bungee", "ink_white", None, "bd_blue")],
    "E_SiteWall": [("PISO WIFI", "Bungee", "ink_yellow", None, "bd_black"), ("Bulaklakan", "Pacifico", "ink_white", "ink_pink", "bd_green")],
    "E_StairWall": [("GULAYAN", "Chango", "ink_green", "ink_white", "bd_white")],
    "NB_StairHouse": [("Kapihan", "Pacifico", "ink_white", None, "bd_brown")],
    "NB_Station": [("Estasyon", "BarlowBold", "ink_white", None, "bd_blue"), ("LABASAN", "BarlowBold", "ink_black", None, "bd_yellow")],
    "NB_Turnstile": [("PASUKAN", "BarlowBold", "ink_white", None, "bd_blue")],
    "N_YardEast": [("MAKINA", "BlackOpsOne", "ink_black", None, "bd_orange"), ("BATERYA", "Bungee", "ink_yellow", None, "bd_red")],
    "N_Terminal": [("TERMINAL", "BarlowBold", "ink_yellow", None, "bd_green"), ("BIYAHENG QUIAPO", "Bangers", "ink_white", "ink_red", "bd_navy")],
    "CC_Main": [("Goto", "Lobster", "ink_white", "ink_red", "bd_red"), ("MANI", "Rye", "ink_brown", None, "bd_yellow"), ("PAYONG", "Righteous", "ink_white", None, "bd_blue"), ("LARUAN", "Bangers", "ink_yellow", "ink_blue", "bd_pink")],
    "CC_Strip": [("PRUTAS", "Chango", "ink_yellow", "ink_green", "bd_green")],
}
SPARE = [("TINDAHAN", "BowlbyOne", "ink_white", "ink_red", "bd_blue"), ("Merkado", "Lobster", "ink_yellow", None, "bd_green")]
TRADES = {  # hanging boards on the old side
    "W_Botica": ("Botica", "UnifrakturCook", "gilt", None, "bd_green"),
    "MidW_Sastreria": ("Sastreria", "Lobster", "gilt", None, "bd_wine"),
    "W_Casa1": ("Panaderia", "Rye", "ink_cream", None, "bd_brown"),
    "W_Casa3": ("RELOJERO", "Limelight", "gilt", None, "bd_black"),
    "MidA_Core": ("CAFE", "CinzelDeco", "gilt", None, "bd_wine"),
    "SW_Almacen": ("ALMACEN", "Ultra", "ink_cream", None, "bd_brown"),
    "SW_Bodega": ("BODEGA", "BlackOpsOne", "ink_black", None, "bd_tan"),
    "W_Casa2": ("Tabacos", "Rye", "gilt", None, "bd_brown"),
    "ForkA_Tip": ("LIBRERIA", "AbrilFatface", "gilt", None, "bd_navy"),
}


def shape(text, font, sides, grow=0.0):
    """Letters as (points, faces) with capital height 1, starting at x 0. Kept, because names repeat."""
    key = (text, font, sides, grow)
    if key in _shape:
        return _shape[key]
    c = bpy.data.curves.new("sign", "FONT")
    c.font = bpy.data.fonts.load(str(FONTS / f"{font}.ttf"), check_existing=True)
    c.resolution_u, c.offset, c.fill_mode = 2, grow, "FRONT"
    c.extrude = 0.5 if sides else 0.0
    ob = bpy.data.objects.new("sign", c)
    bpy.context.scene.collection.objects.link(ob)

    def mesh(body):
        c.body = body
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bm = bmesh.new()  # drop outline points that the eye cannot see at sign size
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.dissolve_limit(bm, angle_limit=0.21, use_dissolve_boundaries=False, verts=bm.verts, edges=bm.edges)
        bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 4])
        bm.to_mesh(me)
        bm.free()
        got = [tuple(v.co) for v in me.vertices], [tuple(q.vertices) for q in me.polygons]
        bpy.data.meshes.remove(me)
        return got
    cap = max(p[1] for p in mesh("H")[0]) - grow
    v, f = mesh(text)
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(c)
    x0 = min(p[0] for p in v) + grow
    v = [((p[0] - x0) / cap, p[1] / cap, p[2]) for p in v]
    _shape[key] = v, f
    return v, f


def width(text, font):
    return max(p[0] for p in shape(text, font, False)[0])


def write(w, text, font, mid, y, h, d, m, outline=None, deep=0.03, most=None):
    """Put raised letters on a wall frame, centred at mid. Shrinks to fit 'most' metres."""
    size = width(text, font)
    if most and size * h > most:
        y, h = y + (h - most / size) / 2, most / size
    a = mid - size * h / 2
    card, K._card = K._card, "signs"
    if outline:
        v, f = shape(text, font, False, 0.035)
        K.stone()
        K.put(outline, *facing_out(w, [w.p(a + p[0] * h, y + p[1] * h, d + 0.006) for p in v], f))
    v, f = shape(text, font, True)
    K.stone()
    K.put(m, *facing_out(w, [w.p(a + p[0] * h, y + p[1] * h, d + (deep if p[2] > 0 else 0.0)) for p in v], f, sides=True))
    K._card = card


def facing_out(w, pts, faces, sides=False):
    """The wall frame may mirror the letters, so turn faces outward again."""
    from mathutils import Vector
    out = Vector(w.dir(0, 0, 1))
    a, b = Vector(w.dir(1, 0, 0)), Vector((0, 0, 1))
    flip = a.cross(b).dot(out) < 0
    return pts, [q[::-1] for q in faces] if flip else faces


def board(w, a, b, y0, y1, spec, d=0.02):
    text, font, ink, line, back = spec
    card, K._card = K._card, "signs"
    w.block(back, a, b, y0, y1, d, d + 0.1, 0.02)
    frame = "gilt" if ink == "gilt" else "steel"
    for p, q, r, s in ((a - 0.03, b + 0.03, y1 - 0.03, y1 + 0.03), (a - 0.03, b + 0.03, y0 - 0.03, y0 + 0.03), (a - 0.03, a + 0.02, y0, y1), (b - 0.02, b + 0.03, y0, y1)):
        w.block(frame, p, q, r, s, d, d + 0.13, 0.01)
    K._card = card
    h = (y1 - y0) * (0.5 if text.isupper() else 0.56)
    write(w, text, font, (a + b) / 2, (y0 + y1) / 2 - h * (0.5 if text.isupper() else 0.42), h, d + 0.1, ink, line, most=(b - a) * 0.76)


def hanging(w, u, y, spec, reach=1.15):
    """A trade board on a wrought bracket, square to the street, painted on both sides."""
    text, font, ink, line, back = spec
    root, tip = w.at(u, 0.1), w.at(u, reach)
    card, K._card = K._card, "signs"
    w.bar("iron", (u, y + 0.78, 0.0), (u, y + 0.78, reach + 0.08), 0.018, 6)
    w.bar("iron", (u, y + 1.05, 0.0), (u, y + 0.79, reach * 0.62), 0.013, 6)
    for turn in (1, -1):
        out = (w.u[0] * turn, w.u[1] * turn)
        q = K.Wall(root, tip, outward=out)
        q.o = getattr(q, "o", None)
        c = 0.12
        L, H = q.len, 0.62
        line_ = [(c, y), (L - c, y), (L, y + c), (L, y + H - c), (L - c, y + H), (c, y + H), (0, y + H - c), (0, y + c)]
        q.slab(back, line_, 0.0, 0.03, 0.015)
        inner = K.inset(line_, 0.05)
        for i in range(8):
            K.ridge(q, ink if ink == "gilt" else "iron", inner[i], inner[(i + 1) % 8], 0.022, 0.03, proud=0.008)
        write(q, text, font, L / 2, y + H / 2 - 0.12, 0.25, 0.03, ink, line, 0.018, most=L - 0.2)
        for e in (0.2, L - 0.2):
            q.block("iron", e - 0.012, e + 0.012, y + H - 0.02, y + 0.79, 0.0, 0.012, 0)
    K._card = card
