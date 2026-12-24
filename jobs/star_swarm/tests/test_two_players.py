"""Tests for two players taking turns (no window needed)."""
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "jobs/star_swarm"), str(ROOT / "tools")]
from game import Match, STEP


def run(match, seconds):
    """Play on; returns how often the turn changed."""
    changes = 0
    for _ in range(round(seconds / STEP)):
        match.world.dive_wait = 1e9             # nobody gets shot by accident
        changes += match.step()
    return changes


class TwoPlayers(unittest.TestCase):
    def setUp(self):
        self.match = Match(2, 500, random.Random(1))
        self.one, self.two = self.match.worlds

    def test_the_turn_changes_when_a_ship_is_lost(self):
        self.assertEqual(run(self.match, 3), 0)
        self.one.lose_ship()
        self.assertEqual((run(self.match, 1.2), self.match.turn), (0, 0))       # the explosion is seen first
        self.assertEqual((run(self.match, 0.3), self.match.turn), (1, 1))
        self.assertEqual((self.one.lives, self.two.lives), (2, 3))
        self.two.lose_ship()
        self.assertEqual((run(self.match, 1.5), self.match.turn), (1, 0))

    def test_everything_waits_for_its_player(self):
        run(self.match, 3)
        self.one.score, self.one.wave = 1230, 4
        self.one.destroy(self.one.enemies[-1])
        left, clock = len(self.one.enemies), None
        self.one.lose_ship()
        run(self.match, 1.4)
        clock = self.one.clock
        run(self.match, 5)
        self.assertEqual((self.one.clock, self.one.wave, len(self.one.enemies)), (clock, 4, left))
        self.assertEqual((self.two.score, self.two.wave, len(self.two.enemies)), (0, 1, 36))

    def test_the_back_player_is_protected_at_first(self):
        self.one.lose_ship(); run(self.match, 1.4)
        self.two.lose_ship(); run(self.match, 1.4)
        self.assertEqual(self.match.turn, 0)
        self.assertGreater(self.one.safe, 1.5)

    def test_one_player_out_the_other_plays_on(self):
        self.one.lives = 1
        self.one.lose_ship()
        self.assertEqual((run(self.match, 2.2), self.match.turn, self.one.over), (1, 1, True))
        self.assertFalse(self.match.over)
        for _ in range(2):
            self.two.lose_ship()
            self.assertEqual((run(self.match, 2.2), self.match.turn), (0, 1))
        self.two.lose_ship()
        run(self.match, 2.2)
        self.assertTrue(self.match.over)

    def test_the_high_score_is_shared(self):
        self.one.high_score = 9000
        self.one.lose_ship(); run(self.match, 1.4)
        self.assertEqual(self.two.high_score, 9000)

    def test_who_won(self):
        for a, b, words in ((10, 5, "PLAYER 1 WINS!"), (5, 10, "PLAYER 2 WINS!"), (5, 5, "A DRAW!")):
            self.one.score, self.two.score = a, b
            self.assertEqual(self.match.result(), words)

    def test_one_player_never_hands_over(self):
        match = Match(1)
        for _ in range(3):
            match.world.lose_ship()
            self.assertEqual(run(match, 2.2), 0)
        self.assertTrue(match.over)


if __name__ == "__main__":
    unittest.main()
