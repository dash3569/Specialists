"""Potions, scrolls and good weapons."""
import random
import unittest
from unittest.mock import patch

import items
import party
import rules_tables as rules
import spells
from adventure import Adventure
from battle import Battle
from sheet import Sheet
from test_explore import FakeWindow
from warrens import WARRENS


class Items(unittest.TestCase):
    def setUp(self):
        random.seed(2)
        self.game = Adventure(party.ready_made())
        self.heroes = self.game.heroes
        for hero in self.heroes:                                           # they start with a potion each
            hero.take_item(items.POTION)
        self.bram, self.mage = self.heroes[0], next(hero for hero in self.heroes if hero["class"] == "magic-user")

    def battle(self):
        cave = self.game.enter(WARRENS)
        battle = Battle.in_room(cave, "the lookout", (12, 16), self.heroes)
        battle.begin()
        battle.turn, battle.pending, battle.tied = "heroes", [], False
        for piece in battle.heroes:
            piece.done, piece.steps, piece.swings = False, 3, 0
        return battle

    def test_the_hoard_holds_a_good_weapon_somebody_can_use(self):
        cave = self.game.enter(WARRENS)
        words = " ".join(self.game.pick_up(cave, (14, 1)))
        self.assertIn("+1", words)
        sword = self.bram["weapons"][-1]
        self.assertEqual((sword["magic"], self.bram.use(sword)), (1, None))
        self.assertEqual(self.game.pick_up(cave, (14, 1)), [])

    def test_every_party_gets_something_it_can_use(self):
        for job in rules.CLASSES:
            heroes = [hero for hero in party.ready_made() if hero["class"] == job]
            for what in ("potion", "scroll", "weapon"):
                self.assertTrue(items.find(heroes, what))
            self.assertTrue(heroes[0].may_wield(heroes[0]["weapons"][-1]["name"]))

    def test_a_potion_is_shared_and_used_up(self):
        self.assertIsNone(items.drink(self.heroes, self.bram))
        self.heroes[3].give_item(items.POTION)
        self.assertIsNone(items.drink(self.heroes, self.bram))             # not hurt
        self.bram["hit_points"] = 1
        self.assertIn("back", items.drink(self.heroes, self.bram))
        self.assertGreater(self.bram["hit_points"], 1)
        self.assertEqual(items.count(self.heroes, items.POTION), 0)

    def test_a_potion_in_a_fight_goes_to_a_friend_who_is_down(self):
        self.heroes[1].give_item(items.POTION, 2)
        battle = self.battle()
        giver, friend = battle.heroes[0], battle.heroes[1]
        self.assertIsNone(spells.potion_for(battle, giver))                # everybody is well
        friend.body.character["hit_points"], friend.body.bleeding = 0, True
        friend.at = next(spot for spot in battle.steps_from(giver.at))
        self.assertIs(spells.potion_for(battle, giver), friend)
        spells.drink(battle, giver)
        self.assertTrue(friend.standing and giver.done and not friend.body.bleeding)
        self.assertIsNone(spells.potion_for(battle, giver))                # has had a turn
        self.assertEqual(items.count(self.heroes, items.POTION), 1)

    def test_a_scroll_is_read_once(self):
        self.mage["spells_prepared"] = []
        self.mage.give_item(items.SCROLL + "shield")
        battle = self.battle()
        mage = next(piece for piece in battle.heroes if piece.body.character is self.mage)
        self.assertEqual(spells.prepared(mage), {"shield": 1})
        spells.cast(battle, mage, "shield", mage.at)
        self.assertEqual((spells.prepared(mage), items.scrolls(self.mage)), ({}, []))

    def test_a_scroll_is_copied_from_the_sheet(self):
        self.mage["spells_known"] = ["sleep"]
        self.mage.give_item(items.SCROLL + "shield")
        window, sheet = FakeWindow(), Sheet(self.game, self.heroes.index(self.mage), "cave", None)
        sheet.window = window
        next(button for button in sheet.buttons() if button.name == "copy").action()
        self.assertEqual((self.mage["spells_known"], items.to_copy(self.mage)), (["sleep", "shield"], None))
        self.assertIn("shield", self.mage.castable_spells())

    def test_a_found_scroll_is_new_to_the_mage(self):
        with patch.object(items.random, "choice", lambda options: options[0]):
            reader, name = items.scroll_for(self.heroes)
        self.assertTrue(reader is self.mage and name not in reader["spells_known"])


if __name__ == "__main__":
    unittest.main()
