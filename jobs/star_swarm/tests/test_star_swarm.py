"""Tests for the rules of STAR SWARM (no window needed).

    python3 -B -m unittest discover -s jobs/star_swarm/tests
"""
import json
import os
import random
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "jobs/star_swarm"), str(ROOT / "tools")]
import game
from game import World, SHIP_Y, STEP


def run(world, seconds):
    for _ in range(round(seconds / STEP)):
        world.step()


def quiet(wave=1):
    """A world with the swarm in place and no dives starting by themselves."""
    w = World(rng=random.Random(1))
    w.wave = wave
    w.start_wave()
    w.dive_wait = 1e9
    run(w, 1.7)
    return w


class Rules(unittest.TestCase):
    def test_formation(self):
        self.assertEqual(Counter(e.kind for e in World().enemies),
                         {"moth": 2, "hornet": 6, "dragonfly": 8, "beetle": 20})

    def test_steering_stays_inside(self):
        w = World()
        for x, want in ((-50, 15), (100, 100), (999, 345)):
            w.steer(x)
            self.assertEqual(w.ship_x, want)

    def test_tap_gives_one_shot_and_holding_gives_a_steady_stream(self):
        w = quiet()
        w.press(); w.release(); run(w, 0.5)
        self.assertEqual(w.events.count("fire"), 1)
        w.events.clear(); w.press(); run(w, 1.99)
        self.assertEqual(w.events.count("fire"), 10)
        w.stop_firing(); w.events.clear(); run(w, 1)
        self.assertNotIn("fire", w.events)

    def test_shot_hits_and_diving_is_worth_double(self):
        for state, points in (("formation", 50), ("dive", 100)):
            w = quiet()
            e = w.enemies[-1]
            e.state = state
            w.shots = [[e.x, e.y]]
            w.hits()
            self.assertNotIn(e, w.enemies)
            self.assertEqual((w.score, w.shots), (points, []))

    def test_ramming_costs_a_ship(self):
        w = quiet()
        e = w.enemies[-1]
        e.state, e.x, e.y = "dive", w.ship_x, SHIP_Y
        w.hits()
        self.assertEqual(w.lives, 2)
        self.assertNotIn(e, w.enemies)

    def test_protection_after_a_new_ship(self):
        w = quiet()
        w.lose_ship(); run(w, 1.4)
        self.assertTrue(w.ship_here)
        w.enemy_shots = [[w.ship_x, SHIP_Y, 0, 0]]
        w.hits()
        self.assertEqual(w.lives, 2)
        w.enemy_shots = []
        run(w, 2.1)
        w.enemy_shots = [[w.ship_x, SHIP_Y, 0, 0]]
        w.hits()
        self.assertEqual(w.lives, 1)

    def test_divers_fly_back_without_jumping(self):
        for seed in range(30):
            w = quiet(wave=1 + seed % 12)
            w.rng.seed(seed)
            w.safe = 1e9
            e = w.enemies[seed]
            w.steer(20 + seed * 10)
            w.start_dive(e)
            wraps, before = 0, (e.x, e.y)
            for _ in range(60 * 20):
                w.step()
                if abs(e.x - before[0]) + abs(e.y - before[1]) > 12:
                    wraps += 1                              # only off the bottom, then in over the top
                    self.assertTrue(before[1] > game.H and e.y < 0, (before, e.x, e.y))
                before = (e.x, e.y)
                if e.state == "formation":
                    break
            self.assertEqual((e.state, wraps), ("formation", 1))

    def test_commander_brings_two_escorts_who_also_come_home(self):
        w = quiet()
        w.safe = 1e9
        w.start_dive(w.enemies[0])
        self.assertEqual(Counter(e.state for e in w.enemies)["escort"], 2)
        run(w, 20)
        self.assertTrue(all(e.state == "formation" for e in w.enemies))

    def test_escorts_carry_on_when_the_commander_is_shot(self):
        w = quiet()
        w.safe = 1e9
        w.start_dive(w.enemies[0]); run(w, 1.5)
        w.destroy(w.enemies[0]); run(w, 20)
        self.assertTrue(all(e.state == "formation" for e in w.enemies))

    def test_limits_hold_in_every_wave(self):
        for wave in (1, 5, 40):
            w = World(rng=random.Random(wave))
            w.wave = wave
            w.start_wave()
            w.safe = 1e9
            for _ in range(60 * 40):
                w.step()
                self.assertLessEqual(len(w.enemy_shots), w.level["shots"])
                self.assertLessEqual(sum(e.state == "dive" for e in w.enemies), w.level["groups"] + 2)

    def test_new_game_is_easy_again(self):
        self.assertEqual(World().level, game.levels(1))
        self.assertEqual(game.levels(1)["groups"], 1)

    def test_bonus_ship_every_10000(self):
        w = quiet()
        w.score = 9990
        w.destroy(w.enemies[0])
        self.assertEqual((w.lives, w.next_bonus), (4, 20000))

    def test_next_wave(self):
        w = quiet()
        for e in list(w.enemies):
            w.destroy(e)
        run(w, 2)
        self.assertEqual((w.wave, len(w.enemies)), (2, 36))

    def test_game_over(self):
        w = quiet()
        w.lives = 1
        w.lose_ship(); run(w, 2.1)
        self.assertTrue(w.over)

    def test_high_score_file(self):
        real = game.SAVE_FILE
        with tempfile.TemporaryDirectory() as folder:
            game.SAVE_FILE = os.path.join(folder, "new", "star_swarm.json")
            try:
                self.assertEqual(game.load_high_score(), 0)
                game.save_high_score(1234)
                self.assertEqual(game.load_high_score(), 1234)
                for bad in ("rubbish", "[]", json.dumps({"high_score": None})):
                    Path(game.SAVE_FILE).write_text(bad)
                    self.assertEqual(game.load_high_score(), 0)
            finally:
                game.SAVE_FILE = real

    def test_pictures_are_whole(self):
        for name, (rows, colours) in game.make_pictures().items():
            self.assertEqual({len(r) for r in rows}, {len(rows[0])}, name)
            self.assertLessEqual(set("".join(rows)) - {"."}, set(colours), name)


if __name__ == "__main__":
    unittest.main()
