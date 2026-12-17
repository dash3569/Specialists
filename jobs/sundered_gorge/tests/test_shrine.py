"""The upper shrine: traps, and the cleric who turns the dead."""
import random
import unittest
from unittest.mock import patch

import party
import rules_tables as rules
import saving
import traps
import turning
import wilds
from adventure import Adventure
from battle import Battle
from explore import Explore
from fight import Hero, Monster, Strike
from fight_screen import FightScreen
from level import JAMMED, LOCKED, SECRET
from lairs import level_called
from shrine import CANDLES, CRYPTS, DROWNED_LEVEL, LAKE, LANTERN, LETTERS, SLUICE, FOOT_STAIRS, HALL, UPPER_STAIRS, WELL, READING, STAIRS, UPPER_SHRINE as LAIR, WAX
from test_explore import FakeWindow
from wilds_screen import Wilds

TRIP, STONE, SPEAR = (6, 15), (7, 3), (20, 3)


def rolls(*numbers):
    """The next dice fall like this."""
    return patch.object(rules, "roll", side_effect=list(numbers))


class Map(unittest.TestCase):
    def rooms(self, **how):
        return {room.name for spot in LAIR.reach(**how) if (room := LAIR.room_at(*spot))}

    def test_only_the_store_needs_a_thief(self):
        self.assertEqual(set(LAIR.rooms) - self.rooms(shut=JAMMED + LOCKED + SECRET), {WAX})

    def test_there_is_a_secret_way_past_the_warden(self):
        hall = {spot for spot in LAIR.reach(shut="") if (room := LAIR.room_at(*spot)) and room.name == HALL}
        self.assertNotIn(STAIRS, self.rooms(without=hall))
        self.assertIn(STAIRS, self.rooms(without=hall, shut=""))

    def test_the_reading_room_has_a_way_without_a_trap(self):
        self.assertIn(READING, self.rooms(without={SPEAR}))


class Crypts(unittest.TestCase):
    def test_the_map(self):
        self.assertIs(level_called(CRYPTS.name), CRYPTS)
        for a, b in ((LAIR, CRYPTS), (CRYPTS, LAIR)):
            for spot, (name, there, _, _) in a.stairs.items():
                self.assertEqual((a.tile(*spot), name in (b.name, "The Drowned Level")), (".", True))
        inside = {room.name for spot in CRYPTS.reach(FOOT_STAIRS, shut=SECRET + LOCKED) if (room := CRYPTS.room_at(*spot))}
        self.assertEqual(inside, set(CRYPTS.rooms))
        self.assertNotIn(CRYPTS.start, CRYPTS.reach(FOOT_STAIRS))          # the old gate has to be found
        beside = {spot for spot in CRYPTS.reach(FOOT_STAIRS) if spot not in ((13, 10),)}
        self.assertIn(WELL, {room.name for spot in CRYPTS.reach(FOOT_STAIRS, without={(13, 10)}) if (room := CRYPTS.room_at(*spot))})
        self.assertTrue(beside and CANDLES in inside)

    def test_the_stairs_and_the_way_home(self):
        window, game, out = FakeWindow(), Adventure(party.ready_made()), []
        screen = Explore(game, LAIR, None, None, outside=out.append)
        window.show(screen)
        screen.window = window
        screen.cave.at, screen.cave.steps = UPPER_STAIRS, 70
        screen.key(window, "g")
        window.wait()
        below = window.screen
        self.assertEqual((below.cave.level, below.cave.at, below.cave.steps), (CRYPTS, FOOT_STAIRS, 70))
        below.key(window, "g")
        window.wait()
        self.assertEqual((window.screen.cave.level, window.screen.cave.at), (LAIR, UPPER_STAIRS))
        below.cave.at, below.cave.facing = CRYPTS.start, 2
        below.walk("up")
        self.assertEqual(out, [below.cave])

    def test_the_old_gate_is_kept(self):
        game = Adventure(party.ready_made())
        game.place, game.done = wilds.GORGE, {"back gate"}
        screen = Wilds(game, None, None)
        self.assertIn("back gate", [button.name for button in screen.buttons()])
        game.done.clear()
        self.assertNotIn("back gate", [button.name for button in screen.buttons()])
        screen.window = FakeWindow()
        screen.come_out(game.enter(CRYPTS))
        self.assertIn("back gate", game.done)


