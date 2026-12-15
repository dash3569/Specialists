# Progress: The Sundered Gorge (the RPG)

Whoever is working updates this after every step. Newest notes at the top of the log.

**Now:** milestone 2, step 2 is complete. Monsters are visible. You can still walk past them. Start the game with
`python3 jobs/sundered_gorge/game/main.py`.
**Half done:** nothing. `settings.txt` shows as changed in git: that is the owner's own model choice, not a cut-off
step. Leave it alone and keep it out of commits.
**Next step:** wait for the owner's go before milestone 2, step 3 (fight screen). Ask about spells and tall heroes below.
Stop after every step so the owner can check usage.

## Milestone 2: fighting in the warrens (plan shown to the owner on 2026-12-15, no changes asked for)
- [x] 1. Fight rules with no screen: who goes first, hitting, damage, falling and dying. Tests only. Keep them in a
      file without tkinter, all numbers from `rules_tables.py`. The monsters' own numbers (hit dice, armour class,
      damage) go in one table in the game folder; see `references/rpg_rules/README.md`.
- [x] 2. Gnawers and giant rats drawn in the first-person view (`gnawer()` in `mockup/draw_mockup.py` is approved)
- [ ] 3. The fight screen: a grid; click a square to move and a monster to attack; one key repeats the last action;
      dice shown with the number needed
- [ ] 4. Monsters that think: move, gang up, and run when it goes badly (Gnawers are cowards)
- [ ] 5. After a fight: experience, treasure, resting, death and what happens if all four fall
- [ ] 6. Wandering monsters, and forcing jammed doors (noise can attract them)
- [ ] 7. Fight sounds and a full check; then the owner plays it

## Milestone 1: make a party and walk the Gnawer warrens (no fighting yet)
- [x] 1. Game folder, main window, title screen, Credits / License screen
- [x] 2. The character record (every field of the export format, `"format": 1`) in its own file, with tests
- [x] 3. Making a party: roll your own, or the ready-made four
- [x] 4. Thornwatch's menu (places not built yet say so)
- [x] 5. The Gnawer warrens map, designed by hand, with a test that every room can be reached
- [x] 6. First-person view in pixel art with torchlight; moving and turning
- [x] 7. The map that fills itself in
- [x] 8. Sounds, then a full check (the owner has played it)

## How the code is laid out (jobs/sundered_gorge/game/)
- `main.py` starts it. `window.py` is the only file that imports tkinter: scaling, drawing helpers, keys, clicks.
  Its top comment says what a screen must have (draw, key, tick, wheel). Positions are in layout units, 1156 x 750
  like the mock-ups; `theme.py` has the sizes, colours and fonts.
- `pixels.py` is the replacement for Pillow: a Picture to paint on, shown with `window.picture()`.
- `title_art.py` paints the title picture (a bigger version of the outdoor mock-up, under half a second). The
  gorge screen in milestone 5 can reuse its parts. `title.py` is the title and credits screens.
- `character.py` is the character record. Its top comment lists every field. Use `create()` for a new character,
  `classes_allowed()` for what a set of scores permits, and `Character.from_json()` / `to_json()` for files.
  `tests/character_format_1.json` is a saved example that must load for ever: never edit it.
- `menu.py`: base every screen with buttons on its `Menu` (mouse, arrow keys, Tab, Enter, Escape, pop-up notes).
- `party.py` has the rules for making a party (`Maker`), the first gear (`KITS`), names and `ready_made()`;
  `faces.py` draws portraits from a record's "look"; `party_screens.py` has the three screens.
- `adventure.py`: `Adventure` is the state of one game (heroes, day, rumours heard). Put anything that must be
  saved later in it. Nothing is saved yet, so a party is gone when the game closes.
- `parts.py`: the pieces of the main screen layout (party cards, key bar, story panel, map of the wilds, portraits).
- `thornwatch.py`: the town menu. PLACES holds the texts; a place with a last text shows it as "not built yet".
  The gate goes to the warrens. The inn already gives rumours, one a day.
- `level.py`: `Level`, a cave drawn with letters (its top comment lists them), with rooms, groups, things and traps.
  It never changes in play: doors opened, traps found and squares seen belong in `Adventure`.
- `warrens.py`: the Gnawer warrens. Add later lairs to LEVELS in `tests/test_levels.py` to get the same checks.
- `adventure.py` also has `Cave`: where the party is in a lair, doors opened, rooms visited, and the rules for a step.
- `cave_art.py`: `Painter` paints the first-person view in about 10 ms (its top comment explains how). Shown with
  `window.dots()`, which swaps a picture in place. `explore.py` is the screen: keys, smooth steps, what is said.
- `creatures.py` paints the Gnawers and rats. Explore passes fixed figures from inhabitants() to Painter.paint().
  Each column keeps the wall distance so only visible parts show. Replace fixed poses with living groups later.
- `maps.py` draws the corner map and the big one (M) from `Cave.seen`, which `Cave.look()` fills in. Call `look()`
  again after anything that opens the way, such as forcing a door or finding a secret one (add it to `Cave.opened`).
- `sounds.py` makes the sounds; `soundkit.py` is an unchanged copy of `tools/soundkit.py` that plays them. Screens use
  `window.play("door")`; a screen's `loop` repeats while it shows. F10 is sound on and off (M is the map).

- `fight.py` holds MONSTERS and the fight rules. Wrap each character in Hero once per fight. Roll surprise once
  per side, then initiative each round. Land each blow at once with apply_phase([blow]); only on ties collect both
  sides' strikes and apply them together. When a fight ends, anyone still bleeding counts as bandaged (step 5).
  The grid must check positions and action counts, and call bleed once per round for untended fallen heroes.

