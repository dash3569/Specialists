# Progress: The Sundered Gorge (the RPG)

Whoever is working updates this after every step. Newest notes at the top of the log.

**Now:** the owner played (2026-12-16) and found the warrens' ordinary fights a little too hard for the ready-made party.
They chose three fixes, now built: see "Making it easier" below. Start the game with `python3 jobs/sundered_gorge/game/main.py`.
**Half done:** nothing. `settings.txt` shows as changed in git: that is the owner's own model choice, not a cut-off
step. Leave it alone and keep it out of commits.
**Not part of the RPG, and not cut off:** on 2026-12-15 the owner had Star Swarm (`jobs/star_swarm/`) rewritten, and
`tools/harness.py` now clicks Start in the games it tests. Finished, tested and committed.
**Also not part of the RPG:** `blender_maker/` (2026-12-17) makes 3D models for the owner's next game idea, an online RPG. See its README.
`rules/tkinter_games.md` holds lessons written by the specialists, not by the RPG work. Committed 2026-12-20.
**Trouble at Millbrook (a separate game), paused 2026-12-18:** the owner read both sample stories and likes Claude's (`jobs/millbrook_story_2`)
better than gemma's (`jobs/millbrook_story_1`). Ask: should Claude write all the stories from now on? The design still says the Specialists do.
Step 2, the town, waits for the owner's go. The owner is getting the other PC (the 7060) online.
**Windows version, merged into `main` 2026-12-24:** the owner uses it on their Windows 11 PC and said to merge and update both
versions. Every Windows part checks `os.name == "nt"`. The installer holds the program and rules only (no jobs but Trouble at Millbrook's
files). `.github/workflows/windows.yml` now also runs `tests/` on Linux, and the installer is only published if both pass.
**Godot, online help and chat (2026-12-24, Claude), made on the owner's Windows PC and merged here:** Godot 4 games
(`tools/godot_kit.py`, Windows only for now), online help when a Godot game is stuck (`tools/online_helper.py`; off unless
`online_helper: claude`), Copy for online AI / Paste answer, lessons after each stage, an online check of the lessons
(`check_lessons`), Chat mode (`chat_tab.py`, local AI only: the owner said no to Claude Code in it) and `show_terminal: no`. See README.md.
**RPG mode (2026-12-24, Claude; the owner chose simple rules, program-rolled dice, a whole party, and sheets/people/quests/story
on screen):** `rpg_tab.py`, a third button beside Build and Chat. The AI is the game master and uses the Chat AI. The program rolls dice
for every turn (the AI must use them in order) and keeps the record; the AI ends an answer with RECORD lines (HP, GOLD, XP, GAIN, LOSE, NPC,
QUEST, DONE) that the program applies; levels go up by XP on their own. The record goes only with the newest turn and older turns fold into
"the story so far" (STORY_AT, KEEP), so Ollama can keep what it already read and long adventures stay quick. Saved in `games/` (not in git).
Settings (the owner asked for more than fantasy): Fantasy, Sci-fi, Modern, Post-apocalyptic (`GENRES`: world, money, six classes, a ready
party, special rules); old saves count as Fantasy. The owner asked (2026-12-24) for the AI to play the other party members and for no dice on screen: the
user picks one hero ("you" in the game, the first one in old saves), the game master plays the companions; the AI writes rolls in
[brackets] and `for_players` hides them (also while writing). The dice are still rolled by the program and sent. Memory (Ollama was killed twice on 2026-12-24 when a second big AI loaded
next to the 35B; Ollama doesn't know the 28 GB limit, so it never makes room): the owner chose no building while the RPG is open
(New game/New story greyed, `launch` refuses); starting a build first unloads the RPG's AI (`free_memory`); opening the RPG or sending
while a build runs offers to pause the build and loads only when it stopped; picking another chat/RPG AI unloads the old one first.
The Chat tab doesn't block builds (the owner chose RPG only). The real cause of those kills: two tests in test_godot_window.py had no ollama_url, so
their window reached the real Ollama, fell back to the first installed AI (gemma4:26b) and loaded it beside the 35B. They now use a
dead address, and the chat/RPG load an AI by themselves only when it is the one the settings name (`auto_load`). The owner's first real adventure (15 answers, the 35B
and gemma4:e4b) had no RECORD lines at all: the instructions were only at the top. Now every turn ends with `record_reminder` (the
form and a made-up example) and every record has an EVENT line, shown in the Story so far box under the story (`story_text`). A replay
of that adventure to gemma4:e4b then wrote RECORD with EVENT and QUEST. Memory… button (Chat and RPG top bars, the owner asked): every AI in
memory with its real use (`memory_use`: on Linux the runner's memory, as Ollama said 2.2 GB for gemma4:e4b using 8.0) and Unload buttons;
an AI a running build uses can't be unloaded there. Not yet tried with a real model: the owner plays it first.
When a review problem or a stage has used up its tries, online help is asked first; only then is it skipped or stuck.
Online answers are left out of `training/`. The tester's "Must be true" checks don't run for Godot games or on Windows.
**The Bells of Kestrel Hollow (a separate, original party RPG), finished 2026-12-23:** `jobs/kestrel_hollow/`. Claude planned and
drew it, gemma built a first stage 1, then the owner asked Claude to fix that and finish the game. The owner hasn't played it yet: ask how hard it
feels (all numbers are in `game/world.py`). Tests: `python3 -m unittest discover -s tests` in that folder; `python3 tests/player.py watch` plays the
whole game in the window, `python3 tests/player.py many 12 1` plays 12 quick games. Lessons are in `rules/tkinter_games.md`.
**Teaching a small model (2026-12-23, Claude), built and tested, NOT committed:** the owner asked for a worked-examples library and
step recording. `examples/tkinter/` holds 10 short working programs; `tools/teaching.py` sends the 2-3 that match a builder or
fixer task (recipe line `examples: tkinter`) and saves every builder/fixer answer with its test result in `training/steps.jsonl`
(gitignored). `python3 specialists.py training [--export FILE --max-chars N]` shows or exports the passed ones for fine-tuning.
Tests: `tests/test_teaching.py`. The owner's Windows PC (their main PC) has an RTX 3050, probably 6 GB: enough for a 4B QLoRA
only with short examples. This sits on top of the "tester / Must be true" work (tools/checker.py, specialists/tester.md) that
another helper left uncommitted on the `windows` branch on 2026-12-23 afternoon; the owner closed that session. The owner said
to move both to `main` and commit (2026-12-23): done, and `main` was then merged into `windows`. Note: The Bells of Kestrel Hollow
(`jobs/kestrel_hollow/`) and the AGENTS.md lessons were committed on `windows` only; they reach `main` when `windows` is merged.
**Practice runs for a 4B model (2026-12-23 night, Claude, the owner asked for them):** `tools/practice.py` builds the 20 small
requests in `requests/practice/` one after another (jobs `practice_*`, recipe `practice`: no artist, tester or sound) so the
model's passed steps are recorded in `training/`. It stops at `--until`, gives up on a job after `--job-minutes`, waits when the
processor is over 85 C, and stops if a file `STOP_PRACTICE` exists; run it again to carry on. Model: `qwen3:4b-instruct`, settings
in `~/specialists_model_test/settings_4b.txt`. Don't use plain `qwen3:4b`: it thinks out loud inside its answers and ignores
"think: false" (its plan was mostly talk and got cut off). The small test job `jobs/dot_maze_test` (recipe
`test_examples_small`, both uncommitted and temporary) passed stage 1 in 9 minutes with the maze example. Also fixed: a plan
heading like "Stage -4" was not counted as a stage.
**Practice results (2026-12-24):** in 8 hours the 4B model started 6 of the 20 games and finished none (23 good steps); it
slowed to about 2 tokens a second once code and examples were in the prompt, and left functions empty. The owner decided to
keep the current model in `settings.txt`; the 4B experiment is over. Learned from it: the code check now also finds functions
left with only `pass` (`codecheck.empty_functions`), from the last stage on (earlier stages may leave things for later), and
`rules/tkinter_games.md` has a rule against them. Tests: `tests/test_empty_functions.py`.
**Short reviewer problems (2026-12-24, owner asked):** the 35b reviewer thought out loud inside its problems ("Actually,
looking at the log..."). `specialists/reviewer.md` now asks for at most three sentences per problem, and any problem still
longer than 600 characters is asked again by the new `specialists/problem_shortener.md` (same model as the reviewer, 300
tokens) before the fixer gets it (`shorten_problems`). Tests: `tests/test_short_problems.py`.
**Play log fix (2026-12-24):** the play log said "disappeared: 1" every second whenever the score or timer text changed
(and counted a moved shape as gone). The 35b reviewer took that as "the dot disappears", and the fixer spent 20 minutes on a
problem that wasn't there. `tools/harness.py` now counts only shapes that really went away (`vanished`). Test:
`tests/test_play_log.py` (fails with the old code).
**Chat "Build this" button (2026-12-24, owner asked):** in Chat mode, "Build this…" asks the chat's AI to write a build
request and a job name from the conversation (`BUILD_ASK`, `build_request`, one answer, not streamed), then opens the usual
New game window filled in on the jobs side (`build_from_chat`; a taken name gets _2). Nothing starts until the owner presses
Start, and the request isn't added to the chat. Tests: `test_build_this`, `test_reading_the_request` in `tests/test_chat_tab.py`.
**OSRIC rule book in the chat (2026-12-24, owner asked, using the book's index):** `tools/make_rulebook.py` (needs pdftotext;
run only if the PDF changes) writes `references/osric/book.json`: the text of each printed page (PDF page = printed + 12),
tables row by row with each value named by its column ("3: 4"), and a lookup list from the book's index, index of tables
and contents lists. `rulebook.py` finds up to 4 pages for a question (index entries, rare words count more; plain word search
only when the index has nothing). The chat's "Rule book: OSRIC" switch sends those pages with the newest question only and
shows "Looked up in OSRIC: pages ..." with Open page buttons (only where the PDF exists; it isn't in git). Tested with the 35b
model: the rules were right; table numbers were wrong until the AI was told to copy the rows it uses first. An answer takes
about 5-9 minutes (3 minutes before the first words). Tests: `tests/test_rulebook.py`, `test_rule_book` in test_chat_tab.
**Chat AI (2026-12-24, owner asked):** Settings tab "The chat" / "Chat AI" saves `chat_model` in settings.txt; Chat mode
starts with it (else the main AI); building is unchanged. The owner chose gemma4:e4b (rule book turning question: 2 min 40 s,
table right, shorter answer) and raised Ollama's memory limit from 24 to 28 GB so the 35b (19 GB) and it fit together
(measured peak 26.2 GB). Tests: `test_chat_ai_is_only_for_the_chat`, `test_chat_ai_in_the_tab` in tests/test_settings.py.
**Chat AI in memory (2026-12-24, owner asked):** opening Chat mode loads the chat's AI at once (an empty /api/generate),
so the first answer doesn't wait for loading; the top bar shows "In memory (x GB)" / "Not in memory" (checked through
/api/ps every few seconds) with a Load/Unload button. The chat's AI stays loaded 2 hours after its last use (was 30 minutes; the owner asked for 2 hours). It won't
unload an AI that a running job is building with. Picking an AI in the chat saves it as the Chat AI (settings.txt
chat_model) and updates the Settings tab. Test: `test_loading_and_unloading` in tests/test_chat_tab.py.
**Practice runs with the 35b model (started 2026-12-24 noon, Claude, the owner asked):** model `hf.co/unsloth/Qwen3.6-35B-A3B-GGUF:UD-IQ4_NL` (18 GB, fits in memory; the owner chose it over qwen4:35b-a3b, 36 GB), settings in `~/specialists_model_test/settings_35b.txt`, until 07:30 on 2026-12-25. `tools/practice.py` now takes `--prefix`, so these jobs are `practice35_*` and never carry on the 4B model's `practice_*` jobs (test: `tests/test_practice.py`). Log: `~/specialists_model_test/practice35_2026-12-24.log`. Stop early by making a file `STOP_PRACTICE` in the Specialists folder.
**Next step:** nothing is left to build: every milestone is done. The owner plays it, and we fix what they find. The owner said to go on with milestone 4 (2026-12-16) without playing the easier warrens
first, so ask now and then how hard it feels, and fix what they find.
On 2026-12-17 the owner went to bed and asked Claude to complete the whole RPG without stopping between steps or milestones.
Still test, log, commit and push after every step, and list every choice made for the owner to check.

## Milestone 4: stronger spells, the Tusk hall and the Coiled Dark (plan by Claude, shown to the owner on 2026-12-16)
- [x] 1. The six second-level spells, from level 3 (`spells.py`, `tests/test_spells.py`)
- [x] 2. The Tusk hall: big slow brutes and the cave-boar, drawn and with numbers; the map, very high and wide (`tusk_hall.py`)
- [x] 3. The feud: tricking the Tusks and the Grenn into fighting each other (`feud.py`)
- [x] 4. The Coiled Dark: the maze, moving quietly, the blind wyrm that hunts by sound, the old adventurer's gear
- [x] 5. The third-level spells, from level 5
- [x] 6. A full check. The owner hasn't played it yet (told Claude to go on overnight)

## Milestone 5: the wilds, the Mire-folk, the shrine, the traitor, the ending, saving (plan by Claude, 2026-12-17)
Saving comes first, so that nothing the owner plays is lost any more.
- [x] 1. Saving: several slots, from the town menu and by itself on coming home; loading from the title; export and import
- [x] 2. The wilds: travelling with outdoor pictures, the ford, the Weeping Wood, encounters on the way
- [x] 3. The Mire-folk mound
- [x] 4. The upper shrine: acolytes, risen dead and turning them, traps
- [x] 5. The crypts
- [x] 6. The drowned level and the Lantern-Keeper
- [x] 7. The traitor (different every game), the clues and the ending
- [x] 8. What is left of the design: clans that react, pick pockets, sense evil, reading strange writing
- [x] 9. A full check (the owner still has to play it)

## Making it easier (the owner chose these three on 2026-12-16; fewer monsters was offered and not chosen)
- [x] 1. A better ready-made party: better scores, a shield for Dorra, a healing potion each
- [x] 2. Three more hit points at level 1, for every new character (`FIRST_LEVEL_EXTRA`)
- [x] 3. Easy or Normal, chosen when starting a new game (Easy makes monsters weaker, Normal stays as it is)

## Milestone 3: shops, levelling up and the Grenn caves (the owner said to go on, 2026-12-16)
- [x] 1. Levelling up at the inn, one level a night (`Adventure.level_up()`)
- [x] 2. The smithy, the store and the chapel (`shop.py` the sums, `shop_screen.py` the screen); burning oil in fights (O)
- [x] 3. Each cave its own ceiling height and stone colour
- [x] 4. The Grenn: pictures, numbers, short bows for monsters
- [x] 5. The Grenn caves: the map, the lookout, runners, the Grenn's pay for clearing the warrens, choosing a cave at the gate
- [x] 6. A full check (the owner still has to play it)

## Between milestones 2 and 3: treasure (the owner asked for these four on 2026-12-16, then to go on with milestone 3)
The owner said no to a loot screen with drops from every monster: don't build it.
- [x] 1. Treasure drawn in the cave (`treasure.py`); it is gone once it is taken
- [x] 2. The party's gold on the screen while exploring
- [x] 3. Real items: a healing potion, a scroll, a good weapon in the chief's hoard
- [x] 4. The thief picks locks, and the party searches for secret doors

## Milestone 2: fighting in the warrens (plan shown to the owner on 2026-12-15, no changes asked for)
- [x] 1. Fight rules with no screen: who goes first, hitting, damage, falling and dying. Tests only. Keep them in a
      file without tkinter, all numbers from `rules_tables.py`. The monsters' own numbers (hit dice, armour class,
      damage) go in one table in the game folder; see `references/rpg_rules/README.md`.
- [x] 2. Gnawers and giant rats drawn in the first-person view (`gnawer()` in `mockup/draw_mockup.py` is approved)
- [x] 3a. The fight screen: a grid; click a square to move and a monster to attack; one key repeats the last action;
      dice shown with the number needed
- [x] 3b. Ranged weapons for everyone but the cleric, and the spare weapons shown on the cards
- [x] 3c. First-level spells in fights: sleep, magic missile, shield, burning hands, cure light wounds, bless,
      protection from evil. Slots come back with a night in town
- [x] 3d. The character sheet, moved up from milestone 3 because the owner missed it: abilities, armour class, spells, gear;
      change what is worn and in hand. Also choose which spells to prepare (keep `Adventure.spells` in step with it), and
      cast cure light wounds outside a fight
- [x] 4. Monsters that think: pick their target, gang up, go round each other, and run when their nerve breaks. The
      fighter's "hold the line", and the party's retreat by the way it came in (R)
- [x] 5. After a fight: experience, treasure, resting, death and what happens if all four fall
- [x] 6. Wandering monsters, and forcing jammed doors (noise can attract them)
- [x] 7. Fight sounds and a full check (the owner still has to play it)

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
  saved later in it (`easy` too: it is passed on to Cave, Battle and Monster). Nothing is saved yet, so a party is gone when the game closes.
- `parts.py`: the pieces of the main screen layout (party cards, key bar, story panel, map of the wilds, portraits).
- `thornwatch.py`: the town menu. PLACES holds the texts; a place with a last text shows it as "not built yet".
  The gate goes to the warrens. The inn already gives rumours, one a day.
- `level.py`: `Level`, a cave drawn with letters (its top comment lists them), with rooms, groups, things and traps.
  It never changes in play: doors opened, traps found and squares seen belong in `Adventure`.
- `warrens.py`, `grenn_caves.py`, `tusk_hall.py`: the lairs. Add later ones to LAIRS in `lairs.py`: the gate offers them and the tests check them.
- `feud.py`: the war between the Grenn and the Tusks. `Cave.lost` holds who died in it, for good.
- `treasure.py` draws treasure, `items.py` has potions, scrolls and found gear, `shop.py` and `shop_screen.py` the shops.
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
- `battle.py` is one fight on the grid (no tkinter): turns, walking, sight, who is behind whom, "the same again", simple
  monsters. Its top comment says how a round goes. Each cave square is 2 x 2 fight squares. `Cave.beaten` holds the
  rooms that were won. `creatures.residents()` says who fights in a room and where they stand.
- `tactics.py` is how monsters choose whom to strike; the weights are at its top. Nerve, held squares, run() and leave() are
  in `battle.py`. Somebody who left the fight has gone=True and at=None: check `standing` before using `at`.
- After a fight `Cave.after_fight()` writes down what changed: `beaten`, `survivors` (a room the party ran from keeps who is
  left, with their wounds, until the party goes to town) and `fled` (kinds that got away: use it in steps 5 and 6).
- `sheet.py` is the character sheet, opened with C or by clicking a card: from town, the cave, or a fight (only to look).
- `spells.py` casts the first-level spells (its top comment says how); numbers in `rules_tables.SPELL_NUMBERS`.
  `Piece.effects` holds the spells working on somebody. `Adventure.spells` is what each hero prepares every night.
- `Piece.helpless` means asleep, held, stuck or sick (HELPLESS in `battle.py`); `at_mercy` means one blow finishes them.
  `Battle.saves()` is a monster's saving throw. Hold person works on every kind with a `sort` in fight.MONSTERS, so a beast
  has None, but not on the `large` ones (the Tusks).
- `fight_screen.py` shows a Battle and passes it keys and clicks. Things that happen after a pause go through after();
  Space skips the pause. `explore.py` starts fights (meet, start_fight).

- Experience and treasure: `Adventure.after_fight()` (experience, the room's treasure, the master's reward), `pick_up()`,
  `loot` (this trip's gold, shared at home), `back_to_town(carried)`, `rest()`, `raise_dead()`. A lair lists its treasure in
  `finds` and its `master` (see `warrens.py`). `Cave.taken` and `Adventure.broken` must be saved later.
- `wandering.py`: wandering monsters, see its top comment. Each lair lists them in `wandering` (see `warrens.py`); numbers are
  in `rules_tables.py` under "exploring a lair". A fight can start on any square. Set `rules.WANDER_UP_TO = 0` in a test that
  must not be disturbed (play_through.py does). `Cave.fled` is still not used for anything.
- `saving.py` writes the whole `Adventure` and every `Cave` by itself: a new field there is saved without doing anything, as long as
  it is made of numbers, words, lists, sets, tuples and dictionaries. Nothing is written until `saving.use(folder)` was called:
  `main.py` does that, tests use a temporary folder. `lairs.level_called()` must know every level. `saves_screen.py` shows the slots.
- The wilds: `wilds.py` has the rules (roads, hours, the toll, camping, who turns up), `wilds_screen.py` the screen, `outdoors.py`
  paints the places once and puts the sky of each hour behind them. `Adventure.place`, `hour` and `done` (short words for what has
  happened in the story) are saved. `gate.py` is gone: the town gate opens the wilds. New figures go into `beasts.py`.
  `Explore(outside=...)` is told when the party walks out of a lair. `Battle.outdoors` makes a fight on grass.
- The mound: `mire_mound.py` (the lair, what is traded) and `mire_trade.py` (the screen). `Level.friendly` and `stores`, `Cave.friends`:
  who talks is a guest until something is taken from a storeroom. New lairs say who stands where in `Level.people`.
- The shrine: `shrine.py` has the maps. `traps.py` has the rules for traps (found, disarmed, edged past, lured into), `Explore` the
  keys (D, E, L); `Cave.traps_known`, `traps_gone` and `traps_passed` are saved. `turning.py`: the cleric and the dead (T in a fight);
  `Kind.undead` says how hard they are to turn. `tests/balance.py` has `trip()`: several rooms with no rest between.
- Stairs: `Level.stairs` (G to take them); each level of the shrine is a lair of its own with its own `Cave`. `"back gate"` in
  `Adventure.done`: the crypts can be entered straight from the gorge.
- The drowned level: `~` is deep water until `Cave.drained` (`Level.wheel`); `Level.water` paints black water on the floor. A level that is
  only reached by stairs has `start=` and no `E`. `Kind.casts`: a monster that casts hold person (`Battle.cast_hold`, and what came of it in
  `Battle.spoken`). In very wide rooms a fight only uses the part near the party (`battle.WIDEST`).
- The story: `traitor.py` (the suspects, clues, searching rooms, accusing, the ending's reward), `people_screen.py` (the townsfolk and the
  ending). `Adventure.traitor` is picked with dice of its own when a game starts.
- `clans.py`: how the clans react when a lair falls. `talents.py`: listening, picking pockets, sensing evil, old writing.
  `tests/campaign.py` plays the whole adventure with the pretend party and shows the level each lair is reached at.
- `rolled_cave.py`: the cave behind the crack. `roll()` makes a plan of plain values (saved as `Adventure.rolled`), `levels()` makes Levels
  of it. `tests/cave_balance.py` measures how hard the caves are; `tests/test_rolled.py` runs the checks for hand-drawn maps on 40 of them.
- Imported heroes earn like everybody else. There are no guests any more; an old save's `guests` field is ignored on loading.
- The Coiled Dark (`coiled_dark.py`): `Level.hunter` is somebody who hunts by sound. `wandering.listen()` and `how_near()` keep
  count in `Cave.noise`; numbers are the WYRM_ ones in rules_tables. Q creeps, N throws a noise (costs a spell).
- `tests/balance.py [LEVEL] [TIMES] [easy]` lets a pretend party fight every room and prints how often it wins. Run it for
  each new lair. With rest before each fight the party wins nearly always; the danger is several fights on one trip.
- Nobody goes up a level yet: that is milestone 3. The sheet and the inn say when there is enough experience.

## Later milestones (see "Build order" in the design)
2 fighting; 3 shops, gear, character sheet, Grenn caves; 4 spells, Tusk hall, Coiled Dark;
5 the wilds, Mire-folk, shrine, traitor, ending, saving; 6 random cave and levels past 6.

## Known problems
None yet.

## Questions for the owner
Not needed for step 1. Ask before the step that needs them:
- None now. Answered on 2026-12-17: traps only from the shrine on; the traitor is a different person every game (see the design).

## What the owner likes
- The old-school look (said so of the title screen), and the approved mock-ups.
- Small steps, a short plain-words report after each, and the game opened on their screen when they say "run it" or
  "show me" (start it in the background). Their own party is lost if you close the game, so never close it for them.
- The sounds, except harsh or buzzy ones: the first door creak had to go. An AI can't hear, so ask.

## Milestone 6 steps
- [x] 1. Levels 7 to 10 and their spells
- [x] 2. Bigger monsters (`deep_folk.py` the pictures, `fight.py` the numbers)
- [x] 3. The rolled cave (`rolled_cave.py`)
- [x] 4. The crack in the gorge: going in, giving up, a new cave
- [x] 5. A full check (the owner still has to play it)

## Log
- 2026-12-18 (Claude): the owner then chose no restriction on experience or treasure at all, so the guest rule (next entry) is gone.
  Old saves with guests (game 2) need no repair.
- 2026-12-18 (Claude): the owner got no experience: their new heroes had been exported and brought back with "Bring old friends", which
  made them guests. At the owner's wish only heroes who have finished this adventure are guests now; the screen marks them. The guest
  marks were taken off the owner's game 5 (backup in `sundered_gorge/backups/` beside the saves). Game 3 is a level 6 party, ending
  done, made so the owner can try the cave behind the crack.
- 2026-12-17 (Claude): the owner still found rolled scores low and chose: three dice, every 1, 2 and 3 rolled again
  (`ABILITY_LEAST_DIE`). Scores are 12 to 18 and average 15 (it was 13). All races and classes stay possible. The ready-made
  party got the same at the owner's wish: each hero's scores add up to 90, the average of a rolled one, best where the job
  needs it. Measured at level 1 (pretend party, rested): the warrens were already won every time, the Grenn captain's hall went
  from 97 to 100 in 100, the Tusk warlord from about 50 to about 60. The whole-fights test now sends in hurt heroes one time in three,
  because healthy ones no longer lost any.
- 2026-12-17 (Claude): the owner asked for a desktop launcher: `~/Desktop/The Sundered Gorge.desktop`, icon `sundered_gorge_icon.png` (the
  torch from the mock-up). It names the game folder's full path, so change it if the project moves. Started from its own settings on an
  invisible screen: the title came up. Also removed a stray old copy of `parts.py` with a garbled name, left by a typo of mine.
- 2026-12-17 (Claude, overnight): milestone 6 steps 2 to 5, so everything in the design is built. Eleven bigger monsters of our own (ember
  hounds, glass spiders, stone-backs, ash-wraiths, horned brutes and their lord, the deep folk and their warlocks, the hollow king, and the
  cinder-wyrm, which breathes fire three times in a fight). Choices: a cave has one to three floors and one of four kinds of inhabitants;
  it is rolled for the party's middle level, 6 to 10; beating its master teaches as much as a lair does, so a cave is worth about a level;
  treasure grows with the level but magic is limited (+2, and +3 from level 9), and goes to whoever has nothing as good; locked and
  secret doors never stand in the way of the end; before the ending the crack is choked with stone; giving a cave up asks twice.
  Found on the way: nobody was listed to be met on the road above level 9, which would have stopped the game (fixed, with a test).
  Measured (pretend party, good gear): rested it wins 99 to 100 in 100 ordinary rooms, 96 to 100 masters, and gets through a whole floor
  in one go 48 to 90 times in 100 (easier from level 8 on, because of the big spells). Perhaps too easy at level 10: ask the owner. Five whole games went from level 1 to 10 in 139 to 190 days. 1000 caves were rolled without a
  failure, and 80 long random-key runs behind the crack didn't crash. 416 unit tests, full check and play-through passed, pictures
  looked at. Nobody has played it by hand.
- 2026-12-17 (Claude, overnight): milestone 6 step 1. Once the main quest is done heroes can rise to level 10; the tables stop there
  (our choice: the book goes on, but this covers the cave). All numbers come from the book; the 840 to-hit numbers for levels 1 to 10 were
  compared with its tables and match. Eight new spells: cure serious wounds, protective circle, cure critical wounds and flame strike for
  clerics; ice storm, fear, hold monster and cone of cold for magic-users. Fighters from level 7 strike three times in two rounds.
  The character sheet now shows more than nine pieces of gear. Unit tests and play-through passed, pictures looked at.
- 2026-12-17 (Claude, overnight): milestone 5 steps 8 and 9. The clans: when the first of the three falls, the others post more guards and
  the Grenn move their treasure to the captain's hall; when two have fallen, the Tusks hold the miller (150 gold for freeing him), or the
  Grenn offer peace at the ledge (200 gold, the same experience as beating them, and they are friends from then on). The thief listens at
  closed doors (H) and, after scouting a room unseen, picks a pocket there (K: the lair's keys first, then coins; a bad roll means
  a fight alone) or at the inn (a note in the traitor's pocket is one clue, not proof). The cleric gets a bad feeling near rooms of the
  cult. The magic-user reads old writing in the shrine, which shows two secret doors and warns about the Keeper. Rumours that are old
  news are dropped, five new ones are about the shrine, and every other day the cook tells a cleric whether the rumour is true.
  Measured: nine whole games by the pretend party reached every lair at the level it was made for (1 2 3 4 5 5 6), in 56 to 78 days.
  Unit tests, full check and play-through passed, pictures looked at. Nothing of milestone 5 was played by hand.
- 2026-12-17 (Claude, overnight): milestone 5 step 7, the traitor and the ending. My choices: six townsfolk (Hobb, Ansa, Tam, Corvin, Wenna,
  Dorn) who differ in writing hand, ink and cloak; the reading room, the Keeper's desk and a freed prisoner each give one clue, and the
  Keeper's letters two. Once there is a clue, a thief can search one room a day (caught: 25 gold), and somebody tells a cleric of one who
  is innocent. The captain only listens with something in writing (the Keeper's letters, or what lies in the traitor's room). Accusing
  the wrong one costs 100 gold and the day. Exposing the traitor: 150 gold each. Keeper beaten and traitor exposed, in either order:
  the ending, 1000 gold each, "The Sundered Gorge" in each hero's record, and the party is exported by itself. Then the game goes on.
  Unit tests, full check and play-through passed, pictures looked at. Not played by hand.
- 2026-12-17 (Claude, overnight): milestone 5 step 6, the drowned level. My choices: black water everywhere; deep water bars the way to
  the lake until somebody turns the sluice wheel; a lake-worm; cages with a jailer; the clans' tribute in a store that only a thief
  finds, with a back way to the Keeper. The Lantern-Keeper casts hold person three times a fight at up to three heroes who stand close
  together (2 to 4 rounds, shorter than the book's 13, or the fight would be over at once); wounding the Keeper first stops it that
  round. The letters are in the Keeper's chest. Measured at level 6, rested: the Keeper 92 in 100, everything else 100;
  sluice, lake and Keeper without rest: 57 in 100. Unit tests, full check and play-through passed. Not played by hand.
- 2026-12-17 (Claude, overnight): milestone 5 step 5, the crypts. My choices: three tombs to rob (an abbot, a knight, a merchant), two
  of them behind traps; acolytes digging in a chapel; a drowned prior at the well, whom no cleric can turn. Grave-eaters' claws numb
  like the spiders' bite. The shortcut is an old gate behind a secret door: walk out through it once, and "The old gate" can be chosen
  in the gorge for good. Measured at level 5: each room alone is won (the well 96 in 100); the hall, two tombs and the well
  in one go, without rest, 54 in 100, and 73 at level 6. Found and fixed on the way: a fight could get stuck when a turned
  monster was cut down while backing away. Unit tests, full check and play-through passed. Not played by hand.
- 2026-12-17 (Claude, overnight): milestone 5 step 4, the upper shrine. My choices: a thief gets one look at each trap just before
  the party walks into it, and more by searching (S); their book chance plus 25. Then: D disarm (a bad miss sets it off), E edge past
  (the clumsiest hero rolls Dexterity; a rope gives +4, so rope is worth buying now), L lure somebody in (double damage, and the
  rest are surprised). A trap that has gone off is used up. A party that all falls to a trap is carried home as after a lost fight.
  Turning the dead (T) costs the cleric's turn, once a fight, by the rule book's table; the dead never lose their nerve otherwise.
  The warden holds the stairs, but a secret door in the bone chapel goes round them. The stairs lead nowhere until step 5.
  Measured: a rested party of level 5 wins any one room; storming porch, nave and hall without rest works 70 times in 100 at level 5,
  23 at level 4, 93 at level 6. Unit tests, full check and play-through passed, pictures looked at. Not played by hand.
- 2026-12-17 (Claude, overnight): milestone 5 step 3, the Mire-folk mound in the marsh. My choices: talking to the sentries always
  works, and makes the party guests; the elder trades a guide (40 gold: a dry way from the marsh to the gorge, past the ford),
  potions (28) and one third-level scroll (220), and warns about the shrine. A thief can rob their store; then the whole mound
  fights. Fighting them gives no reward for a beaten lair. Unit tests, full check and play-through passed. Not played by hand.
- 2026-12-17 (Claude, overnight): milestone 5 step 2, the wilds. My choices: the party leaves at 7 in the morning; ford and gorge
  are two hours each; a lair takes a minute a square; the gate shuts at 20:00 (then 10 gold for the guards, or sleep outside).
  A night outside eats one ration each and brings the spells back; without rations it doesn't. The gang at the ford (a sergeant and
  four deserters) wants 8 gold a day: pay, talk, sneak past, or beat them for good. Four spiders guard the pilgrim's grave; their
  bite can stop a hero for a few rounds (not death, as in the rule book). At the grave a prayer gives the mace +2 gladly, digging
  wakes the pilgrim. Somebody turns up on 1 in 6 legs (2 in 6 in the dark), and who depends on the party's level.
  Measured with the pretend party: the gang beats 14 in 100 parties of level 1, the spiders 7; from level 3 on they are easy.
  Unit tests, full check and play-through passed, pictures looked at. Not played by hand.
- 2026-12-17 (Claude, overnight): milestone 5 step 1, saving. My choices: five slots; a new game takes the first empty one and
  saves itself there on coming home, after a night or the chapel, on setting out, and on leaving for the main menu. If all five
  are full it says "Not saved!" until a slot is chosen, and replacing somebody else's game asks twice. Leaving in the middle of a
  trip goes back to when the party set out. "For later adventures" in town writes the party to the export folder; "Bring old
  friends" (shown once somebody was exported) takes them along as guests, who gain nothing. Unit tests, full check and
  play-through passed (all in temporary folders; the owner's folder was not touched).
- 2026-12-17 (Claude, overnight): milestone 4 step 5, the third-level spells (from level 5): prayer, dispel magic, fireball,
  lightning bolt, haste. A fireball and a bolt hurt friends too, as in the rules table, and the game warns before the click. My
  choices: a bolt starts beside the caster; haste reaches every friend near; a prayer and a chant don't add up; a hero who is
  held is easy to hit, but isn't killed by one blow as monsters are. Dispel magic has nothing to do before the shrine.
  Long spell lists get a taller box. Unit tests, full check and play-through passed. Not played by hand.
- 2026-12-17 (Claude, overnight): milestone 4 step 4, the Coiled Dark. My choices, for the owner to check: the screen says how
  awake the wyrm is; walking wakes it, creeping (Q) mostly doesn't and is best behind a thief, but takes twice as long; a
  magic-user gives up the least spell that is ready to throw a noise (N), and the wyrm hears nothing for 25 steps; a sleeping wyrm
  is taken by surprise; it bites twice a round, and invisibility and mirror image don't fool it. Beating it is worth level 5.
  Measured with the pretend party at level 4: rested it wins 96 in 100, tired and out of spells 71 (Easy: 98 and 86).
  Unit tests, full check and play-through passed, pictures looked at. Not played by hand.
- 2026-12-17 (Claude): milestone 4 step 3, the feud. My choices, for the owner to check: two ways to start it. While the Grenn
  on the ledge still talk, L tells them the Tusks are coming (the ordinary talking chance, +20 if they have paid the party;
  one try, and a lie they see through means a fight). Or the quiver of Grenn arrows from the bow-maker's cave is left
  beside the dead boar (L again). The war comes when the party is next in town: 4 Grenn and 3 Tusks are gone for good, never
  a leader and never the last one in a room, for half their experience. It can't happen once either clan is beaten.
  Tested by 8 new tests and the play-through; not played by hand, and the thinner lairs were not measured.
- 2026-12-16 (Claude): milestone 4 step 2, the Tusk hall: 7 brutes, a warlord and the boar, for level 3; beating it is worth level 4.
  New for large enemies: weapons do the book's damage against larger creatures, giants get -4 to hit dwarves, and hold person
  doesn't work. The thief's way: pick the store's lock, then a secret door to the warlord. Simple automatic fights, 150 each,
  level 3 with spells, full health: feasting hall 99% won, pit and boar 100%, warlord 93%; hall and warlord in one go 78% (Easy
  96%). The feud with the Grenn is not built yet. Played by script only. The owner is happy with how spells are memorized.
- 2026-12-16 (Claude): milestone 4 step 1. Chant, hold person, invisibility, web, mirror image, stinking cloud. My choices, told
  to the owner: webs and clouds only catch enemies, and those who save aren't troubled; a web reaches one square per level; an
  invisible thief can backstab, and nobody gets a free swing at somebody invisible. At level 3 a magic-user always learns a
  second-level spell. Scrolls found are still first level. Tested by 216 tests, random fights and pictures; not played by hand,
  and the balance at level 3 was not measured.
- 2026-12-16 (Claude): "Making it easier" step 3. Easy or Normal is on the "Your party" screen (Normal unless chosen, and fixed
  for that game). My numbers, told to the owner: Easy monsters have 3/4 of their health and -2 to hit (EASY_HEALTH, EASY_TO_HIT);
  they give a point or so less experience, because that counts hit points. Automatic trips with all three steps, 200 each:
  lookout, larder, big den 97% won in Normal and 100% in Easy; lookout, big den, chief 86% and 98%. The Grenn caves were
  not measured again; they are easier too. Not played by hand yet.
- 2026-12-16 (Claude): "Making it easier" step 2. The number 3 is my choice. The same automatic trips with steps 1 and 2: 95% and
  87% won.
- 2026-12-16 (Claude): "Making it easier" step 1. Automatic fights, 200 each, level 1 with spells: lookout, larder and big den
  in one trip went from 58% to 88% won; lookout, big den and chief in one trip from 26% to 68%. The exact scores are my choice.
- 2026-12-16 (Claude): milestone 3, steps 3 to 6: the Grenn caves (`grenn_caves.py`; `lairs.py` lists every lair, `gate.py` asks
  which one). `Level` got roof, stone, away, parley, hello and tunnels; `Painter(roof, stone)` is made once per lair. Monsters
  can have a bow or be a runner (`fight.Kind`). My choices, told to the owner: T sends the thief to scout (move quietly
  +40%; success means surprise, failure means the thief is alone for a round); the Grenn pay 100 gold once for the Gnawers;
  a scout who escapes adds two raiders to the captain's hall. Simple automatic fights, 150 each, level 2 with spells, full
  health, starting gear: ledge 100% won, bow-maker 100%, sleeping cave 97%, captain 92%, captain after the alarm 53%.
  Wandering Grenn scouts can raise the alarm too. Not played by hand yet. The warrens' traps are still not built.
- 2026-12-16 (Claude): milestone 3, steps 1 and 2. My choices, told to the owner: the party shares one purse; the smith
  buys at half price and never magic; healing costs 1 gold a point, a potion 40, oil 6; a magic-user learns one random new
  spell a level. Rope, torches and rations are for sale but do nothing yet, and say so. Ammunition still isn't counted.
  Second-level spells come with milestone 4, so level 3 gives none yet (`spells.choices()` leaves them out).
- 2026-12-16 (Claude): the four treasure steps are done. `items.py`: potions (shared by the party; D in a fight, a button on
  the sheet), scrolls (read once in a fight, or copied into the spell book), the hoard's +1 weapon (kind chosen to suit the
  party). My choices, told to the owner: a potion gives 1d8+1; S searches a whole room, or the tunnel beside the party (thief
  3 in 6, elf 2, others 1); a failed lock (P) or any search rolls for wanderers, and both can be tried again and again.
  The traps on the warrens map still do nothing: neither the pit nor the tripwire is built.
- 2026-12-16 (Claude): step 7 done. 14 sounds for fights, spells, healing, doors and danger (`fighting()` in `sounds.py`).
  Nobody has listened to them yet: ask the owner. `tests/test_bot.py` plays whole trips with random keys; it found that
  ending a turn or bandaging while aiming a spell left the next hero aiming it, which could crash (fixed).
  `play_through.py` walked into the den before its map, rats, chief and nest pictures, so those showed a fight; fixed.
  All 169 tests, the full check and the play-through pass. Design, decided by the owner: the random cave is rolled whole
  when the party first walks in, and the later caves get higher ceilings, wider tunnels and their own look. The wilds
  stay in milestone 5 (the owner was asked about moving them up, and said no).
- 2026-12-15 (Claude): step 6 done. The owner agreed to the door rule: strongest hero, a die, better odds with Strength, try
  again, each try is noise. My choices, told to the owner: 10 squares walked are one turn, so the die for wanderers is
  rolled every 30 squares; hiding works 50%, talking 40% changed by the best Charisma; rats can't be talked to and never run
  out; noise brings wanderers with the next step, so the player can read first. Resting inside a lair isn't built, so
  its extra roll isn't either. Automatic fights from full
  health (150 each, no spells): always won, losing 4 hit points in all to Gnawers and 1 to rats. Not played by hand yet.
- 2026-12-15 (Claude): step 5 done. The owner decided: rest as long as needed (the book's slow healing), and level 2 after
  clearing the warrens. My choices, told to the owner: the chief's reward is a whole level's experience for each class;
  the dead wake with 1 hit point; the gate stays shut while anybody is dead or unconscious; treasure is shared equally.
  The warrens hold about 500 gold (388 to 597) without the junk store and the secret stash, which can't be reached yet.
  The ready-made four, all at 1 hit point, are well in 2 to 4 days. Played by script only, not by hand.
- 2026-12-15 (Claude): step 4 done. The owner decided: the fallen are dragged along in a retreat, and Gnawers run on the
  ordinary 6 or less on a d20. My choices, told to the owner: each hero runs on their own with R and the fight ends when
  all who can walk are out; nobody follows the party; a monster stops when it comes next to a fighter with a hand weapon;
  rats go for the nearest, Gnawers for the easiest target; monsters with no way out fight on.
  Automatic fights, old monsters against new (150 each, the ready-made four at full health): big den 90% to 89% won with
  spells, 79% to 75% without; chief's den 85% both with spells, 81% to 77% without; the other three 99% to 100%.
  Played by script on an invisible screen; nobody has played it by hand yet.
- 2026-12-15 (Claude): step 3d done, the character sheet. Spells are chosen in town only; clerics can heal between fights
  from their sheet in a cave. Not there yet: giving things to each other (the shops step may want it). Bows and big
  weapons don't make you put your shield away: there is no rule for that, ask the owner if it matters.
- 2026-12-15 (Claude): step 3c done, all seven first-level spells. My choices, told to the owner: these spells only touch
  those they are meant for; a caster hurt earlier in the round can't cast until the next one, but loses no spell. Which
  spells are prepared can't be changed yet, so clerics only have cure light wounds ready: that comes with the sheet.
  Automatic fights with sleep, full health and spells in every room (400 each): 99% to 100% won everywhere. Sleep comes
  once a day, so a whole trip is harder than that.
- 2026-12-15 (Claude): free swings done (the owner said yes). Red dots show where leaving costs one. Clicking an enemy or
  using Space never takes such a way by itself; the player has to walk it.
- 2026-12-15 (Claude): step 3b done. The owner played 3a and missed spells, a character pane and ranged weapons (only the
  thief had one, and nothing said so). New characters now start with a short bow (fighter) or darts (magic-user), the
  cards list spare weapons, and the W key says what it will take in hand.
  Automatic fights with shooting at a distance: 89% won in the big den, 88% in the chief's den, 100% elsewhere (400 each).
- 2026-12-15 (Claude): step 3a done. The owner decided: first-level spells in fights, -1 to hit for humans and elves in
  the warrens, dwarves' bonus counts against Gnawers. Step 3 was split so spells get their own step. My choices, told to
  the owner: changing weapons is free before attacking, nobody can shoot with an enemy next to them, a turn ends after
  attacking, and a night in town heals everybody for now. Played automatically 400 times a room from full health with
  the ready-made four (no spells): they win 71% in the big den, 85% in the chief's den and always in the other three.
  Played by script on an invisible screen, one win and one loss; nobody has played it by hand yet.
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

- 2026-12-25 RPG: the game master's instructions now hold two good example answers (EXAMPLES in rpg_tab.py, shown only when
  the hero has companions). Their stories are verbatim from the 35B's practice games (tools/make_rpg_examples.py); only wrong
  record lines were trimmed. Practice examples for fine-tuning: training/rpg_examples/examples.jsonl (55 so far, gitignored).
- 2026-12-29 Storyteller cutscenes: the 35B kept only 14 of 84 in a night (62 were over 1,000 words). Now: `storyteller.py` asks for 500 to 700
  words, never over 1,200 (the owner is fine with 1,200); `tools/make_story_examples.py` has `--kinds` and throws out scenes that spell a name two
  ways (`changed_name`). Tests: `tests/test_story_examples.py`. A 20-minute trial kept 1 good scene of 6; next try: show the AI an example scene.
- 2026-12-29 Storyteller cutscenes, the example scene worked: `SAMPLE_SCENE` in `tools/make_story_examples.py` (written by Claude, shown to the AI
  before each cutscene request, never saved) gave 27 kept of 29 in an hour, about 515 words each, none copying it. After reading them, 5 of the 27
  were taken out; the checker now also catches one-off name slips ("Jordans slides") and speech inside [brackets]. 84 cutscenes in all.
  The Storyteller in Chat doesn't show the AI the sample yet: ask the owner.
- 2026-12-29 Storyteller: the sample cutscene now lives in `storyteller.py` and the Storyteller in Chat shows it too (`EXAMPLES`). One try each with
  the 35B: a cutscene of 1,185 words (still long: the sample works less well there than in the example maker) and a normal 1,415-word story.
  The example maker now picks names, places, weather and 12 more scenes (`cutscene_ask`) and throws out worn-out places (`WORN`). Four tries, four
  passed, one taken out after reading (it contradicted itself). 87 cutscenes. The owner starts the next overnight run by saying go:
  `python3 tools/make_story_examples.py --kinds cutscene --until 07:30` in a window.
- 2026-12-29 Storyteller in Chat, improvements built in (the owner asked; no GPU rental date yet): when a cutscene is asked for, the AI sees the sample
  as its own earlier answer (`sample_for`; the same pirate scene went from 1,185 to 488 words); a new story gets 4 fresh names and a place added to the
  request, only in what is sent (`fresh_names`; the same names among the instructions were ignored); a finished cutscene is checked (`look_over`: names
  spelled two ways, over 1,200 words) and a note is shown under it. Known: ordinary stories may still say Elias or Oakhaven.
  Windows: every installer build had failed since 2026-12-26, because a test of the Linux-only xterm terminal ran on Windows (now skipped there), and
  songwriter.py and storyteller.py were missing from `windows/specialists.iss` (added; `tests/test_installer_files.py` checks the list).
- 2026-12-30 Overnight cutscenes (10:50 PM to 07:30, 35B, varied names and places): 142 passed the checks, 125 thrown out. Claude read all 142: 64 set
  aside (contradictions, wrong names, not what was asked) in `thrown_out_later.jsonl`, 78 kept, 27 of them after small typo fixes. Now 384 examples:
  165 cutscenes, 80 rpg, 77 short, 62 chapters. Passing the checks isn't enough: 45% were bad. The checks missed: labels in odd capitals (NELl, ODette),
  labels that don't match the names asked for (HARLETT, GRETAS), the sample's Wren and Osk turning up, and two scenes in one answer. Not built yet: ask the owner.
- 2026-12-30 Cutscene checks improved in `tools/make_story_examples.py` (the owner asked): `cast_problem` (odd capitals, names near-missed or missing,
  the sample's people), one scene per answer, and `tidy` puts speakers' names in capitals. Tried on last night's 142: stops 9 of the 64 bad ones and no good
  one (11 more had name faults that were fixed by hand). Contradictions still need reading. Not in Chat; no new AI run yet.
