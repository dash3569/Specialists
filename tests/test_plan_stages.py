"""Reading the stages of a plan, including the slips small models make in the headings."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import specialists as sp  # noqa: E402


class PlanStages(unittest.TestCase):
    def test_normal_headings(self):
        plan = "## Summary\nA game.\n\n## Stage 1: Window\n- open it\n\n## Stage 2: Moving\n- arrows\n\n## Checklist\n1. x"
        stages = sp.parse_plan(plan)
        self.assertEqual([s["title"] for s in stages], ["Window", "Moving"])
        self.assertEqual(stages[1]["text"], "- arrows")

    def test_slips_in_the_stage_number_still_count(self):
        plan = ("## Stage 1: Window\n- a\n\n## Stage 2: Moving\n- b\n\n## Stage 3: Dots\n- c\n\n"
                "## Stage -4: Win Screen and Restart\n- d\n\n## Must be true\n1. [Stage 1] x")
        self.assertEqual([s["title"] for s in sp.parse_plan(plan)], ["Window", "Moving", "Dots", "Win Screen and Restart"])

    def test_bold_and_hash_headings(self):
        plan = "## **Stage 1: Window**\n- a\n\n### Stage #2 - Moving\n- b\n"
        self.assertEqual([s["title"] for s in sp.parse_plan(plan)], ["Window", "Moving"])

    def test_no_stages_means_one_whole_program_stage(self):
        self.assertEqual(sp.parse_plan("Just do it.")[0]["title"], "Whole program")


if __name__ == "__main__":
    unittest.main()
