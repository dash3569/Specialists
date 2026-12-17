"""After a fight: experience, treasure, going home, resting and the dead."""
import random
import unittest
from unittest.mock import patch

import party
import rules_tables as rules
from treasure import treasures
from adventure import Adventure
from battle import Battle
from warrens import WARRENS


class After(unittest.TestCase):
    def setUp(self):
        random.seed(2)
        self.game = Adventure(party.ready_made())
        self.cave = self.game.enter(WARRENS)
        self.bram, self.dorra, self.ilyen, self.pip = self.game.heroes

    def fight(self, room, spot, winner="heroes", beaten=None, fled=0):
        """A fight that ended like this. beaten: how many fell (None: all who didn't flee)."""
        made = Battle.in_room(self.cave, room, spot, self.game.heroes)
        for piece in made.monsters:
            piece.body.xp = 20
        people = made.monsters
        made.fled = people[:fled]
        made.beaten = people[fled:] if beaten is None else people[fled:fled + beaten]
        made.monsters = [one for one in people if one not in made.fled + made.beaten]
        made.winner = winner
        return self.game.after_fight(self.cave, room, made, spot)

    def test_experience_is_shared_by_all_four_and_runners_give_half(self):
        self.bram["condition"] = "dead"
        extra = {hero["name"]: rules.xp_percent(hero["class"], hero["race"], hero["abilities"]) for hero in self.game.heroes}
        self.fight("the lookout", (12, 16), fled=2)                 # 20 + 10 + 10
        for hero in self.game.heroes:
            self.assertEqual(hero["experience"], 10 * extra[hero["name"]] // 100)
        self.assertEqual(extra["Bram Holloway"], 120 if self.bram["abilities"]["STR"] >= 16 else 110)

    def test_running_gives_experience_for_the_beaten_but_no_treasure(self):
        words = self.fight("the lookout", (12, 16), "fled", beaten=1)
        self.assertEqual(self.dorra["experience"], 5)
        self.assertEqual((self.game.loot, len(words), self.cave.taken), (0, 1, set()))
        self.assertNotIn("the lookout", self.cave.beaten)

    def test_losing_does_not_empty_the_room(self):
        self.fight("the lookout", (12, 16), "monsters", beaten=1)
        self.assertNotIn("the lookout", self.cave.beaten)
        self.assertEqual(self.game.loot, 0)

    def test_treasure_is_found_once(self):
        self.fight("the lookout", (12, 16))
        found = self.game.loot
        self.assertTrue(3 <= found <= 18)
        self.assertEqual(self.game.pick_up(self.cave, "the lookout"), [])
        self.assertEqual(len(self.game.pick_up(self.cave, (14, 1))), 3)
        self.assertGreaterEqual(self.game.loot, found + 302)

    def test_home_shares_it_out_and_it_gives_experience(self):
        before = [hero["gold"] for hero in self.game.heroes]
        self.game.loot = 102
        self.game.back_to_town()
        self.assertEqual([hero["gold"] - was for hero, was in zip(self.game.heroes, before)], [25.5] * 4)
        self.assertEqual((self.dorra["experience"], self.game.loot, self.game.day), (28, 0, 2))      # 10% more: her wisdom
        self.assertIn("25.5 gold each", self.game.news[0])
        self.game.back_to_town()
        self.assertEqual(self.game.news, [])

    def test_all_four_down_costs_half_of_this_trip_only(self):
        self.game.loot = 101
        for hero in self.game.heroes:
            hero["hit_points"], hero["gold"] = -3, 10.0
        self.bram["condition"] = "dead"
        self.game.back_to_town(carried=True)
        self.assertEqual({hero["gold"] for hero in self.game.heroes}, {22.5})
        self.assertIn("Half the treasure is gone", self.game.news[0])
        self.assertEqual({(hero["condition"], hero["hit_points"]) for hero in self.game.heroes}, {("alive", 2)})

    def test_the_dead_stay_dead_until_the_chapel(self):
        self.pip["condition"], self.pip["hit_points"] = "dead", -10
        self.game.back_to_town()
        self.game.rest()
        self.assertEqual((self.game.dead(), self.pip["hit_points"]), ([self.pip], -10))
        self.assertEqual(self.game.raise_dead(), [self.pip])
        self.assertEqual((self.pip["condition"], self.pip["hit_points"], self.game.dead()), ("alive", 1, []))

    def test_rest_takes_days_and_a_cleric_makes_it_quicker(self):
        def days(heroes):
            game = Adventure(heroes)
            for hero in heroes:
                hero["hit_points"] = -4
            chosen = [list(hero["spells_prepared"]) for hero in heroes]
            took = game.rest()
            self.assertEqual(game.day, 1 + took)
            self.assertTrue(all(hero["hit_points"] == hero["max_hit_points"] for hero in heroes))
            self.assertEqual([hero["spells_prepared"] for hero in heroes], chosen)
            return took
        four = party.ready_made()
        alone = [hero for hero in party.ready_made() if hero["class"] != "cleric"]
        most = max(hero["max_hit_points"] for hero in alone)
        self.assertEqual(days(alone), most + 4)                     # one a day, by the book
        self.assertLess(days(four), most + 4)

    def test_prayers_that_fail_do_not_hang_the_rest(self):
        self.bram["hit_points"] = 1
        with patch.object(rules, "percent", return_value=True):
            self.assertEqual(self.game.rest(), self.bram["max_hit_points"] - 1)

    def test_beating_the_chief_is_worth_a_level_once(self):
        self.fight("the chief's den", (12, 5))
        for hero in self.game.heroes:
            self.assertGreaterEqual(rules.level_for_xp(hero["class"], hero["experience"]), 2)
        had = self.bram["experience"]
        self.cave.beaten.clear()
        self.assertEqual(len(self.fight("the chief's den", (12, 5))), 1)
        self.assertLess(self.bram["experience"] - had, 50)

    def test_every_treasure_can_be_found(self):
        for find in WARRENS.finds:
            if isinstance(find.where, str):
                self.assertTrue(any(group.room == find.where and group.fights for group in WARRENS.groups), find)
            else:
                self.assertIn(find.where, WARRENS.reach(shut=""))
            self.assertTrue(find.items or rules.roll(find.gold) > 0)

    def test_treasure_is_seen_until_it_is_taken(self):
        everything = treasures(WARRENS)
        self.assertEqual(len(everything), len([find for find in WARRENS.finds if find.look]))
        hoard = {n for n, find in enumerate(WARRENS.finds) if find.where == (14, 1)}
        self.cave.taken |= hoard
        self.assertEqual(len(treasures(WARRENS, self.cave.taken)), len(everything) - 1)

    def test_a_whole_warrens_is_one_level_not_two(self):
        """Everything that can be reached today, at its highest."""
        self.game.loot = 18 + 100 + 50 + 200 + 300
        self.game.back_to_town()
        for hero in self.game.heroes:
            hero.gain(100)
            hero["experience"] += rules.lair_reward(hero["class"], 2)
            self.assertEqual(rules.level_for_xp(hero["class"], hero["experience"]), 2, hero["name"])


if __name__ == "__main__":
    unittest.main()
