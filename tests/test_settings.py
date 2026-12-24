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

    def test_chat_ai_is_only_for_the_chat(self):
        import chat_tab
        with mock.patch.object(settings_tab, "SETTINGS", self.path):
            self.assertEqual(chat_tab.ChatPage.settings(None)[2], "big")
            settings_tab.save_settings(self.path, {"chat_model": "gemma4:e4b"})
            self.assertEqual(chat_tab.ChatPage.settings(None)[2], "gemma4:e4b")
        for role in ("builder", "fixer", "reviewer", "planner"):
            self.assertEqual(self.sent(role)["model"], "big")

    def test_chat_ai_in_the_tab(self):
        import os
        import tkinter as tk
        if not (os.environ.get("DISPLAY") or os.name == "nt"):
            self.skipTest("needs a screen")
        root = tk.Tk()
        try:
            tabs = settings_tab.ttk.Notebook(root)
            colours = {"bg": "#000", "panel": "#111", "text": "#fff", "dim": "#888", "accent": "#08f", "good": "#0f0", "bad": "#f00", "warn": "#ff0"}
            tab = settings_tab.SettingsTab(tabs, colours, self.path)
            self.assertEqual(tab.chat.get(), settings_tab.SAME)
            tab.sizes = {"big": 18.0, "gemma4:e4b": 6.6}
            tab.chat.set("gemma4:e4b")
            tab.save()
            self.assertIn("chat_model: gemma4:e4b", self.path.read_text())
            self.assertIn("model: big", self.path.read_text())
            tab.chat.set(settings_tab.SAME)
            tab.save()
            self.assertNotIn("chat_model", self.path.read_text())
        finally:
            root.destroy()

    def test_every_role_is_listed(self):
        found = settings_tab.roles()
        self.assertEqual(found["story_checker"], "Story checker")
        self.assertEqual(found["builder_multi"], "Builder (big games)")


if __name__ == "__main__":
    unittest.main()
