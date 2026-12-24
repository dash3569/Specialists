"""Worked examples and the training record. No model is used: its answers are made up here."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HOME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HOME))
import specialists as sp  # noqa: E402
import teaching  # noqa: E402

GOOD_RUN = {"passed": True, "reason": "ran 10 seconds without errors", "output": ""}
BAD_RUN = {"passed": False, "reason": "crashed", "output": "NameError: x"}
STATS = {"seconds": 1, "prompt_tokens": 1, "answer_tokens": 1, "cut_off": False}

# Starts an example, closes its window after a moment, and fails on any error in between.
RUN_BRIEFLY = """
import runpy, sys, tkinter as tk
errors = []
real_init = tk.Tk.__init__
def init(self, *a, **k):
    real_init(self, *a, **k)
    self.report_callback_exception = lambda *exc: errors.append(exc[1])
    self.after(1500, self.destroy)
tk.Tk.__init__ = init
runpy.run_path(sys.argv[1], run_name="__main__")
if errors:
    raise errors[0]
"""


class Examples(unittest.TestCase):
    def test_every_example_has_a_title_and_words(self):
        found = teaching.load_examples("tkinter")
        files = sorted(p.name for p in (HOME / "examples" / "tkinter").glob("*.py"))
        self.assertEqual(sorted(e["name"] for e in found), files)
        for e in found:
            self.assertGreaterEqual(len(e["keywords"]), 8, e["name"])
            self.assertLess(len(e["code"]), 3600, f"{e['name']} is too long to send")

    def test_the_right_example_is_picked(self):
        maze = teaching.pick_examples("tkinter", "Stage 2: the maze. The player walks through walls and turns "
                                                 "in the middle of a cell instead of at the cell centre.")
        self.assertEqual(maze[0]["name"], "grid_maze.py")
        closing = teaching.pick_examples("tkinter", "_tkinter.TclError: invalid command name after closing the window")
        self.assertEqual(closing[0]["name"], "game_loop.py")
        self.assertEqual(teaching.pick_examples("tkinter", "Write a short poem about the sea."), [])

    def test_examples_stay_within_the_budget(self):
        task = " ".join(w for e in teaching.load_examples("tkinter") for w in e["keywords"])
        chosen = teaching.pick_examples("tkinter", task)
        self.assertLessEqual(len(chosen), teaching.MOST_EXAMPLES)
        self.assertLessEqual(sum(len(e["code"]) for e in chosen), teaching.EXAMPLE_BUDGET)

    def test_builder_and_fixer_get_examples_but_not_the_reviewer(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch("builtins.print"):
            job = sp.new_job("g", "A maze game.", "tkinter_game", "every_step", Path(tmp))
            task = "# Build now: stage 1\n\nDraw the maze from tiles; the player moves through the corridors cell by cell."
            self.assertIn("# Worked examples", sp.code_message(job, task, role="builder"))
            self.assertIn("grid_maze.py", sp.code_message(job, task, role="fixer"))
            self.assertNotIn("# Worked examples", sp.code_message(job, task, role="reviewer"))
            job.recipe["examples"] = ""
            self.assertNotIn("# Worked examples", sp.code_message(job, task, role="builder"))

    @unittest.skipUnless(os.environ.get("DISPLAY") or os.name == "nt", "needs a screen")
    def test_every_example_runs(self):
        for path in sorted((HOME / "examples" / "tkinter").glob("*.py")):
            with self.subTest(path.name):
                run = subprocess.run([sys.executable, "-c", RUN_BRIEFLY, str(path)], capture_output=True,
                                     text=True, timeout=30)
                self.assertEqual(run.returncode, 0, run.stderr[-800:])


class Recording(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        patches = [mock.patch.object(teaching, "TRAINING", self.tmp / "training"), mock.patch("builtins.print"),
                   mock.patch.object(sp, "check_code", lambda path, empty_too=False: None),
                   mock.patch.object(sp, "still_true", lambda job, result: result)]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.job = sp.new_job("g", "A small game.", "tkinter_game", "every_step", self.tmp / "jobs")
        self.job.state.update(stage=0)

    def build(self, answers, run):
        answers = iter(answers)
        with mock.patch.object(sp, "ask", lambda *a: (next(answers), STATS)), \
                mock.patch.object(sp, "run_program", lambda *a, **k: run):
            sp.use_code(self.job, {"model": "small:4b"}, "builder", "Build stage 1.", "stage 1")
            sp.test(self.job)
        return teaching.read_steps()

    def test_a_passed_step_is_recorded_with_what_it_was_sent(self):
        steps = self.build(["Here.\n```python\nprint('hi')\n```"], GOOD_RUN)
        self.assertEqual(len(steps), 1)
        s = steps[0]
        self.assertEqual((s["role"], s["result"], s["model"], s["job"], s["stage"]), ("builder", "passed", "small:4b", "g", 1))
        self.assertEqual(s["user"], "Build stage 1.")
        self.assertIn("print('hi')", s["answer"])
        self.assertIn("Rules for this kind of program", s["system"])
        self.assertEqual(self.job.pending, [])

    def test_an_unusable_answer_is_kept_out_of_the_good_ones(self):
        steps = self.build(["I would write a loop.", "```python\nprint('hi')\n```"], GOOD_RUN)
        self.assertEqual([s["result"] for s in steps], ["unusable", "passed"])

    def test_a_failed_step_is_marked_failed(self):
        steps = self.build(["```python\nprint(x)\n```"], BAD_RUN)
        self.assertEqual([(s["result"], s["reason"]) for s in steps], [("failed", "crashed")])

    def test_summary_and_export(self):
        self.build(["```python\nprint('hi')\n```"], GOOD_RUN)
        self.build(["```python\nprint(x)\n```"], BAD_RUN)
        self.assertIn("builder: 1 passed, 1 failed", teaching.summary())
        out = self.tmp / "train.jsonl"
        self.assertEqual(teaching.export(out), (1, 0))
        example = json.loads(out.read_text().splitlines()[0])
        self.assertEqual([m["role"] for m in example["messages"]], ["system", "user", "assistant"])
        self.assertEqual(teaching.export(out, max_chars=50), (0, 1))

    def test_a_damaged_line_is_skipped(self):
        self.build(["```python\nprint('hi')\n```"], GOOD_RUN)
        with open(self.tmp / "training" / teaching.STEPS_FILE, "a") as f:
            f.write('{"half a li')
        self.assertEqual(len(teaching.read_steps()), 1)


if __name__ == "__main__":
    unittest.main()
