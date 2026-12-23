"""Prove that no surface vanishes when a player looks at it from behind.

The map shader draws both sides, so nothing can vanish while it says "Cull Off". A back drawn that way borrows the light of its front,
which is fine for scraps but not for a whole roof, so the share of such looks still has a limit. With a one-sided shader the limit is strict.

Run: blender -b build/export.blend --python-exit-code 1 -P corner/check_backs.py
Eyes at random places, not the ones backs.py used, look all round. A look that meets the back of a face first, with nothing right behind it, is a hole.
"""
import math
import random
import sys
from collections import Counter
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from backs import GAP, in_the_open, tree  # noqa: E402
from cores import spread  # noqa: E402
from cull import SEE_THROUGH, eyes  # noqa: E402

SHADER = Path(__file__).resolve().parents[3] / "Assets/_Project/Shaders/SH_Env_StylizedLit.shader"
BOTH_SIDES = "Cull Off" in SHADER.read_text().split('Name "ForwardLit"')[1].split("HLSLPROGRAM")[0]
EYES, LOOKS, LIMIT = 1200, 3000, 0.40 if BOTH_SIDES else 0.10   # percent of all looks


def main():
    objects = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("V10_", "GB_"))]
    world, rng = tree(objects), random.Random(11)
    starts = []
    for o in objects:
        if not any(k in o.name.split("__")[-1] for k in SEE_THROUGH):
            starts.append((len(starts) and starts[-1][0] + starts[-1][2], o.name, len(o.data.polygons)))
    first = [s[0] for s in starts]
    base = eyes()
    spots = np.array([[a + rng.uniform(-d, d) for a, d in zip(base[rng.randrange(len(base))], (1.2, 1.2, 0.5))] for _ in range(EYES)])
    spots = in_the_open(world, spots)

    def look(k):
        r, seen, places = random.Random(k), Counter(), {}
        e = Vector(spots[k])
        for _ in range(LOOKS):
            a, y = r.uniform(0, 2 * math.pi), r.uniform(-0.6, 0.6)
            d = Vector((math.cos(a) * math.sqrt(1 - y * y), math.sin(a) * math.sqrt(1 - y * y), y))
            at, n, face, far = world.ray_cast(e, d)
            if at is None or far < 0.35 or n.dot(d) < 0.02:
                continue
            past = world.ray_cast(at + d * 0.0005, d, GAP)
            if past[0] is None or past[1].dot(d) > 0:
                seen[face] += 1
                places[face] = (tuple(round(c, 1) for c in at), tuple(round(c, 1) for c in e))
        return seen, places
    total, where = Counter(), {}
    for seen, places in spread(look, range(len(spots))):
        for face, n in seen.items():
            name = starts[np.searchsorted(first, face, side="right") - 1][1]
            total[name] += n
            where[name] = places[face]
    share = 100 * sum(total.values()) / (len(spots) * LOOKS)
    print(f"ONE-SIDED {share:.3f}% of {len(spots) * LOOKS} looks from {len(spots)} eyes meet the back of a face, limit {LIMIT}, the shader draws {"both sides" if BOTH_SIDES else "fronts only"}")
    for name, n in total.most_common(12):
        print("  ", n, name, "at", where[name][0], "from", where[name][1])
    if share > LIMIT:
        raise SystemExit(1)
    print("ONE-SIDED passed")


main()
