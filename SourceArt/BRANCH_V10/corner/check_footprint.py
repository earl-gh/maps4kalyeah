"""Prove that the finished corner keeps the approved walking space.

Run: blender -b build/corner.blend -P corner/check_footprint.py
Every new vertex between 3 cm and head height must lie inside, or within LIMIT of, a solid from the layout spec.
Then it looks at every shop front from just before it: the first thing there must be the front, not the wall that it stands on.
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
SPEC = json.loads((ROOT / "branch_layout_spec_v3.json").read_text(encoding="utf-8-sig"))
HEAD, LIMIT = 2.6, 0.15
LOWER = {**{f"V10_cart@MidS_Cart__{m}": 1.80 for m in ("bd_red", "bd_yellow", "bd_blue", "bd_white", "silver")}, "V10_flower_stall__canvas": 2.0, "V10_newsstand@newsstand__tarp": 2.0, "V10_signs@newsstand__sign_A": 2.0, "V10_signs@newsstand__sign_B": 2.0, "V10_signs@newsstand__hardwood": 2.0, "V10_tranvia__teal": 2.3, "V10_tranvia__hardwood": 2.3}
FAR = ("V10_vista", "V10_church", "V10_pole@Far_")  # scenery beyond the water and the outer walls, where nobody can stand
DECK = ("V10_rift_plate@deck", "V10_rift_plate@pit")  # the plates are walked on; they may only be a low lip
TREES = ("V10_tree", "V10_palm", "V10_rift_glow")  # trunks stand where the approved greybox trees stood; the glow is only light
# Stall: the awning height approved in the greybox; the hero is 1.30 m tall


def outline(c):
    if "poly" in c:
        return c["poly"]
    x, z = c["center"]
    if "radius" in c:
        n = c.get("sides", 16)
        return [[x + c["radius"] * math.cos(2 * math.pi * (i + 0.5) / n), z + c["radius"] * math.sin(2 * math.pi * (i + 0.5) / n)] for i in range(n)]
    a = math.radians(c.get("yaw", 0))
    w, d = c["size"]
    return [[x + u * w / 2 * math.cos(a) + v * d / 2 * math.sin(a), z - u * w / 2 * math.sin(a) + v * d / 2 * math.cos(a)] for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def outside(p, poly):
    """Distance from p to the outline, zero inside."""
    odd, best = False, 9e9
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]:
            odd = not odd
        L = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
        t = max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L)) if L else 0
        best = min(best, math.dist(p, (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))))
    return 0 if odd else best


solids = [(b["id"], b["poly"]) for b in SPEC["buildings"]] + [(p["id"], p["poly"]) for p in SPEC["platforms"]] + [(c["id"], outline(c)) for c in SPEC["covers"] if c.get("base", 0) < 1]
for s in SPEC["stairs"]:  # approved solid blocks too
    a, b, h = s["from"], s["to"], s["width"] / 2
    k = math.dist(a, b)
    nx, nz = -(b[1] - a[1]) / k * h, (b[0] - a[0]) / k * h
    solids.append((s["id"], [(a[0] + nx, a[1] + nz), (b[0] + nx, b[1] + nz), (b[0] - nx, b[1] - nz), (a[0] - nx, a[1] - nz)]))
bad, worst, count = {}, 0, 0
for ob in bpy.data.objects:
    if not ob.name.startswith("V10_") or ob.name.startswith(FAR):
        continue
    if ob.name.startswith(TREES):
        continue
    if ob.name.startswith(DECK):
        high = max(v.co.z for v in ob.data.vertices)
        if high > 0.05:
            bad[ob.name] = [("too high to walk over", round(high, 3))]
        continue
    for p in {(round(v.co.x, 2), round(v.co.y, 2)) for v in ob.data.vertices if 0.03 < v.co.z < LOWER.get(ob.name, HEAD)}:
        count += 1
        d = min(outside(p, q) for _, q in solids)
        worst = max(worst, d)
        if d > LIMIT:
            bad.setdefault(ob.name, []).append((round(d, 2), p))
print(f"FOOTPRINT {count} points, worst reach {worst:.3f} m, limit {LIMIT} m")
for name, items in bad.items():
    print("  OUT", name, len(items), max(items))
fronts, buried = json.loads((ROOT / "build/fronts.json").read_text()), []
view = bpy.context.evaluated_depsgraph_get()
for zone, kind, x, z, nx, nz, half, y0, y1 in fronts:
    hits = []
    for s in (-0.71, -0.23, 0.29, 0.83):
        for t in (0.3, 0.5, 0.7):
            eye = (x + nx * 0.135 - nz * s * half, z + nz * 0.135 + nx * s * half, y0 + (y1 - y0) * t)
            hit, _, _, _, ob, _ = bpy.context.scene.ray_cast(view, eye, (-nx, -nz, 0), distance=0.3)
            name = ob.name if hit else "nothing"
            if name.startswith("V10_booth@St_") or any(outside(eye[:2], q) == 0 for i, q in solids if i.startswith("St_")):
                continue   # a stair stands right before the shop
            hits.append(name.startswith((f"V10_shop_2026@{zone}__", "V10_signs", "V10_blockers")) and not name.endswith({"tindahan": "__concrete", "walled": "?"}.get(kind, ("__concrete", "__paint"))))   # a low wall is painted, and block joints are open
    if sum(hits) < len(hits) * 0.8:
        buried.append((zone, kind, round(x, 1), round(z, 1), f"{len(hits) - sum(hits)} of {len(hits)} looks end on the wall"))
print(f"FRONTS {len(fronts)} shop fronts, {len(buried)} buried in a wall")
for q in buried:
    print("  OUT", *q)
boards, cropped = json.loads((ROOT / "build/boards.json").read_text()), []
LOOSE = ("V10_signs", "V10_pole", "V10_tree", "V10_palm", "V10_bunting", "V10_lamp", "V10_cart", "V10_jeepney")   # what stands or hangs in a street is no neighbour
for zone, text, x, z, nx, nz, half, y0, y1 in boards:
    seen = Counter()
    for side in (-1.5, 0, 1.5):   # a passer-by looks from the front and from either side, up to 3 m away
        for far in ((8.0, 6.0) if y0 > 4 else (3.0, 1.6)):   # a high board is read from down the street
            eye = Vector((x + nx * far - nz * side, z + nz * far + nx * side, min(1.6, y0)))
            at = Vector((x + nx * 0.3, z + nz * 0.3, (y0 + y1) / 2))
            if not bpy.context.scene.ray_cast(view, at, (eye - at).normalized(), distance=(eye - at).length)[0]:
                break
        else:
            continue
        for s in (-0.95, -0.5, 0, 0.5, 0.95):
            for h in (0.15, 0.85):
                at = Vector((x - nz * s * half + nx * 0.03, z + nx * s * half + nz * 0.03, y0 + (y1 - y0) * h))
                hit, place, _, _, ob, _ = bpy.context.scene.ray_cast(view, eye, (at - eye).normalized(), distance=(at - eye).length - 0.28)
                seen["looks"] += 1
                if hit and not ob.name.startswith(LOOSE) and f"@{zone}__" not in ob.name:   # its own piers and awnings may pass
                    seen[ob.name.split("__")[0]] += 1
    if not seen["looks"] or sum(v for k, v in seen.items() if k != "looks") > seen["looks"] * 0.1:
        cropped.append((zone, text, round(x, 1), round(z, 1), dict(seen)))
print(f"BOARDS {len(boards)} shop boards, {len(cropped)} cropped by a neighbour")
for q in cropped:
    print("  OUT", *q)
sys.exit(1 if bad or buried or cropped else 0)
