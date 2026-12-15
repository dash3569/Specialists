# Step 1: Planner: plan

{"seconds": 221, "prompt_tokens": 1139, "answer_tokens": 1524, "cut_off": false}

## Instructions

You are the planner on a small software team. You do not write code. You turn a request into a build plan for one Python file, which a builder will write one stage at a time.

Write the plan in exactly this format:

## Summary
Two to four sentences: what the program is and how the player controls it.

## Things that change
A list of every moving object, counter, timer and game state (score, lives, wave, game over, and so on). For each one say: what it starts as, what changes it (each frame or on which input), and what ends or resets it. Nothing may be left without a way to change and a way to end.

## Stage 1: <short title>
A short list of what to build in this stage. Stage 1 opens the window and draws the starting scene, and runs on its own.

## Stage 2: <short title>
...

Use 3 to 5 stages. Each stage adds one area of behavior on top of the last and leaves a program that runs. Build the most basic play first: controls and movement, then collisions and scoring, then waves, levels or difficulty, then finishing touches such as messages and restart.

## Checklist
A numbered list of every requirement in the request, each written so someone can check it by playing (for example "Clicking fires from the base nearest the click"). Include every rule from the request. Do not add features the request did not ask for.

Keep the plan under 900 words. Write only the plan.

## Sent

# The request

Create a top-down dungeon action game called "Crypt Runner" in Python using tkinter (standard library only, one file).

The player is a hero exploring a dungeon seen from above. Each level is one screen: a maze of stone walls on a grid of 32 x 22 tiles, each tile 25 pixels, so the field is 800 x 550 pixels, with a status bar of 50 pixels below it (window 800 x 600).

Levels:
- Write at least 3 level maps in the code as lists of strings, one character per tile: # wall, . floor, P player start, G monster spawner, F food, K key, D locked door, T treasure, X exit, B bomb potion.
- Every level must be possible to finish: the exit can be reached, and every locked door that blocks the way has a key that can be reached before it.
- Reaching the exit goes to the next level. After the last level, start again from level 1 with monsters 25% faster.

The hero:
- Moves with the arrow keys or W A S D, in 8 directions (two keys at once move diagonally), smoothly (not tile by tile), and cannot walk through walls or locked doors.
- Faces the direction it last moved. Space throws a short-range fire bolt in that direction (at most 3 bolts on screen at once). Bolts stop at walls.
- Starts with 1000 health. Health goes down by 1 every half second on its own, and by 10 each time a monster touches the hero (at most once every half second per monster).
- Food gives 100 health. Treasure gives 100 points. Keys are collected and shown in the status bar; walking into a locked door with a key uses the key and removes the door.
- B (the bomb potion) is collected; pressing E uses one: every monster on the screen is destroyed (with points).
- The game is over when health reaches 0.

Monsters:
- Spawners (G) create a monster next to themselves every 3 seconds, up to 12 monsters on the screen at once. A spawner takes 3 bolt hits to destroy and gives 50 points.
- Monsters walk toward the hero and cannot pass through walls; when blocked, they slide along the wall or try the other direction so they don't get stuck forever.
- A bolt destroys a monster: 10 points.
- There are two kinds of monster: slow "ghouls" (destroyed by 1 bolt) and fast "wraiths" (destroyed by 2 bolts). Later levels have more wraiths.

Screen:
- The status bar shows health, score, level, keys, bomb potions and the high score.
- When health is below 200, show a warning message in the status bar, for example "Hero needs food!".
- Game over shows GAME OVER and "Press Enter to play again"; Enter starts a new game from level 1 (the high score stays).
- P pauses and unpauses.
- Use root.after() for the game loop, never a while loop or time.sleep.

Keep the code organised so a second hero could be added later: keep each hero's state (position, facing, health, keys, potions, score) together in one object or dict, and read its controls from a table of keys, not from hard-coded keys spread through the code.

Make it look polished, dark and atmospheric, and play sound effects and some background music.


Write the plan.

## Answer

## Summary
A top-down dungeon action game where the player navigates maze levels using arrow keys or WASD, throws fire bolts with Space, collects keys to open locked doors, and reaches an exit to advance. Monsters spawn from spawners and chase the player; the game ends when health reaches zero. The player controls movement in 8 directions, attacks with bolts, and uses collected items (keys, bomb potions) to survive increasingly difficult levels.

