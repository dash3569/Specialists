# Step 1: Planner: plan

{"seconds": 305, "prompt_tokens": 832, "answer_tokens": 1681, "cut_off": false}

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

Build STAR SWARM, an original retro fixed-screen space arcade shooter. Everything must be playable with the mouse alone.

Mouse controls
- Move the mouse horizontally and the ship follows its X position directly along the bottom. Clamp to the playfield, account for scaling and window offsets, and keep it responsive.
- Left click fires immediately. Hold left for continuous fire at a steady rate. Stop on release, pause, focus loss or leaving play.
- Right click toggles pause and resume. Hide the cursor only during active play. Restore it on pause, menus, and game over.
- Big clearly clickable Start, Restart, Resume, Main Menu, Sound on/off, Fullscreen and Quit buttons where appropriate. Show mouse instructions. Never require keyboard input.

Art direction from the owner's preview
- Scale a 4:3 playfield to the window. Crisp chunky pixel art, black space, sparse tiny multicoloured scrolling stars. Red SCORE and HIGH SCORE labels above six white digits at upper left and right. Gold-orange slanted STAR SWARM title centred between them. Spare ship icons bottom left and gold WAVE 01 bottom right.
- Five formation rows starting with two large gold moth commanders with ruby centres, six bright pink hornets, eight cyan dragonflies, then two rows of ten blue-violet beetles with lime eyes. Animated wings and visibly different silhouettes.
- White triangular ship with teal panels and twin orange engine flames. Yellow player shots, red enemy shots, bright orange pixel explosions and floating points. Draw original art in code.

Play
- Formation sways side to side. Enemies peel off in curving dives, shoot and rejoin their slots. Sometimes a commander dives with two escorts. Extra points for diving enemies. Three lives, bonus life every 10000 points, brief protection on respawn. Easy first wave, then endless gradually harder waves with fair limits on simultaneous attacks. Keep the high score across restarts.
- Animated title screen with enemy point values. Retro firing, diving, explosion and bonus sounds, gentle rhythmic background pulse. Avoid harsh buzzing.
- Test mouse movement and held fire, menus, pause, resizing and fullscreen, collision detection, score, lives, wave changes and restarting.


Write the plan.

## Answer

## Summary
STAR SWARM is a retro fixed-screen space arcade shooter played entirely with the mouse. The player ship sits at the bottom of a 4:3 playfield and follows the mouse's horizontal position. Left click fires; holding fires continuously. Right click toggles pause. The player faces descending alien formations that sway, peel off in dives, and shoot back across progressively harder waves.

## Things that change

| Thing | Starts as | Changes by | Ends / resets by |
|-------|-----------|------------|-------------------|
| **Player X** | Centre of playfield | Mouse X each frame, clamped to playfield bounds | Fixed at centre on new life / new game |
| **Player alive** | True | Set false on enemy bullet or diver collision | Set true on respawn after brief delay |
| **Lives** | 3 | Decremented on player hit | Reset to 3 on new game; bonus life at every 10 000 pts |
| **Score** | 0 | Increased by killing enemies (divers worth more) | Reset to 0 on new game |
| **High score** | 0 | Updated when score exceeds it | Persists across restarts within session |
| **Wave** | 1 | Incremented when all enemies cleared | Reset to 1 on new game |
| **Player bullets** | Empty list | New bullet appended on fire | Removed on hit or off-screen |
| **Enemy bullets** | Empty list | Appended when enemy fires | Removed on hit or off-screen |
| **Enemy formation** | 5 rows (2 commanders, 6 hornets, 8 dragonflies, 2×10 beetles) | Sways horizontally; individual enemies removed on death | Rebuilt each wave with more rows / faster sway |
| **Diving enemies** | None | Enemies selected to peel off with curving path | Return to slot or die |
| **Explosions** | Empty list | Appended on any kill | Removed after animation frames expire |
| **Floating point text** | Empty list | Appended on kill | Removed after float animation |
| **Stars** | Sparse random positions | Scroll downward each frame | Recycled to top when off bottom |
| **Game state** | TITLE | Transitions: TITLE → PLAYING → PAUSED → GAME_OVER → TITLE | — |
| **Fire cooldown** | Ready | Set on each shot; counts down per frame | Ready again after interval |
| **Respawn timer** | 0 | Set on death | Expires → respawn with brief invincibility |
| **Sound on/off** | On | Toggled by button | Persists in session |
| **Fullscreen** | Off | Toggled by button | Persists in session |
| **Cursor visible** | True | Hidden during active play | Shown on pause, menus, game over |

