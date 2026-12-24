"""The fixer gets one problem at a time. No model is used: its answers are made up here."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import specialists as sp  # noqa: E402

GOOD = {"passed": True, "reason": "ok", "output": ""}
BAD = {"passed": False, "reason": "crashed", "output": "NameError: x"}


def edit(old, new):
    return f"Changed it.\n\n<<<<<<< SEARCH\n{old}\n=======\n{new}\n>>>>>>> REPLACE\n"


class OneProblem(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.job = sp.new_job("g", "A small test game, please.", "tkinter_game", "every_step", Path(self.tmp.name))
        self.job.code_path.write_text("a = 1\nb = 1\n")
        self.job.state.update(phase="done", stages=[{"title": "t", "text": "t"}], stage=1)
        self.asked = []

    def run_job(self, answers, results):
        answers, results = iter(answers), iter(results)

        def call(job, settings, role, user, label):
            self.asked.append((role, user))
            job.state["step"] += 1
            return next(answers)
        with mock.patch.object(sp, "call", call), mock.patch.object(sp, "test", lambda job: next(results)), \
                mock.patch("builtins.print"):
            sp.advance(self.job, {})

    def report(self, text="1. First thing.\n   More about it.\n2. Second thing."):
        with mock.patch("builtins.print"):
            sp.report_problems(self.job, text)

    def test_split(self):
        self.assertEqual(sp.split_problems("1. One\n   a. more\n2) Two"), ["One\n   a. more", "Two"])
        self.assertEqual(sp.split_problems("It is too fast."), ["It is too fast."])
        self.assertEqual(sp.split_problems("In level 2:\n1. One\n2. Two"), ["In level 2:\n\nOne", "In level 2:\n\nTwo"])

    def test_one_after_the_other(self):
        self.report()
        self.run_job([edit("a = 1", "a = 2")], [GOOD])
        self.assertIn("First thing", self.asked[0][1])
        self.assertIn("More about it", self.asked[0][1])
        self.assertNotIn("Second thing", self.asked[0][1])
        self.assertEqual(self.job.state["phase"], "review_fix")
        self.run_job([edit("b = 1", "b = 2")], [GOOD])
        self.assertIn("Second thing", self.asked[1][1])
        self.assertNotIn("First thing", self.asked[1][1])
        self.assertEqual(self.job.state["phase"], "review")
        self.assertEqual(self.job.code(), "a = 2\nb = 2\n")

    def test_useless_answers_skip_only_that_problem(self):
        self.report()
        self.run_job(["no code", "no code again"], [])
        self.assertEqual(self.job.state["todo"], ["Second thing."])
        self.assertIn("First thing", self.job.state["unresolved"])
        self.run_job([edit("b = 1", "b = 2")], [GOOD])
        self.assertEqual(self.job.code(), "a = 1\nb = 2\n")

    def test_failed_repairs_put_the_program_back(self):
        self.report()
        self.run_job([edit("a = 1", "a = x")], [BAD])
        self.assertEqual(self.job.state["phase"], "fix")
        for i in range(3):
            self.run_job([edit("a = x" + "#" * i, "a = x" + "#" * (i + 1))], [BAD])
        self.assertIn("First thing", self.asked[1][1])      # the repair is told what was being fixed
        self.run_job([edit("b = 1", "b = 2")], [GOOD])
        self.assertEqual(self.job.code(), "a = 1\nb = 2\n")
        self.assertEqual(self.job.state["phase"], "review")

    def test_reviewer_list_is_split_and_state_survives_saving(self):
        self.job.state["phase"] = "review"
        self.run_job(["## Problems\n\n1. Alpha\n2. Beta\n\nVERDICT: FIX"], [])
        again = sp.open_job(Path(self.tmp.name), "g")
        self.assertEqual(again.state["phase"], "review_fix")
        self.assertEqual([t.splitlines()[0] for t in again.state["todo"]], ["Alpha", "Beta"])
        json.dumps(again.state)

    def test_old_job_without_a_list_still_works(self):
        self.job.state.update(phase="review_fix", fix_for="review", review_round=1)
        (self.job.dir / "problem.txt").write_text("Old style list")
        self.run_job([edit("a = 1", "a = 2")], [GOOD])
        self.assertEqual(self.job.state["phase"], "review")

    def test_unusable_answer_while_building_still_stops(self):
        self.job.state.update(phase="build", stage=0, fix_for="stage")
        with self.assertRaises(sp.Stop):
            self.run_job(["nothing", "nothing"], [])


if __name__ == "__main__":
    unittest.main()
