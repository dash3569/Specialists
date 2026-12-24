"""What must be true: the plan's list, the tester's checks, and the fixer getting whatever isn't true. No model is used."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import test_one_problem as base
from test_one_problem import GOOD, edit, sp

PLAN = """## Summary
A game.

## Stage 1: One
Do a.

## Stage 2: Two
Do b.

## Must be true
1. [Stage 1] a is 2.
2. **[Stage 1]** b is 1.
3. [Stage 2]: c is 5.

## Checklist
1. Nothing.
"""


def check(number, line):
    return f"### CHECK {number}\n```python\ndef check(play):\n    {line}\n```\n"


def fake_checks(code_path, checks):
    """Each made-up check holds a Python condition about the made-up program."""
    space, found = {}, {}
    exec(Path(code_path).read_text(), space)
    for name, source in checks.items():
        try:
            good = eval(source.strip().splitlines()[-1], dict(space))
            found[name] = ("PASS", "") if good else ("FAIL", "it was not so")
        except Exception as e:
            found[name] = ("BROKEN", repr(e))
    return found


@unittest.skipIf(os.name == "nt", "not on Windows yet")
class MustBeTrue(base.OneProblem):
    def setUp(self):
        super().setUp()
        (self.job.dir / "plan.md").write_text(PLAN)
        self.job.state.update(phase="build", stage=0, fix_for="stage", stages=sp.parse_plan(PLAN), pause="every_step")
        patch = mock.patch.object(sp, "run_checks", fake_checks)
        patch.start()
        self.addCleanup(patch.stop)

    def step(self, *answers):
        """One or more steps, with a test that also plays the checks, as the real one does."""
        def call(job, settings, role, user, label):
            self.asked.append((role, user))
            job.state["step"] += 1
            return answers.pop(0)
        answers = list(answers)
        with mock.patch.object(sp, "call", call), mock.patch.object(sp, "test", lambda job: sp.still_true(job, GOOD)), \
                mock.patch("builtins.print"):
            while answers:
                sp.advance(self.job, {})

    def status(self):
        return [c["status"] for c in self.job.state["checks"].values()]

    def test_plan_list(self):
        self.assertEqual(sp.must_be_true(PLAN), [(1, "a is 2."), (1, "b is 1."), (2, "c is 5.")])
        self.assertEqual(sp.must_be_true("## Checklist\n1. x"), [])

    def test_whole_job(self):
        self.step("```python\na = 1\nb = 1\n```")
        self.assertEqual(self.job.state["phase"], "checks")
        self.step(check(1, "a == 2") + check(2, "b == 1"))
        self.assertNotIn("CHECK 3", self.asked[-1][1])           # stage 2 comes later
        self.assertEqual((self.status(), self.job.state["phase"]), (["false", "true", "new"], "review_fix"))
        self.step(edit("a = 1", "a = 2"))
        self.assertIn("This must be true: a is 2.", self.asked[-1][1])
        self.assertEqual((self.job.state["phase"], self.job.state["stage"]), ("build", 1))
        # Stage 2 breaks what was true: that goes to the fixer at once, before new checks are written
        self.step(edit("b = 1", "b = 7\nc = 5"))
        self.assertEqual(self.job.state["phase"], "fix")
        self.step(edit("b = 7", "b = 1"))
        self.assertIn("b is 1.", self.asked[-1][1])
        self.assertEqual(self.job.state["phase"], "checks")
        self.step(check(3, "c == 5"))
        self.assertEqual((self.status(), self.job.state["phase"]), (["true"] * 3, "review"))

    def test_one_fix_for_two_things(self):
        self.step("```python\na = 1\nb = 0\n```")
        self.step(check(1, "a == 2") + check(2, "b == 1"))
        self.step(edit("a = 1\nb = 0", "a = 2\nb = 1"))
        self.assertEqual(self.job.state["phase"], "build")

    def test_a_check_with_a_mistake_is_written_again_then_dropped(self):
        self.step("```python\na = 2\nb = 1\n```")
        self.step(check(1, "a == 2") + check(2, "zzz == 1"), check(2, "yyy == 1"))
        self.assertIn("zzz", self.asked[-1][1])
        self.assertNotIn("CHECK 1:", self.asked[-1][1])
        self.assertEqual((self.status(), self.job.state["phase"]), (["true", "dropped", "new"], "build"))

    def test_fixer_says_the_check_is_wrong(self):
        self.step("```python\na = 3\nb = 1\n```")
        self.step(check(1, "a == 2") + check(2, "b == 1"))
        self.step("CHECK WRONG: a has to be 3 here.")
        self.assertEqual((self.status()[0], self.job.state["phase"]), ("dropped", "build"))
        self.assertIn("a has to be 3", self.job.state["unresolved"])

    def test_not_fixed_goes_on_without_it(self):
        self.step("```python\na = 1\nb = 1\n```")
        self.step(check(1, "a == 2") + check(2, "b == 1"))
        for i in range(4):
            self.step(edit("a = 1" + "0" * i, "a = 1" + "0" * (i + 1)))
        self.assertEqual(self.job.state["phase"], "fix")
        self.step(edit("b = 1", "b = 1\nc = 5"))                  # goes back first, then builds stage 2
        self.assertEqual(self.job.code(), "a = 1\nb = 1\nc = 5\n")
        self.assertEqual(self.status()[0], "unfixed")

    def test_old_plan_or_no_tester(self):
        (self.job.dir / "plan.md").write_text(PLAN.replace("Must be true", "Other"))
        self.step("```python\na = 1\n```")
        self.assertEqual((self.job.state["phase"], self.job.state["stage"]), ("build", 1))


GAME = '''
import tkinter as tk
from soundkit import Sounds
class Game:
    def __init__(self, root):
        self.root, self.x, self.on = root, 0, False
        self.canvas = tk.Canvas(root, width=300, height=200); self.canvas.pack()
        self.sounds = Sounds(root, {"go": [("sweep", 300, 900, 0.15)]})
        self.canvas.create_text(150, 100, text="START", tags="t")
        self.canvas.tag_bind("t", "<Button-1>", self.begin)
        root.bind("<Right>", lambda e: setattr(self, "x", self.x + 5))
    def begin(self, event):
        self.on = True; self.sounds.play("go"); self.canvas.delete("t"); self.canvas.create_text(50, 10, text="Score: 0"); self.tick()
    def tick(self):
        self.x += 1; self.root.after(100, self.tick)
root = tk.Tk(); game = Game(root); root.mainloop()
'''
CHECKS = {
    "clock": 'g = play.object("Game"); play.start(); a = g.x; play.run(30); assert 299 <= g.x - a <= 301, g.x - a',
    "keys": 'play.start(); g = play.object("Game"); a = g.x; play.press("Right", "Right"); assert g.x == a + 10, g.x - a',
    "text": 'play.start(); assert "Score" in play.text(); assert "START" not in play.text()',
    "sound": 'play.start(); assert play.sounds == ["go"], play.sounds',
    "false": 'play.start(); assert play.object("Game").x > 1000, "x is too small"',
    "crash": 'play.start(); play.object("Game").x = None; play.run(1)',
    "mistake": 'play.object("Nobody")',
}


@unittest.skipIf(os.name == "nt", "not on Windows yet")
class RealTool(unittest.TestCase):
    def test_a_small_game(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "game.py"
            path.write_text(GAME)
            found = sp.run_checks(path, {n: f"def check(play):\n    {c}\n" for n, c in CHECKS.items()})
            self.assertEqual({n: v for n, (v, _) in found.items()},
                             {"clock": "PASS", "keys": "PASS", "text": "PASS", "sound": "PASS", "false": "FAIL", "crash": "FAIL",
                              "mistake": "BROKEN"}, found)
            self.assertIn("x is too small", found["false"][1])
            path.write_text(GAME.replace("self.begin)", "print)"))
            self.assertIn("does not start", sp.run_checks(path, {"a": "def check(play):\n    play.start()\n"})["a"][1])


for name in [n for n in dir(base.OneProblem) if n.startswith("test_")]:
    setattr(MustBeTrue, name, None)                          # those run from their own file

if __name__ == "__main__":
    unittest.main()