## Things that change
- **Player position (x, y):** starts at P tile; changes each frame based on held keys; resets on new game
- **Player facing direction:** starts right; changes on movement input; persists until next move
- **Player health:** starts 1000; decreases by 1 every 0.5s passively, by 10 on monster contact; increases by 100 on food pickup; ends game at 0
- **Player keys collected:** starts 0; increases on K pickup; decreases when opening D door
- **Player bomb potions:** starts 0; increases on B pickup; decreases when E pressed
- **Player score:** starts 0; increases on monster kill (+10), spawner kill (+50), treasure (+100); persists across levels, resets on game over
- **High score:** starts 0; updates when score exceeds it; persists across games
- **Current level:** starts 1; increases on reaching X; wraps to 1 after last level (monsters speed up 25%)
- **Active bolts:** max 3 on screen; created on Space press; move each frame; destroyed on wall hit or monster kill
- **Monsters:** spawned by G every 3s, max 12; move toward player each frame; destroyed by bolts (1 hit ghoul, 2 hits wraith)
- **Spawner health:** starts 3; decreases on bolt hit; destroyed at 0
- **Game state:** playing, paused, game over; changes on P press or health reaching 0
- **Timers:** passive health drain (0.5s), spawner cooldown (3s), monster contact damage cooldown (0.5s per monster)

## Stage 1: Window, grid rendering, and player movement
Build the 800x600 window with dark background. Render the tile grid (32x22, 25px tiles) from a level map string list. Draw walls as dark gray, floor as black, player as a colored square. Implement smooth player movement with arrow keys and WASD in 8 directions. Player cannot walk through walls or locked doors. Track player position as float coordinates. Draw the status bar showing health, score, level, keys, potions. Use root.after() for the game loop at ~60fps.

## Stage 2: Items, doors, and level progression
Add item rendering and pickup: food (green, +100 health), treasure (gold, +100 score), keys (yellow, increment key count), bomb potions (purple). Implement locked doors: when player has keys and moves into D tile, consume one key and remove door. Add exit tile (X): reaching it loads next level. Write 3 level maps as string lists. After last level, loop to level 1 with a speed multiplier. Track keys and potions in status bar.

## Stage 3: Monsters, spawners, and combat
Add monster spawner tiles (G) that create monsters every 3 seconds, max 12 per level. Implement two monster types: ghouls (slow, 1 HP) and wraiths (fast, 2 HP). Monsters pathfind toward player, sliding along walls when blocked. Add passive health drain (1 per 0.5s) and contact damage (10 per 0.5s per monster). Implement fire bolts: Space throws in facing direction, max 3 active, destroyed on wall or monster hit. Bolt kills monster: +10 score. Spawner takes 3 hits, gives +50 score. Implement bomb potion: E key destroys all monsters on screen with points.

## Stage 4: Game states, polish, and audio
Add pause (P key) that freezes game loop. Add game over screen when health reaches 0, showing "GAME OVER" and "Press Enter to play again"; Enter restarts from level 1 keeping high score. Add warning message in status bar when health < 200. Implement sound effects using winsound or simple beep generation for: bolt fire, monster death, item pickup, door open, bomb explosion. Add background music loop if possible with standard library. Style everything dark and atmospheric: dark grays, muted colors, glowing effects for items. Organize hero state into a dict/object for future extensibility.

## Checklist
1. Window is 800x600 pixels with 800x550 game field and 50px status bar
2. Grid is 32x22 tiles, each 25x25 pixels
3. At least 3 level maps defined as string lists with all specified tile types
4. Every level is completable (exit reachable, all locked doors have accessible keys)
5. Player moves smoothly with arrow keys and WASD in 8 directions
6. Player cannot walk through walls or locked doors
7. Player faces last movement direction
8. Space throws fire bolt in facing direction, max 3 on screen
9. Bolts stop at walls
10. Player starts with 1000 health
11. Health decreases by 1 every 0.5 seconds passively
12. Health decreases by 10 on monster contact (max once per 0.5s per monster)
13. Food gives 100 health
14. Treasure gives 100 points
15. Keys are collected and shown in status bar
16. Walking into locked door with key uses key and removes door
17. Bomb potion collected with B tile, used with E key to destroy all monsters
18. Game over when health reaches 0
19. Spawners create monsters every 3 seconds, max 12 monsters on screen
20. Spawners take 3 bolt hits to destroy, give 50 points
21. Monsters walk toward player, cannot pass walls, slide along walls when blocked
22. Bolt destroys monster for 10 points
23. Two monster types: slow ghouls (1 bolt) and fast wraiths (2 bolts)
24. Later levels have more wraiths
25. Status bar shows health, score, level, keys, bomb potions, high score
26. Warning message shown when health below 200
27. Game over shows message and Enter restarts from level 1, high score persists
28. P pauses and unpauses
29. Game loop uses root.after(), no while loops or time.sleep
30. Hero state organized in object/dict, controls read from table
31. Dark atmospheric visual style
32. Sound effects and background music play
