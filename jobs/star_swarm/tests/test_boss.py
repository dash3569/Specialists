"""Tests for the Hive Queen, the boss after every 10 waves (no window needed)."""
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "jobs/star_swarm"), str(ROOT / "tools")]
import game
from game import SHIP_Y, STEP, Match, World


def run(world, seconds):
    for _ in range(round(seconds / STEP)):
        world.step()


def fight(number=1, seed=1):
    """A world where the Queen has just flown in."""
    w = World(rng=random.Random(seed))
    w.wave, w.bosses = 10 * number, number - 1
    w.start_boss()
    w.safe = 1e9
    run(w, 2.7)
    return w


class Boss(unittest.TestCase):
    def test_she_comes_after_waves_10_and_20_only(self):
        w = World(rng=random.Random(1))
        w.safe = 1e9
        seen = []
        while w.wave < 22:
            w.safe = 1e9
            seen.append("boss" if w.boss else w.wave)
            if w.boss:
                w.beat_boss(w.boss)
            for e in list(w.enemies):
                w.destroy(e)
            run(w, 2)
        self.assertEqual(seen, [*range(1, 11), "boss", *range(11, 21), "boss", 21])

    def test_health_anger_and_reward(self):
        w = fight()
        queen, score = w.boss, w.score
        for hit in range(1, 60):
            w.shots = [[queen.x, queen.y]]
            w.hits()
            self.assertEqual((queen.health, queen.angry, w.score), (60 - hit, hit >= 30, score))
        w.boss_brood(queen)
        w.shots = [[queen.x, queen.y]]
        w.hits()
        self.assertEqual((w.enemies, w.enemy_shots, w.score, w.bosses), ([], [], score + 3000, 1))
        run(w, 2)
        self.assertEqual((w.wave, len(w.enemies)), (11, 36))

    def test_she_stays_on_the_screen_and_above_the_ship(self):
        for number in (1, 6):
            w = fight(number)
            w.boss.angry = number == 6
            for _ in range(60 * 40):
                w.step()
                self.assertTrue(40 < w.boss.x < game.W - 40 and 50 < w.boss.y < 95, (w.boss.x, w.boss.y))

    def test_limits(self):
        for number in (1, 3, 30):
            w = fight(number)
            w.boss.angry = True
            for _ in range(60 * 60):
                w.step()
                self.assertLessEqual(len(w.enemies) - 1, 4)
                self.assertLessEqual(len(w.enemy_shots), 32)

    def test_a_curtain_can_always_be_slipped_through(self):
        w = fight()
        w.enemy_shots = []
        w.boss_curtain(w.boss)
        xs = sorted(s[0] for s in w.enemy_shots)
        self.assertGreaterEqual(min(b - a for a, b in zip(xs, xs[1:])), 35.9)       # the ship is 20 wide

    def test_losing_a_ship_keeps_her_wounds(self):
        w = fight()
        w.boss.health = 25
        w.lose_ship()
        run(w, 1.5)
        self.assertEqual((w.boss.health, w.ship_here), (25, True))

    def test_two_players_each_have_their_own_queen(self):
        m = Match(2, rng=random.Random(1))
        one, two = m.worlds
        one.wave = 10
        one.start_boss()
        one.boss.health = 9
        one.lose_ship()
        for _ in range(120):
            m.step()
        self.assertEqual((m.turn, two.boss, one.boss.health), (1, None, 9))

    def test_a_simple_player_can_win_in_reasonable_time(self):
        for number, least, most in ((1, 12, 60), (3, 20, 100)):
            w = fight(number)
            w.press()
            seconds = 0
            while w.boss and seconds < 200:
                w.safe = 1e9
                w.steer(w.boss.x)
                run(w, 0.25)
                seconds += 0.25
            print(f"Queen {number}: beaten in {seconds:.0f} seconds by always staying under her")
            self.assertTrue(least <= seconds <= most, seconds)


if __name__ == "__main__":
    unittest.main()
