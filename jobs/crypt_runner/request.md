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
- When health is below 200, show a warning message in the status bar, for example "Low health! Find food!".
- Game over shows GAME OVER and "Press Enter to play again"; Enter starts a new game from level 1 (the high score stays).
- P pauses and unpauses.
- Use root.after() for the game loop, never a while loop or time.sleep.

Keep the code organised so a second hero could be added later: keep each hero's state (position, facing, health, keys, potions, score) together in one object or dict, and read its controls from a table of keys, not from hard-coded keys spread through the code.

Make it look polished, dark and atmospheric, and play sound effects and some background music.


High score: save the high score to a file so it is kept between plays, load it when the game starts, and let the player reset it: on the game over screen show "Press H to reset the high score"; pressing H there sets it to 0 and saves it. (See rule 11.)
