"""The shops, paid healing, burning oil and levelling up."""
import random
import unittest
from unittest.mock import patch

import items
import party
import rules_tables as rules
import shop
import spells
from adventure import Adventure
from battle import Battle
from character import problems_with
from shop_screen import ROWS, SHOPS, Shop
from test_explore import FakeWindow
from warrens import WARRENS


class Buying(unittest.TestCase):
    def setUp(self):
        random.seed(1)
        self.game = Adventure(party.ready_made())
        self.heroes = self.game.heroes
        self.bram, self.mage = self.heroes[0], next(hero for hero in self.heroes if hero["class"] == "magic-user")

    def rich(self, each):
        for hero in self.heroes:
            hero["gold"] = float(each)

    def test_the_purse_is_shared(self):
        self.rich(30)
        self.assertTrue(shop.pay(self.heroes, 70, self.bram))
        self.assertEqual((self.bram["gold"], shop.purse(self.heroes)), (0, 50))
        self.assertFalse(shop.pay(self.heroes, 51, self.bram))
        self.assertEqual(shop.purse(self.heroes), 50)

    def test_better_armour_is_put_on_and_worse_is_not(self):
        self.rich(500)
        before = self.bram.armour_class()
        self.assertTrue(shop.buy(self.heroes, self.bram, "plate mail")[0])
        self.assertEqual((self.bram.worn_armour()["name"], self.bram.armour_class()), ("plate mail", before - 2))
        shop.buy(self.heroes, self.bram, "leather")
        self.assertEqual(self.bram.worn_armour()["name"], "plate mail")
        self.assertIsNotNone(self.bram.worn_shield())

    def test_selling(self):
        sword = next(thing for thing in self.bram["weapons"] if thing["name"] == "long sword")
        had = self.bram["gold"]
        self.assertTrue(shop.sell(self.bram, sword)[0])
        self.assertEqual(self.bram["gold"], had + 7.5)
        self.assertFalse(shop.sell(self.bram, sword)[0])                       # not twice
        self.bram.give_weapon("long sword", magic=1)
        self.assertFalse(shop.sell(self.bram, self.bram["weapons"][-1])[0])

    def test_nobody_carries_more_than_the_sheet_can_show(self):
        self.rich(500)
        while shop.buy(self.heroes, self.bram, "dagger")[0]:
            self.assertLessEqual(len(self.bram["armour"]) + len(self.bram["weapons"]), shop.MOST_GEAR)
        self.assertEqual(len(self.bram["armour"]) + len(self.bram["weapons"]), shop.MOST_GEAR)

    def test_the_chapel_heals_for_gold(self):
        self.rich(10)
        self.bram["hit_points"] = -3
        cost = shop.healing_cost(self.bram)
        self.assertEqual(cost, self.bram["max_hit_points"] + 3)
        self.assertTrue(shop.heal(self.heroes, self.bram)[0])
        self.assertEqual((self.bram["hit_points"], shop.purse(self.heroes)), (self.bram["max_hit_points"], 40 - cost))

    def test_everything_on_every_shelf_can_be_bought(self):
        """Every button of every shop, for every hero: it fits the screen, and the characters stay in order."""
        for kind, (_, tabs, _) in SHOPS.items():
            for number in range(4):
                for tab, _ in tabs:
                    self.rich(9999)
                    screen = Shop(self.game, kind, None)
                    screen.window, screen.number, screen.tab = FakeWindow(), number, tab
                    self.assertLessEqual(len(screen.rows()), 2 * ROWS)
                    for name, _, _, action, about in screen.rows():
                        if tab != "sell":
                            hero = screen.hero
                            hero["armour"], hero["weapons"] = hero["armour"][:2], hero["weapons"][:2]
                            self.assertTrue(action()[0], name)
                        self.assertTrue(about)
                        self.assertEqual(problems_with(screen.hero.record), [])


class Rising(unittest.TestCase):
    def setUp(self):
        random.seed(4)
        self.game = Adventure(party.ready_made())

    def test_one_level_a_night(self):
        for hero in self.game.heroes:
            hero["experience"] = 5000
        self.assertEqual(len(self.game.level_up()), 4)
        for hero in self.game.heroes:
            self.assertEqual((hero["level"], hero["hit_points"], problems_with(hero.record)), (2, hero["max_hit_points"], []))
            self.assertEqual(len(hero["spells_prepared"]), hero.spell_slots()[0])
        self.assertEqual(len(self.game.level_up()), 4)

    def test_the_mage_learns_a_spell(self):
        mage = next(hero for hero in self.game.heroes if hero["class"] == "magic-user")
        knew, mage["experience"] = len(mage["spells_known"]), 2400
        self.game.level_up()
        self.assertEqual(len(set(mage["spells_known"])), knew + 1)

    def test_nobody_rises_too_early_or_too_far_or_dead(self):
        self.assertEqual(self.game.level_up(), [])
        for hero in self.game.heroes:
            hero["experience"] = 10 ** 6
        self.game.heroes[0]["condition"] = "dead"
        for _ in range(9):
            self.game.level_up()
        self.assertEqual(self.game.heroes[0]["level"], 1)
        for hero in self.game.heroes[1:]:
            self.assertLessEqual(hero["level"], rules.MAX_LEVEL)
            self.assertEqual(problems_with(hero.record), [])


class Oil(unittest.TestCase):
    def test_it_burns_where_it_lands_and_a_little_beside_that(self):
        random.seed(1)
        game = Adventure(party.ready_made())
        game.heroes[3].give_item(spells.OIL)
        battle = Battle.in_room(game.enter(WARRENS), "the lookout", (12, 16), game.heroes)
        battle.begin()
        battle.turn, battle.pending, battle.tied = "heroes", [], False
        for piece in battle.heroes:
            piece.done, piece.steps, piece.swings = False, 3, 0
        thrower, (one, two, *rest) = battle.heroes[0], battle.monsters
        for foe in rest:
            battle.monsters.remove(foe)
        one.at, two.at = (25, 29), (26, 29)
        for foe in (one, two):
            foe.body.hp = foe.body.max_hp = 8
        with patch.object(rules, "roll", lambda dice: 4 if dice == "1d6" else 20):
            spells.throw_oil(battle, thrower, one.at)
        self.assertEqual((one.body.hp, two.body.hp, thrower.done, items.count(game.heroes, spells.OIL)), (4, 7, True, 0))


if __name__ == "__main__":
    unittest.main()
