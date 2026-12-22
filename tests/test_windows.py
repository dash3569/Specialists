"""The Windows parts: the guarded test run, the sound kit, the running marker and the window.

Runs only on Windows (GitHub runs it on a Windows computer for every push).
"""
import os
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOME))
sys.path.insert(0, str(HOME / "tools"))

ON_WINDOWS = os.name == "nt"
if ON_WINDOWS:
    import specialists  # noqa: E402

GAME = textwrap.dedent('''
    import tkinter as tk
    root = tk.Tk()
    root.title("test game")
    canvas = tk.Canvas(root, width=300, height=200, bg="#102030", highlightthickness=0)
    canvas.pack()
    canvas.create_rectangle(20, 20, 120, 90, fill="#ff4040", outline="")
    canvas.create_oval(150, 60, 260, 170, fill="#40ff80", outline="")
    label = canvas.create_text(150, 185, text="KEYS 0", fill="white")
    keys = [0]
    def key(event):
        keys[0] += 1
        canvas.itemconfigure(label, text="KEYS %d" % keys[0])
    root.bind("<Key>", key)
    {extra}
    root.mainloop()
''')


@unittest.skipUnless(ON_WINDOWS, "Windows only")
class GuardedTestRun(unittest.TestCase):
    def run_game(self, extra="", seconds=4):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        game = Path(folder.name) / "game.py"
        game.write_text(GAME.replace("{extra}", textwrap.dedent(extra)))
        shot = Path(folder.name) / "screenshot.png"
        result = specialists.run_program(game, seconds, screenshot_to=shot)
        return result, shot

    def test_a_good_game_passes_and_gets_keys(self):
        result, shot = self.run_game()
        print(result["output"][-3000:])
        self.assertTrue(result["passed"], result["reason"] + "\n" + result["output"][-2000:])
        self.assertNotIn("HARNESS: blocked", result["output"])
        self.assertRegex(result["output"], r"KEYS [1-9]", "no key press reached the game")

    def test_the_screenshot_is_a_real_picture(self):
        result, shot = self.run_game()
        self.assertTrue(shot.exists(), "no screenshot.png\n" + result["output"][-2000:])
        data = shot.read_bytes()
        self.assertTrue(data.startswith(b"\x89PNG"))
        import zlib
        pos, raw = 8, b""
        while pos < len(data):
            length = int.from_bytes(data[pos:pos + 4], "big")
            kind = data[pos + 4:pos + 8]
            if kind == b"IDAT":
                raw += data[pos + 8:pos + 8 + length]
            pos += 12 + length
        pixels = zlib.decompress(raw)
        width = int.from_bytes(data[16:20], "big")
        row = 1 + width * 3
        colours = {pixels[r * row + 1 + c * 3: r * row + 4 + c * 3]
                   for r in range(0, len(pixels) // row, 7) for c in range(0, width, 7)}
        print("screenshot", width, "wide,", len(colours), "colours sampled")
        self.assertGreaterEqual(len(colours), 3, "the screenshot is blank (one or two flat colours)")
        self.assertIn(bytes([0xff, 0x40, 0x40]), colours, "the red rectangle isn't in the screenshot")

    def test_saving_a_high_score_at_home_is_allowed(self):
        result, _ = self.run_game('''
            import json, os
            path = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "t.json")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                json.dump({"high": 5}, f)
            with open(path) as f:
                assert json.load(f)["high"] == 5
        ''')
        self.assertTrue(result["passed"], result["reason"] + "\n" + result["output"][-2000:])
        self.assertNotIn("HARNESS: blocked", result["output"])

    def blocked(self, extra, what):
        result, _ = self.run_game(extra)
        print(result["output"][-1500:])
        self.assertFalse(result["passed"], f"{what} was allowed")
        self.assertIn("HARNESS: blocked", result["output"], f"{what} wasn't blocked by the guard")

    def test_reading_the_owners_files_is_blocked(self):
        self.blocked('''
            import os
            open(os.path.join(os.environ.get("SYSTEMROOT", "C:/Windows"), "win.ini")).read()
        ''', "reading C:\\Windows\\win.ini")

    def test_writing_outside_is_blocked(self):
        self.blocked('''
            open(r"C:\\specialists_guard_test.txt", "w").write("x")
        ''', "writing to C:\\")

    def test_starting_programs_is_blocked(self):
        self.blocked('''
            import subprocess
            subprocess.run(["cmd", "/c", "echo", "hi"])
        ''', "starting cmd")

    def test_the_network_is_blocked(self):
        self.blocked('''
            import socket
            socket.create_connection(("example.com", 80), timeout=3)
        ''', "a network connection")

    def test_calling_windows_directly_is_blocked(self):
        self.blocked('''
            import ctypes
            ctypes.windll.kernel32.GetTickCount()
        ''', "ctypes")


@unittest.skipUnless(ON_WINDOWS, "Windows only")
class SoundKit(unittest.TestCase):
    def test_plays_or_stays_silent_without_crashing(self):
        import tkinter as tk
        import soundkit
        root = tk.Tk()
        root.withdraw()
        try:
            sounds = soundkit.Sounds(root, {"blip": [("tone", 880, 0.05)], "tune": [("notes", "C5 E5", 0.05)]})
            self.assertEqual(sounds.player, "windows")
            sounds.play("blip")
            sounds.start_music("tune")
            root.update()
            time.sleep(0.2)
            sounds.stop_music()
            sounds.close()
            print("sound player after playing:", sounds.player)
        finally:
            root.destroy()


@unittest.skipUnless(ON_WINDOWS, "Windows only")
class RunningAndStop(unittest.TestCase):
    def test_a_job_marks_itself_running_and_stops_when_asked(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        job = Path(folder.name) / "job"
        job.mkdir()
        script = textwrap.dedent(f'''
            import sys, time
            sys.path.insert(0, {str(HOME)!r})
            import specialists
            from types import SimpleNamespace
            with specialists.Working(SimpleNamespace(dir=__import__("pathlib").Path({str(job)!r}))):
                time.sleep(60)
        ''')
        proc = subprocess.Popen([sys.executable, "-X", "utf8", "-c", script], stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)
        try:
            for _ in range(100):
                if (job / "running.txt").exists():
                    break
                time.sleep(0.1)
            self.assertEqual((job / "running.txt").read_text().strip(), str(proc.pid))
            import specialists_window
            self.assertTrue(specialists_window.windows_alive(proc.pid))
            (job / "stop.txt").write_text("stop\n")
            out, _ = proc.communicate(timeout=10)
        finally:
            if proc.poll() is None:
                proc.kill()
        self.assertEqual(proc.returncode, 130, out)
        self.assertIn("Stopped", out)
        self.assertFalse((job / "running.txt").exists())
        self.assertFalse(specialists_window.windows_alive(proc.pid))


@unittest.skipUnless(ON_WINDOWS, "Windows only")
class TheWindow(unittest.TestCase):
    def test_it_opens_and_closes(self):
        import tkinter as tk
        import specialists_window
        root = tk.Tk()
        window = specialists_window.Window(root)
        self.assertIsInstance(window.terminal, specialists_window.WindowsTerminal)
        root.after(2500, root.destroy)
        root.mainloop()


if __name__ == "__main__":
    unittest.main(verbosity=2)
