"""Fights on the grid, without a window."""
import random
import unittest
from unittest.mock import patch

import battle
import fight
import party
import spells
import tactics
import rules_tables as rules
from adventure import Adventure, Cave
from battle import Battle, far
from creatures import inhabitants, residents
from explore import Explore
from fight_screen import FightScreen
from level import DOOR, JAMMED, LOCKED, SECRET
from test_explore import FakeWindow
from warrens import WARRENS

ROOM = {(x, y) for x in range(8) for y in range(8)}


def piece_of(fight_now, name):
    return next(piece for piece in fight_now.heroes if piece.name == name)


class Grid(unittest.TestCase):
    def make(self, foes=(("gnawer", "knife", 4, 1),), order=(6, 1), squares=ROOM, **more):
        """Bram, Dorra, Ilyen and Pip against some foes, with nobody surprised. order: the two sides' dice."""
        self.party = party.ready_made()
        made = Battle(self.party, foes, squares, [(3, 6), (4, 6), (3, 7), (4, 7)], **more)
        with patch.object(rules, "roll", side_effect=[6, 6, *order]):
            made.begin()
        return made

    def put(self, fight_now, **places):
        for name, at in places.items():
            piece_of(fight_now, name).at = at

    def hit(self, fight_now, piece, target, die=20, damage=1):
        with patch.object(rules, "roll", side_effect=[die, damage]):
            return fight_now.attack(piece, target)


