# Progress: The Sundered Gorge (the RPG)

Whoever is working updates this after every step. Newest notes at the top of the log.

**Now:** milestone 1 is built (all 8 steps); the owner is to play it. Start the game with `python3 jobs/sundered_gorge/game/main.py`.
**Half done:** nothing.
**Next step:** fix what the owner finds while playing. Then milestone 2 (fighting), only after the owner says go:
split it into small steps here first, as for milestone 1. Waiting for the owner to say go.

## Milestone 1: make a party and walk the Gnawer warrens (no fighting yet)
- [x] 1. Game folder, main window, title screen, Credits / License screen
- [x] 2. The character record (every field of the export format, `"format": 1`) in its own file, with tests
- [x] 3. Making a party: roll your own, or the ready-made four
- [x] 4. Thornwatch's menu (places not built yet say so)
- [x] 5. The Gnawer warrens map, designed by hand, with a test that every room can be reached
- [x] 6. First-person view in pixel art with torchlight; moving and turning
- [x] 7. The map that fills itself in
- [x] 8. Sounds, then a full check (the owner still has to play it)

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
  Monsters in the view (milestone 2) go over the rows that `paint()` returns; it doesn't keep wall distances yet.
- `maps.py` draws the corner map and the big one (M) from `Cave.seen`, which `Cave.look()` fills in. Call `look()`
  again after anything that opens the way, such as forcing a door or finding a secret one (add it to `Cave.opened`).
- `sounds.py` makes the sounds; `soundkit.py` is an unchanged copy of `tools/soundkit.py` that plays them. Screens use
  `window.play("door")`; a screen's `loop` repeats while it shows. F10 is sound on and off (M is the map).

## Later milestones (see "Build order" in the design)
2 fighting; 3 shops, gear, character sheet, Grenn caves; 4 spells, Tusk hall, Coiled Dark;
5 the wilds, Mire-folk, shrine, traitor, ending, saving; 6 random cave and levels past 6.

## Known problems
None yet.

## Questions for the owner
None right now.

## Log
- 2026-12-15 (Claude): the owner played milestone 1 and liked it, except the door sound. Replaced the creak with a
  latch, a soft rub and a thump; waiting to hear if that is better.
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
