"""The Tusk hall: large enemies, and who lives there."""
import random
import unittest
from unittest.mock import patch

import fight
import party
import rules_tables as rules
import spells
import wandering
from adventure import Adventure
from battle import Battle
from creatures import SIZES, inhabitants, portrait, residents
from level import JAMMED, LOCKED, SECRET
from tusk_hall import TUSK_HALL

BRUTE = "tusk brute"


class Tusks(unittest.TestCase):
    def setUp(self):
        random.seed(8)
        self.game = Adventure(party.ready_made())
        self.cave = self.game.enter(TUSK_HALL)
        self.bram, self.dorra, self.ilyen, self.pip = map(fight.Hero, self.game.heroes)

    def test_everybody_has_a_place_and_numbers(self):
        for group in TUSK_HALL.groups:
            people = residents(TUSK_HALL, group.room)
            self.assertEqual(sum(kind == group.kind for kind, *_ in people), group.count, group)
            for _, role, x, y in people:
                self.assertEqual(TUSK_HALL.room_at(int(x), int(y)).name, group.room)
                self.assertTrue(portrait(role).rows and role in SIZES)
        self.assertEqual(len(inhabitants(TUSK_HALL)), sum(group.count for group in TUSK_HALL.groups))

    def test_they_fit_under_the_roof(self):
        self.assertGreater(TUSK_HALL.roof, max(SIZES[role] for role in ("tusk warlord", "tusk club")) + .5)

    def test_only_a_lockpick_opens_the_back_way(self):
        rooms = {room.name for spot in TUSK_HALL.reach(shut=JAMMED + LOCKED + SECRET) if (room := TUSK_HALL.room_at(*spot))}
        self.assertEqual(set(TUSK_HALL.rooms) - rooms, {"the store"})

    def test_weapons_do_their_other_damage(self):
        self.bram.character.give_weapon("two-handed sword", in_hand=True)
        for name, dice in (("gnawer", "1d10"), (BRUTE, "3d6")):
            foe = fight.Monster(name)
            with patch.object(rules, "roll", side_effect=[20, 5]) as roll:
                fight.strike(self.bram, foe)
            self.assertEqual(roll.call_args_list[1].args, (dice,))

    def brute(self):
        with patch.object(rules, "monster_hit_points", return_value=15):
            return fight.Monster(BRUTE)

    def test_dwarves_are_hard_to_hit_for_giants(self):
        for hero, change in ((self.bram, 0), (self.dorra, -4)):
            with patch.object(rules, "roll", return_value=1):
                self.assertEqual(fight.strike(self.brute(), hero).bonus, change)

    def test_giants_cannot_be_held(self):
        battle = Battle.in_room(self.cave, "the sleeping pit", (22, 8), self.game.heroes)
        everywhere = {spot for spot in battle.squares}
        with patch.object(spells, "squares", return_value=everywhere):
            self.assertEqual(spells.touched(battle, battle.heroes[1], "hold person", (44, 10)), [])

    def test_the_boar_walks_about_until_it_is_dead(self):
        boar = next(one for one in TUSK_HALL.wandering if one.kind == "cave-boar")
        self.cave.at = (13, 11)
        with patch.object(wandering, "choices", return_value=[boar]):
            band = wandering.turn_up(self.cave)
        self.assertEqual(band.members, [(0, "boar")])
        battle = wandering.fight(self.cave, band, self.game.heroes)
        beast = battle.monsters[0]
        battle.begin()
        battle.tied = False
        battle.land([fight.Harm(beast.body, 99)])
        self.assertEqual(battle.winner, "heroes")
        self.game.after_wandering(self.cave, band, battle)
        self.assertIn("the boar's pen", self.cave.beaten)
        self.assertNotIn(boar, wandering.choices(self.cave))

    def test_the_warlord_teaches_the_fourth_level(self):
        for hero in self.game.heroes:
            hero["experience"] = rules.XP_FOR_LEVEL[hero["class"]][2]
        battle = Battle.in_room(self.cave, "the warlord's seat", (13, 6), self.game.heroes)
        battle.begin()
        battle.tied = False
        battle.land([fight.Harm(foe.body, 99) for foe in battle.monsters])
        words = " ".join(self.game.after_fight(self.cave, "the warlord's seat", battle, (13, 6)))
        self.assertIn("level 4", words)
        self.assertEqual(len(self.game.ready_to_rise()), 4)


if __name__ == "__main__":
    unittest.main()
