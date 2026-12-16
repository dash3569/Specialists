"""The Grenn caves: archers, scouts who run for help, scouting ahead, and talking at the ledge."""
import random
import unittest
from unittest.mock import patch

import adventure
import cave_art
import party
import rules_tables as rules
from adventure import Adventure
from battle import Battle
from creatures import inhabitants, residents
from explore import Explore
from fight_screen import FightScreen
from grenn_caves import GRENN_CAVES
from test_explore import FakeWindow

HALL = "the captain's hall"


class Grenn(unittest.TestCase):
    def setUp(self):
        random.seed(3)
        self.window, self.game = FakeWindow(), Adventure(party.ready_made())
        self.screen = Explore(self.game, GRENN_CAVES, None, None)
        self.cave = self.screen.cave
        self.window.show(self.screen)

    def press(self, *names):
        for name in names:
            self.screen.key(self.window, name)
            self.window.wait()

    def walk_in(self):
        self.press("up", "up", "up")

    # ---------- talking ----------
    def test_the_ledge_talks_first_and_pays_once(self):
        self.walk_in()
        self.assertIs(self.window.screen, self.screen)
        self.assertTrue(self.screen.asking)
        self.press("up")                                         # no walking past them
        self.assertTrue(self.screen.asking)
        self.press("t")
        self.assertEqual((self.game.loot, self.screen.asking, self.cave.at), (0, None, (14, 15)))
        self.game.broken.add("The Gnawer Warrens")
        for gold in (adventure.GRENN_PAY, adventure.GRENN_PAY):
            self.press("up", "t")
            self.assertEqual(self.game.loot, gold)

    def test_after_a_fight_they_never_talk_again(self):
        self.walk_in()
        self.press("f")
        self.assertIsInstance(self.window.screen, FightScreen)
        self.game.back_to_town()
        self.assertFalse(self.screen.will_talk("the ledge"))

    # ---------- the alarm ----------
    def test_a_scout_who_gets_away_brings_two_more(self):
        self.assertEqual(self.cave.present(HALL), [0, 1, 2])
        self.assertEqual(len(inhabitants(GRENN_CAVES, (), None, self.cave.away)), len(inhabitants(GRENN_CAVES)) - 2)
        self.assertEqual(len(Battle.in_room(self.cave, HALL, (6, 6), self.game.heroes).monsters), 3)
        battle = Battle.in_room(self.cave, "the ledge", (14, 15), self.game.heroes)
        battle.begin()
        scout = next(piece for piece in battle.monsters if piece.body.kind.runner)
        self.assertTrue(scout.fleeing)
        scout.at = next(iter(battle.exits))
        battle.leave(scout)
        self.assertEqual(len(self.game.warned(self.cave, battle)), 1)
        self.assertEqual(self.game.warned(self.cave, battle), [])           # said once
        self.assertEqual(self.cave.present(HALL), [0, 1, 2, 3, 4])
        self.assertEqual(len(Battle.in_room(self.cave, HALL, (6, 6), self.game.heroes).monsters), 5)

    def test_everybody_has_a_place_and_numbers(self):
        for group in GRENN_CAVES.groups:
            people = residents(GRENN_CAVES, group.room)
            self.assertEqual(sum(kind == group.kind for kind, *_ in people), group.count, group)
            for _, _, x, y in people:
                self.assertEqual(GRENN_CAVES.room_at(int(x), int(y)).name, group.room)

    # ---------- bows ----------
    def battle(self):
        battle = Battle.in_room(self.cave, "the bow-maker's cave", (5, 12), self.game.heroes)
        battle.begin()
        battle.turn, battle.pending, battle.tied = "monsters", [], False
        for piece in battle.monsters:
            piece.done, piece.swings, piece.steps, piece.fleeing = False, 0, 3, False
        return battle

    def test_archers_stand_and_shoot_until_somebody_is_beside_them(self):
        battle = self.battle()
        archer = battle.monsters[0]
        piece, way, _ = battle.monster_moves()
        self.assertEqual((piece, way), (archer, []))
        with patch.object(rules, "roll", lambda dice: {"d20": 19}.get(dice, 5)):
            target, blow = battle.monster_strikes(piece)
        self.assertGreater(blow.damage, 0)
        self.assertNotIn(target.at, battle.steps_from(archer.at))
        hero = battle.heroes[0]
        hero.at, archer.done = battle.steps_from(archer.at)[0], False
        self.assertEqual(battle.targets(archer), [hero])

    def test_magic_shield_is_better_against_arrows(self):
        self.assertLess(rules.SPELL_NUMBERS["shield"]["against_arrows"], rules.SPELL_NUMBERS["shield"]["armour_class"])

    # ---------- scouting ----------
    def look_ahead(self, rolled):
        self.cave.at = (14, 16)
        self.screen.stand()
        self.assertEqual(self.cave.lived_in()[0], "the ledge")
        with patch.object(rules, "roll", lambda dice: rolled if dice == "1d100" else 4):
            self.press("t")

    def test_a_quiet_thief_means_surprise(self):
        self.look_ahead(1)
        self.assertIn("2 grenn raiders and 1 grenn scout", self.screen.story[1])
        self.press("up", "up")
        battle = self.window.screen.battle
        battle.begin()
        self.assertTrue(battle.scouted and all(piece.unaware for piece in battle.monsters))

    def test_a_warned_captain_is_not_surprised(self):
        self.cave.raise_alarm()
        self.cave.opened.add((6, 6))
        self.cave.at, self.cave.facing = (6, 7), 0
        self.screen.stand()
        with patch.object(rules, "roll", lambda dice: 1):
            self.press("t")
        self.assertIn("waiting for you", self.screen.story[1])
        self.assertEqual(self.cave.scouted, set())

    def test_a_thief_who_is_heard_is_alone_for_a_round(self):
        self.look_ahead(99)
        battle = self.window.screen.battle
        battle.begin()
        self.assertEqual((battle.alone.name, self.cave.at), ("Pip", (14, 14)))
        while battle.turn == "monsters" and battle.round == 1:
            battle.finish(next(piece for piece in battle.monsters if not piece.done))
        if battle.round == 1:
            self.assertEqual([piece for piece in battle.heroes if not piece.done], [battle.alone])

    # ---------- the look ----------
    def test_a_high_roof_and_doors_under_it(self):
        painter = cave_art.Painter(GRENN_CAVES.roof, GRENN_CAVES.stone)
        for x, y, turn in ((14.5, 9.5, 0), (14.5, 9.5, 1), (6.5, 9.5, 0), (6.5, 8.5, .4), (5.5, 10.5, 2), (14.5, 15.5, 2)):
            rows = painter.paint(self.cave.looks_like, x, y, turn, 0, self.screen.figures)
            self.assertEqual((len(rows), {len(row) for row in rows}), (cave_art.HEIGHT, {cave_art.WIDTH}))


if __name__ == "__main__":
    unittest.main()