class OnTheGrid(Grid):
    def test_the_front_two_stand_in_front_and_foes_keep_apart(self):
        made = self.make([("gnawer", "knife", 3, 6)] * 4)
        self.assertEqual({piece_of(made, "Bram").at, piece_of(made, "Dorra").at}, {(3, 6), (4, 6)})
        spots = [piece.at for piece in made.heroes + made.monsters]
        self.assertEqual(len(set(spots)), 8)
        self.assertTrue(all(far(m.at, h.at) >= battle.APART for m in made.monsters for h in made.heroes))

    def test_steps_come_from_the_move_rate(self):
        made = self.make()
        self.assertEqual([piece.steps for piece in made.heroes], [3, 3, 4, 3])
        self.assertEqual(max(map(len, made.ways(piece_of(made, "Ilyen")).values())), 4)

    def test_rocks_and_enemies_block_but_friends_do_not(self):
        lane = {(0, y) for y in range(8)}
        made = self.make([("gnawer", "knife", 0, 0)], squares=ROOM)
        made.squares = lane
        self.put(made, Bram=(0, 7), Dorra=(0, 6), Ilyen=(7, 7), Pip=(7, 6))
        made.monsters[0].at = (0, 4)
        self.assertEqual(set(made.ways(piece_of(made, "Bram"))), {(0, 5)})
        made.squares = {(0, 0), (1, 1), (1, 0)}
        self.assertNotIn((1, 1), made.steps_from((0, 0)))          # no squeezing past a corner

    def test_walk_then_attack_ends_the_turn(self):
        made = self.make()
        bram, foe = piece_of(made, "Bram"), made.monsters[0]
        foe.body.hp, foe.at = 9, (4, 2)
        way = made.way_to(bram, foe)
        self.assertLessEqual(len(way), 3)
        made.walk(bram, way)
        self.hit(made, bram, foe)
        self.assertTrue(bram.done)
        self.assertIsNot(made.active, bram)
        self.assertEqual((foe.foe, foe.body.hp), (bram, 7))         # 1 and 1 for strength

    def test_low_roof_and_goblin_kind(self):
        bonus = {}
        for low in (False, True):
            made = self.make(low_roof=low)
            foe = made.monsters[0]
            foe.body.hp = 99
            self.put(made, Bram=(3, 1), Dorra=(5, 1), Ilyen=(3, 0), Pip=(4, 0))
            for piece in made.heroes:
                foe.foe = None
                bonus[piece.name, low] = self.hit(made, piece, foe).bonus
        self.assertEqual([bonus[name, False] for name in ("Bram", "Dorra", "Ilyen", "Pip")], [1, 1, 0, 0])
        self.assertEqual([bonus[name, True] for name in ("Bram", "Dorra", "Ilyen", "Pip")], [0, 1, -1, 0])
        made = self.make([("giant rat", "rat", 4, 1)])
        self.put(made, Dorra=(5, 1))
        self.assertEqual(self.hit(made, piece_of(made, "Dorra"), made.monsters[0]).bonus, 0)

    def test_backstab_needs_somebody_to_hold_the_target(self):
        made = self.make()
        bram, pip, foe = piece_of(made, "Bram"), piece_of(made, "Pip"), made.monsters[0]
        foe.body.hp = 99
        self.put(made, Bram=(4, 2), Pip=(4, 0))
        self.assertFalse(made.behind(foe, pip.at, pip))             # it would turn round
        self.hit(made, bram, foe)
        self.assertTrue(made.behind(foe, pip.at, pip))
        self.assertFalse(made.behind(foe, (3, 1), pip))             # beside it is not behind it
        blow = self.hit(made, pip, foe)
        self.assertEqual((blow.multiplier, blow.bonus), (2, 4))
        self.assertIs(foe.foe, bram)

    def test_the_thief_walks_round_the_back(self):
        made = self.make()
        bram, pip, foe = piece_of(made, "Bram"), piece_of(made, "Pip"), made.monsters[0]
        foe.body.hp = 99
        self.put(made, Bram=(4, 2), Pip=(6, 2))
        self.hit(made, bram, foe)
        self.assertTrue(made.behind(foe, made.way_to(pip, foe)[-1], pip))

    def test_shooting(self):
        made = self.make()
        pip, foe = piece_of(made, "Pip"), made.monsters[0]
        self.assertEqual(made.swap(pip), "sling")
        self.assertIsNone(made.why_not(pip, foe))
        foe.at = (5, 6)
        self.assertIn("too close", made.why_not(pip, foe))
        foe.at = (4, 1)
        made.squares = ROOM - {(4, 4)}
        self.assertIn("can't see", made.why_not(pip, foe))
        self.assertEqual(made.swap(pip), "short sword")
        self.assertEqual(sum(weapon["in_hand"] for weapon in pip.body.character["weapons"]), 1)

    def test_everyone_but_the_cleric_can_shoot_or_throw(self):
        made = self.make()
        foe = made.monsters[0]
        foe.body.hp = 99
        for name, weapon, shots in (("Bram", "short bow", 2), ("Ilyen", "dart (thrown)", 3), ("Pip", "sling", 1)):
            piece = piece_of(made, name)
            self.assertEqual(made.next_weapon(piece)["name"], weapon)
            self.assertEqual(made.swap(piece), weapon)
            for shot in range(shots):
                self.assertFalse(piece.done)
                self.hit(made, piece, foe)
            self.assertTrue(piece.done)
            self.assertIsNone(foe.foe)                              # a shot doesn't make it turn round
        self.assertIsNone(made.next_weapon(piece_of(made, "Dorra")))

    def test_fighters_cut_down_several_weak_ones(self):
        made = self.make([("gnawer", "knife", 3, 1), ("gnawer", "knife", 4, 1), ("gnawer", "knife", 5, 1)])
        bram = piece_of(made, "Bram")
        bram.body.character["level"] = 2
        self.put(made, Bram=(4, 2))
        for foe in list(made.monsters):
            foe.body.hp = 1
        self.hit(made, bram, made.monsters[0])
        self.assertFalse(bram.done)
        self.hit(made, bram, made.monsters[0])
        self.assertTrue(bram.done)
        self.assertEqual(len(made.monsters), 1)

    def test_tied_dice_let_the_fallen_hit_back(self):
        made = self.make(order=(3, 3))
        bram, foe = piece_of(made, "Bram"), made.monsters[0]
        self.put(made, Bram=(4, 2))
        foe.body.hp = bram.body.character["hit_points"] = 1
        self.hit(made, bram, foe)
        self.assertTrue(foe.standing and made.falling(foe))
        self.assertIn("finished", made.why_not(piece_of(made, "Dorra"), foe))
        for piece in made.heroes[1:]:
            made.end(piece)
        self.assertEqual(made.turn, "monsters")
        made.monster_moves()
        with patch.object(rules, "roll", side_effect=[20, 1]):
            made.monster_strikes(foe)
        self.assertEqual((made.winner, bram.standing), ("heroes", False))

    def test_turning_away_gives_a_free_swing(self):
        made = self.make()
        pip, foe = piece_of(made, "Pip"), made.monsters[0]
        health = pip.body.character["hit_points"]
        self.put(made, Pip=(4, 2))
        made.active = pip
        ways = made.ways(pip)
        self.assertFalse(made.risk(pip, ways[3, 2]))                # still next to it
        self.assertEqual(made.risk(pip, ways[4, 3]), {foe})
        self.assertNotIn((4, 3), made.safe_ways(pip))
        with patch.object(rules, "roll", side_effect=[20, 2]):
            way, swings = made.walk_to(pip, (4, 3))
        self.assertEqual((way, pip.at, pip.body.character["hit_points"]), ([(4, 3)], (4, 3), health - 2))
        self.assertEqual(swings[0][1].bonus, rules.ATTACK_MODIFIERS["rear attack"])
        pip.at = (4, 2)
        self.assertFalse(made.risk(pip, [(4, 3)]))                  # only one a round

    def test_a_free_swing_can_stop_you(self):
        made = self.make()
        pip, foe = piece_of(made, "Pip"), made.monsters[0]
        self.put(made, Pip=(4, 2))
        made.active = pip
        pip.body.character["hit_points"] = 1
        with patch.object(rules, "roll", side_effect=[20, 2]):
            way, _ = made.walk_to(pip, (4, 3))
        self.assertEqual((way, pip.at, pip.standing, pip.done), ([], (4, 2), False, True))
        self.assertIsNot(made.active, pip)

    def test_bows_do_not_step_back_by_themselves(self):
        made = self.make()
        bram, foe = piece_of(made, "Bram"), made.monsters[0]
        self.put(made, Bram=(4, 2))
        made.swap(bram)
        self.assertIsNone(made.way_to(bram, foe))
        self.assertIn((4, 3), made.ways(bram))

    def test_bandaging(self):
        made = self.make()
        bram, dorra = piece_of(made, "Bram"), piece_of(made, "Dorra")
        bram.body.wound(bram.body.character["hit_points"])
        self.assertEqual(made.tendable(dorra), [bram])
        made.active = dorra
        self.assertTrue(made.tend(dorra, bram))
        self.assertTrue(dorra.done)
        self.assertFalse(bram.body.bleeding)

    def test_the_same_again(self):
        made = self.make()
        bram, foe = piece_of(made, "Bram"), made.monsters[0]
        self.assertIsNone(made.again(bram))
        bram.last, foe.at = ("attack", foe), (4, 2)
        self.assertEqual(made.again(bram)[:2], ("attack", foe))
        foe.at, bram.steps = (0, 0), 1
        self.assertEqual((made.again(bram)[0], len(made.again(bram)[2])), ("walk", 1))
        bram.last = ("end", None)
        self.assertEqual(made.again(bram)[0], "end")

    def test_surprise(self):
        made = Battle(party.ready_made(), [("gnawer", "knife", 4, 1)], ROOM, [(3, 6), (4, 6), (3, 7), (4, 7)])
        with patch.object(rules, "roll", side_effect=[1, 1, 3, 3, 5, 2]):
            made.begin()                                            # both: the whole first round is lost
        self.assertEqual((made.round, made.turn), (2, "heroes"))
        made = Battle(party.ready_made(), [("gnawer", "knife", 4, 1)], ROOM, [(3, 6), (4, 6), (3, 7), (4, 7)])
        with patch.object(rules, "roll", side_effect=[1, 6, 6, 1]):
            made.begin()
        self.assertEqual(made.turn, "monsters")


