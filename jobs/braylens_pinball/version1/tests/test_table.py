import math, unittest
import table as t


def play(tb, seconds, player=None):
    seen = []
    for n in range(int(seconds * t.STEPS)):
        if player and n % 4 == 0:
            player(tb, n)
        tb.step()
        seen += tb.events
        tb.events.clear()
    return seen


def robot(reach, rng):
    """Flips a little late or early, like a child would."""
    def act(tb, n):
        if tb.phase == "ready":
            tb.launch()
        for s in (0, 1):
            px = t.PIVOTS[s][0]
            near = tb.y > 775 and (px - 5 < tb.x < px + reach if s == 0 else px - reach < tb.x < px + 5)
            if near and rng.random() < .12:
                tb.flip(s, True)
            elif not near and rng.random() < .1:
                tb.flip(s, False)
    return act


class TableTest(unittest.TestCase):
    def test_gaps_between_pups(self):
        for i, a in enumerate(t.PUPS):
            for b in t.PUPS[i + 1:]:
                self.assertGreaterEqual(math.dist(a[1:], b[1:]) - 2 * t.PUP_R, 50)

    def test_step_is_shorter_than_ball(self):
        self.assertLess(t.MAX_SPEED / t.STEPS, t.BALL_R / 2)

    def test_launch_always_reaches_the_table(self):
        for seed in range(60):
            tb = t.Table(seed=seed); tb.launch()
            play(tb, 3)
            self.assertTrue(tb.gate, seed)

    def test_waits_in_lane_and_one_launch(self):
        tb = t.Table(seed=1); play(tb, 2)
        self.assertEqual((tb.x, tb.y), (t.LANE_X, t.LANE_Y))
        self.assertTrue(tb.launch()); self.assertFalse(tb.launch())

    def test_free_ball_once_then_costs_one(self):
        tb = t.Table(seed=1); tb.launch(); tb.x, tb.y, tb.gate = 286, 950, True; tb.step()
        self.assertEqual((tb.balls, tb.phase), (3, "ready"))
        tb.launch(); tb.x, tb.y, tb.gate = 286, 950, True; tb.step()
        self.assertEqual((tb.balls, tb.phase), (2, "lost"))
        play(tb, 2); self.assertEqual(tb.phase, "ready"); self.assertFalse(tb.free_used)

    def test_late_drain_is_never_free(self):
        tb = t.Table(seed=1); tb.launch(); tb.clock = 10.5; tb.x, tb.y, tb.gate = 286, 950, True; tb.step()
        self.assertEqual(tb.balls, 2)

    def test_six_pups_bonus_and_lights_off(self):
        tb = t.Table(seed=1); tb.phase = "play"; tb.gate = True
        seen = []
        for _, x, y in t.PUPS:
            tb.x, tb.y, tb.vx, tb.vy = x, y - 45, 0, 100
            tb.step(); seen += tb.events; tb.events.clear()
        self.assertEqual(tb.score, 5600); self.assertIn(("bonus",), seen); self.assertEqual(len(tb.lit), 6)
        tb.phase = "ready"; play(tb, 5); self.assertEqual(tb.lit, set())

    def test_game_over_after_three(self):
        tb = t.Table(seed=1)
        for _ in range(3):
            tb.launch(); tb.clock = 11; tb.x, tb.y, tb.gate = 286, 950, True; play(tb, 2)
        self.assertEqual(tb.phase, "over")
        tb.new_game(); self.assertEqual((tb.score, tb.balls, tb.phase), (0, 3, "ready"))

    def test_stuck_ball_is_nudged(self):
        tb = t.Table(seed=1); tb.phase = "play"; tb.gate = True; tb.held = [True, True]; tb.angles = [t.RAISED] * 2
        tb.x, tb.y = 178, 778
        self.assertIn(("nudge",), play(tb, 8))

    def test_resting_flipper_lets_ball_roll_off(self):
        tb = t.Table(seed=1); tb.phase = "play"; tb.gate = True; tb.free_used = True; tb.x, tb.y = 60, 690
        play(tb, 6); self.assertEqual(tb.balls, 2)

    def test_flip_sends_ball_up_to_the_pups(self):
        tb = t.Table(seed=1); tb.phase = "play"; tb.gate = True; tb.x, tb.y = 230, 800
        play(tb, .1); tb.flip(0, True); top = 900
        for _ in range(480):
            tb.step(); top = min(top, tb.y)
        self.assertLess(top, 400)

    def test_ball_never_escapes(self):
        import random
        for seed in range(25):
            tb = t.Table(seed=seed); act = robot(85, random.Random(seed))
            for n in range(60 * t.STEPS):
                if n % 4 == 0: act(tb, n)
                tb.step()
                if tb.phase == "over": tb.new_game()
                if tb.phase != "play": continue
                self.assertTrue(t.LEFT + 8 < tb.x < t.RIGHT - 8 and tb.y > 25, (seed, n, tb.x, tb.y))
                if tb.gate: self.assertLess(tb.x, 602 - 9)
                if tb.gate and tb.y > 240: self.assertLess(tb.x, 546, (seed, n, tb.x, tb.y))
                if tb.y > 860: self.assertTrue(150 < tb.x < 420, (seed, n, tb.x, tb.y))


if __name__ == "__main__":
    unittest.main()
