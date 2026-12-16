# star_swarm

- Result: **finished**
- Program: `/home/al/Projects/Specialists/jobs/star_swarm/game.py`
- Play it: `python3 /home/al/Projects/Specialists/jobs/star_swarm/star_swarm.py`
- Look picture from the artist: `/home/al/Projects/Specialists/jobs/star_swarm/look.png`
- Sounds from the artist, to listen to: `/home/al/Projects/Specialists/jobs/star_swarm/sounds`
- Model time: 118 min 22 s over 8 steps, 4 test runs
- Problems found and fixed along the way: 0

## Steps

| # | Specialist | Task | Time | Tokens written |
|---|---|---|---|---|
| 1 | Planner | plan | 5 min 5 s | 1,681 |
| 2 | Artist | look | 10 min 46 s | 4,753 |
| 3 | Builder | stage 1 | 14 min 26 s | 6,065 |
| 4 | Builder | stage 2 | 19 min 5 s | 8,391 |
| 5 | Builder | stage 3 | 26 min 57 s | 9,776 |
| 6 | Builder | stage 4 | 26 min 57 s | 9,780 |
| 7 | Reviewer | review 1 | 13 min 20 s | 1,207 |
| 8 | Lesson writer | lessons | 1 min 46 s | 5 |

## Proposed lessons

No new lessons.

To add these to the rules, edit lessons.md if you like, then run: `python3 specialists.py accept-lessons star_swarm`

## Rewritten by Claude Code, 2026-12-15

The owner asked for fixes after playing it, so `game.py` was rewritten: pixel art taken from the owner's preview
(`Star_Swarm.png`), a playfield that scales to the window, divers that can ram the ship and fly back to their places,
fairer waves, and full menus. The Specialists' own version is `versions/07_before_claude.py`.
The steps and the review above are about that older version.

- Tests: `python3 -B -m unittest discover -s jobs/star_swarm/tests`
- `star_swarm.py` is built from `game.py` plus the sound kit. Change `game.py`, then build it again
  (`make_standalone` in `specialists.py`).