class Nerve(Grid):
    """Monsters that think and run, the fighter's line, and the party's retreat."""
    EXITS = {(4, 0): ((2, -1), (0, -1))}

    def test_half_down_and_a_bad_roll_makes_them_run(self):
        for die, runs in ((rules.MORALE_FLEES_UP_TO, True), (rules.MORALE_FLEES_UP_TO + 1, False)):
            made = self.make([("gnawer", "knife", x, 1) for x in (2, 4, 6)], exits=self.EXITS)
            for foe in made.monsters:
                foe.body.hp = foe.body.max_hp = 4
            with patch.object(rules, "roll", side_effect=[die]) as roll:
                made.land([fight.Harm(made.monsters[0].body, 9)])
                self.assertEqual(roll.call_count, 0)                # one of three is not half
                made.land([fight.Harm(made.monsters[0].body, 9)])
                self.assertEqual(roll.call_count, 1)
            self.assertEqual([foe.fleeing for foe in made.monsters], [runs])
            self.assertIn(f"rolled {die}", made.take_news())
            self.assertEqual(made.take_news(), "")

    def test_one_badly_hurt_tests_its_own_nerve_once(self):
        made = self.make([("gnawer chief", "chief", x, 1) for x in (2, 4, 6)], exits=self.EXITS)
        foe = made.monsters[0]
        foe.body.hp = foe.body.max_hp = 12
        with patch.object(rules, "roll", side_effect=[20]):
            made.land([fight.Harm(foe.body, 10)])
            made.land([fight.Harm(foe.body, 1)])                    # no second roll
        self.assertFalse(foe.fleeing)

    def test_the_cornered_fight_on(self):
        made = self.make([("gnawer", "knife", 3, 1), ("gnawer", "knife", 4, 1)])
        with patch.object(rules, "roll", side_effect=[]):
            made.land([fight.Harm(made.monsters[0].body, 9)])
        self.assertFalse(made.monsters[0].fleeing)

    def test_running_away_is_open_to_a_swing_and_ends_the_fight(self):
        made = self.make(order=(1, 6), exits=self.EXITS)
        foe, bram = made.monsters[0], piece_of(made, "Bram")
        foe.fleeing, foe.at, foe.body.hp = True, (4, 2), 9
        self.put(made, Bram=(4, 3), Dorra=(0, 7))
        with patch.object(rules, "roll", side_effect=[20, 1]):
            piece, way, swings = made.monster_moves()
        self.assertEqual((piece, len(way), way[-1], [one[0] for one in swings]), (foe, 2, (4, 0), [bram]))
        self.assertEqual((foe.gone, foe.body.hp, made.monsters, made.fled), (True, 7, [], [foe]))
        self.assertEqual((made.turn, made.winner, made.doors_used), ("over", "heroes", {(2, -1)}))
        self.assertIsNone(made.monster_strikes(foe))

    def test_a_swing_can_bring_down_a_runner(self):
        made = self.make([("gnawer", "knife", 4, 1), ("gnawer", "knife", 7, 1)], order=(1, 6), exits=self.EXITS)
        foe = made.monsters[0]
        foe.fleeing, foe.at, foe.body.hp = True, (4, 2), 1
        made.band = 9
        made.nerve_tested = True
        self.put(made, Bram=(4, 3))
        with patch.object(rules, "roll", side_effect=[20, 1]):
            _, way, swings = made.monster_moves()
        self.assertEqual((way, len(swings), foe.standing, foe.gone), ([], 1, False, False))
        self.assertIsNone(made.monster_strikes(foe))
        self.assertEqual((made.turn, made.monsters[0].done), ("monsters", False))       # the other one goes on

    def test_runners_show_their_backs_and_give_no_free_swings(self):
        made = self.make()
        foe, pip = made.monsters[0], piece_of(made, "Pip")
        foe.fleeing, foe.facing, foe.body.hp = True, (0, -1), 9
        self.put(made, Pip=(4, 2))
        self.assertTrue(made.behind(foe, pip.at, pip))
        self.assertFalse(made.risk(pip, [(4, 3)]))
        self.assertEqual(self.hit(made, pip, foe).bonus, rules.ATTACK_MODIFIERS["rear attack"])
        self.assertEqual(foe.facing, (0, -1))

    def test_a_blocked_runner_fights(self):
        made = self.make(order=(1, 6), exits=self.EXITS)
        foe = made.monsters[0]
        foe.fleeing = True
        made.squares = {(4, y) for y in range(8)}
        self.put(made, Bram=(4, 0), Dorra=(4, 5), Ilyen=(4, 6), Pip=(4, 7))
        self.assertEqual(made.monster_moves()[1:], ([], []))
        with patch.object(rules, "roll", side_effect=[1]):
            self.assertEqual(made.monster_strikes(foe)[0].name, "Bram")

    def test_the_fighter_holds_the_line(self):
        hall = {(x, y) for x in range(3) for y in range(8)}
        made = self.make([("gnawer", "knife", 1, 1)], order=(1, 6), squares=hall)
        foe, bram = made.monsters[0], piece_of(made, "Bram")
        self.put(made, Bram=(1, 4), Dorra=(0, 7), Ilyen=(2, 6), Pip=(1, 7))
        foe.at, foe.steps = (2, 2), 4
        self.assertNotIn((2, 5), made.ways(foe))
        self.assertIn((2, 5), made.ways(foe, held=False))
        self.assertIs(tactics.choose(made, foe)[0], bram)           # it can only get at him
        foe.fleeing = True
        self.assertIn((2, 5), made.ways(foe))                       # somebody running for their life isn't stopped
        foe.fleeing = False
        made.swap(bram)                                             # a bow holds nobody
        self.assertIn((2, 5), made.ways(foe))
        made.swap(bram)
        bram.body.character["hit_points"] = 0
        self.assertIn((2, 5), made.ways(foe))

    def test_gnawers_pick_the_weakest_and_rats_the_nearest(self):
        picks = {}
        for kind in ("gnawer", "giant rat"):
            made = self.make([(kind, "knife", 4, 1)], order=(1, 6))
            made.monsters[0].at = (4, 3)
            self.put(made, Dorra=(4, 4), Ilyen=(6, 4), Bram=(0, 7), Pip=(1, 7))
            picks[kind] = tactics.choose(made, made.monsters[0])[0].name
        self.assertEqual(picks, {"gnawer": "Ilyen", "giant rat": "Dorra"})

    def test_they_go_round_each_other(self):
        made = self.make([("gnawer", "knife", 4, 1), ("gnawer", "knife", 4, 2)], order=(1, 6))
        lane = {(4, y) for y in range(8)} | {(x, y) for x in (5, 6) for y in range(1, 6)}
        made.squares = lane
        self.put(made, Bram=(4, 5), Dorra=(4, 6), Ilyen=(4, 7), Pip=(5, 5))
        first, second = made.monsters
        first.at, second.at = (4, 4), (4, 3)
        made.squares -= {(5, 4)}
        self.assertEqual(tactics.closer(made, second)[-1][0], 6)    # the long way, not waiting behind the first

    def test_the_party_gets_away_one_by_one(self):
        made = self.make(out={(3, 7), (4, 7)})
        made.heroes[0].body.character["hit_points"] = 0             # out cold, and dragged along
        made.active = made.heroes[1]
        for hero in made.heroes[1:]:
            self.assertEqual(made.turn, "heroes")
            way, swings = made.run(hero)
            self.assertEqual((hero.gone, hero.standing, hero.at, swings), (True, False, None, []))
        self.assertEqual((made.turn, made.winner), ("over", "fled"))
        self.assertEqual(len(made.survivors()), 1)

    def test_running_past_an_enemy_gives_it_a_swing(self):
        made = self.make(out={(4, 7)})
        dorra, foe = piece_of(made, "Dorra"), made.monsters[0]
        foe.at = (5, 6)
        self.put(made, Dorra=(4, 6), Pip=(0, 7))
        made.active = dorra
        self.assertEqual(made.run_risk(dorra, made.run_way(dorra)), {foe})
        with patch.object(rules, "roll", side_effect=[1]):
            _, swings = made.run(dorra)
        self.assertEqual((len(swings), dorra.gone, made.again(piece_of(made, "Bram"))), (1, True, None))

    def test_no_way_past(self):
        made = self.make(out={(4, 0)})
        made.squares = {(4, y) for y in range(8)}
        self.put(made, Bram=(4, 3), Dorra=(4, 4), Ilyen=(4, 5), Pip=(4, 6))
        self.assertIsNone(made.run_way(piece_of(made, "Bram")))

    def test_ways_out_of_the_real_rooms(self):
        cave, found = Cave(WARRENS), {}
        for room, spot in (("the lookout", (12, 16)), ("the chief's den", (12, 5)), ("the larder", (17, 8)),
                           ("the big den", (12, 11)), ("the bone hall", (17, 3))):
            exits, out = battle.ways_out(cave, room, spot)
            found[room] = {beyond for beyond, _ in exits.values()}
            self.assertTrue(out and not out & set(exits))
            made = Battle.in_room(cave, room, spot, party.ready_made())
            self.assertLessEqual(set(exits) | out, made.squares)
        self.assertEqual(found["the lookout"], {(12, 13)})
        self.assertEqual(found["the chief's den"], {(15, 3)})       # the secret door is not given away
        self.assertEqual(found["the larder"], {(21, 10)})
        self.assertEqual(found["the big den"], {(7, 8), (17, 8), (12, 6)})
        self.assertEqual(found["the bone hall"], set())             # the only other door is jammed

    def test_who_is_left_is_remembered_until_the_party_goes_home(self):
        game = Adventure(party.ready_made())
        cave = game.enter(WARRENS)
        cave.at = (12, 15)
        made = Battle.in_room(cave, "the lookout", (12, 16), game.heroes)
        made.begin()
        made.monsters[1].body.hp = 0
        made.monsters[2].body.hp, made.monsters[2].body.max_hp = 2, 5
        made.monsters = [foe for foe in made.monsters if foe.standing]
        made.winner = "fled"
        cave.after_fight("the lookout", made, (12, 16))
        self.assertEqual((cave.at, cave.facing, cave.beaten), ((12, 16), 2, set()))
        again = Battle.in_room(cave, "the lookout", (12, 16), game.heroes)
        self.assertEqual([foe.number for foe in again.monsters], [0, 2])
        self.assertEqual((again.monsters[1].body.hp, again.monsters[1].body.max_hp), (2, 5))
        self.assertEqual(len(inhabitants(WARRENS, survivors=cave.survivors)), len(inhabitants(WARRENS)) - 1)
        game.back_to_town()
        self.assertEqual(len(Battle.in_room(cave, "the lookout", (12, 16), game.heroes).monsters), 3)


