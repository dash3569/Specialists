# crypt_runner

- Result: **finished**
- Program: `/home/al/Projects/Specialists/jobs/crypt_runner/game.py`
- Play it: `python3 /home/al/Projects/Specialists/jobs/crypt_runner/crypt_runner.py`
- Look picture from the artist: `/home/al/Projects/Specialists/jobs/crypt_runner/look.png`
- Sounds from the artist, to listen to: `/home/al/Projects/Specialists/jobs/crypt_runner/sounds`
- Model time: 50 min 22 s over 5 steps, 5 test runs
- Problems found and fixed along the way: 4

- Stages 3 and 4, the level maps, the pixel art and the sounds were made by Claude, not by the specialists; the reviewer step was not run. look.md and look.png show the artist's earlier look.

## Steps

| # | Specialist | Task | Time | Tokens written |
|---|---|---|---|---|
| 1 | Planner | plan | 3 min 41 s | 1,524 |
| 2 | Artist | look | 11 min 2 s | 4,172 |
| 3 | Builder | stage 1 | 14 min 0 s | 4,895 |
| 4 | Fixer | fix, stage 1 | 7 min 3 s | 588 |
| 5 | Builder | stage 2 | 14 min 36 s | 6,373 |

## Problems

- Stage 1 (test): Shapes keep piling up on the canvas: 36340 to 81761 in 6 seconds, of which 34822 to 80242 are exact copies stacked on top of an identical shape. Something is being drawn again (each frame, each click, or each update) without deleting the shapes drawn before, so old copies pile up underneath: the screen shows stale things and the game gets slower and slower. Delete the old shapes (canvas.delete with the saved ids or a tag) before drawing new ones, or move them with canvas.coords instead of drawing them again. Shapes on screen each second: 24228, 36340, 48453, 57537, 66621, 74191, 81761; stacked copies: 22710, 34822, 46934, 56018, 65102, 72672, 80242.
- Stage 3 (Claude): The three level maps had rows of the wrong length, no locked doors, no spawners in levels 2 and 3, and exits that could not be reached.
- Stage 3 (Claude): The whole maze (about 1,500 shapes) was drawn again every frame.
- Stage 3 (Claude): Each sound's volume came after the sound, where the sound kit ignores it.

## Proposed lessons

- Level maps: every row must be exactly the same length, with walls all round. Check each map with a flood fill from the start: the exit and every key and item must be reachable, and each door's key must come before the door.
- Use every tile type the request lists (for example locked doors and spawners) in the maps, not just in the code.
- In SOUNDS, put ("volume", n) before the parts it applies to; after them it does nothing.

To add these to the rules, edit lessons.md if you like, then run: `python3 specialists.py accept-lessons crypt_runner`