class Drowned(unittest.TestCase):
    def setUp(self):
        random.seed(5)
        self.window, self.game = FakeWindow(), Adventure(party.ready_made())
        self.screen = Explore(self.game, DROWNED_LEVEL, None, None, stairs=(DROWNED_LEVEL.start, 2, 9))
        self.window.show(self.screen)
        self.screen.window = self.window
        self.cave = self.screen.cave

    def test_the_wheel_lets_the_water_out(self):
        self.cave.at = (12, 4)
        self.assertEqual(self.cave.step(), "deep")
        self.assertEqual(self.cave.at, (12, 4))
        self.cave.at = DROWNED_LEVEL.wheel
        self.assertEqual(DROWNED_LEVEL.room_at(*self.cave.at).name, SLUICE)
        self.screen.key(self.window, "g")
        self.assertTrue(self.cave.drained)
        self.cave.at = (12, 4)
        self.assertEqual(self.cave.step(), "moved")
        again = saving.from_record(saving.to_record(self.game)).caves[DROWNED_LEVEL.name]
        self.assertTrue(again.drained)

    def test_everything_below_lies_behind_the_water(self):
        dry = {room.name for spot in DROWNED_LEVEL.reach(shut="~") if (room := DROWNED_LEVEL.room_at(*spot))}
        self.assertIn(SLUICE, dry)
        self.assertNotIn(LANTERN, dry)
        self.assertIn(LANTERN, {room.name for spot in DROWNED_LEVEL.reach() if (room := DROWNED_LEVEL.room_at(*spot))})

    def test_there_is_no_daylight_down_here(self):
        self.assertIsNone(self.cave.outside())
        self.cave.facing = 0
        self.assertEqual(self.cave.step(), "rock")

    def test_a_fight_in_a_huge_room_uses_the_part_near_the_party(self):
        made = Battle.in_room(self.cave, LAKE, (21, 11), self.game.heroes)
        xs = [x for x, _ in made.squares]
        self.assertEqual((min(xs), max(xs)), (20, 45))
        self.assertTrue(all(piece.at in made.squares for piece in made.monsters + made.heroes))
        self.assertTrue(set(made.exits) <= made.squares)

    def test_the_letters(self):
        words = self.game.pick_up(self.cave, LANTERN)
        self.assertIn(LETTERS, self.game.done)
        self.assertTrue(any("inside the walls" in line for line in words))

    def battle(self):
        self.cave.at = (13, 13)
        made = Battle.in_room(self.cave, LANTERN, (13, 12), self.game.heroes)
        made.begin()
        keeper = next(one for one in made.monsters if one.body.kind.casts)
        for piece in made.monsters:
            piece.done = piece is not keeper
        for n, hero in enumerate(made.heroes):
            hero.at, hero.effects = (26 + n % 2, 29 + n // 2), {}
        keeper.at, keeper.hurt, keeper.steps, keeper.swings = (26, 33), False, 3, 0
        made.turn, made.tied, made.coming = "monsters", False, ["heroes"]
        return made, keeper

    def test_the_keeper_says_stand_still(self):
        battle, keeper = self.battle()
        with patch.object(battle, "saves", lambda *a: False):
            self.assertEqual(battle.monster_moves(), (keeper, [], []))
            self.assertIsNone(battle.monster_strikes(keeper))
        self.assertEqual(sum(hero.helpless for hero in battle.heroes), rules.SPELL_NUMBERS["hold person"]["most"])
        self.assertIn("can't move", battle.spoken)
        self.assertEqual(keeper.spells_left, rules.KEEPER_SPELLS - 1)

    def test_wounding_the_keeper_stops_the_spell(self):
        battle, keeper = self.battle()
        keeper.hurt = True
        self.assertIsNone(battle.spell_spot(keeper))
        keeper.hurt, keeper.spells_left = False, 0
        self.assertIsNone(battle.spell_spot(keeper))


class Traps(unittest.TestCase):
    def setUp(self):
        random.seed(3)
        self.window, self.game = FakeWindow(), Adventure(party.ready_made())
        for hero in self.game.heroes:
            hero["hit_points"] = hero["max_hit_points"] = 30
            hero["hit_points_by_level"] = [30]
        self.screen = Explore(self.game, LAIR, lambda carried: setattr(self, "home", carried), None)
        self.screen.window = self.window
        self.window.show(self.screen)
        self.cave, self.home = self.screen.cave, None
        self.cave.beaten.update(LAIR.rooms)
        self.cave.at, self.cave.facing = (7, 15), 3
        self.screen.stand()

    def press(self, name):
        with patch.object(rules, "WANDER_UP_TO", 0):
            self.screen.key(self.window, name)
            self.window.wait()

    def health(self):
        return [hero["hit_points"] for hero in self.game.heroes]

    def test_a_thief_sees_it_in_time(self):
        with patch.object(rules, "TRAP_BONUS", 95), patch.object(rules, "percent", lambda chance: True):
            self.press("up")
        self.assertEqual((self.cave.at, self.cave.traps_known), ((7, 15), {TRIP}))
        self.press("up")                                     # and nobody walks into it by mistake
        self.assertEqual(self.cave.at, (7, 15))
        self.assertEqual(self.health(), [30] * 4)

    def test_an_unseen_one_hurts_everybody_once(self):
        with patch.object(rules, "percent", lambda chance: False):
            self.press("up")
        self.assertEqual(self.cave.at, TRIP)
        self.assertTrue(all(left < 30 for left in self.health()))
        before = self.health()
        self.press("down")
        self.press("up")
        self.assertEqual(self.health(), before)

    def test_a_party_that_falls_is_carried_home(self):
        for hero in self.game.heroes:
            hero["hit_points"] = 1
        with patch.object(rules, "percent", lambda chance: False):
            self.press("up")
        self.assertIs(self.home, True)
        self.assertTrue(all(hero["condition"] == "alive" for hero in self.game.heroes))

    def test_disarming(self):
        self.cave.traps_known.add(TRIP)
        with rolls(1):
            self.assertEqual(traps.disarm(self.cave, self.game.heroes)[3], "done")
        self.assertIsNone(traps.ahead(self.cave))
        self.press("up")
        self.assertEqual((self.cave.at, self.health()), (TRIP, [30] * 4))

    def test_a_bad_slip_sets_it_off(self):
        self.cave.traps_known.add(TRIP)
        needs = traps.chance(traps.thief(self.game.heroes))
        with rolls(needs + 1):
            self.assertEqual(traps.disarm(self.cave, self.game.heroes)[3], "fails")
        self.assertIsNotNone(traps.ahead(self.cave))
        with patch.object(rules, "TRAP_SLIP", 0), patch.object(rules, "thief_skill", lambda *a: 1), \
                rolls(100, *[4, 20] * 4):
            self.assertEqual(traps.disarm(self.cave, self.game.heroes)[3], "sprung")
        self.assertEqual(self.health(), [28] * 4)            # 4, and half of it saved

    def test_edging_past_and_the_rope(self):
        self.cave.traps_known.add(TRIP)
        self.game.heroes[0].give_item("rope")
        with_one = traps.careful(self.game.heroes)[1]
        for hero in self.game.heroes:
            hero["items"] = [item for item in hero["items"] if item["name"] != "rope"]
        self.assertEqual(with_one, min(19, traps.careful(self.game.heroes)[1] + rules.ROPE_BONUS))
        with patch.object(traps.rules, "roll", lambda dice: 1):
            self.press("e")
        self.assertEqual((self.cave.at, self.health()), (TRIP, [30] * 4))
        self.assertIsNotNone(traps.armed(self.cave, TRIP))

    def test_luring_somebody_in(self):
        self.cave.traps_known.add(TRIP)
        self.cave.beaten.clear()
        with patch.object(rules, "TRAP_ON_MONSTERS", 50):
            band, battle, words = traps.lure(self.cave, self.game.heroes)
        self.assertEqual(battle.winner, "heroes")
        self.assertEqual(len(battle.beaten), len(band.members))
        self.assertIsNone(traps.ahead(self.cave))
        self.assertTrue(self.game.after_wandering(self.cave, band, battle))

    def test_those_it_leaves_standing_are_surprised(self):
        self.cave.traps_known.add(TRIP)
        self.cave.beaten.clear()
        with patch.object(rules, "TRAP_ON_MONSTERS", 0):
            self.press("l")
        self.assertIsInstance(self.window.screen, FightScreen)
        self.assertTrue(self.window.screen.battle.scouted)

    def test_it_is_in_the_saved_game(self):
        self.cave.traps_known.add(TRIP)
        self.cave.traps_gone.add(STONE)
        again = saving.from_record(saving.to_record(self.game)).caves[LAIR.name]
        self.assertEqual((again.traps_known, again.traps_gone), ({TRIP}, {STONE}))


class Turning(unittest.TestCase):
    def battle(self, *kinds, level=5, exits=True):
        random.seed(2)
        heroes = party.ready_made()
        self.cleric = next(hero for hero in heroes if hero["class"] == "cleric")
        self.cleric["level"] = level
        squares = {(x, y) for x in range(12) for y in range(8)}
        foes = [(kind, "risen", 2 + n, 1) for n, kind in enumerate(kinds)]
        made = Battle(heroes, foes, squares, [(5, 7), (6, 7), (5, 6), (6, 6)], exits={(0, 0): ((0, -1), (0, -1))} if exits else {})
        made.begin()
        made.turn, made.tied, made.coming = "heroes", False, ["monsters"]
        for piece in made.heroes:
            piece.done, piece.steps = False, 4
        piece = next(one for one in made.heroes if one.body.character is self.cleric)
        made.active = piece
        return made, piece

    def test_only_a_cleric_only_the_dead_only_once(self):
        battle, cleric = self.battle("risen", "risen")
        fighter = next(one for one in battle.heroes if one is not cleric)
        self.assertIn("Only a cleric", turning.why_not(battle, fighter))
        self.assertIsNone(turning.why_not(battle, cleric))
        turning.turn(battle, cleric)
        self.assertIn("tried", turning.why_not(battle, cleric))
        battle, cleric = self.battle("acolyte")
        self.assertIn("no risen dead", turning.why_not(battle, cleric))

    def test_they_run_and_do_not_strike(self):
        for exits in (True, False):
            battle, cleric = self.battle("risen", "risen", exits=exits)
            turning.turn(battle, cleric)
            self.assertTrue(all("turned" in foe.effects and foe.fleeing for foe in battle.monsters))
            before = [hero.body.character["hit_points"] for hero in battle.heroes]
            for piece in battle.heroes:
                piece.done = True
            battle.next_side()
            while battle.turn == "monsters":
                piece = battle.monster_moves()[0]
                self.assertIsNone(battle.monster_strikes(piece))
            self.assertEqual([hero.body.character["hit_points"] for hero in battle.heroes], before)

    def test_one_cut_down_while_backing_away_does_not_stop_the_fight(self):
        battle, cleric = self.battle("risen", "risen", exits=False)
        turning.turn(battle, cleric)
        first = battle.monsters[0]
        for piece in battle.heroes:
            piece.done = True
        first.at = (5, 5)
        first.body.hp = 1
        for piece in battle.heroes:
            for weapon in piece.body.character["weapons"]:
                weapon["in_hand"] = weapon["name"] not in rules.MISSILE_WEAPONS and not any(
                    one["in_hand"] for one in piece.body.character["weapons"] if one is not weapon)
        battle.next_side()
        with patch("battle.strike", lambda *a, **how: Strike(first.body, 20, 1, 0, 9, 1, 0)):
            while battle.turn == "monsters":
                battle.monster_strikes(battle.monster_moves()[0])
        self.assertNotIn(first, battle.monsters)

    def test_they_come_back(self):
        battle, cleric = self.battle("risen", exits=False)
        turning.turn(battle, cleric)
        foe = battle.monsters[0]
        foe.effects["turned"] = 1
        battle.new_round()
        self.assertFalse(foe.fleeing)

    def test_at_level_six_the_weak_ones_fall_to_dust(self):
        battle, cleric = self.battle("risen", "risen guard", level=6)
        self.assertIn("dust", turning.turn(battle, cleric))
        self.assertEqual((battle.winner, len(battle.beaten)), ("heroes", 2))

    def test_a_young_cleric_can_fail(self):
        battle, cleric = self.battle("risen pilgrim", level=1)
        with patch.object(rules, "roll", return_value=2):
            self.assertIn("come on", turning.turn(battle, cleric))
        self.assertFalse(battle.monsters[0].fleeing)

    def test_the_dead_keep_their_nerve(self):
        battle, _ = self.battle("risen", "risen")
        battle.monsters[0].body.hp, battle.band = 1, 8
        with patch.object(battle, "nerve_breaks", side_effect=AssertionError):
            battle.test_nerve()
        self.assertTrue(Monster("risen").standing and Hero(self.cleric).standing)


if __name__ == "__main__":
    unittest.main()
