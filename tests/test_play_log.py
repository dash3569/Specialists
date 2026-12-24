"""The play log says a shape disappeared only when one really went away: not when text changed or a shape moved."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import specialists as sp  # noqa: E402

GAME = '''
import tkinter as tk
root = tk.Tk()
c = tk.Canvas(root, width=300, height=200, bg="gray")
c.pack()
player = c.create_rectangle(10, 10, 30, 30, fill="green")
dot = c.create_oval(200, 100, 210, 110, fill="red")
coin = c.create_oval(100, 150, 110, 160, fill="yellow")
label = c.create_text(150, 10, text="Time: 30")
t = [30]

def tick():
    t[0] -= 1
    c.itemconfig(label, text=f"Time: {t[0]}")      # text changes every second
    c.move(player, 5, 0)                           # the player moves every second
    if t[0] == 27:
        c.delete(coin)                             # one shape really goes away, once
    root.after(1000, tick)

root.after(1000, tick)
root.mainloop()
'''


@unittest.skipUnless(os.name != "nt" and os.environ.get("DISPLAY"), "needs the Linux sandbox")
class PlayLog(unittest.TestCase):
    def test_only_real_disappearances_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "game.py"
            path.write_text(GAME)
            result = sp.run_program(path, 6)
        log = sp.play_log(result["output"]).splitlines()
        self.assertGreaterEqual(len(log), 5, result["output"][-1500:])
        gone = [line.split("disappeared: ")[1].split(";")[0] for line in log]
        self.assertEqual(gone.count("1"), 1, log)
        self.assertEqual(set(gone) - {"0", "1"}, set(), log)
        self.assertTrue(any("green x1" in line for line in log[1:]), log)


if __name__ == "__main__":
    unittest.main()
