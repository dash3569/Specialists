"""Levels 7 to 10, after the main quest, and the spells that come with them."""
import random
import unittest
from unittest.mock import patch

import party
import rules_tables as rules
import spells
import turning
from adventure import Adventure
from fight import MONSTERS, attacks_per_round
from test_battle import Magic, piece_of

RAT, GRENN, BOAR, RISEN = (("giant rat", "rat", 4, 1), ("grenn raider", "raider", 4, 1), ("cave-boar", "boar", 4, 1), ("risen", "risen", 4, 1))


class Levels(unittest.TestCase):
    def setUp(self):
        random.seed(3)

    def test_every_table_goes_all_the_way_up(self):
        for job in rules.CLASSES:
            self.assertEqual(len(rules.XP_FOR_LEVEL[job]), rules.TOP_LEVEL)
            self.assertEqual(sorted(rules.XP_FOR_LEVEL[job]), rules.XP_FOR_LEVEL[job])
            for level in range(1, rules.TOP_LEVEL + 1):
                for kind in rules.SAVE_KINDS:
                    if level > 1:
                        self.assertLessEqual(rules.save_needed(job, level, kind), rules.save_needed(job, level - 1, kind))
                if level > 1:
                    self.assertLessEqual(rules.to_hit_needed(job, level, 5), rules.to_hit_needed(job, level - 1, 5))
        for job, slots in rules.SPELL_SLOTS.items():
            self.assertEqual({len(one) for one in slots}, {5})
            self.assertEqual(len(slots), rules.TOP_LEVEL)
        self.assertEqual({len(one) for one in rules.TURN_UNDEAD.values()}, {8})

    def test_nobody_passes_level_six_before_the_ending(self):
        game = Adventure(party.ready_made())
        for hero in game.heroes:
            hero["experience"] = 10 ** 6
        for _ in range(12):
            game.level_up()
        self.assertEqual({hero["level"] for hero in game.heroes}, {rules.MAX_LEVEL})
        game.done.add("heroes")
        for _ in range(12):
            game.level_up()
        self.assertEqual({hero["level"] for hero in game.heroes}, {rules.TOP_LEVEL})
        for hero in game.heroes:
            self.assertEqual(hero["max_hit_points"], sum(hero["hit_points_by_level"]))
            self.assertEqual(len(hero["spells_prepared"]), sum(hero.spell_slots()))
        fighter = next(hero for hero in game.heroes if hero["class"] == "fighter")
        self.assertEqual(fighter["hit_points_by_level"][-1], 3)             # no more dice after the ninth
        mage = next(hero for hero in game.heroes if hero["class"] == "magic-user")
        self.assertLessEqual({4, 5}, {rules.SPELLS[name]["level"] for name in mage["spells_known"]})

    def test_every_spell_works_somewhere(self):
        self.assertEqual(set(rules.SPELLS), set(spells.CHOOSE))
        self.assertEqual(set(rules.SPELLS), set(spells.WORK))
        self.assertEqual(set(rules.SPELLS), set(rules.SPELL_NUMBERS))


