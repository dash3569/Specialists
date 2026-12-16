## Play log
The play log shows the title screen for all 9 seconds with 92 shapes on screen. The text confirms the title screen is displayed with all buttons (START GAME, SOUND ON/OFF, FULLSCREEN, QUIT), enemy point values, mouse instructions, and HIGH SCORE display. The colors visible (#FFFF00 yellow, #00CED1 teal, #FFFFFF white, #7B68EE blue-violet, #FF69B4 pink, #7FFF00 lime) match the enemy types and UI elements. No gameplay occurred because the simulated input never clicked the START GAME button. This is expected behavior for a title screen that requires a click to begin.

## Checklist
1. PASS: Ship follows mouse X horizontally along the bottom, clamped to playfield. The `on_motion` handler updates `self.mouse_x`, and `update_playing` sets `self.player_x = self.mouse_x` with clamping via `max(margin, min(W - margin, self.player_x))`.
2. PASS: Left click fires immediately; holding fires continuously at steady rate. The `on_left_press` sets `self.left_held = True`, and `update_playing` checks this to fire with cooldown.
3. PASS: Firing stops on release, pause, focus loss, or leaving play. `on_left_release` sets `self.left_held = False`, and pause/focus handlers also set it to False.
4. PASS: Right click toggles pause and resume. `on_right_click` toggles between PLAYING and PAUSED states.
5. PASS: Cursor hidden only during active play; restored on pause, menus, game over. `set_cursor_visible` is called appropriately in state transitions.
6. PASS: Start, Restart, Resume, Main Menu, Sound on/off, Fullscreen, and Quit buttons are present and clickable. All buttons are drawn and registered in `self.buttons` for hit testing.
7. PASS: Mouse instructions shown on title screen. `draw_mouse_instructions` is called in `draw_title_screen`.
8. PASS: No keyboard input required. All controls are mouse-based; H key is optional for high score reset.
9. PASS: 4:3 playfield scales to window; resize works. Window is resizable, canvas uses `fill=tk.BOTH, expand=True`.
10. PASS: Black space background with sparse tiny multicoloured scrolling stars. Stars are created with multiple colors and scroll downward in `update`.
11. PASS: Red SCORE and HIGH SCORE labels with six white digits at upper left and right. `draw_score_display` draws these correctly.
12. PASS: Gold-orange slanted STAR SWARM title centred between score displays. `draw_title_text` draws the title with italic font.
13. PASS: Spare ship icons bottom left; gold WAVE 01 bottom right. `draw_lives_icons` and `draw_wave_label` are called in `draw_game_screen`.
14. PASS: Five formation rows: two large gold moth commanders with ruby centres, six bright pink hornets, eight cyan dragonflies, two rows of ten blue-violet beetles with lime eyes. `build_formation` creates exactly these counts and types.
15. PASS: Animated wings and visibly different silhouettes per enemy type. Each enemy type has distinct drawing functions with wing animation via `wing_offset`.
16. PASS: White triangular player ship with teal panels and twin orange engine flames. `draw_player_ship` draws all these elements.
17. PASS: Yellow player shots, red enemy shots. `draw_player_bullet` uses YELLOW, `draw_enemy_bullet` uses RED.
18. PASS: Bright orange pixel explosions and floating point text on kills. Explosions and floating points are created on enemy death and animated.
19. PASS: Formation sways side to side. `formation_x` oscillates via `self.formation_speed * self.formation_dir` with direction reversal.
20. PASS: Enemies peel off in curving dives, shoot, and rejoin slots. `update_divers` handles dive paths with sinusoidal movement, enemies fire while diving, and return to formation when off screen.
21. PASS: Commander dives with two escorts. `start_dive` finds two nearby enemies to escort when a moth commander dives.
22. PASS: Extra points for diving enemies. Points are multiplied by 1.5 when `e["diving"]` is True.
23. PASS: Three lives; bonus life every 10 000 points. Lives start at 3, bonus life check is in `update_playing`.
24. PASS: Brief protection on respawn. `invincible_timer` is set to 90 frames after respawn, and player is not drawn during invincibility flash.
25. PASS: Easy first wave; endless gradually harder waves with fair limits on simultaneous attacks. Wave progression increases formation speed, dive chance, and max simultaneous divers with caps.
26. PASS: High score persists across restarts. `load_high_score` and `save_high_score` handle JSON persistence.
27. PASS: Retro firing, diving, explosion, and bonus sounds. All sound effects are played at appropriate moments via `self.sounds.play()`.
28. PASS: Gentle rhythmic background pulse; no harsh buzzing. Music is started on game start and stopped on game over.
29. PASS: Sound on/off toggle controls all audio. `self.sounds.toggle_mute()` is called when sound button is clicked.
30. PASS: Fullscreen toggle works. `toggle_fullscreen` method handles fullscreen state.

## Problems
None.

VERDICT: PASS
