import json
import unittest
from collections import Counter
from pathlib import Path

SPEC = json.loads((Path(__file__).resolve().parents[1] / "layout.json").read_text(encoding="utf-8"))

BUILT = ("buildings", "platforms", "decks", "stairs", "pits", "covers", "roofs")   # a lane and its entrance may share a name


class Layout(unittest.TestCase):
    def test_every_built_id_is_used_once(self):
        """Models and collision are named after the id, so a double id overwrites a building."""
        ids = Counter(i["id"] for part in BUILT for i in SPEC[part])
        self.assertEqual([], [k for k, n in ids.items() if n > 1])


if __name__ == "__main__":
    unittest.main()
