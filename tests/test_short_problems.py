"""Long reviewer problems are asked again as short findings before the fixer gets them."""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import specialists as sp  # noqa: E402

LONG = ("The red dot disappears: in `tick` the dot is deleted. Actually, looking at the log again, maybe not. "
        "Let's look at `spawn_dot`. " * 10)


class Job:
    def __init__(self):
        self.notes = []

    def note(self, text):
        self.notes.append(text)


class ShortProblems(unittest.TestCase):
    def test_only_long_problems_are_shortened(self):
        asked = []

        def fake_call(job, settings, role, user, label):
            asked.append((role, user))
            return "1. In `spawn_dot` the new dot is placed inside the player; place it away from the player."

        with mock.patch.object(sp, "call", fake_call):
            short = sp.shorten_problems(Job(), {}, f"1. The score never shows in `draw`.\n2. {LONG}")
        self.assertEqual(len(asked), 1)
        self.assertEqual(asked[0][0], "problem_shortener")
        self.assertIn("Let's look", asked[0][1])
        self.assertEqual(short, ["The score never shows in `draw`.",
                                 "In `spawn_dot` the new dot is placed inside the player; place it away from the player."])

    def test_a_useless_answer_keeps_the_original(self):
        for answer in ("", "ok", LONG + LONG):
            with mock.patch.object(sp, "call", lambda *a, answer=answer: answer):
                self.assertEqual(sp.shorten_problems(Job(), {}, f"1. {LONG}"), [LONG.strip()])

    def test_shortener_uses_the_reviewers_model(self):
        spec = sp.load_specialist("problem_shortener")
        self.assertEqual(spec["like"], "reviewer")
        self.assertLessEqual(spec["max_output"], 400)

    def test_reviewer_is_told_to_be_short(self):
        self.assertIn("at most three sentences", sp.load_specialist("reviewer")["instructions"])


if __name__ == "__main__":
    unittest.main()
