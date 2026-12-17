"""Where do flipper shots go? Tries every flip moment for balls arriving in several ways. python3 aim.py"""
import os, sys
from collections import Counter
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, "..", "game"))
import table as t


def shot(start, side, when):
    tb = t.Table(seed=1); tb.phase = "play"; tb.gate = True; tb.clock = 20
    tb.x, tb.y, tb.vx, tb.vy = start
    for n in range(int((when + 2.2) * t.STEPS)):
        if n == int(when * t.STEPS):
            tb.flip(side, True); at = tb.x, tb.y
            if tb.y > 860 or tb.phase != "play": return None
        tb.step()
        for e in tb.events:
            if n > when * t.STEPS:
                if e[0] == "over_the_top": return "RAMP%d" % e[1], at
                if e[0] == "ramp": hit = True
        for e in tb.events:
            if n > when * t.STEPS and e[0] in ("pup", "hole", "gift", "sling", "lost", "free"): return e[0], at
        tb.events.clear()
    return "soft", at


def report():
    for side in (0, 1):
        f = (lambda x: x) if side == 0 else (lambda x: 632 - x)
        sg = 1 if side == 0 else -1
        starts = {"rolling down the lane": (f(48), 660, 0, 0), "slow roll onto flipper": (f(170), 760, 40 * sg, 20),
                  "falling straight": (f(250), 600, 0, 100), "from the far side": (f(400), 600, -150 * sg, 120), "from its own side": (f(190), 640, 60 * sg, 100)}
        total = Counter()
        for name, st in starts.items():
            got, xs = Counter(), []
            for k in range(400):
                r = shot(st, side, k * .005)
                if not r: break
                if abs(r[1][0] - t.PIVOTS[side][0]) > 100 or r[1][1] < 740: continue
                got[r[0]] += 1
                if r[0].startswith("RAMP"): xs.append(round(abs(r[1][0] - t.PIVOTS[side][0])))
            total += got
            print("  left " if side == 0 else "  right", f"{name:24}", {k: f"{v * 5}ms" for k, v in got.most_common()}, (min(xs), max(xs)) if xs else "")
        print("ALL", "left" if side == 0 else "right", {k: f"{100 * v // sum(total.values())}%" for k, v in total.most_common()})


if __name__ == "__main__":
    report()
