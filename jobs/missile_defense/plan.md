## Summary
A missile-defense arcade game in an 800×600 tkinter window. The player moves the mouse to aim a green crosshair and left-clicks to fire interceptor missiles from the nearest available base toward the crosshair. Enemy missiles rain down targeting cities and bases; explosions destroy them in chain reactions. Waves escalate in speed and size, with later waves introducing splitting missiles. Game over when all six cities are destroyed; click to restart.

## Things that change

| Object / State | Starts as | Changes by | Ends / Resets by |
|---|---|---|---|
| **Score** | 0 | +100 per enemy missile destroyed; bonus between waves | Resets on game-over restart |
| **High score** | 0 | Updated when score exceeds it | Persists across restarts (in-memory) |
| **Wave number** | 1 | Increments after all enemies in wave are cleared | Resets to 1 on restart |
| **Game state** | PLAYING | Transitions: PLAYING → WAVE_CLEAR → PLAYING → GAME_OVER → PLAYING | Click restarts from GAME_OVER |
| **Cities (6)** | Alive at fixed x positions | Destroyed when enemy missile reaches them | One rebuilt every 10,000 points; all gone → game over |
| **Bases (3)** | Alive with 10 missiles each | Lose missiles on fire; destroyed when hit | Refilled between waves; destroyed bases stop firing |
| **Enemy missiles** | Spawned at top, random x | Move toward targets each frame | Destroyed by explosion, or reach target (destroys city/base) |
| **Player missiles** | Created on click | Fly toward crosshair point | Explode on arrival, creating explosion |
| **Explosions** | Created on missile arrival | Grow then shrink over ~15 frames | Removed when fully shrunk |
| **Crosshair** | Follows mouse | Updates on mouse motion | Always visible during play |
| **Enemy speed/count** | Wave 1 baseline | Scale up each wave | Reset on restart |
| **Splitting missiles** | None | Some enemies split mid-air in later waves | Reset on restart |

## Stage 1: Window, background, static scene, crosshair

Build the 800×600 window with the sky gradient, stars, crescent moon, ground polygon with hills, and bottom dark strip. Draw the three bases (trapezoid shapes with blue missile-bar rectangles) and six cities (building rectangles with lit windows) at the reference positions. Draw the green crosshair that follows mouse motion. Draw the HUD text (score, wave, high score) and the bottom instruction line. The program opens, shows the full static scene, and the crosshair moves with the mouse. No game logic yet.

## Stage 2: Enemy missiles and player missiles

Add enemy missile spawning: missiles appear at random x positions along the top and travel toward random city/base targets at a steady speed. Each frame, move all active enemy missiles and redraw them (red trail line + glowing tip using canvas tags for efficiency). Add player missile firing on left-click: find the base closest to the click x-position that has missiles remaining; decrement that base's count; create a player missile that flies from the base toward the crosshair point. Draw player missiles as dashed light-blue lines. When a player missile reaches its target point, remove it and trigger an explosion (Stage 3 placeholder: just remove the missile for now). Run the game loop with `after(16, ...)` for ~60 fps.

## Stage 3: Explosions, collisions, scoring, city/base destruction

Implement explosions: when a player missile arrives, create a layered explosion (orange → yellow → light-yellow → white circles) that grows over ~8 frames then shrinks over ~8 frames, then disappears. Each frame, check whether any enemy missile tip overlaps any explosion radius; if so, destroy that enemy missile (score +100) and create a new explosion at its position (chain reaction). Check whether an enemy missile reaches its target city or base: if so, destroy that city (draw rubble) or base (mark destroyed, stop firing). Update score display. When all enemies in the current wave are destroyed or have landed, transition to wave-clear state.

## Stage 4: Waves, splitting, city rebuild, game over, restart

Implement wave progression: each new wave increases enemy count and speed. In later waves (wave ≥ 3), some enemy missiles split into 2–3 missiles mid-air at a random height. Between waves, award bonus points for surviving cities and unused base missiles, refill all bases to 10 missiles, and start the next wave. Rebuild one destroyed city every 10,000 points. When all six cities are destroyed, show "GAME OVER — Click to play again" centered on screen. On click, reset everything to initial state (score 0, wave 1, all cities and bases restored). Update high score display.

## Stage 5: Polish and edge cases

Ensure base missile bars update visually as missiles are fired (remove bar rectangles as count decreases). Ensure destroyed bases cannot fire and the firing logic falls through to the next closest base. Verify explosion chain reactions feel satisfying. Confirm smooth 60 fps by using canvas tag-based movement (move existing items rather than delete-and-redraw where possible). Make sure the crosshair is drawn on top of everything. Test that clicking when no base can fire does nothing. Confirm the visual style matches the reference exactly: colors, shapes, sizes, dash patterns, font choices.

## Checklist

1. Window is 800×600 with dark sky gradient background.
2. Stars, crescent moon, ground hills, and dark bottom strip are drawn as in the reference.
3. Six cities are drawn at fixed positions with building shapes and lit windows.
4. Three bases are drawn at left, middle, right with trapezoid shapes and blue missile bars.
5. Destroyed cities show rubble (small dark rectangles and dashed orange oval).
6. Green crosshair follows mouse position at all times.
7. Left-click fires a missile from the base closest to the click point.
8. If the closest base is destroyed or out of missiles, the next closest base fires instead.
9. If no base can fire, nothing happens.
10. Each base starts each wave with 10 missiles; bars decrease visually as missiles are fired.
11. Player missiles fly toward the crosshair point and explode on arrival.
12. Explosions are layered circles (orange, yellow, light-yellow, white) that grow then shrink.
13. Any enemy missile touching an explosion is destroyed and creates its own explosion (chain reaction).
14. Enemy missiles are destroyed when they hit an explosion.
15. Enemy missiles that reach a city destroy it (draw rubble).
16. Enemy missiles that reach a base destroy it (base stops firing).
17. Score increases by 100 per enemy missile destroyed.
18. High score is tracked and displayed.
19. Waves increase in enemy count and speed.
20. In later waves, some enemy missiles split into 2–3 mid-air.
21. Between waves, bonus points are awarded for surviving cities and unused missiles.
22. Between waves, bases are refilled to 10 missiles.
23. One city is rebuilt every 10,000 points.
24. Game over triggers when all six cities are destroyed.
25. Game over screen shows "Click to play again".
26. Clicking on game over restarts the game from the beginning.
27. Animation runs at approximately 60 fps using `after()`.
28. All drawing uses the colors, shapes, and sizes from the reference code.
29. The entire game is in a single Python file using only tkinter and the standard library.