## Later milestones (see "Build order" in the design)
2 fighting; 3 shops, gear, character sheet, Grenn caves; 4 spells, Tusk hall, Coiled Dark;
5 the wilds, Mire-folk, shrine, traitor, ending, saving; 6 random cave and levels past 6.

## Known problems
None yet.

## Questions for the owner
Not needed for step 1. Ask before the step that needs them:
- Before step 3: should the first-level spells (sleep, magic missile, cure light wounds...) already work in fights? The
  design puts spells in milestone 4, but until then a magic-user or cleric has little to do in a fight.
- Before step 3 or 4: the design says the warrens are too low for tall characters to fight well. Who counts as tall,
  and what should it cost them?
- Before step 3: dwarves get +1 to hit "goblin-kind" (rules_tables.py). Do Gnawers count? fight.py ignores it so far.
- Before step 6: there is no rule in `rules_tables.py` for forcing a door. Suggest one (by Strength) and ask.

## What the owner likes
- The old-school look (said so of the title screen), and the approved mock-ups.
- Small steps, a short plain-words report after each, and the game opened on their screen when they say "run it" or
  "show me" (start it in the background). Their own party is lost if you close the game, so never close it for them.
- The sounds, except harsh or buzzy ones: the first door creak had to go. An AI can't hear, so ask.

## Log
- 2026-12-15 (Claude): checked Codex's steps 1 and 2 (good) and fixed three things in the fight rules: blows land at
  once unless initiative is tied, a bandaged hero doesn't bleed again in the next fight, and a hit does at least 1
  damage (OUR RULE, LEAST_DAMAGE). Three new tests. Level 1 fights may be hard (heroes hit Gnawers 35-41% of the
  time, 8 in the big den): judge it when a fight can be played.
- 2026-12-15 (Codex): milestone 2 step 2 done. Gnawers based on the approved drawing, chief with a flowered
  hat, unarmed nest residents and giant rats. Fixed positions chosen for the preview. Full check passed (78 tests),
  including room counts and the larder door hiding rats. Inspected screenshot and all eight play-through pictures.
  The script jumps to the larder, chief and nest for pictures. No fighting or monster movement yet.
- 2026-12-15 (Codex): milestone 2 step 1 done. Added fight rules and eight tests. Provisional monster stats
  in MONSTERS make rats and ordinary Gnawers weak enough for extra fighter swings. Guards and chiefs are stronger.
  Backstab replaces the rear bonus. Monsters fall at zero. No balance playtest yet. Full check passed (76 tests),
  title screenshot inspected. No screen changed.
- 2026-12-15 (Claude): handed over to Codex for milestone 2, step 1. Added tests/play_through.py and the notes for Codex
  in AGENTS.md.
- 2026-12-15 (Claude): the owner played milestone 1 and liked it, except the door sound. Replaced the creak with a
  latch, a soft rub and a thump; the owner has heard the new one and asked for
  no more changes.
- 2026-12-15 (Claude): step 8 done, milestone 1 complete. Played through from title to warrens and home by script on an
  invisible screen. Nobody has listened to the sounds yet: loudness and character are guesses until the owner hears them.
- 2026-12-15 (Claude): step 7 done. The torch maps the whole room and 3 squares along each tunnel (LIGHT).
- 2026-12-15 (Claude): step 6 done. Going to the gorge and back takes one day (my choice, told to the owner). Not built
  yet, and the game says so for the first two: forcing doors, picking locks, traps going off, finding secret doors.
- 2026-12-15 (Claude): step 5 done. The map is not in the game yet; step 6 shows it. For milestone 2: the design says
  the tunnels are too low for tall characters to fight well, and no rule for that is written yet. The junk store's
  key is not placed anywhere, so for now only a thief could open it (it is an extra, not needed to finish).
- 2026-12-15 (Claude): step 4 done. The inn's rumours are written already (RUMOURS in adventure.py, six of them lies).
- 2026-12-15 (Claude): the owner found the rolled scores too low, so each is now the best of three rolls of 3d6
  (OUR RULE in rules_tables.py).
- 2026-12-15 (Claude): step 3 done. First gear is chosen for each class and paid from the rolled starting gold
  (nobody starts with less than 5 gold): my choice, told to the owner, who may want it changed.
- 2026-12-15 (Claude): step 2 done. The owner decided a new magic-user's player picks any two
  first-level spells (see the design). Still to choose in step 3: what gear the ready-made four start with (the mock-up shows Bram AC 4, Dorra AC 5, Ilyen AC 9, Pip AC 6).
- 2026-12-15 (Claude): step 1 done. Opens maximized, scales to any window size, F11 for full screen. Tested on an
  invisible 1920 x 1080 screen with a window manager, and with tools/check_game.py; not on the owner's real desktop.
- 2026-12-15 (Claude): owner decided humans get a little extra experience; set to 10% in rules_tables.py.
- 2026-12-15 (Claude): owner decided Thornwatch starts as plain menus, with pictures later. Owner also wants
  to stop after every step to check usage, so wait for a go-ahead between steps.
- 2026-12-15 (Claude): drew an outdoor mock-up of the gorge; the owner likes it too.
- 2026-12-15 (Claude): drew a mock-up of the warrens screen; the owner likes it. It is the look to match.
- 2026-12-15 (Claude): design decisions recorded, this file and AGENTS.md written,
  `tools/check_game.py` added.
