"""Every building gets its own surfaces, the choice never changes by itself, and hand-picked colours survive."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "corner"))
import assign_variants as A  # noqa: E402


class Variants(unittest.TestCase):
    looks = [{"name": m, "tex": "", "tint": "FFFFFF"} for m in A.MIX] + [{"name": "plaster@Casa", "tex": "plaster", "tint": "F0C39A"}]
    pairs = [("plaster", "Casa"), ("plaster", "Botica"), ("rolap", "Lotto")]

    def test_hand_tint_survives(self):
        looks, zones = A.assign([dict(k) for k in self.looks], self.pairs)
        got = {k["name"]: k for k in looks}
        self.assertEqual(got["plaster@Casa"]["tint"], "F0C39A")
        self.assertNotEqual(got["plaster@Casa"]["tex"], got[zones["plaster@Botica"]]["tex"])

    def test_running_twice_changes_nothing(self):
        once = A.assign([dict(k) for k in self.looks], self.pairs)
        self.assertEqual(once, A.assign([dict(k) for k in once[0]], self.pairs))

    def test_same_surface_shares_one_material(self):
        looks, zones = A.assign([dict(k) for k in self.looks], [("iron", "A"), ("iron", "B"), ("iron", "C")])
        self.assertEqual(zones["iron@A"], zones["iron@C"])
        self.assertEqual(len({k["name"] for k in looks}), len(looks))


if __name__ == "__main__":
    unittest.main()
