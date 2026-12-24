"""The mouse and the pause key, with a real window. Needs a screen: run it on an invisible one (Xvfb).

    python3 -B jobs/star_swarm/tests/test_mouse_and_pause.py
"""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "jobs/star_swarm"), str(ROOT / "tools"), str(ROOT)]
INVISIBLE = os.environ.get("STAR_SWARM_TEST_SCREEN") == "yes"


@unittest.skipUnless(INVISIBLE, "needs its own screen: run this file by itself")
class MouseAndPause(unittest.TestCase):
    def setUp(self):
        import game
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        game.SAVE_FILE = os.path.join(self.tmp.name, "star_swarm.json")        # never the owner's high score
        self.app = game.App()
        self.root, self.canvas = self.app.root, self.app.canvas
        self.assertTrue(self.app.fullscreen)                                    # that is how it opens
        self.app.toggle_fullscreen()
        self.root.geometry("720x540+150+90")
        self.root.focus_force()
        self.wait(0.3)
        self.addCleanup(self.app.quit)

    def wait(self, seconds):
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            self.root.update()
            time.sleep(0.004)

    def move(self, x, y):
        """Put the real pointer somewhere, counted from the window's corner."""
        self.root.event_generate("<Motion>", warp=True, x=x, y=y)
        self.root.update_idletasks()

    def pointer(self):
        return (self.root.winfo_pointerx() - self.canvas.winfo_rootx(), self.root.winfo_pointery() - self.canvas.winfo_rooty())

    def button(self, what, number):
        self.canvas.event_generate(f"<Button{what}-{number}>", x=300, y=300)

    def key(self, what="Press", name="p"):
        self.root.event_generate(f"<Key{what}>", keysym=name)

    def test_the_mouse_stays_in_while_playing(self):
        self.app.start()
        for spot in ((-120, 200), (850, 200), (300, -60), (300, 620), (-100, -60)):
            self.move(*spot)
            self.wait(0.15)
            x, y = self.pointer()
            self.assertTrue(0 <= x < 720 and 0 <= y < 540, (spot, x, y))
        self.move(-120, 300)
        self.wait(0.2)
        self.assertEqual(self.app.world.ship_x, 15)                             # the ship went to the edge as well

    def test_the_mouse_is_free_in_menus_and_when_paused(self):
        self.move(-120, 200)
        self.wait(0.15)
        self.assertEqual(self.pointer(), (-120, 200))                           # title screen
        self.app.start()
        self.wait(0.15)
        self.assertGreaterEqual(self.pointer()[0], 0)
        self.key()
        self.move(-120, 200)
        self.wait(0.15)
        self.assertEqual((self.app.state, self.pointer()), ("paused", (-120, 200)))

    def test_a_wide_window_keeps_it_in_the_playfield(self):
        self.root.geometry("900x450+60+90")
        self.wait(0.3)
        self.app.start()
        self.move(10, 200)
        self.wait(0.15)
        self.assertGreaterEqual(self.pointer()[0], 150)                         # the black edge is 150 wide

    def push(self, dx, dy):
        """Push the mouse as a hand would (a warp jumps over the fence, a push doesn't)."""
        import ctypes
        x11, xtst = ctypes.CDLL("libX11.so.6"), ctypes.CDLL("libXtst.so.6")
        x11.XOpenDisplay.restype = ctypes.c_void_p
        screen = ctypes.c_void_p(x11.XOpenDisplay(None))
        xtst.XTestFakeRelativeMotionEvent(screen, dx, dy, ctypes.c_ulong(0))
        x11.XSync(screen, 0)
        x11.XCloseDisplay(screen)

    def test_a_fast_flick_never_gets_out(self):
        self.app.start()
        self.move(300, 300)
        self.wait(0.2)
        self.assertIsNotNone(self.app.fence.where)
        corners = [(150 * a, 150 * b) for a in (-1, 1) for b in (-1, 1) for _ in range(8)]      # hard, but as a hand can
        for flick in [(-2000, 0), (3000, 0), (0, -2000), (0, 3000)] + corners:
            self.push(*flick)
            x, y = self.pointer()                                               # at once: the game had no time to react
            self.assertTrue(0 <= x < 720 and 0 <= y < 540, (flick, x, y))
        self.key()
        self.assertIsNone(self.app.fence.where)
        self.push(-2000, 0)
        self.assertLess(self.pointer()[0], 0)                                   # paused: free again

    def test_only_a_lasting_loss_of_focus_pauses(self):
        import subprocess
        code = ("import sys,time,tkinter as tk; r=tk.Tk(); r.geometry('100x100+10+10'); r.update(); print('up',flush=True)\n"
                "for line in sys.stdin:\n    r.focus_force(); r.update(); print('mine',flush=True)")
        other = subprocess.Popen([sys.executable, "-c", code], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.addCleanup(lambda: other.communicate())
        other.stdout.readline()
        self.app.start()
        self.wait(0.1)

        def take_focus():
            other.stdin.write("take\n"); other.stdin.flush(); other.stdout.readline()
        take_focus()
        self.wait(0.08)
        self.root.focus_force()
        self.wait(0.5)
        self.assertEqual(self.app.state, "playing")
        take_focus()
        self.wait(0.6)
        self.assertEqual(self.app.state, "paused")

    def test_p_pauses_and_resumes(self):
        self.app.start()
        for name, state in (("p", "paused"), ("p", "playing"), ("P", "paused"), ("P", "playing")):
            self.key(name=name)
            self.key("Release", name)
            self.assertEqual(self.app.state, state)
            self.wait(0.1)

    def test_holding_p_pauses_only_once(self):
        self.app.start()
        self.key()
        for _ in range(9):
            self.wait(0.03)
            self.key("Release")
            self.key()
        self.assertEqual(self.app.state, "paused")

    def test_two_players_hand_over_the_mouse(self):
        x, y = next((b[0], b[1]) for b in self.app.buttons if b[4] == self.app.start_two)
        click = lambda: self.canvas.event_generate("<ButtonPress-1>", x=int(x * self.app.scale), y=int(y * self.app.scale))
        click()
        first = self.app.world
        self.assertEqual((self.app.state, self.app.match.two), ("playing", True))
        first.score = 700
        first.lose_ship()
        self.wait(1.6)
        self.assertEqual((self.app.state, self.app.match.turn), ("ready", 1))
        self.assertIsNone(self.app.fence.where)                                 # the mouse is free between turns
        self.app.ready_at = self.app.clock
        click()
        self.assertEqual(self.app.state, "ready")                               # too soon: that was the last player
        self.wait(0.8)
        clock = self.app.world.clock
        click()
        self.assertEqual(self.app.state, "playing")
        self.wait(0.1)
        self.assertGreater(self.app.world.clock, clock)
        self.assertEqual((self.app.world.score, first.score, first.lives), (0, 700, 2))
        self.assertEqual(self.app.world.shots, [])                              # the click to begin is not a shot

    def test_p_does_nothing_on_the_title_screen(self):
        self.key()
        self.assertEqual(self.app.state, "title")

    def test_both_buttons_fire(self):
        self.app.start()
        world = self.app.world
        self.button("Press", 3)
        self.wait(0.7)
        self.assertEqual(self.app.state, "playing")                             # the right button no longer pauses
        self.assertGreaterEqual(len(world.shots), 2)
        self.button("Press", 1)
        self.button("Release", 3)
        self.assertTrue(world.firing)                                          # the left one is still down
        self.button("Release", 1)
        self.assertFalse(world.firing)

    def test_the_right_button_does_not_press_menu_buttons(self):
        x, y, *_ = self.app.buttons[0]
        self.canvas.event_generate("<ButtonPress-3>", x=int(x * self.app.scale), y=int(y * self.app.scale))
        self.assertEqual(self.app.state, "title")


if __name__ == "__main__":
    if not INVISIBLE:
        import specialists
        number, screen = specialists.start_xvfb(specialists.find_xvfb())
        os.environ.update(DISPLAY=f":{number}", STAR_SWARM_TEST_SCREEN="yes")
        import subprocess
        try:
            code = subprocess.run([sys.executable, "-B", __file__, "-v"]).returncode
        finally:
            specialists.stop_xvfb(number, screen)
        sys.exit(code)
    unittest.main()
