"""Signs: each has a place on a sheet and a real font, the two years are made differently, and small trades have no board."""
import json
import sys
import unittest
from pathlib import Path

CORNER = Path(__file__).resolve().parents[1] / "corner"
sys.path.insert(0, str(CORNER))
import sign_specs as D  # noqa: E402


class Signs(unittest.TestCase):
    def test_every_font_is_here_with_its_licence(self):
        for q in D.every():
            self.assertTrue((CORNER / f"fonts/{q['font']}.ttf").is_file(), q["font"])
            self.assertTrue(list((CORNER / "fonts").glob(f"{q['font']}-*.txt")), q["font"])

    def test_no_two_businesses_share_a_name(self):
        names = [q["text"] for q in D.every()]
        self.assertEqual(len(names), len(set(names)))

    def test_every_needed_face_is_painted(self):
        sizes, rects = CORNER.parent / "build/sign_sizes.json", json.loads((CORNER / "sign_rects.json").read_text(encoding="utf-8"))
        if not sizes.is_file():
            self.skipTest("Run the build first")
        for make, text, w, h in json.loads(sizes.read_text(encoding="utf-8")):
            self.assertIn(f"{make}|{text}|{w}|{h}", rects)

    def test_faces_do_not_share_space(self):
        rects = list(json.loads((CORNER / "sign_rects.json").read_text(encoding="utf-8")).values())
        for i, a in enumerate(rects):
            for b in rects[i + 1:]:
                apart = a[0] != b[0] or a[1] + a[3] <= b[1] + 1e-6 or b[1] + b[3] <= a[1] + 1e-6 or a[2] + a[4] <= b[2] + 1e-6 or b[2] + b[4] <= a[2] + 1e-6
                self.assertTrue(apart, (a, b))

    def test_old_signs_are_made_by_hand(self):
        self.assertTrue(all(q["make"] in ("carved", "mural", "enamel", "fascia", "stack", "cloth") for q in [*D.TRADES.values(), *D.FACADES.values()]))

    def test_every_modern_trade_has_its_own_composition(self):
        import sign_layouts
        for house in D.SIGNS.values():
            for q in house:
                if q and q["make"] != "carved":
                    self.assertIn(q["text"], sign_layouts.DESIGN)
        made = list(sign_layouts.DESIGN.values())
        self.assertEqual(len(made), len(set(made)))

    def test_many_shops_have_no_board(self):
        bays = [q for house in D.SIGNS.values() for q in house]
        self.assertGreater(sum(q is None for q in bays), len(bays) / 3)
        self.assertNotIn("MANI", [q["text"] for q in D.every()])

    def test_layouts_vary(self):
        lays = [q["lay"] or q["make"] for house in D.SIGNS.values() for q in house if q]
        self.assertGreaterEqual(len(set(lays)), 6)
        self.assertLess(sum(bool(q["sub"]) for house in D.SIGNS.values() for q in house if q), len(lays) / 3)


if __name__ == "__main__":
    unittest.main()
