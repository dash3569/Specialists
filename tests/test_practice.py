import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import practice  # noqa: E402


class JobNames(unittest.TestCase):
    def test_default_prefix_keeps_old_names(self):
        self.assertEqual(practice.job_name("practice", "requests/practice/05_snake.txt"), "practice_05_snake")

    def test_other_prefix_gives_separate_jobs(self):
        self.assertEqual(practice.job_name("practice35", Path("x/01_dot_collector.txt")), "practice35_01_dot_collector")


if __name__ == "__main__":
    unittest.main()
