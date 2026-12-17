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
            near = tb.ramp is None and tb.y > 775 and (px - 5 < tb.x < px + reach if s == 0 else px - reach < tb.x < px + 5)
            if near and rng.random() < .12:
                tb.flip(s, True)
            elif not near and rng.random() < .1:
                tb.flip(s, False)
    return act


class TableTest(unittest.TestCase):
    def test_gaps_between_pups(self):
        for i, a in enumerate(t.PUPS):
            for b in t.PUPS[i + 1:]:
                self.assertGreaterEqual(math.dist(a[1:], b[1:]) - 2 * t.PUP_R, 50, (a, b))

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
        tb = t.Table(seed=1); tb.launch(); tb.x, tb.y, tb.gate = 316, 950, True; tb.step()
        self.assertEqual((tb.balls, tb.phase), (3, "ready"))
        tb.launch(); tb.x, tb.y, tb.gate = 316, 950, True; tb.step()
        self.assertEqual((tb.balls, tb.phase), (2, "lost"))
        play(tb, 2); self.assertEqual(tb.phase, "ready"); self.assertFalse(tb.free_used)

    def test_late_drain_is_never_free(self):
        tb = t.Table(seed=1); tb.launch(); tb.clock = 10.5; tb.x, tb.y, tb.gate = 316, 950, True; tb.step()
        self.assertEqual(tb.balls, 2)

    def test_six_pups_bonus_and_lights_off(self):
        tb = t.Table(seed=1); tb.phase = "play"; tb.gate = True
        seen = []
        for _, x, y in t.PUPS:
            tb.x, tb.y, tb.vx, tb.vy = x, y - 39, 0, 100
            tb.step(); seen += tb.events; tb.events.clear()
        self.assertGreaterEqual(tb.score, 5600); self.assertIn(("bonus",), seen); self.assertEqual(len(tb.lit), 6)
        tb.phase = "ready"; play(tb, 5); self.assertEqual(tb.lit, set())

    def test_game_over_after_three(self):
        tb = t.Table(seed=1)
        for _ in range(3):
            tb.launch(); tb.clock = 11; tb.x, tb.y, tb.gate = 316, 950, True; play(tb, 2)
        self.assertEqual(tb.phase, "over")
        tb.new_game(); self.assertEqual((tb.score, tb.balls, tb.phase), (0, 3, "ready"))

    def test_stuck_ball_is_nudged(self):
        tb = t.Table(seed=1); tb.phase = "play"; tb.gate = True; tb.held = [True, True]; tb.angles = [t.RAISED] * 2
        tb.x, tb.y = 208, 778
        self.assertIn(("nudge",), play(tb, 8))

    def test_resting_flipper_lets_ball_roll_off(self):
        tb = t.Table(seed=1); tb.phase = "play"; tb.gate = True; tb.free_used = True; tb.x, tb.y = 48, 660
        play(tb, 6); self.assertEqual(tb.balls, 2)

    def test_flip_sends_ball_up_to_the_pups(self):
        tb = t.Table(seed=1); tb.phase = "play"; tb.gate = True; tb.x, tb.y = 260, 800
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
                if tb.gate and tb.y > 240: self.assertLess(tb.x, 606, (seed, n, tb.x, tb.y))
                if tb.y > 860: self.assertTrue(180 < tb.x < 450, (seed, n, tb.x, tb.y))

    def ball(self, x, y, vx, vy):
        tb = t.Table(seed=2); tb.phase = "play"; tb.gate = True; tb.x, tb.y, tb.vx, tb.vy = x, y, vx, vy
        return tb

    def into_ramp(self, i, speed):
        x, y, tx, ty = t.RAMPS[i].at(0)
        return self.ball(x - tx * 12, y - ty * 12, tx * speed, ty * speed)

    def test_ramps_carry_a_fast_ball_to_the_flipper(self):
        for i in (0, 1):
            tb = self.into_ramp(i, 620); seen = []
            for _ in range(6 * t.STEPS):
                tb.step(); seen += [e[0] for e in tb.events]; tb.events.clear()
                if "over_the_top" in seen and tb.ramp is None: break
            self.assertIn("over_the_top", seen); self.assertGreater(tb.y, 600)
            self.assertTrue(tb.x < 80 if i == 0 else tb.x > 550)

    def test_slow_ball_rolls_back_out_of_a_ramp(self):
        for i in (0, 1):
            tb = self.into_ramp(i, 250); seen = [e[0] for e in play(tb, 1.9)]
            self.assertIn("ramp", seen); self.assertNotIn("over_the_top", seen); self.assertIsNone(tb.ramp)

    def test_both_flippers_can_make_both_ramps(self):
        from aim import shot
        for side in (0, 1):
            x, sg = (250, 1) if side == 0 else (382, -1)
            for start in ((x, 600, 0, 100), (316 + 84 * sg, 600, -150 * sg, 120)):
                got = [(shot(start, side, k * .01) or ("",))[0] for k in range(130)]
                for ramp in ("RAMP0", "RAMP1") if start[2] == 0 else (f"RAMP{1 - side}",):
                    self.assertGreaterEqual(got.count(ramp), 6, (side, start, ramp))     # at least 60 ms of good timing

    def test_presents_drop_and_come_back(self):
        tb = self.ball(0, 0, 0, 0); seen = []
        for x, y in t.GIFTS:
            tb.x, tb.y, tb.vx, tb.vy = x - 6, y + 22, 60, -300
            seen += [e[0] for e in play(tb, .08)]
        self.assertIn("all_gifts", seen); self.assertEqual(tb.gifts, set())
        tb.phase = "ready"; play(tb, 2); self.assertEqual(tb.gifts, {0, 1, 2})

    def test_joy_lanes(self):
        tb = self.ball(0, 0, 0, 0); seen = []
        for _, x, _ in t.LETTERS:
            tb.x, tb.y, tb.vx, tb.vy = x, 90, 0, 150; seen += [e[0] for e in play(tb, .2)]
        self.assertIn("joy", seen); self.assertEqual(tb.letters, set())

    def test_workshop_holds_then_kicks_out(self):
        tb = self.ball(t.HOLE[0], t.HOLE[1] - 20, 0, 100); play(tb, .4); self.assertGreater(tb.in_hole, 0)
        self.assertIn(("kickout",), play(tb, 1.3)); self.assertEqual(tb.in_hole <= 0, True)

    def test_spinner_and_slings(self):
        tb = self.ball(t.SPINNER[0], t.SPINNER[1] + 14, 0, -400); self.assertIn(("spin",), play(tb, .6))
        tb = self.ball(150, 640, -200, 60); self.assertIn(("sling", 0), play(tb, .4)); 


if __name__ == "__main__":
    unittest.main()
