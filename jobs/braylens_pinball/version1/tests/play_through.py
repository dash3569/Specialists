"""Plays the real game on an invisible screen and saves pictures: python3 play_through.py FOLDER [WIDTHxHEIGHT]
Uses a temporary home folder, so the real high score is never touched."""
import os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.dont_write_bytecode = True
if "DRIVEN" not in os.environ:
    sys.path.insert(0, str(ROOT))
    import specialists as sp
    home = tempfile.mkdtemp(); size = sys.argv[2] if len(sys.argv) > 2 else "1920x1080"
    x = subprocess.Popen([sp.find_xvfb(), ":87", "-screen", "0", size + "x24"], stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    try:
        code = subprocess.call([sys.executable, __file__, sys.argv[1]], env=dict(os.environ, DISPLAY=":87", HOME=home, DRIVEN="1"))
    finally:
        x.terminate(); shutil.rmtree(home, ignore_errors=True)
    sys.exit(code)

import builtins, traceback, tkinter as tk
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "game"))
played = {}
builtins._specialists_sound_played = lambda n: played.__setitem__(n, played.get(n, 0) + 1)
import main, table as T
from PIL import Image
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
bad = []
tk.Tk.report_callback_exception = lambda self, *e: (bad.append(e), traceback.print_exception(*e))
root = tk.Tk(); g = main.Game(root)


def wait(secs, act=None):
    end = time.time() + secs; n = g.frame; t0 = time.time()
    while time.time() < end:
        if act: act()
        root.update(); time.sleep(.001)
    return (g.frame - n) / (time.time() - t0)


def key(k, hold=.06):
    root.focus_force(); root.event_generate("<KeyPress>", keysym=k); wait(hold); root.event_generate("<KeyRelease>", keysym=k); wait(.06)


def shot(name):
    root.update(); raw = str(out / "x.xwd")
    subprocess.run(["xwd", "-root", "-silent", "-out", raw], check=True)
    d = open(raw, "rb").read(); import struct
    h = struct.unpack(">25I", d[:100]); w, hh, line, start = h[4], h[5], h[12], h[0] + h[19] * 12
    Image.frombuffer("RGB", (w, hh), d[start:start + line * hh], "raw", "BGRX", line, 1).save(out / f"{name}.png"); os.remove(raw)


def check(ok, what):
    print("ok  " if ok else "BAD ", what)
    if not ok: bad.append(what)


print("title frames/s", round(wait(2))); shot("1_title")
key("space"); check(g.screen == "play" and g.table.phase == "ready", "space starts, ball waits"); wait(.3); g.root.update(); shot("2_ready")
key("space"); check(g.table.phase == "play", "one press launches")
print("play frames/s", round(wait(1.6))); 
key("p"); y = g.table.y; wait(.4); check(g.paused and g.table.y == y, "P pauses"); shot("3_paused"); key("p"); check(not g.paused, "P goes on")
key("Escape"); check(g.paused, "first Escape only pauses"); key("p")
root.event_generate("<KeyPress>", keysym="Control_L")
for _ in range(12):                                        # what a held key looks like to the program
    root.event_generate("<KeyRelease>", keysym="Control_L"); root.event_generate("<KeyPress>", keysym="Control_L"); root.update(); time.sleep(.005)
wait(.2); check(g.table.held[0] and g.table.angles[0] == T.RAISED, "a held flipper stays up")
root.event_generate("<KeyRelease>", keysym="Control_L"); wait(.3); check(not g.table.held[0] and g.table.angles[0] == T.REST, "and drops when let go")
root.event_generate("<KeyPress>", keysym="Control_R"); wait(.2); check(g.table.held == [False, True], "right Ctrl is the right flipper"); root.event_generate("<KeyRelease>", keysym="Control_R"); wait(.1)
key("Left"); check(g.table.held == [False, False], "arrows do nothing now")
key("m"); check(g.sounds.is_muted(), "M mutes"); key("m"); check(not g.sounds.is_muted(), "M again")
if g.table.phase != "play": key("space"); wait(1.5)
g.table.lit = {0, 1, 2, 4, 5}; g.table.x, g.table.y = 178, 285; g.table.vx, g.table.vy = 0, 60; g.table.gate = True; g.table.phase = "play"
wait(.2); check(g.table.party > 0, "six pups start the party"); print("fireworks frames/s", round(wait(1.6))); shot("4_great"); wait(4); check(not g.table.party, "party ends")
for n in range(3):
    t = g.table
    if t.phase == "ready": key("space")
    t.clock = 11; t.x, t.y, t.gate = 286, 930, True; wait(.5)
    if n == 0: check(t.balls == 2, "a lost ball costs one"); shot("5_lost")
    wait(1.8)
check(g.table.phase == "over", "game over after three"); wait(.3); shot("6_over")
best = g.table.score; check(main.load_high_score() == best > 0, "high score saved")
key("h"); check(main.load_high_score() == 0, "H resets it"); key("space"); check(g.table.phase == "ready" and g.table.score == 0, "space plays again")
g.table.score = 777; g.quit(); check(main.load_high_score() == 777, "closing saves the high score")
print("sounds", played); print("PROBLEMS" if bad else "ALL GOOD"); sys.exit(bool(bad))
