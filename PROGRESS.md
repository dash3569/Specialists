# Progress: The Sundered Gorge (the RPG)

Whoever is working updates this after every step. Newest notes at the top of the log.

**Now:** milestone 1, steps 1 and 2 are done. Start the game with `python3 jobs/sundered_gorge/game/main.py`.
**Half done:** nothing.
**Next step:** Milestone 1, step 3 (making a party). Waiting for the owner to say go.

## Milestone 1: make a party and walk the Gnawer warrens (no fighting yet)
- [x] 1. Game folder, main window, title screen, Credits / License screen
- [x] 2. The character record (every field of the export format, `"format": 1`) in its own file, with tests
- [ ] 3. Making a party: roll your own, or the ready-made four
- [ ] 4. Thornwatch's menu (places not built yet say so)
- [ ] 5. The Gnawer warrens map, designed by hand, with a test that every room can be reached
- [ ] 6. First-person view in pixel art with torchlight; moving and turning
- [ ] 7. The map that fills itself in
- [ ] 8. Sounds, then a full check; the owner plays it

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
- "New game" only shows a "not built yet" note until step 3.

## Later milestones (see "Build order" in the design)
2 fighting; 3 shops, gear, character sheet, Grenn caves; 4 spells, Tusk hall, Coiled Dark;
5 the wilds, Mire-folk, shrine, traitor, ending, saving; 6 random cave and levels past 6.

## Known problems
None yet.

## Questions for the owner
None right now.

## Log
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
