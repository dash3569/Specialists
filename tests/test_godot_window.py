"""Opens the Specialists window with an empty scratch jobs folder and checks the Godot choices in it.

    python -X utf8 tests/test_godot_window.py      (a window shows for a few seconds; no AI model is used)
"""
import gc
import json
import sys
import tempfile
import tkinter as tk
import unittest
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HOME))
import settings_tab as T  # noqa: E402
import specialists_window as W  # noqa: E402

sys.path.insert(0, str(HOME / "tools"))
import godot_kit  # noqa: E402

try:
    GODOT = bool(godot_kit.find_godot())
except godot_kit.GodotMissing:
    GODOT = False


def inside(widget, kind):
    return [w for c in widget.winfo_children() for w in ([c] if isinstance(c, kind) else []) + inside(c, kind)]


class Window(unittest.TestCase):
    def setUp(self):
        # A closed window must be cleaned up by the thread that made it, or Tk ends the whole program
        gc.disable()
        self.addCleanup(gc.enable)
        self.addCleanup(gc.collect)

    @unittest.skipUnless(GODOT, "needs Godot")
    def test_new_game_and_play(self):
        with tempfile.TemporaryDirectory() as tmp:
            W.JOBS = Path(tmp) / "jobs"
            W.REQUESTS = Path(tmp) / "requests"
            W.JOBS.mkdir()
            root = tk.Tk()
            window = W.Window(root)
            started = []
            window.launch = lambda name, *args: started.append(args) or True
            window.new_job()
            root.update()
            dialog = next(w for w in root.winfo_children() if isinstance(w, tk.Toplevel))
            text, radios = inside(dialog, tk.Text)[0], inside(dialog, tk.Radiobutton)
            radios[1].invoke()
            radios[2].invoke()
            self.assertTrue(text.get("1.0", "end").startswith("Create a 2D ... game in Godot 4."))
            text.insert("end", "Catch falling balls with a paddle. " * 4)
            radios[0].invoke()
            self.assertIn("tkinter", text.get("1.0", "2.0"))
            self.assertIn("Catch falling balls", text.get("1.0", "end"))
            radios[2].invoke()
            root.update()
            start = next(b for b in inside(dialog, W.ttk.Button) if b.cget("text") == "Start")
            self.assertLessEqual(start.winfo_rooty() + start.winfo_height(), dialog.winfo_rooty() + dialog.winfo_height(), "Start is cut off")
            inside(dialog, tk.Entry)[0].insert(0, "try_godot")
            start.invoke()
            self.assertEqual(started[0][-1], "godot_game")

            game = W.JOBS / "g" / "game"
            game.mkdir(parents=True)
            (game / "project.godot").write_text("x")
            (W.JOBS / "g" / "job.json").write_text(f'{{"phase": "done", "play_file": {str(game / "project.godot")!r}}}'.replace("'", '"'))
            window.selected, run = "g", []
            real, W.subprocess.Popen = W.subprocess.Popen, lambda command, **more: run.append(command)
            try:
                window.do_play()
            finally:
                W.subprocess.Popen = real
            self.assertIn("Godot_v4", run[0][0])
            self.assertEqual(run[0][1:], ["--path", str(game)])
            root.destroy()

    def test_copy_and_paste_buttons(self):
        with tempfile.TemporaryDirectory() as tmp:
            W.JOBS, W.REQUESTS = Path(tmp) / "jobs", Path(tmp) / "requests"
            game = W.JOBS / "g" / "game"
            game.mkdir(parents=True)
            (game / "main.gd").write_text("extends Node2D\n")
            (game / "project.godot").write_text("x")
            (W.JOBS / "g" / "problem.txt").write_text("- main.gd line 1: pretend")
            (W.JOBS / "g" / "job.json").write_text(json.dumps({
                "recipe": "godot_game", "pause": "none", "phase": "stuck", "stages": [{"title": "One", "text": "Files: main.gd"}], "stage": 0,
                "fixes": 0, "fix_for": "stage", "review_round": 0, "step": 0, "problems": [], "steps": []}))
            root = tk.Tk()
            window, started, said = W.Window(root), [], []
            window.launch = lambda name, *args: started.append(args) or True
            real, W.messagebox.showinfo = W.messagebox.showinfo, lambda title, words, **more: said.append(words)
            try:
                mine = root.clipboard_get()
            except tk.TclError:
                mine = ""
            try:
                root.clipboard_clear()
                window.selected = "g"
                window.refresh_once()
                root.update()
                for key in ("copy", "paste", "play"):
                    self.assertFalse(window.buttons[key].instate(["disabled"]), key)
                    b = window.buttons[key]
                    self.assertLessEqual(b.winfo_rootx() + b.winfo_width(), root.winfo_rootx() + root.winfo_width(), key + " is cut off")
                window.buttons["copy"].invoke()
                self.assertTrue(said[-1].startswith("Copied"), said)
                self.assertIn("main.gd line 1: pretend", root.clipboard_get())
                window.buttons["paste"].invoke()
                dialog = next(w for w in root.winfo_children() if isinstance(w, tk.Toplevel))
                box, use = inside(dialog, tk.Text)[0], next(b for b in inside(dialog, W.ttk.Button) if b.cget("text") == "Use and test it")
                self.assertEqual(box.get("1.0", "end").strip(), "", "the request itself must not be offered as the answer")
                use.invoke()
                self.assertEqual(started, [])
                box.insert("1.0", "Done.\n\n### FILE: main.gd\n```gdscript\nextends Node2D\n```")
                use.invoke()
                self.assertEqual(started[0][:2], ("paste-answer", "g"))
                self.assertIn("### FILE: main.gd", Path(started[0][2]).read_text())
            finally:
                W.messagebox.showinfo = real
                root.clipboard_clear()
                if mine:
                    root.clipboard_append(mine)
                    root.update()
                root.destroy()

    def test_unchecked_lessons_are_not_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            W.JOBS = Path(tmp) / "jobs"
            (W.JOBS / "g").mkdir(parents=True)
            (W.JOBS / "g" / "lessons.md").write_text("1. A rule.\n")
            state = {"recipe": "godot_game", "phase": "done", "steps": [], "stages": []}
            (W.JOBS / "g" / "job.json").write_text(json.dumps(state))
            settings, W.settings_tab.SETTINGS = W.settings_tab.SETTINGS, Path(tmp) / "settings.txt"
            W.settings_tab.SETTINGS.write_text("model: x\ncheck_lessons: yes\nollama_url: http://127.0.0.1:9\n")
            root = tk.Tk()
            window, started, asked = W.Window(root), [], []
            window.launch = lambda name, *args: started.append(args) or True
            real, W.messagebox.askyesno = W.messagebox.askyesno, lambda title, words, **more: asked.append(words) or len(asked) == 1
            try:
                window.selected = "g"
                window.refresh_once()
                self.assertFalse(window.buttons["copy"].instate(["disabled"]))
                window.do_lessons()
                self.assertEqual(started, [("check-lessons", "g")])
                (W.JOBS / "g" / "job.json").write_text(json.dumps({**state, "lessons_checked": "Claude Code"}))
                (W.JOBS / "g" / "lessons_check.md").write_text("Checked by Claude Code.\n")
                window.refresh_once()
                self.assertTrue(window.buttons["copy"].instate(["disabled"]))
                window.do_lessons()                      # answered No: nothing is added
                self.assertIn("Checked by Claude Code.", asked[-1])
            finally:
                W.messagebox.askyesno, W.settings_tab.SETTINGS = real, settings
                root.destroy()

    def test_with_and_without_the_terminal(self):
        kept = W.JOBS, W.settings_tab.SETTINGS
        with tempfile.TemporaryDirectory() as tmp:
            W.JOBS, W.settings_tab.SETTINGS = Path(tmp), Path(tmp) / "settings.txt"
            try:
                for choice, panes in (("yes", 2), ("no", 1)):
                    W.settings_tab.SETTINGS.write_text(f"model: x\nshow_terminal: {choice}\nollama_url: http://127.0.0.1:9\n")
                    root = tk.Tk()
                    window = W.Window(root)
                    root.update()
                    self.assertEqual(len(window.rows.panes()), panes)
                    self.assertEqual(any("terminal" in str(b.cget("text")) for b in inside(root, W.ttk.Button)), choice == "yes")
                    window.switch("chat")
                    window.switch("build")
                    window.close()
            finally:
                W.JOBS, W.settings_tab.SETTINGS = kept

    @unittest.skipUnless(sys.platform.startswith("linux"), "the built-in terminal (xterm) is Linux only")
    def test_the_terminal_ends_with_its_window(self):
        started = []

        class PretendXterm:
            def __init__(self, *args, **kwargs):
                self.ended = False
                started.append(self)

            def poll(self):
                return 0 if self.ended else None

            def terminate(self):
                self.ended = True

            def wait(self, timeout=None):
                return 0

        real, W.subprocess.Popen = W.subprocess.Popen, PretendXterm
        try:
            root = tk.Tk()
            terminal = W.Terminal(root)
            terminal.pack()
            terminal.start()
            root.update()
            root.destroy()                 # closed without the window's own Close, as the tests and a crash do
        finally:
            W.subprocess.Popen = real
        self.assertEqual(len(started), 1)
        self.assertTrue(started[0].ended)

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux only")
    def test_the_terminal_ends_when_its_program_is_killed(self):
        import os
        import signal
        import subprocess
        import time
        parent = subprocess.Popen([sys.executable, "-c", "import signal, subprocess, sys, time; sys.path.insert(0, sys.argv[1]); "
                                   "signal.signal(signal.SIGHUP, signal.SIG_IGN); "          # as when started with nohup
                                   "import specialists_window as W; "
                                   "p = subprocess.Popen(['sleep', '60'], preexec_fn=W.end_with_parent); "
                                   "print(p.pid, flush=True); time.sleep(60)", str(HOME)], stdout=subprocess.PIPE, text=True)
        child = int(parent.stdout.readline())
        parent.stdout.close()
        parent.kill()
        parent.wait()
        for _ in range(50):
            try:
                os.kill(child, 0)
            except ProcessLookupError:
                break
            if Path(f"/proc/{child}/stat").read_text().split()[2] == "Z":
                break                      # ended, waiting to be cleaned up
            time.sleep(0.1)
        else:
            os.kill(child, signal.SIGKILL)
            self.fail("the terminal outlived the program that started it")

    def test_settings_keep_the_same(self):
        self.assertEqual((T.same("builder_godot"), T.same("builder")), (T.LIKE_BIG, T.SAME))
        self.assertEqual(T.roles()["fixer_godot"], "Fixer (Godot)")


if __name__ == "__main__":
    unittest.main(verbosity=2)
