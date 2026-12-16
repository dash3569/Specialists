"""The character sheet."""
import unittest
from unittest.mock import patch

import party
import rules_tables as rules
from adventure import Adventure
from explore import Explore
from sheet import Sheet, span
from test_explore import FakeWindow
from thornwatch import Thornwatch
from warrens import WARRENS


class TheSheet(unittest.TestCase):
    def setUp(self):
        self.game, self.window = Adventure(party.ready_made()), FakeWindow()
        self.bram, self.dorra, self.ilyen, self.pip = self.game.heroes

    def sheet(self, number, where="town"):
        made = Sheet(self.game, number, where, "the screen before")
        made.window = self.window
        return made

    def press(self, sheet, name):
        button = next(b for b in sheet.buttons() if b.name == name)
        button.action()

    def test_armour_comes_off_and_goes_on(self):
        sheet, before = self.sheet(0), self.bram.armour_class()
        self.press(sheet, "armour 1")
        self.assertEqual(self.bram.armour_class(), before + 1)
        self.assertIn(f"now {before + 1}", sheet.says)
        self.press(sheet, "armour 1")
        self.assertEqual(self.bram.armour_class(), before)

    def test_one_suit_at_a_time(self):
        self.bram.give_armour("leather")
        self.press(self.sheet(0), "armour 2")
        self.assertEqual([a["worn"] for a in self.bram["armour"]], [False, True, True])

    def test_weapons(self):
        self.press(self.sheet(0), "weapon 1")
        self.assertEqual(self.bram.weapon_in_hand()["name"], "short bow")
        self.assertEqual(sum(w["in_hand"] for w in self.bram["weapons"]), 1)

    def test_gear_a_class_cannot_use_says_so(self):
        self.ilyen.give_armour("plate mail")
        self.ilyen.give_weapon("long sword")
        for name in ("armour 0", "weapon 3"):
            sheet = self.sheet(2)
            self.press(sheet, name)
            self.assertIn("magic-user can't", sheet.says)
        self.assertEqual((self.ilyen.worn_armour(), self.ilyen.weapon_in_hand()["name"]), (None, "staff"))

    def test_choosing_spells_lasts_after_a_night(self):
        self.press(self.sheet(2), "spell magic missile")
        self.assertEqual(self.ilyen["spells_prepared"], ["magic missile"])
        slots = self.dorra.spell_slots()[0]
        for name in ("bless", "protection from evil"):
            self.press(self.sheet(1), f"spell {name}")
        self.assertEqual(self.dorra["spells_prepared"], (["cure light wounds"] * slots + ["bless", "protection from evil"])[-slots:])
        ready = list(self.dorra["spells_prepared"])
        self.dorra["spells_prepared"] = []
        self.game.back_to_town()
        self.assertEqual((self.dorra["spells_prepared"], self.ilyen["spells_prepared"]), (ready, ["magic missile"]))

    def test_spells_are_not_chosen_in_a_cave_and_nothing_in_a_fight(self):
        self.assertFalse([b.name for b in self.sheet(2, "cave").buttons() if b.name.startswith("spell")])
        self.assertEqual({b.name.split()[0] for b in self.sheet(1, "fight").buttons()}, {"hero", "back"})

    def test_healing_between_fights(self):
        sheet = self.sheet(1, "cave")
        self.assertFalse([b for b in sheet.buttons() if b.name.startswith("heal")])
        self.bram["hit_points"], count = -2, self.dorra["spells_prepared"].count("cure light wounds")
        with patch.object(rules, "roll", return_value=8), patch.object(rules, "percent", return_value=False):
            self.press(sheet, f"heal {self.bram['id']}")
        self.assertEqual((self.bram["hit_points"], self.dorra["spells_prepared"].count("cure light wounds")), (6, count - 1))

    def test_spans(self):
        self.assertEqual([span("1d8", 1), span("2d4"), span("1d4+1"), span("1d4", -2)], ["2 to 9", "2 to 8", "2 to 5", "1 to 2"])

    def test_opened_from_town_and_cave_and_back(self):
        town = Thornwatch(self.game, "the title")
        cave = Explore(self.game, WARRENS, lambda carried: None, "the title")
        for screen, where in ((town, "town"), (cave, "cave")):
            screen.window = self.window
            screen.key(self.window, "c")
            sheet = self.window.screen
            self.assertEqual((sheet.where, sheet.number), (where, 0))
            sheet.window = self.window
            sheet.key(self.window, "3")
            self.assertEqual(sheet.number, 2)
            sheet.key(self.window, "escape")
            self.assertIs(self.window.screen, screen)


if __name__ == "__main__":
    unittest.main()
