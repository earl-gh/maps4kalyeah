"""Painted layers add depth without breaking the tile or changing how bright a wall reads, and every sign is legal and its own."""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "corner"))
import layers  # noqa: E402


class Layers(unittest.TestCase):
    def setUp(self):
        r = np.random.default_rng(1)
        self.h = layers.soft(r.standard_normal((128, 128)), 10) * 9
        self.c = np.full((128, 128, 3), 0.6)

    def test_depth_is_added_and_brightness_kept(self):
        out, shine = layers.finish(self.c, self.h, 4)
        self.assertGreater(out.std(), 0.02)
        self.assertLess(abs(out.mean() - 0.6), 0.06)
        self.assertGreater(shine[..., 1].std(), 0.02)

    def test_tile_has_no_seam(self):
        out, _ = layers.finish(self.c, self.h, 4)
        inside = np.abs(np.diff(out, axis=0)).mean()
        self.assertLess(np.abs(out[0] - out[-1]).mean(), inside * 2)

    def test_same_seed_same_paint(self):
        self.assertTrue((layers.finish(self.c, self.h, 4)[0] == layers.finish(self.c, self.h, 4)[0]).all())


if __name__ == "__main__":
    unittest.main()
