# Guide for AI helpers (Claude Code and Codex)

Two helpers take turns on this project. When one reaches its usage limit, the owner switches to the
other. You can't see each other's conversations, so everything that matters must be in the files.

## Start here, every time
1. Read `PROGRESS.md`: what is done, what is half done, what is next.
2. Run `git status` and `git log --oneline -10`. If there are changes nobody committed, the last helper
   was cut off: read them, then finish or undo that one step before starting anything new.
3. For the RPG, read `requests/rpg_adventure_design.md` and `references/rpg_rules/README.md`.

## How to work
- One helper at a time. Never work while the other one is running.
- Take small steps. After each one: test it, update `PROGRESS.md`, commit, and push to `main`.
  The owner has approved committing and pushing the RPG work after each tested step. Never force-push,
  and never push something that fails its tests.
- Only start the next milestone when the owner has played the last one and says go.
- If the owner says "wrap up", finish or undo the current step, then test, update `PROGRESS.md`,
  commit and push.
- No git name is set on this computer. Don't change the git settings; give it for each commit:
  `git -c user.name=dash3569 -c user.email=dash3569@users.noreply.github.com commit ...`
- The owner is not a programmer. Explain things briefly in plain words, and say honestly what was
  and wasn't tested. Game design choices are the owner's: ask, and write the answer in the design.

## The RPG: The Sundered Gorge
- Design: `requests/rpg_adventure_design.md`. The owner decided what is in it. Don't change or drop
  anything there without asking.
- Look: match `mockup.png` (caves) and `mockup_outdoors.png` (outdoors) in `jobs/sundered_gorge/mockup/`,
  which the owner approved. The `draw_*.py` files beside them
  show how they were drawn (stone, torchlight, Gnawers, faces). They use Pillow, which the game must not:
  redo the drawing with tkinter only, and keep each step quick (a mock-up takes a second or more).
- Rules numbers: `references/rpg_rules/rules_tables.py`. Lines marked OUR RULE are on purpose.
- The game goes in `jobs/sundered_gorge/game/`, starting with `main.py`, all `.py` files in that one
  folder. Its tests go in `jobs/sundered_gorge/tests/` (python unittest, files named `test_*.py`).
- Python 3 and tkinter only; nothing to install. No downloaded pictures or sounds: pixel art is drawn
  by code, and sounds come from `tools/soundkit.py`.
- `rules_tables.py` is copied into the game folder unchanged. If a rule changes, change it in
  `references/rpg_rules/` and copy it again. No other file keeps its own rules numbers.
- Keep game rules (fights, experience, saving) in files that don't import tkinter, so they can be tested.
- The character record has `"format": 1`. Never rename or remove a field; later games read it.
- `OGL.txt` ships with the game, and a Credits / License screen shows it. Don't use the rulebook's
  name, D&D names or trademarks in the game. Monsters have our own names and looks.
- The cave after the ending is rolled by `rolled_cave.py`. Its plan is in the saved game, so never change what the plan's fields mean.
- Saves go in `~/.local/share/specialists-games/sundered_gorge/`. Tests must never touch the owner's
  real saves: use a temporary folder.

## Testing
**The owner watches all tests.** Say what is about to run, then run it in a terminal window on their screen (`gnome-terminal`,
`DISPLAY=:0`), never hidden in the background. This goes for unit tests, the full check, play-throughs and AI model tests.
Keep the window open at the end, and save the output to a file outside the project so you can read the results.

    python3 tools/check_game.py jobs/sundered_gorge

It reads the code for mistakes, runs the tests, plays the game in a sandbox on an invisible screen and
saves `screenshot.png`. Look at the picture: passing doesn't mean it looks right. The sandbox holds
only the game's `.py` files and the sound kit, so the game must still start if `OGL.txt` is missing.

After changing a screen, also run `python3 jobs/sundered_gorge/tests/play_through.py FOLDER` (a folder outside the
project) and look at the pictures it saves. Add each new screen to it.

### For Codex
Tested on 2026-12-15 with codex-cli 0.177.4: inside your workspace-write sandbox the unit tests run, but
`check_game.py` and `play_through.py` can't start their invisible screen, `.git` is read-only, and there is no network.
Ask the owner for approval to run the full check, the play-through, `git commit` and `git push` outside the sandbox.
Don't skip them or weaken the checks. Quick tests that need no approval:

    PYTHONPATH=jobs/sundered_gorge/game PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s jobs/sundered_gorge/tests

## Running the Specialists (local models)
Learned while building `jobs/kestrel_hollow/` (2026-12-23):
- **Send the fixer a few problems at a time:** two or three, in one file if possible, and say that it already has the files.
  qwen3-coder:30b fixed a single error correctly, but given 16 problems in four files it wrote no code.
- **A passed test only means the game didn't crash.** Always look at `screenshot.png` and read the new code before going on
  to the next stage. A game whose buttons were all invisible passed the test.

## Leave these alone unless the owner asks
- `settings.txt`, the finished games in `jobs/`, and anything outside this folder.
- Don't start local model jobs (`specialists.py new` or `continue`) on your own. They run the computer
  hot for hours, and it froze twice under that load in December 2026 (cause not known).
