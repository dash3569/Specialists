# falling_blocks

- Result: **finished**
- Program: `/home/al/Projects/Specialists/jobs/falling_blocks/game.py`
- Play it: `python3 /home/al/Projects/Specialists/jobs/falling_blocks/falling_blocks.py`
- Look picture from the artist: `/home/al/Projects/Specialists/jobs/falling_blocks/look.png`
- Sounds from the artist, to listen to: `/home/al/Projects/Specialists/jobs/falling_blocks/sounds`
- Model time: 104 min 22 s over 14 steps, 6 test runs
- Problems found and fixed along the way: 10

## Steps

| # | Specialist | Task | Time | Tokens written |
|---|---|---|---|---|
| 1 | Planner | plan | 3 min 36 s | 1,524 |
| 2 | Artist | look | 10 min 16 s | 4,151 |
| 3 | Artist | look, retry | 8 min 36 s | 3,794 |
| 4 | Builder | stage 1 | 11 min 1 s | 4,356 |
| 5 | Builder | stage 2 | 11 min 53 s | 5,058 |
| 6 | Builder | stage 3 | 12 min 36 s | 5,107 |
| 7 | Reviewer | review 1 | 9 min 11 s | 1,138 |
| 8 | Lesson writer | lessons | 37 s | 5 |
| 9 | Fixer | fix, problems from the player | 9 min 42 s | 1,128 |
| 10 | Reviewer | review 1 | 8 min 47 s | 944 |
| 11 | Lesson writer | lessons | 46 s | 5 |
| 12 | Fixer | fix, problems from the player | 7 min 51 s | 121 |
| 13 | Reviewer | review 1 | 8 min 38 s | 959 |
| 14 | Lesson writer | lessons | 52 s | 5 |

## Problems

- Review (player): 1. The high score is lost when the game is closed. Save it to a file and load it when the game starts, following rule 11 in the rules exactly (use GAME_NAME falling_blocks). Save it when a game ends with a new high score and when the window is closed.
- Review (player): 2. Let me reset the high score: on the game over screen show "Press H to reset the high score" under "Press Enter to play again". Pressing H there sets the high score to 0, saves it, updates the HIGH SCORE display and shows "High score reset" until the next game starts. H does nothing during play.
- Review (player): 3. The window title says "Tetris". Change it to "Falling Blocks", and don't use the word Tetris anywhere the player can see it.
- Review (player): 4. In the side panel, the "NEXT" label and the next-piece preview overlap the "HIGH SCORE" label and value. Move the NEXT label and preview lower so nothing overlaps.
- Review (player): 1. The word NEXT is still drawn on top of the HIGH SCORE label in the side panel (they overlap). The
- Review (player): side panel shows SCORE, LEVEL, ROWS and HIGH SCORE, each a label with its value under it, starting
- Review (player): near the top. Move the NEXT label and the next-piece preview further down so the NEXT label starts
- Review (player): at least 30 pixels below the HIGH SCORE value, and nothing in the panel overlaps anything else.
- Review (player): Check the y positions in the drawing code (next_label_y) against the height the four labels and
- Review (player): values use.

## Proposed lessons

No new lessons.

To add these to the rules, edit lessons.md if you like, then run: `python3 specialists.py accept-lessons falling_blocks`
