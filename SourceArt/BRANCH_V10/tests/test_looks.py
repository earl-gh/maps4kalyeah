"""The look file feeds both Blender and Unity, so a slip in it must fail here first."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXTURES = ROOT.parents[1] / "Assets/_Project/Maps/BRANCH_V10/Textures"
LOOKS = json.loads((ROOT / "corner/looks.json").read_text(encoding="utf-8"))["looks"]


class LooksTest(unittest.TestCase):
    def test_names_are_unique(self):
        names = [k["name"] for k in LOOKS]
        self.assertEqual(len(names), len(set(names)))

    def test_every_texture_is_painted(self):
        for k in LOOKS:
            if k["tex"]:
                for kind in ("BC", "N"):
                    self.assertTrue((TEXTURES / f"T_V10_{k['tex']}_{kind}.png").is_file(), k["name"])

    def test_values_are_in_range(self):
        for k in LOOKS:
            self.assertRegex(k["tint"], re.compile(r"^[0-9A-F]{6}$"), k["name"])
            self.assertGreater(k["tile"], 0, k["name"])
            for field in ("rough", "metal", "vary"):
                self.assertTrue(0 <= k[field] <= 1, f"{k['name']} {field}")


if __name__ == "__main__":
    unittest.main()