class Magic(Grid):
    def ready(self, made, name, *prepared):
        hero = piece_of(made, name)
        hero.body.character["spells_prepared"] = list(prepared)
        made.active = hero
        return hero

    def cast(self, made, hero, name, spot, *dice):
        with patch.object(rules, "roll", side_effect=dice), patch.object(rules, "percent", return_value=False):
            return spells.cast(made, hero, name, spot)

    def test_sleep_takes_the_weakest_and_one_blow_finishes_them(self):
        made = self.make([("gnawer", "knife", 3, 1), ("gnawer", "knife", 4, 1), ("gnawer chief", "chief", 5, 1)])
        a, b, chief = made.monsters
        a.body.hp, b.body.hp, chief.body.hp = 5, 2, 9
        ilyen = self.ready(made, "Ilyen", "sleep")
        self.put(made, Ilyen=(4, 4))
        self.cast(made, ilyen, "sleep", (4, 1), 1, 0)
        self.assertEqual([foe.asleep for foe in (a, b, chief)], [False, True, False])
        self.assertEqual((ilyen.done, ilyen.body.character["spells_prepared"]), (True, []))
        bram = piece_of(made, "Bram")
        self.put(made, Bram=(4, 2))
        made.attack(bram, b)                                        # no dice at all
        self.assertEqual(made.monsters, [a, chief])

    def test_sleepers_do_nothing_until_they_wake(self):
        made = self.make()
        foe = made.monsters[0]
        ilyen = self.ready(made, "Ilyen", "sleep")
        self.put(made, Ilyen=(4, 3), Pip=(4, 2))
        self.cast(made, ilyen, "sleep", (4, 1), 4)
        pip = piece_of(made, "Pip")
        self.assertFalse(made.risk(pip, [(4, 3)]))
        made.swap(pip)
        self.assertIsNone(made.why_not(pip, foe))                   # it isn't "too close" any more
        with patch.object(rules, "roll", return_value=3):
            for _ in range(4):
                for piece in made.heroes:
                    if not piece.done:
                        made.end(piece)
                self.assertTrue(foe.asleep)
                self.assertEqual(made.turn, "heroes")
            for piece in made.heroes:
                made.end(piece)
        self.assertFalse(foe.asleep)

    def test_magic_missile_never_misses_but_needs_sight(self):
        made = self.make()
        foe, ilyen = made.monsters[0], self.ready(made, "Ilyen", "magic missile")
        foe.body.hp = 9
        made.squares = ROOM - {(x, 4) for x in range(8)}
        self.assertEqual(spells.aims(made, ilyen, "magic missile"), set())
        made.squares = ROOM
        self.cast(made, ilyen, "magic missile", foe.at, 5)
        self.assertEqual(foe.body.hp, 4)

    def test_burning_hands_covers_three_squares(self):
        made = self.make([("gnawer", "knife", 3, 1), ("gnawer", "knife", 4, 1), ("gnawer", "knife", 6, 1)])
        ilyen = self.ready(made, "Ilyen", "burning hands")
        self.put(made, Ilyen=(4, 2))
        for foe in made.monsters:
            foe.body.hp = 3
        people = list(made.monsters)
        self.cast(made, ilyen, "burning hands", (4, 1))
        self.assertEqual([foe.body.hp for foe in people], [2, 2, 3])

    def test_shield_bless_and_protection(self):
        made = self.make()
        foe, bram = made.monsters[0], piece_of(made, "Bram")
        ilyen = self.ready(made, "Ilyen", "shield")
        self.cast(made, ilyen, "shield", ilyen.at)
        foe.at = (3, 5)
        with patch.object(rules, "roll", side_effect=[10]):
            self.assertEqual(fight.strike(foe.body, ilyen.body, **made.magic(foe, ilyen)).needed,
                             rules.to_hit_needed("fighter", 0, 4))
        foe.at = (4, 1)
        dorra = self.ready(made, "Dorra", "bless")
        self.cast(made, dorra, "bless", dorra.at)
        self.assertEqual(made.magic(bram, foe)["extra"], 1)
        dorra.swings, dorra.done = 0, False
        dorra.body.character["spells_prepared"] = ["protection from evil"]
        self.cast(made, dorra, "protection from evil", bram.at)
        self.assertEqual(made.magic(foe, bram)["extra"], -2)
        rat = battle.Piece(fight.Monster("giant rat"), "the rat", "rat", (0, 0), "monsters")
        self.assertEqual(made.magic(rat, bram)["extra"], 0)         # a rat isn't evil, only hungry

    def test_cure_gets_somebody_up_again(self):
        made = self.make()
        dorra, bram, pip = self.ready(made, "Dorra", "cure light wounds"), piece_of(made, "Bram"), piece_of(made, "Pip")
        self.assertEqual(spells.aims(made, dorra, "cure light wounds"), set())      # nobody is hurt
        bram.body.wound(bram.body.character["hit_points"] + 2)
        pip.at = bram.at                                            # standing over the body
        self.cast(made, dorra, "cure light wounds", bram.at, 8)
        self.assertEqual((bram.body.character["hit_points"], bram.standing, bram.body.bleeding), (6, True, False))
        self.assertNotEqual(bram.at, pip.at)

    def test_being_hurt_stops_casting_until_the_next_round(self):
        made = self.make()
        ilyen = self.ready(made, "Ilyen", "sleep")
        ilyen.body.character["hit_points"] = 4
        made.land([fight.Harm(ilyen.body, 1)])
        self.assertIn("concentrate", spells.why_not(ilyen))
        with patch.object(rules, "roll", side_effect=[6, 1]):
            made.new_round()
        self.assertIsNone(spells.why_not(ilyen))

    def test_a_night_in_town_brings_spells_back(self):
        heroes = party.ready_made()
        game = Adventure(heroes)
        before = [list(hero["spells_prepared"]) for hero in heroes]
        for hero in heroes:
            hero["spells_prepared"] = []
        game.back_to_town()
        self.assertEqual([hero["spells_prepared"] for hero in heroes], before)

    def test_every_spell_has_everything(self):
        first = set(rules.SPELLS)
        self.assertEqual(first, set(spells.WORK))
        self.assertEqual(first, set(spells.CHOOSE))
        self.assertEqual(first, set(rules.SPELL_NUMBERS))


