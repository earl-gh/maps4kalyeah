"""Bots must walk the lane that names their route."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import layout_core as lc
import simulate_bots as bots


class Routes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = lc.load()
        cls.world = lc.World(cls.spec)

    def walk(self, *route):
        stops = [tuple(self.spec["spawns"]["attackers"][0])] + bots.stops(route)
        return [p for a, b in zip(stops, stops[1:]) for p in self.world.path(a, b)]

    def crosses(self, route, x0, x1, z):
        return any(x0 < p[0] < x1 and abs(p[1] - z) < 0.6 for p in self.walk(*route))

    def test_b_long_runs_under_the_viaduct(self):
        self.assertTrue(self.crosses(["B Long"], 27, 34, -10))

    def test_b_short_uses_its_own_street(self):
        self.assertTrue(self.crosses(["B Short"], 19, 24, -12))

    def test_a_lanes(self):
        self.assertTrue(self.crosses(["A Long"], -36, -28, -5))
        self.assertTrue(self.crosses(["A Short"], -18, -10, -10))


if __name__ == "__main__":
    unittest.main()
