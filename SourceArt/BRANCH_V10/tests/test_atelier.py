"""The painted surfaces, the leaves and the seam between the two years."""
import ctypes
import json
import math
import re
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT.parents[1] / "Assets/_Project"
TEXTURES = ASSETS / "Maps/BRANCH_V10/Textures"
LOOKS = json.loads((ROOT / "corner/looks.json").read_text(encoding="utf-8"))["looks"]


class Atelier(unittest.TestCase):
    def test_every_look_has_its_three_maps(self):
        for k in LOOKS:
            for part in ("BC", "N", "ORM") if k.get("tex") else ():
                self.assertTrue((TEXTURES / f"T_V10_{k['tex']}_{part}.png").is_file(), (k["name"], part))

    def test_cut_leaves_carry_an_outline(self):
        cut = [k for k in LOOKS if k.get("cut") and not k.get("glow")]   # a sheet of light has no outline
        self.assertTrue(cut)
        for k in cut:
            im = Image.open(TEXTURES / f"T_V10_{k['tex']}_BC.png")
            self.assertEqual(im.mode, "RGBA", k["name"])
            low, high = im.getchannel("A").getextrema()
            self.assertLess(low, 20)
            self.assertGreater(high, 230)

    def test_doubled_surfaces_part(self):
        """The trim moves, not the wall. A corner of two faces that look the same way moves once."""
        import lift
        self.assertEqual(lift.order(0.2, 9.0, 3, 1), (3, 1))
        self.assertEqual(lift.order(9.0, 0.2, 3, 1), (1, 3))
        self.assertEqual(lift.order(1.0, 1.0, 3, 1), (3, 1))
        self.assertEqual(len(set(lift.parts(7, [(0, 1, 2), (2, 1, 3), (4, 5, 6)]))), 2)
        pushes = []
        lift.add_push(pushes, (0, 0, 1))
        lift.add_push(pushes, (0, 0, 1))
        lift.add_push(pushes, (1, 0, 0))
        self.assertEqual(len(pushes), 2)
        box = ((0, 0, 2), (1, 1, 2))
        planes = [(0, 0, 1, 2.0), (0, 0, 1, 2.001), (0, 0, 1, 3.0), (0, 0, -1, 2.0), (0, 0, 1, 2.0)]
        self.assertEqual(lift.twins(planes, [box] * 4 + [((50, 50, 2), (51, 51, 2))]), {0, 1})

    def test_edges_are_smoothed_on_every_tier(self):
        """No stair steps: leaves blend at the edge, and no tier draws small and then sharpens what is left."""
        shader = (ASSETS / "Shaders/SH_Env_StylizedLit.shader").read_text(encoding="utf-8")
        self.assertIn("AlphaToMask [_AlphaToMask]", shader)
        for tier, samples, scale in (("Med", 4, 0.9), ("High", 4, 1.0)):
            text = (ASSETS / f"Settings/URP_Android_{tier}.asset").read_text(encoding="utf-8")
            self.assertGreaterEqual(int(re.search(r"m_MSAA: (\d+)", text)[1]), samples, tier)
            self.assertGreaterEqual(float(re.search(r"m_RenderScale: ([\d.]+)", text)[1]), scale, tier)

    def test_far_posts_stand_in_the_open(self):
        spec = json.loads((ROOT / "branch_layout_spec_v3.json").read_text(encoding="utf-8-sig"))
        line = re.search(r"FAR_POSTS = \{(.*?)\}", (ROOT / "corner/street.py").read_text(encoding="utf-8"))[1]
        posts = re.findall(r"\((-?[\d.]+), (-?[\d.]+), ([\d.]+)\)", line)
        self.assertTrue(posts)
        for x, z, _ in posts:
            for b in spec["buildings"]:
                self.assertFalse(inside((float(x), float(z)), b["poly"]), (x, z, b["id"]))

    def test_the_rift_keeps_its_three_colours(self):
        """75 parts sky blue, 15 bluish cyan, 10 greenish cyan, and nothing dark."""
        im = Image.open(TEXTURES / "T_V10_rift_void_BC.png").convert("RGB").resize((256, 256), Image.NEAREST)
        near = {"sky": (0x5C, 0xBD, 0xFF), "cyan": (0x16, 0xE0, 0xF2), "green": (0x1C, 0xEB, 0xCE)}
        count = dict.fromkeys(near, 0)
        dots = [im.getpixel((x, y)) for y in range(256) for x in range(256)]
        for p in dots:
            count[min(near, key=lambda n: sum((a - b) ** 2 for a, b in zip(p, near[n])))] += 1
            self.assertGreater(max(p), 200)
        for name, share in (("sky", 0.75), ("cyan", 0.15), ("green", 0.10)):
            self.assertAlmostEqual(count[name] / len(dots), share, delta=0.03, msg=name)

    def test_the_rising_light_fades_evenly(self):
        """No tongues: across the picture the light has one height, it only gets thinner, and the top is clear."""
        a = Image.open(TEXTURES / "T_V10_rift_aura_BC.png").getchannel("A")
        w, h = a.size
        rows = [[a.getpixel((x, y)) for x in range(0, w, 16)] for y in range(h - 1, -1, -8)]
        middle = [sum(r) / len(r) for r in rows]
        self.assertEqual(middle, sorted(middle, reverse=True))
        self.assertLess(max(rows[-1]), 8)
        for r in rows:
            self.assertLessEqual(max(r) - min(r), 40)

    def test_the_bridge_is_only_panels_nails_and_cracks(self):
        code = (ROOT / "corner/bridge.py").read_text(encoding="utf-8")
        for gone in ("def grating", "def hatch", "def girder", "gusset"):
            self.assertNotIn(gone, code)

    def test_only_the_cracks_glow(self):
        """The panels meet without a gap, so light is made in one place: where a crack is drawn."""
        code = (ROOT / "corner/bridge.py").read_text(encoding="utf-8")
        before, cracks = code.split("def fractures", 1)
        self.assertNotIn('"abyss"', before)
        self.assertNotIn("K.piece(\"rift_glow\")", before)
        self.assertIn('"abyss"', cracks)
        setup = (ASSETS / "Scripts/Editor/BranchV10Corner.cs").read_text(encoding="utf-8")
        self.assertNotIn(" Rift(", setup)

    def test_steps_have_no_buried_or_doubled_faces(self):
        """A buried face bakes black and stains the riser; two faces in one place flicker."""
        sys.path.insert(0, str(ROOT / "corner"))
        import steps
        for q in json.loads((ROOT / "branch_layout_spec_v3.json").read_text(encoding="utf-8-sig"))["stairs"]:
            faces = steps.flight(q["from"], q["to"], q["y0"], q["y1"], q["width"])
            seen = [(k, p, d) for k, p, d in faces if k != "side"]
            lift = sum(max(c[2] for c in p) - min(c[2] for c in p) for _, p, d in seen if d[2] == 0)
            self.assertAlmostEqual(lift, abs(q["y1"] - q["y0"]), 5, "each riser starts where the last tread ends")
            run = sum(math.sqrt(max(0, math.dist(p[0][:2], p[2][:2]) ** 2 - q["width"] ** 2)) for _, p, d in seen if d[2] == 1)
            self.assertAlmostEqual(run, math.dist(q["from"], q["to"]), 4, "treads cover the run once")

    def test_crack_light_goes_on_with_its_panel(self):
        """In every cell where a bridge panel is drawn, the light in its cracks is drawn too."""
        import base64
        table = json.loads((ASSETS / "Maps/BRANCH_V10/V10_Visibility.json").read_text(encoding="utf-8"))
        at = {n: k for k, n in enumerate(table["names"])}
        for site in "AB":
            panel, light = at[f"V10_rift_plate@deck_{site}__deckmetal"], [at[f"V10_rift_plate@deck_{site}__abyss"], at[f"V10_rift_glow@deck_{site}__aura"]]
            for cell in filter(None, table["cells"]):
                bits = base64.b64decode(cell)
                on = lambda k: bits[k >> 3] >> (k & 7) & 1
                if on(panel):
                    self.assertTrue(all(map(on, light)), site)

    def test_far_window_panes_stay_whole(self):
        """The importer thins a flat pane by dropping half of it, which breaks the capiz windows seen from the deck. The map makes its own levels."""
        code = (ASSETS / "Scripts/Editor/ModelImportRules.cs").read_text(encoding="utf-8")
        self.assertIn("generateMeshLods = !skipAutoLod && !OwnLevels(", code)
        self.assertIn("LighterLevels.AddTo(mesh", code)

    def test_lighter_levels_keep_the_painted_shade(self):
        """A flat wall has points only for its shade. A simplifier that sees the shape alone drops them, and the dark foot of the wall fades."""
        from scipy.spatial import Delaunay
        lib = ctypes.CDLL(str(ROOT.parents[1] / ".github/unity/meshopt/libmeshopt.so"))
        u, z = np.meshgrid(np.linspace(0, 14, 29), np.linspace(0, 8, 17))
        at = np.c_[u.ravel(), np.zeros(u.size), z.ravel()].astype(np.float32)
        shade = np.repeat((0.35 + 0.15 * np.clip(at[:, 2:] / 1.5, 0, 1)), 3, 1).astype(np.float32)
        tri = Delaunay(at[:, [0, 2]]).simplices.astype(np.uint32).copy()
        out, n, size = np.empty_like(tri), ctypes.c_size_t, lambda a: a.ctypes.data_as(ctypes.c_void_p)
        weight = np.full(3, 0.15 / (0.02 * 3 ** 0.5 * 14), np.float32)
        lib.meshopt_simplifyWithAttributes.restype = n
        count = lib.meshopt_simplifyWithAttributes(size(out), size(tri), n(tri.size), size(at), n(len(at)), n(12), size(shade), n(12), size(weight), n(3), None, n(0), ctypes.c_float(0.15), 12, None)
        kept = set(at[out.ravel()[:count], 2].round(1).tolist())
        self.assertLess(count, tri.size / 4)
        self.assertTrue(any(1 <= h <= 2 for h in kept), f"the dark foot is gone, points stand at {kept}")
        code = (ASSETS / "Scripts/Editor/LighterLevels.cs").read_text(encoding="utf-8")
        self.assertIn('"meshopt_simplifyWithAttributes"', code)
        self.assertIn("Dim = 0.02f", code)
        self.assertIn("Channels = 9", code)   # a wall keeps its own shade where it meets a pale ceiling

    def test_the_rift_stays_blue_beside_its_panels(self):
        looks = {k["name"]: k for k in json.loads((ROOT / "corner/looks.json").read_text(encoding="utf-8"))["looks"]}
        tint = [int(looks["deckmetal"]["tint"][i:i + 2], 16) for i in (0, 2, 4)]
        self.assertLess(max(tint), 180, "a pale panel makes the rift look white")
        glow = (ROOT.parents[1] / "Assets/_Project/Shaders/SH_Env_RiftGlow.shader").read_text(encoding="utf-8")
        self.assertIn("Blend One OneMinusSrcAlpha", glow)

    def test_1896_is_warm_and_clear(self):
        """The past has a warm grade and a slight vignette. No haze and no blur."""
        setup = (ASSETS / "Scripts/Editor/BranchV10Corner.cs").read_text(encoding="utf-8")
        script = (ASSETS / "Scripts/Runtime/BranchTimeSeam.cs").read_text(encoding="utf-8")
        shader = (ASSETS / "Shaders/Includes/BranchCommon.hlsl").read_text(encoding="utf-8")
        self.assertIn("Vignette", setup)
        self.assertNotIn("DepthOfField", setup)
        self.assertNotIn("veil", script)
        for name in re.findall(r'PropertyToID\("(\w+)"\)', script):
            self.assertIn(name, shader)


def inside(p, poly):
    odd = False
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]:
            odd = not odd
    return odd


if __name__ == "__main__":
    unittest.main()