class Spells(Magic):
    def setUp(self):
        random.seed(2)

    def scene(self, foes, name, spell, spot, level=9, **at):
        made = self.make(foes)
        piece = self.ready(made, name, spell)
        piece.body.character["level"] = level
        self.put(made, **{"Ilyen": (4, 5), "Bram": (0, 4), "Dorra": (0, 5), "Pip": (1, 5), **at})
        for foe in made.monsters:
            foe.body.hp = 90
        return made, piece, spot

    def test_a_fighter_strikes_three_times_in_two_rounds(self):
        made = self.make([BOAR])
        bram, boar = piece_of(made, "Bram"), made.monsters[0]
        bram.body.character["level"] = 7
        self.assertEqual([attacks_per_round(bram.body, boar.body, odd) for odd in (True, False)], [2, 1])
        bram.body.character["level"] = 6
        self.assertEqual(attacks_per_round(bram.body, boar.body, True), 1)

    def test_ice_storm_has_no_saving_throw(self):
        made, ilyen, spot = self.scene([BOAR], "Ilyen", "ice storm", (4, 1))
        with patch.object(rules, "roll", return_value=20), patch.object(made, "saves", side_effect=AssertionError):
            spells.cast(made, ilyen, "ice storm", spot)
        if made.pending:
            made.land(made.pending)
        self.assertEqual(made.monsters[0].body.hp, 70)

    def test_a_cone_gets_wider_and_burns_friends(self):
        made, ilyen, spot = self.scene([BOAR], "Ilyen", "cone of cold", (4, 4), Bram=(4, 3))
        covered = spells.squares(made, ilyen, "cone of cold", spot)
        self.assertNotIn((4, 5), covered)
        self.assertTrue(all(y < 5 for _, y in covered))
        self.assertGreater(len([1 for _, y in covered if y == 1]), len([1 for _, y in covered if y == 4]))
        self.assertEqual({one.name for one in spells.touched(made, ilyen, "cone of cold", spot)}, {"Bram", made.monsters[0].name})
        with patch.object(rules, "roll", return_value=2), patch.object(made, "saves", return_value=True):
            spells.cast(made, ilyen, "cone of cold", spot)
        if made.pending:
            made.land(made.pending)
        self.assertEqual(made.monsters[0].body.hp, 90 - 27 // 2)

    def test_fear_makes_the_living_run_and_not_the_dead(self):
        made, ilyen, spot = self.scene([BOAR], "Ilyen", "fear", (4, 4))
        with patch.object(made, "saves", return_value=False):
            spells.cast(made, ilyen, "fear", spot)
        self.assertTrue(made.monsters[0].fleeing and "turned" in made.monsters[0].effects)
        self.assertEqual(spells.spoiled(made.monsters[0]), [])               # dispel magic doesn't end it by mistake
        made, ilyen, spot = self.scene([RISEN], "Ilyen", "fear", (4, 4))
        self.assertEqual(spells.touched(made, ilyen, "fear", spot), [])

    def test_hold_monster_takes_beasts_too(self):
        made, ilyen, spot = self.scene([BOAR], "Ilyen", "hold monster", (4, 1))
        self.assertEqual(spells.touched(made, ilyen, "hold monster", spot), made.monsters)
        with patch.object(made, "saves", return_value=False):
            spells.cast(made, ilyen, "hold monster", spot)
        self.assertTrue(made.monsters[0].helpless)

    def test_better_healing(self):
        made, dorra, _ = self.scene([BOAR], "Dorra", "cure critical wounds", None, Bram=(0, 4), Dorra=(0, 5))
        bram = piece_of(made, "Bram").body.character
        bram["max_hit_points"], bram["hit_points"] = 60, 10
        with patch.object(rules, "roll", return_value=20), patch.object(rules, "percent", return_value=False):
            spells.cast(made, dorra, "cure critical wounds", (0, 4))
        self.assertEqual(bram["hit_points"], 30)
        healer = dorra.body.character
        healer["spells_prepared"] = ["cure serious wounds"]
        self.assertIn("back", spells.heal_outside(healer, bram))
        self.assertEqual(healer["spells_prepared"], [])

    def test_circle(self):
        made, dorra, _ = self.scene([BOAR], "Dorra", "protective circle", None, Bram=(0, 4), Dorra=(0, 5), Pip=(1, 5))
        with patch.object(rules, "percent", return_value=False):
            spells.cast(made, dorra, "protective circle", dorra.at)
        self.assertEqual({one.name for one in made.heroes if "protection from evil" in one.effects}, {"Bram", "Dorra", "Pip"})

    def test_nobody_turns_the_prior(self):
        made = self.make([("drowned prior", "risen", 4, 1)])
        dorra = piece_of(made, "Dorra")
        made.active = dorra
        dorra.body.character["level"] = 10
        self.assertIn("come on", turning.turn(made, dorra))
        self.assertEqual(MONSTERS["drowned prior"].undead, 99)


if __name__ == "__main__":
    unittest.main()
