## Summary
A missile-defense arcade game in an 800×600 tkinter canvas. The player moves a green crosshair with the mouse and left-clicks to fire interceptors from the nearest base that has missiles. Enemy missiles fall toward six cities and three bases; explosions destroy enemy missiles in range. Waves grow faster, add splitting missiles, and end with bonus scoring and base resupply. Game over when all cities are destroyed; click to restart.

## Things that change

| Object / State | Starts as | Changes when | Ends / Resets |
|---|---|---|---|
| **Score** | 0 | Enemy missile destroyed (+100), city bonus, unused-missile bonus | Resets on game over → restart |
| **High score** | 0 | Updated when score exceeds it | Persists across restarts |
| **Wave** | 1 | All enemies in wave destroyed | Resets to 1 on game over |
| **Cities** (6) | Alive at fixed x positions | Enemy missile reaches city → destroyed (draw rubble) | One rebuilt every 10,000 pts; all gone → game over |
| **Bases** (3) | 10 missiles each | Each player fire decrements by 1 | Refilled between waves; destroyed when hit → rubble, can't fire |
| **Enemy missiles** | Spawn at random x, y=0, move toward random city/base target | Each frame: move toward target; later waves may split mid-flight | Destroyed by explosion → own explosion; or reaches ground → destroys target |
| **Player missiles** | Spawn at base, move toward crosshair click point | Each frame: move toward target point | Arrive at target → explode |
| **Explosions** | Created on missile arrival or enemy destruction | Each frame: radius grows then shrinks | Radius reaches 0 → removed |
| **Crosshair** | Follows mouse | Mouse move event | Always visible during play |
| **Game state** | "playing" | All cities destroyed → "game over" | Click → restart to "playing" |
| **Wave timer / spawn** | Spawns enemies on interval | Interval shortens each wave | Pauses between waves for bonus display |

## Stage 1: Static scene and crosshair

Build the window, draw the full background (sky gradient, stars, moon, hills, ground), draw the three bases with missile bars, six cities with lit windows, the HUD text (score, wave, high score), and the bottom instruction line. Track mouse movement to show the green crosshair (oval + four tick marks). The program runs at 60 fps via `after()`, redrawing only the crosshair each frame. No gameplay yet — just the visual scene and crosshair following the mouse.

## Stage 2: Enemy missiles and player firing

Add enemy missile spawning: each frame (or on a timer), spawn enemies at random x positions at y=0 moving toward random city/base targets. Draw them as red lines with glowing tips. On left-click, determine the closest base to the click that has missiles remaining; decrement that base's count and spawn a player missile (dotted light-blue line) flying toward the click point. When a player missile reaches its target, create a multi-layered explosion (orange/yellow/white concentric ovals) that grows then shrinks over several frames. When an enemy missile reaches a city or base, destroy that target (draw rubble) and remove the enemy. Update the HUD score and base missile bars each frame.

## Stage 3: Explosions, chain reactions, and wave logic

Expand explosion logic: each frame, check every enemy missile against every active explosion; if an enemy is within the explosion radius, destroy it and spawn a new explosion at its position (chain reactions). Award +100 per enemy destroyed. When all enemies in a wave are destroyed, advance the wave: award bonus points for surviving cities (+500 each) and unused missiles (+50 each), refill all bases to 10 missiles, and start the next wave with faster spawns and more enemies. Check if score crossed a 10,000-point threshold to rebuild one destroyed city.

## Stage 4: Splitting missiles and difficulty scaling

Add splitting behavior: starting around wave 3+, some enemy missiles split into 2–3 missiles mid-flight (at a random y position), each heading toward a different target. Scale difficulty per wave: decrease spawn interval, increase enemy count, increase enemy speed slightly. Ensure base destruction is handled — if a base is hit, draw rubble, mark it unable to fire, and skip it when choosing the nearest base. If all bases are destroyed, the player cannot fire (but game continues until all cities are gone).

## Stage 5: Game over and restart

When all six cities are destroyed, transition to game-over state: stop spawning enemies, display "GAME OVER" and "Click to play again" centered on screen. On click, fully reset all state (score to 0, wave to 1, rebuild all cities, refill all bases, clear all missiles and explosions) and resume play. Keep high score persistent across restarts. Polish: ensure smooth 60 fps animation, use canvas tags for efficient redraw, and verify all visual styles match the reference (colors, shapes, sizes).

## Checklist

1. Window is 800×600 with dark sky gradient background, stars, crescent moon, and brown hills.
2. Six cities are drawn with blue buildings and yellow lit windows; destroyed cities show rubble.
3. Three bases (left, middle, right) are drawn as trapezoid shapes with blue missile bars indicating remaining ammo.
4. Mouse movement shows a green crosshair (oval with four tick marks) following the cursor.
5. Left-click fires one player missile from the closest base to the click point that has missiles remaining.
6. If the closest base is destroyed or empty, the next closest base that can fire is used.
7. If no base can fire, clicking does nothing.
8. Each base starts each wave with 10 missiles; firing decrements the count and updates the visual bars.
9. Player missiles fly toward the crosshair point and explode into a multi-layered circle (orange/yellow/white).
10. Any enemy missile touching an explosion is destroyed and creates its own explosion (chain reactions).
11. Enemy missiles fall from the top toward cities and bases, drawn as red lines with glowing tips.
12. A hit city or base is destroyed and drawn as rubble.
13. Waves increase in speed and enemy count.
14. In later waves, some enemy missiles split into 2–3 mid-air.
15. Between waves, bonus points are awarded for each surviving city and unused missile, then bases are refilled.
16. One city is rebuilt every 10,000 points.
17. Game over occurs when all cities are destroyed; "Click to play again" is shown.
18. Clicking after game over restarts the game.
19. HUD displays score (left), wave (center), and high score (right).
20. Animation is smooth at approximately 60 fps using `after()`.
21. Only the standard library (tkinter) is used; the file is self-contained.
