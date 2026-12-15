## Summary
A top-down dungeon action game where the player navigates maze levels using arrow keys or WASD, throws fire bolts with Space, collects keys to open locked doors, and reaches an exit to advance. Monsters spawn from spawners and chase the player; the game ends when health reaches zero. The player controls movement in 8 directions, attacks with bolts, and uses collected items (keys, bomb potions) to survive increasingly difficult levels.

## Things that change
- **Player position (x, y):** starts at P tile; changes each frame based on held keys; resets on new game
- **Player facing direction:** starts right; changes on movement input; persists until next move
- **Player health:** starts 1000; decreases by 1 every 0.5s passively, by 10 on monster contact; increases by 100 on food pickup; ends game at 0
- **Player keys collected:** starts 0; increases on K pickup; decreases when opening D door
- **Player bomb potions:** starts 0; increases on B pickup; decreases when E pressed
- **Player score:** starts 0; increases on monster kill (+10), spawner kill (+50), treasure (+100); persists across levels, resets on game over
- **High score:** loaded from its save file at start (0 if none); updates when score exceeds it; saved at game over and when the window closes; H on the game over screen resets it to 0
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
Add pause (P key) that freezes game loop. Add game over screen when health reaches 0, showing "GAME OVER" and "Press Enter to play again"; Enter restarts from level 1 keeping high score. Add warning message in status bar when health < 200. Add the sounds from the look reference using the team's sound kit (no winsound, no beeps, no other sound code): shooting, hits, monster deaths, pickups, doors, bombs, hurt, game over, and the background music; right-click or M toggles sound. Style everything dark and atmospheric: dark grays, muted colors, glowing effects for items. Organize hero state into a dict/object for future extensibility.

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
27a. The high score is saved to a file (rule 11) and is still there after closing and reopening the game
27b. On the game over screen, H resets the high score and shows "High score reset"; H does nothing during play
28. P pauses and unpauses
29. Game loop uses root.after(), no while loops or time.sleep
30. Hero state organized in object/dict, controls read from table
31. Dark atmospheric visual style
32. Sound effects and background music play