## Stage 1: Window, scaling, stars, title screen, and mouse-driven ship

- Open a 4:3 window scaled to fit the display; handle resize.
- Draw black background with sparse multicoloured scrolling stars.
- Draw the player ship (white triangle, teal panels, twin orange flames) following mouse X along the bottom, clamped to playfield.
- Build the title screen: gold-orange slanted "STAR SWARM" title, enemy point-value display, Start button, Sound on/off button, Fullscreen button, Quit button, mouse instructions.
- Implement right-click pause toggle (placeholder state).
- Hide cursor during active play; show on menus.
- Leave a program that runs showing the title screen and a ship that tracks the mouse.

## Stage 2: Firing, enemy formation, and basic collision

- Implement left-click fire with hold-to-fire at steady rate; stop on release, pause, focus loss.
- Build the five-row enemy formation with distinct silhouettes (gold moth commanders, pink hornets, cyan dragonflies, blue-violet beetles with lime eyes) and animated wings.
- Formation sways side to side.
- Yellow player bullets move upward; red enemy bullets move downward.
- Collision detection: player bullet vs enemy (kill), enemy bullet vs player (lose life).
- Remove bullets off-screen. Draw explosions (orange pixel burst) and floating point text on kills.
- Display SCORE and HIGH SCORE labels with six white digits; ship icons for lives; WAVE 01 label.
- Leave a program that is playable: shoot enemies, lose lives, see score update.

## Stage 3: Diving enemies, scoring rules, lives, and wave progression

- Enemies peel off formation in curving dive attacks, shoot, and rejoin their slots.
- Commander dives bring two escorts.
- Extra points for diving enemies.
- Three lives with respawn delay and brief invincibility (flashing).
- Bonus life every 10 000 points.
- Wave cleared → next wave with more enemies, faster sway, more simultaneous attacks (with fair caps).
- Game over screen with Restart and Main Menu buttons; high score persists across restarts.
- Leave a fully playable game loop through multiple waves.

## Stage 4: Sound and polish

- Retro sound effects: firing, enemy dive, explosion, bonus life, game over.
- Gentle rhythmic background pulse (not harsh).
- Sound on/off toggle wired to all audio.
- Final visual polish: ensure crisp chunky pixel aesthetic, consistent colour palette, smooth animations.
- Test and tune fire rate, dive frequency, difficulty curve, and collision fairness.
- Verify fullscreen toggle, resize handling, focus-loss pause, and cursor management.

## Checklist

1. Ship follows mouse X horizontally along the bottom, clamped to playfield.
2. Left click fires immediately; holding fires continuously at steady rate.
3. Firing stops on release, pause, focus loss, or leaving play.
4. Right click toggles pause and resume.
5. Cursor hidden only during active play; restored on pause, menus, game over.
6. Start, Restart, Resume, Main Menu, Sound on/off, Fullscreen, and Quit buttons are present and clickable.
7. Mouse instructions shown on title screen.
8. No keyboard input required.
9. 4:3 playfield scales to window; resize works.
10. Black space background with sparse tiny multicoloured scrolling stars.
11. Red SCORE and HIGH SCORE labels with six white digits at upper left and right.
12. Gold-orange slanted STAR SWARM title centred between score displays.
13. Spare ship icons bottom left; gold WAVE 01 bottom right.
14. Five formation rows: two large gold moth commanders with ruby centres, six bright pink hornets, eight cyan dragonflies, two rows of ten blue-violet beetles with lime eyes.
15. Animated wings and visibly different silhouettes per enemy type.
16. White triangular player ship with teal panels and twin orange engine flames.
17. Yellow player shots, red enemy shots.
18. Bright orange pixel explosions and floating point text on kills.
19. Formation sways side to side.
20. Enemies peel off in curving dives, shoot, and rejoin slots.
21. Commander dives with two escorts.
22. Extra points for diving enemies.
23. Three lives; bonus life every 10 000 points.
24. Brief protection on respawn.
25. Easy first wave; endless gradually harder waves with fair limits on simultaneous attacks.
26. High score persists across restarts.
27. Retro firing, diving, explosion, and bonus sounds.
28. Gentle rhythmic background pulse; no harsh buzzing.
29. Sound on/off toggle controls all audio.
30. Fullscreen toggle works.
