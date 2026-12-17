"""The Coiled Dark: the blind wyrm, creeping, and noises that aren't there."""
import random
import unittest

from unittest.mock import patch

import party
import rules_tables as rules
import wandering
from adventure import Adventure
from battle import Battle
from coiled_dark import COILED_DARK as LAIR
from explore import Explore
from fight import MONSTERS
from level import JAMMED, LOCKED, SECRET
from test_explore import FakeWindow

COILS = "the wyrm's coils"


def walk(cave, steps):
    """Listen for so many steps, without wanderers."""
    for _ in range(steps):
        wandering.listen(cave)


class Map(unittest.TestCase):
    def test_everything_can_be_reached_and_the_thief_way_is_shut(self):
        self.assertEqual(LAIR.reach(shut=""), set(LAIR.squares(".EDJLS")))
        open_to_all = LAIR.reach(shut=JAMMED + LOCKED + SECRET)
        names = {room.name for spot in open_to_all if (room := LAIR.room_at(*spot))}
        self.assertNotIn("the old camp", names)

    def test_the_wyrm_can_be_met_without_a_thief(self):
        names = {room.name for spot in LAIR.reach(shut=LOCKED) if (room := LAIR.room_at(*spot))}
        self.assertIn(COILS, names)


class Listening(unittest.TestCase):
    def setUp(self):
        random.seed(4)
        self.game = Adventure(party.ready_made())
        self.cave = self.game.enter(LAIR)

    def test_walking_wakes_it_and_creeping_does_not(self):
        def woken(creeping):
            count = 0
            for _ in range(200):
                self.cave.noise = self.cave.quiet = 0
                self.cave.creeping = creeping
                walk(self.cave, 40)
                count += self.cave.noise >= rules.WYRM_ASLEEP
            return count
        walking, slowly, thief = woken(False), woken("slowly"), woken("thief")
        self.assertGreater(walking, 150)
        self.assertLess(slowly, 60)
        self.assertLessEqual(thief, slowly)

    def test_it_comes_when_it_has_heard_enough(self):
        self.cave.at, self.cave.noise = (1, 10), rules.WYRM_COMES
        band = wandering.step_taken(self.cave)
        self.assertEqual(band.wander.kind, "cave-wyrm")
        self.assertLess(self.cave.noise, rules.WYRM_COMES)

    def test_noise_is_heard_but_not_when_fooled_or_dead(self):
        wandering.noise(self.cave)
        self.assertEqual(self.cave.noise, rules.WYRM_HEARS_NOISE)
        self.cave.fooled = 3
        wandering.noise(self.cave)
        self.assertEqual(self.cave.noise, rules.WYRM_HEARS_NOISE)
        walk(self.cave, 3)
        self.assertEqual(self.cave.fooled, 0)
        self.cave.beaten.add(COILS)
        self.assertFalse(wandering.hunting(self.cave))

    def test_a_thrown_noise_costs_a_spell(self):
        mage = next(hero for hero in self.game.heroes if hero["class"] == "magic-user")
        mage["spells_prepared"] = ["sleep"]
        self.cave.noise = 7
        hero, spell = self.game.throw_noise(self.cave)
        self.assertEqual((hero, spell, mage["spells_prepared"]), (mage, "sleep", []))
        self.assertEqual((self.cave.noise, self.cave.fooled), (0, rules.WYRM_FOOLED_STEPS))
        self.assertIsNone(self.game.throw_noise(self.cave))

    def test_sometimes_it_is_only_heard_moving_closer(self):
        self.cave.at, self.cave.creeping = (1, 10), "thief"
        with patch.object(rules, "WANDER_UP_TO", 6), patch.object(rules, "WYRM_WARNS", 100), \
                patch.object(rules, "WYRM_HEARS_THIEF", 0):
            bands = [wandering.step_taken(self.cave) for _ in range(15)]
        self.assertEqual((bands, self.cave.warning, self.cave.noise), ([None] * 15, True, 1))

    def test_every_visit_starts_quiet(self):
        self.cave.noise = 7
        self.assertEqual(self.game.enter(LAIR).noise, 0)

    def test_killing_it_in_a_tunnel_counts(self):
        """It is the same wyrm: its coils are empty, the lair is broken, and the reward comes once."""
        self.cave.at, self.cave.noise = (1, 10), rules.WYRM_COMES
        band = wandering.step_taken(self.cave)
        battle = wandering.fight(self.cave, band, self.game.heroes)
        battle.monsters[0].body.hp, battle.winner = 0, "heroes"
        battle.beaten, battle.monsters = battle.monsters, []
        before = [hero["experience"] for hero in self.game.heroes]
        words = self.game.after_wandering(self.cave, band, battle)
        self.assertIn(COILS, self.cave.beaten)
        self.assertTrue(any("The wyrm is gone" in one for one in words))
        self.assertFalse(self.game.master_beaten(self.cave))
        self.assertTrue(all(hero["experience"] > old for hero, old in zip(self.game.heroes, before)))


class Screen(unittest.TestCase):
    def setUp(self):
        random.seed(1)
        self.window, self.game = FakeWindow(), Adventure(party.ready_made())
        self.screen = Explore(self.game, LAIR, None, None)
        self.window.show(self.screen)
        self.screen.window = self.window

    def test_keys(self):
        self.screen.key(self.window, "q")
        self.assertEqual(self.screen.cave.creeping, "thief")
        self.screen.key(self.window, "q")
        self.assertFalse(self.screen.cave.creeping)
        self.screen.key(self.window, "n")
        self.assertTrue(self.screen.cave.fooled)

    def test_they_do_nothing_in_other_lairs(self):
        from warrens import WARRENS
        other = Explore(self.game, WARRENS, None, None)
        other.window = self.window
        other.key(self.window, "q")
        self.assertFalse(other.cave.creeping)


class Fighting(unittest.TestCase):
    def battle(self):
        squares = {(x, y) for x in range(10) for y in range(10)}
        battle = Battle(party.ready_made(), [("cave-wyrm", "wyrm", 5, 2)], squares, [(x, 9) for x in range(5)])
        battle.turn = "monsters"
        for hero in battle.heroes:
            hero.body.character["hit_points"] = hero.body.character["max_hit_points"] = 200
        return battle

    def test_it_strikes_twice(self):
        battle = self.battle()
        wyrm, hero = battle.monsters[0], battle.heroes[0]
        hero.at = (wyrm.at[0], wyrm.at[1] + 1)
        wyrm.done, wyrm.steps, wyrm.swings, wyrm.plan = False, 0, 0, hero
        finished = []
        battle.finish = finished.append
        self.assertTrue(battle.monster_strikes(wyrm))
        self.assertEqual(finished, [])
        self.assertTrue(battle.monster_strikes(wyrm))
        self.assertEqual(finished, [wyrm])

    def test_tricks_for_the_eye_are_wasted_on_it(self):
        battle = self.battle()
        wyrm, hero = battle.monsters[0], battle.heroes[0]
        hero.effects["invisibility"] = 99
        self.assertFalse(battle.magic(wyrm, hero)["invisible"])
        self.assertTrue(MONSTERS["cave-wyrm"].blind)


if __name__ == "__main__":
    unittest.main()
