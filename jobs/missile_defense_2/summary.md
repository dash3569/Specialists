# missile_defense_2

- Result: **finished**
- Program: `/home/al/Projects/Specialists/jobs/missile_defense_2/game.py`
- Play it: `python3 /home/al/Projects/Specialists/jobs/missile_defense_2/missile_defense_2.py`
- Model time: 161 min 42 s over 22 steps, 9 test runs
- Problems found and fixed along the way: 18

## Steps

| # | Specialist | Task | Time | Tokens written |
|---|---|---|---|---|
| 1 | Planner | plan | 4 min 32 s | 1,569 |
| 2 | Builder | stage 1 | 4 min 35 s | 1,490 |
| 3 | Builder | stage 2 | 7 min 52 s | 3,591 |
| 4 | Fixer | fix, stage 2 | 3 min 52 s | 162 |
| 5 | Fixer | fix, stage 2 | 10 min 13 s | 5,153 |
| 6 | Builder | stage 3 | 11 min 53 s | 4,985 |
| 7 | Builder | stage 4 | 12 min 43 s | 5,349 |
| 8 | Builder | stage 5 | 12 min 33 s | 5,221 |
| 9 | Reviewer | review 1 | 7 min 22 s | 1,153 |
| 10 | Lesson writer | lessons | 1 min 41 s | 161 |
| 11 | Fixer | fix, problems from the player | 19 min 3 s | 7,750 |
| 12 | Reviewer | review 1 | 7 min 13 s | 1,057 |
| 13 | Lesson writer | lessons | 1 min 5 s | 215 |
| 14 | Fixer | fix, problems from the player | 6 min 54 s | 248 |
| 15 | Reviewer | review 1 | 7 min 22 s | 1,027 |
| 16 | Lesson writer | lessons | 2 min 18 s | 223 |
| 17 | Fixer | fix, problems from the player | 7 min 58 s | 764 |
| 18 | Reviewer | review 1 | 7 min 31 s | 986 |
| 19 | Lesson writer | lessons | 1 min 53 s | 5 |
| 20 | Fixer | fix, problems from the player | 12 min 36 s | 3,089 |
| 21 | Reviewer | review 1 | 8 min 6 s | 1,074 |
| 22 | Lesson writer | lessons | 2 min 27 s | 211 |

## Problems

- Stage 2 (test): Reading the code found 1 mistake(s) that will crash the program when that code runs. `Line 190: syntax error: '(' was never closed. Python can't even start the program.`
- Stage 2 (test): Reading the code found 1 mistake(s) that will crash the program when that code runs. `Line 190: syntax error: '(' was never closed. Python can't even start the program.`
- Review (player): 1. The missile bars under each base never go down when I fire. Every click draws all the bars again on top of the old ones without deleting the old ones, so the bars always look full and hidden shapes pile up and slow the game down.
- Review (player): 2. When an enemy missile hits a city, rubble is drawn but the city's buildings are never erased, so a destroyed city still looks almost alive.
- Review (player): 3. The game gets stuck: if every enemy in a wave hits the ground and I shoot none of them down, the next wave never starts and no more enemies come. A wave should end when all its enemies have been spawned and none are left flying, whether I shot any or not.
- Review (player): 4. When an enemy missile reaches the ground it should explode there (use create_explosion), and a destroyed base should look destroyed (dark rubble colour instead of its normal colours).
- Review (player): 1. The enemy missiles fall too fast. Right now spawn_enemy_missile uses speed = 1.5 + wave * 0.2 pixels per frame, so on wave 1 a missile crosses the screen in about 5 seconds. Make them slower: speed = 0.7 + wave * 0.12, so wave 1 takes about 12 seconds to fall and the game still gets harder each wave. Split missiles should keep their 1.1 times the parent's speed.
- Review (player): 2. The player's defense is too slow. In spawn_player_missile, raise the player missile speed from 6.0 to 12.0 pixels per frame. In update_explosions, make explosions grow faster (radius += 5 instead of 3) and stay at full size a little longer before shrinking (shrink by 1 instead of 2), so they are easier to hit with. Keep max_radius at 40.
- Review (player): 1. The high score is lost when the game is closed. Save it to a file and load it when the game starts, following rule 11 in the rules exactly (use GAME_NAME missile_defense). Save it when a game ends with a new high score and when the window is closed.
- Review (player): 2. Let me reset the high score: on the game over screen show "Press H to reset the high score" under "Click to play again". Pressing H there sets the high score to 0, saves it, updates the HI display and shows "High score reset" until the next game starts. H does nothing during play. Bind H on the window (root), since the game is otherwise mouse-only.
- Review (player): 1. The game has no sound at all. Add sound effects using the team's sound kit (already provided; do not write any sound code yourself, no winsound, subprocess or wave files). Use it exactly like this:
- Review (player): At the top with the other imports: from soundkit import Sounds
- Review (player): Add this SOUNDS dict exactly as written:
- Review (player): SOUNDS = {
- Review (player): "fire": [("volume", 0.35), ("sweep", 900, 250, 0.22)],
- Review (player): "boom": [("volume", 0.6), ("noise", 0.7, "low")],
- Review (player): "pop": [("volume", 0.4), ("noise", 0.35, "mid")],
- Review (player): "city_hit": [("volume", 0.8), ("noise", 1.2, "low")],

## Proposed lessons

1. When replacing a visual element (e.g. a destroyed city, a base that runs out of missiles), delete the old canvas items for that element before drawing the replacement, or the old drawing remains visible underneath and piles up each frame. (from: missile bars never decreased visually and destroyed cities still looked alive)

2. A wave or round must end when its spawn condition is exhausted AND all active entities are gone — not only when the player destroys them. Check both conditions every tick so that a wave where every enemy reaches the ground still advances. (from: game got stuck when all enemy missiles hit the ground without being shot down)

3. Tuning constants (speeds, growth rates, cooldowns) must be chosen so the game is playable: the player's offensive tools must be fast enough to react to threats, and threats must be slow enough to aim at. Test the ratio between enemy speed and player speed on the first wave. (from: enemy missiles fell too fast while player missiles were too slow to intercept)

To add these to the rules, edit lessons.md if you like, then run: `python3 specialists.py accept-lessons missile_defense_2`
