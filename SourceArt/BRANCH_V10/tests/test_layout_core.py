"""Tests for the layout geometry core. Run: python -m unittest discover -s SourceArt/BRANCH_V10/tests"""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import layout_core as lc


def room(**extra):
    """A 20 by 10 m room with 2 m thick walls."""
    spec = {
        "map_id": "TEST", "bounds": [-12, 12, -7, 7],
        "buildings": [
            {"id": "S", "poly": [[-12, -7], [12, -7], [12, -5], [-12, -5]], "top": 6},
            {"id": "N", "poly": [[-12, 5], [12, 5], [12, 7], [-12, 7]], "top": 6},
            {"id": "W", "poly": [[-12, -7], [-10, -7], [-10, 7], [-12, 7]], "top": 6},
            {"id": "E", "poly": [[10, -7], [12, -7], [12, 7], [10, 7]], "top": 6},
        ],
        "covers": [], "decks": [], "platforms": [], "stairs": [], "pits": [],
        "spawns": {"attackers": [[-8, 0]], "defenders": [[8, 0]]},
    }
    spec.update(extra)
    return spec


class CoreTests(unittest.TestCase):
    def test_open_room_is_visible_and_walkable(self):
        w = lc.World(room())
        self.assertTrue(w.sees((-8, 0), (8, 0)))
        self.assertAlmostEqual(w.path_length((-8, 0), (8, 0)), 16, delta=0.6)

    def test_low_cover_blocks_walking_but_not_standing_view(self):
        w = lc.World(room(covers=[{"id": "C", "center": [0, 0], "size": [1, 4], "top": 0.85}]))
        self.assertTrue(w.sees((-8, 0), (8, 0)))
        self.assertGreater(w.path_length((-8, 0), (8, 0)), 16.2)

    def test_tall_cover_blocks_view(self):
        w = lc.World(room(covers=[{"id": "C", "center": [0, 0], "size": [1, 4], "top": 2.5}]))
        self.assertFalse(w.sees((-8, 0), (8, 0)))

    def test_full_wall_makes_the_other_side_unreachable(self):
        w = lc.World(room(covers=[{"id": "C", "center": [0, 0], "size": [1, 10], "top": 2.5}]))
        self.assertEqual(w.path_length((-8, 0), (8, 0)), float("inf"))

    def test_stair_reaches_deck_and_ground_stays_open_below(self):
        w = lc.World(room(
            decks=[{"id": "D", "poly": [[2, -5], [6, -5], [6, 5], [2, 5]], "y": 3.8, "thick": 0.35}],
            stairs=[{"id": "T", "from": [-5, 0], "to": [2, 0], "y0": 0, "y1": 3.8, "width": 3.5}]))
        self.assertLess(w.path_length((-8, 0), (4, 0, 3.8)), 16)
        self.assertLess(w.path_length((-8, -4), (4, -4)), 14)

    def test_clear_width(self):
        w = lc.World(room())
        self.assertAlmostEqual(w.clear_width((0, 0), (1, 0)), 10, delta=0.25)

    def test_leak_is_reported(self):
        spec = room()
        spec["buildings"] = [b for b in spec["buildings"] if b["id"] != "E"]
        self.assertTrue(lc.World(spec).leaks())
        self.assertFalse(lc.World(room()).leaks())

    def test_bad_spec_is_rejected(self):
        bad = copy.deepcopy(room())
        bad["buildings"][0]["poly"] = [[0, 0], [1, 1]]
        with self.assertRaises(ValueError):
            lc.World(bad)
        bad = room(covers=[{"id": "S", "center": [0, 0], "size": [1, 1], "top": 2.5}])
        with self.assertRaises(ValueError):
            lc.World(bad)


if __name__ == "__main__":
    unittest.main()