class WholeFights(unittest.TestCase):
    def test_every_room_from_every_side_to_the_end(self):
        """Many fights with "the same again" and random other choices. Nobody may ever stand in rock or in each other."""
        random.seed(3)
        cave, fought, winners = Cave(WARRENS), set(), set()
        cave.opened = set(WARRENS.squares(DOOR + JAMMED + LOCKED + SECRET))
        for room in WARRENS.rooms:
            people = residents(WARRENS, room)
            if not people:
                continue
            left, top, right, bottom = WARRENS.rooms[room].corners
            for spot in sorted(WARRENS.reach(shut="")):
                beside = any(WARRENS.room_at(spot[0] + dx, spot[1] + dy) is WARRENS.rooms[room]
                             for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)))
                if WARRENS.room_at(*spot) or not beside:
                    continue
                for go in range(3):
                    heroes = party.ready_made()
                    for hero in heroes:
                        if go == 2:                      # badly hurt, so that the monsters win now and then
                            hero["hit_points"] = 1
                        mine = [name for name in spells.WORK if rules.SPELLS[name]["class"] == hero["class"]]
                        hero["spells_prepared"] = random.choices(mine, k=3) if mine else []
                    made = Battle.in_room(cave, room, spot, heroes)
                    self.assertEqual(len(made.monsters), len(people))
                    made.begin()
                    self.play(made, retreat_after=random.choice((1, 2, 4, 99, 99, 99)))
                    winners.add(made.winner)
                fought.add(room)
        self.assertEqual(fought, {"the lookout", "the big den", "the larder", "the bone hall", "the chief's den"})
        self.assertEqual(winners, {"heroes", "monsters", "fled"})

    def play(self, made, retreat_after):
        for _ in range(3000):
            standing = [piece.at for piece in made.heroes + made.monsters if piece.standing]
            self.assertEqual(len(standing), len(set(standing)))
            self.assertLessEqual(set(standing), made.squares)
            if made.turn == "over":
                return
            if made.turn == "monsters":
                made.monster_strikes(made.monster_moves()[0])
                continue
            hero = made.active
            self.assertTrue(hero.standing and not hero.done)
            if made.round > retreat_after and made.run_way(hero) is not None and not hero.swings:
                made.run(hero)
                continue
            if made.tendable(hero):
                made.tend(hero, made.tendable(hero)[0])
                continue
            if random.random() < .5 and not spells.why_not(hero):
                name = random.choice(sorted(spells.prepared(hero)))
                spots = sorted(spells.aims(made, hero, name))
                if spots:
                    spells.cast(made, hero, name, random.choice(spots))
                    continue
            if random.random() < .2:
                made.swap(hero)
            if random.random() < .2 and made.ways(hero) and not hero.swings:
                made.walk_to(hero, random.choice(sorted(made.ways(hero))))
                continue
            hero.last = hero.last or ("attack", made.monsters[0])
            doing, target, way = made.again(hero)
            made.walk(hero, way)
            if doing == "attack":
                made.attack(hero, target)
            else:
                made.finish(hero)
        self.fail("the fight never ended")


