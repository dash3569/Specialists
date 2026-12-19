"""The settings: the file, and what specialists.py does with it. No AI and no screen needed."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import settings_tab  # noqa: E402
import specialists  # noqa: E402

OLD = "# A comment: keep me\nmodel: big\nollama_url: http://127.0.0.1:11434\n# More\ncontext_size: 32768\n"


class Settings(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "settings.txt"
        self.path.write_text(OLD)

    def sent(self, role):
        """What would be sent to Ollama for this role."""
        with mock.patch.object(specialists, "receive", lambda settings, payload, label: payload), mock.patch.object(specialists, "fresh_start"), \
                mock.patch.object(specialists, "model_capabilities", return_value=set()):
            return specialists.ask(specialists.load_settings(self.path), specialists.load_specialist(role), "s", "u", "l")

    def test_saving_keeps_the_rest(self):
        settings_tab.save_settings(self.path, {"model": "big", "context_size": "32768", "model_x": None})
        self.assertEqual(self.path.read_text(), OLD)
        settings_tab.save_settings(self.path, {"model": "new:1b", "model_story_checker": "small:9b"})
        self.assertEqual(self.path.read_text(), OLD.replace("big", "new:1b") + "model_story_checker: small:9b\n")
        settings_tab.save_settings(self.path, {"model": "big", "model_story_checker": None})
        self.assertEqual(self.path.read_text(), OLD)
        self.assertEqual([p.name for p in self.path.parent.iterdir()], ["settings.txt"])

    def test_what_is_sent(self):
        before = self.sent("story_checker")
        self.assertEqual(before["model"], "big")
        self.assertNotIn("num_thread", before["options"])
        settings_tab.save_settings(self.path, {"cpu_threads": "3", "model_story_checker": "small:9b", "context_size": "16384"})
        after = self.sent("story_checker")
        self.assertEqual((after["model"], after["options"]["num_thread"], after["options"]["num_ctx"]), ("small:9b", 3, 16384))
        self.assertEqual(self.sent("story_planner")["model"], "big")
        settings_tab.save_settings(self.path, {"cpu_threads": "auto"})
        self.assertNotIn("num_thread", self.sent("story_planner")["options"])

    def test_every_role_is_listed(self):
        found = settings_tab.roles()
        self.assertEqual(found["story_checker"], "Story checker")
        self.assertEqual(found["builder_multi"], "Builder (big games)")


if __name__ == "__main__":
    unittest.main()
