"""A player who presses anything: whole trips with random keys, to find what breaks. No real window is needed."""
import json
import random
import unittest
from unittest.mock import patch

import items
import party
import rules_tables as rules
import saving
from adventure import Adventure
from character import problems_with
from explore import Explore
from fight_screen import FightScreen
from sheet import Sheet
from shop_screen import Shop
from test_explore import FakeWindow
from thornwatch import Thornwatch
from warrens import WARRENS
from wilds_screen import Wilds

CAVE = "up up up up up up left right down f f h t c m s p d e l g h k".split()
FIGHT = "space space space space space space up left down right tab w b d o r e c 1 2 3".split()
TOWN = "up down left right return return tab c".split()
WILDS = "up down left right return return return return c f h t p s".split()
SHOP = "1 2 3 4 tab up down left right return return return c escape".split()
SHEET = "1 2 3 4 up down left right return space c escape".split()


def play(seed, presses, rough, deep=False):
    """deep: after the ending, with strong heroes, beside the crack in the gorge."""
    random.seed(seed)
    game, window = Adventure(party.ready_made()), FakeWindow()
    if not rough:
        for hero in game.heroes:
            hero["hit_points"] = hero["max_hit_points"] = 40
            hero["hit_points_by_level"] = [40]
    for hero in game.heroes:
        hero["gold"], hero["experience"] = 200.0, seed * 900
    game.heroes[0].give_item("flask of oil", 5)
    if deep:
        game.done.add("heroes")
        for hero in game.heroes:
            hero["experience"] = 600000
        for _ in range(5 + seed % 5):
            game.level_up()
        for hero in game.heroes:
            hero["hit_points"] = hero["max_hit_points"]
    for what in ("potion", "potion", "scroll", "weapon"):
        items.find(game.heroes, what)
    game.done.update(("letters", "clue ink") if seed % 2 else ())
    town = Thornwatch(game, None)
    town.window = window
    window.show(town)
    seen = set()
    if deep:
        game.place = "The Gorge"
        wild = Wilds(game, town, None)
        wild.window = window
        window.show(wild)
        wild.look_at_crack()
    for _ in range(presses):
        if window.screen is None:                # "Main menu": there is no title screen here
            window.show(town)
        screen = window.screen
        screen.window = window
        seen.add(type(screen).__name__)
        keys = {Explore: CAVE, FightScreen: FIGHT, Sheet: SHEET, Shop: SHOP, Wilds: WILDS}.get(type(screen), TOWN)
        if type(screen) is Thornwatch and not screen.note and random.random() < .5:
            screen.visit(random.choice(("gate", "gate", "beds", "chapel", "inn", "smithy", "store", "people")))
        else:
            screen.key(window, random.choice(keys))
        window.wait()
        for hero in game.heroes:
            wrong = problems_with(hero.record)
            if wrong:
                raise AssertionError(wrong)
            if (hero["condition"] == "dead") and hero["hit_points"] > 0:
                raise AssertionError("dead, but with hit points")
        if game.loot < 0:
            raise AssertionError("less than no treasure")
    return game, seen


class Bot(unittest.TestCase):
    def test_ending_a_turn_puts_the_spell_away(self):
        """The bot found this: the next hero went on aiming a spell they don't have, and choosing a square crashed."""
        for key in "eb":
            random.seed(3)
            game, window = Adventure(party.ready_made()), FakeWindow()
            cave = Explore(game, WARRENS, None, None)
            window.show(cave)
            for name in ("up", "up"):
                cave.key(window, name)
                window.wait()
            screen = window.screen
            screen.window = window
            battle = screen.battle
            battle.begin()
            battle.turn, battle.pending = "heroes", []
            for piece in battle.heroes:
                piece.done, piece.steps, piece.swings = False, 3, 0
            mage, hurt = battle.heroes[2], battle.heroes[0]
            battle.active, screen.casting = mage, "sleep"
            hurt.body.character["hit_points"], hurt.body.bleeding = -1, True
            hurt.at = next(spot for spot in battle.steps_from(mage.at))
            screen.key(window, key)
            self.assertIsNone(screen.casting, key)

    def test_random_trips_behind_the_crack(self):
        floors = set()
        with patch.object(rules, "WANDER_UP_TO", 2):
            for seed in range(8):
                game, seen = play(seed, 900, False, deep=True)
                self.assertIn("FightScreen", seen)
                floors |= {name for name in game.caves}
                again = saving.from_record(json.loads(json.dumps(saving.to_record(game))))
                self.assertEqual(set(again.caves), set(game.caves))
        self.assertGreaterEqual(len(floors), 8)

    def test_random_trips(self):
        seen = set()
        with patch.object(rules, "WANDER_UP_TO", 3):             # plenty of company
            for seed in range(8):
                seen |= play(seed, 700, seed % 3 == 0)[1]
        self.assertEqual(seen - {"MireTrade", "Ending"}, {"Thornwatch", "Explore", "FightScreen", "Sheet", "Shop", "Wilds", "Saves", "People"})


if __name__ == "__main__":
    unittest.main()
