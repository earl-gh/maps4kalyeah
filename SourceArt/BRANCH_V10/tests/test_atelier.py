"""The painted surfaces, the leaves and the seam between the two years."""
import json
import re
import unittest
from pathlib import Path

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
        cut = [k for k in LOOKS if k.get("cut")]
        self.assertTrue(cut)
        for k in cut:
            im = Image.open(TEXTURES / f"T_V10_{k['tex']}_BC.png")
            self.assertEqual(im.mode, "RGBA", k["name"])
            low, high = im.getchannel("A").getextrema()
            self.assertLess(low, 20)
            self.assertGreater(high, 230)

    def test_far_posts_stand_on_the_map(self):
        x0, x1, z0, z1 = json.loads((ROOT / "branch_layout_spec_v3.json").read_text(encoding="utf-8-sig"))["bounds"]
        line = re.search(r"FAR_POSTS = \[(.*)\]", (ROOT / "corner/street.py").read_text(encoding="utf-8"))[1]
        for x, z, _ in re.findall(r"\((-?[\d.]+), (-?[\d.]+), ([\d.]+)\)", line):
            self.assertTrue(x0 <= float(x) <= x1 and z0 <= float(z) <= z1, (x, z))

    def test_the_seam_stays_quiet(self):
        """The haze between the years must never hide an enemy."""
        script = (ASSETS / "Scripts/Runtime/BranchTimeSeam.cs").read_text(encoding="utf-8")
        shader = (ASSETS / "Shaders/Includes/BranchCommon.hlsl").read_text(encoding="utf-8")
        self.assertLessEqual(float(re.search(r"float veil = ([\d.]+)f", script)[1]), 0.10)
        for name in re.findall(r'PropertyToID\("(\w+)"\)', script):
            self.assertIn(name, shader)


if __name__ == "__main__":
    unittest.main()
