"""The material cards are locked by the approved plan. These checks need no Blender."""
import json
import unittest
from pathlib import Path

DATA = json.loads((Path(__file__).resolve().parents[1] / "corner" / "material_cards.json").read_text(encoding="utf-8"))


class MaterialCards(unittest.TestCase):
    def test_every_card_uses_known_materials(self):
        for name, card in DATA["cards"].items():
            self.assertTrue(card["allow"], name)
            self.assertFalse(set(card["allow"]) - set(DATA["materials"]), name)
            self.assertTrue(card["never"], name)

    def test_fountain_is_only_cream_stone_and_water(self):
        self.assertEqual(set(DATA["cards"]["fountain"]["allow"]), {"marble", "water"})

    def test_marble_belongs_to_the_fountain_alone(self):
        self.assertEqual([n for n, c in DATA["cards"].items() if "marble" in c["allow"]], ["fountain"])

    def test_heritage_roofs_are_clay(self):
        self.assertEqual(set(DATA["cards"]["roof_1896"]["allow"]), {"teja", "hardwood"})


if __name__ == "__main__":
    unittest.main()
