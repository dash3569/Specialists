"""Step 4: Thornwatch and the state of the game."""
import unittest

import adventure
import party
from adventure import RUMOURS, Adventure
from shop_screen import Shop
from people_screen import People
from thornwatch import PLACES, Thornwatch
from wilds_screen import Wilds


class FakeWindow:
    """Stands in for the real window: remembers what was shown."""
    shown = None

    def show(self, screen):
        self.shown = screen

    def play(self, name, gap=0.0):
        pass

    def redraw(self):
        pass


class Rumours(unittest.TestCase):
    def test_one_a_day_and_all_heard_before_any_repeats(self):
        game, heard = Adventure(party.ready_made()), []
        for _ in RUMOURS:
            words = game.rumour()
            self.assertEqual(game.rumour(), words)
            heard.append(words)
            game.day += 1
        self.assertEqual(len(set(heard)), len(RUMOURS))
        for _ in range(30):
            before, words = heard[-1], game.rumour()
            self.assertNotEqual(words, before)
            heard.append(words)
            game.day += 1

    def test_some_are_lies(self):
        self.assertEqual({true for true, _ in adventure.RUMOURS}, {True, False})


class Town(unittest.TestCase):
    def setUp(self):
        self.town = Thornwatch(Adventure(party.ready_made()), "the title")
        self.town.window = FakeWindow()

    def test_every_place_answers(self):
        for name, sign, _, not_yet in PLACES:
            self.town.note = None
            self.town.visit(name)
            if not_yet:
                self.assertEqual(self.town.note, (sign, not_yet))
            elif name == "gate":
                self.assertIsInstance(self.town.window.shown, Wilds)
            elif name in ("smithy", "store", "chapel"):              # nobody is dead
                self.assertIsInstance(self.town.window.shown, Shop)
            elif name == "people":
                self.assertIsInstance(self.town.window.shown, People)
            elif name == "beds":                                    # nobody is hurt
                self.assertEqual(self.town.note[0], sign)
            else:
                self.assertIsNone(self.town.note)
                self.assertIn(self.town.adventure.rumour(), self.town.story[1])

    def test_the_chapel_then_a_bed_then_the_gate(self):
        heroes = self.town.adventure.heroes
        heroes[0]["condition"], heroes[0]["hit_points"], heroes[3]["hit_points"] = "dead", -11, -2
        self.town.visit("gate")
        self.assertIsNone(self.town.window.shown)
        self.assertIn("Bram and Pip can't", self.town.note[1])
        self.town.visit("beds")
        self.assertIn("but for Bram", self.town.story[1])
        self.town.visit("chapel")
        self.assertEqual((heroes[0]["condition"], heroes[0]["hit_points"]), ("alive", 1))
        self.town.visit("beds")
        self.assertIn("well again", self.town.story[1])
        self.assertNotIn("level", self.town.story[1])
        heroes[0]["experience"], heroes[0]["hit_points"] = 5000, 1
        self.town.visit("beds")
        self.assertIn("level 2 now", self.town.story[1])
        self.assertTrue(all(hero["hit_points"] == hero["max_hit_points"] for hero in heroes))
        self.town.visit("gate")
        self.assertIsInstance(self.town.window.shown, Wilds)

    def test_leaving_needs_to_be_chosen_twice(self):
        self.town.back()
        self.assertIsNone(self.town.window.shown)
        self.town.go_to("inn")
        self.town.back()
        self.assertIsNone(self.town.window.shown)
        self.town.back()
        self.assertEqual(self.town.window.shown, "the title")


if __name__ == "__main__":
    unittest.main()
