"""A pretend player plays many games: prints how often everything happens. python3 balance.py"""
import os, random, statistics as st, sys
from collections import Counter
here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [here, os.path.join(here, "..", "game")]
import table as t
from test_table import robot
for name, reach in (("no hands", 0), ("pretend child", 85)):
    score, secs, seen, where, games = [], [], Counter(), Counter(), 40
    for seed in range(games):
        tb = t.Table(seed=seed); act = robot(reach, random.Random(seed)) if reach else (lambda tb, n: tb.launch()); n = 0
        while tb.phase != "over" and n < 240 * 900:
            if n % 4 == 0: act(tb, n)
            tb.step(); n += 1
            for e in tb.events:
                seen[e[0] + (str(e[1]) if e[0] in ("pup", "over_the_top", "ramp") else "")] += 1
                if e[0] == "nudge": where[round(tb.x, -1), round(tb.y, -1)] += 1
            tb.events.clear()
        score.append(tb.score); secs.append(n / 240)
    print(name, "score", st.median(score), max(score), "secs", round(st.median(secs)), round(max(secs)))
    print("  per game:", {k: round(v / games, 1) for k, v in sorted(seen.items())}, "nudged at", where.most_common(6))