class OnScreen(unittest.TestCase):
    def setUp(self):
        random.seed(11)
        self.window, self.home = FakeWindow(), []
        self.game = Adventure(party.ready_made())
        self.cave_screen = Explore(self.game, WARRENS, self.home.append, "the title")
        self.window.show(self.cave_screen)
        for _ in range(2):
            self.press("up")

    def press(self, name):
        self.window.screen.key(self.window, name)
        self.window.wait()

    def play(self):
        self.press("space")
        screen = self.window.screen
        for _ in range(2000):
            if screen.battle.turn == "over":
                break
            hero = screen.battle.active
            hero.last = hero.last or ("attack", screen.battle.monsters[0])
            self.press("space")
        self.press("space")
        return screen

    def test_walking_in_starts_a_fight_and_winning_empties_the_room(self):
        self.assertIsInstance(self.window.screen, FightScreen)
        for hero in self.game.heroes:
            hero["hit_points"] = 500
        self.assertEqual(self.play().battle.winner, "heroes")
        self.assertIs(self.window.screen, self.cave_screen)
        self.assertFalse([f for f in self.cave_screen.figures if 14 <= f[1] < 16 and 11 <= f[0] < 14])
        self.press("down")
        self.press("up")
        self.assertIs(self.window.screen, self.cave_screen)         # nobody left to fight
        for _ in range(3):
            self.press("down")
        self.assertEqual(self.home, [False])
        self.assertFalse(self.game.enter(WARRENS).beaten ^ {"the lookout"})

    def test_losing_means_being_carried_home(self):
        for hero in self.game.heroes:
            hero["hit_points"] = 1
        with patch.dict(fight.MONSTERS, {"gnawer": fight.Kind(6, 0, -5, "1d6", 90, None, True)}):
            screen = self.window.screen
            for monster in screen.battle.monsters:
                monster.body = fight.Monster("gnawer")
            self.assertEqual(self.play().battle.winner, "monsters")
        self.assertEqual((self.home, self.game.day), ([True], 2))
        self.assertTrue(all(h["hit_points"] == 2 and h["condition"] == "alive" for h in self.game.heroes))   # 1, and a night

    def test_running_back_into_the_tunnel_with_r(self):
        for hero in self.game.heroes:
            hero["hit_points"] = hero["max_hit_points"] = 500
        self.press("space")
        screen = self.window.screen
        for _ in range(200):
            if screen.battle.turn == "over":
                break
            self.press("r")
        self.assertEqual((screen.battle.winner, screen.story[0]), ("fled", "You got away"))
        self.press("space")
        self.assertIs(self.window.screen, self.cave_screen)
        self.assertEqual((self.cave_screen.cave.at, self.cave_screen.cave.facing), ((12, 16), 2))
        self.assertEqual(self.cave_screen.pose[:2], (12.5, 16.5))
        self.press("down")                                          # backwards into the room: the fight starts again
        self.assertIsInstance(self.window.screen, FightScreen)
        self.assertEqual(len(self.window.screen.battle.monsters), 3)

    def test_r_warns_before_a_free_swing(self):
        self.press("space")
        screen = self.window.screen
        while screen.battle.turn != "heroes":
            self.window.wait()
        made = screen.battle
        hero, foe = made.active, made.monsters[0]
        hero.body.character["hit_points"] = 500
        foe.at = next(spot for spot in made.steps_from(hero.at) if not made.standing_at(spot))
        foe.free, foe.unaware = True, False
        self.press("r")
        self.assertEqual((screen.story[0], hero.gone, hero.done), ("Run for it?", False, False))
        self.press("w")                                             # anything else takes it back
        self.press("w")
        self.press("r")
        self.assertEqual(screen.story[0], "Run for it?")
        self.press("r")
        self.assertTrue(hero.gone or hero.done or made.round > 1)

    def test_casting_with_keys_and_clicks(self):
        self.press("space")
        screen = self.window.screen
        while screen.battle.turn != "heroes":
            self.window.wait()
        ilyen = piece_of(screen.battle, "Ilyen")
        ilyen.hurt, ilyen.swings, screen.battle.active = False, 0, ilyen
        self.press("c")
        self.assertEqual(screen.casting, "choose")
        self.press("space")                                         # must not attack while the list is open
        self.assertEqual(screen.casting, "choose")
        self.press("1")
        self.assertEqual(screen.casting, "sleep")
        self.press("escape")
        self.assertEqual((screen.casting, screen.leaving), (None, False))
        self.press("c")
        self.press("1")
        spot = sorted(spells.aims(screen.battle, ilyen, "sleep"))[0]
        screen.point(spot)
        screen.clicked(spot)
        self.window.wait()
        self.assertEqual(ilyen.body.character["spells_prepared"], [])
        self.assertIsNone(screen.casting)

    def test_keys(self):
        self.press("space")
        screen = self.window.screen
        while screen.battle.turn != "heroes":
            self.window.wait()
        first = screen.battle.active
        self.press("space")
        self.assertIn("hasn't done anything", screen.story[1])
        self.press("tab")
        self.assertIsNot(screen.battle.active, first)
        for name in ("w", "b", "e", "up", "left"):
            self.press(name)
        self.press("escape")
        self.assertTrue(screen.leaving)
        self.press("escape")
        self.assertEqual(self.window.screen, "the title")


if __name__ == "__main__":
    unittest.main()
