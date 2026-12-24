# Specialists

Builds a program with your local Ollama model, one specialist at a time. Each
specialist is a text file of instructions; the same model plays every part, so
only one model is loaded. Everything each step produces is saved as plain files
you can read or edit.

## Use it

    cd ~/Projects/Specialists
    python3 specialists.py new my_game request.txt     # start; pauses after the plan
    python3 specialists.py continue my_game            # carry on after reading plan.md
    python3 specialists.py status                      # see all jobs
    python3 specialists.py test my_game                # test the program again
    python3 specialists.py fix my_game "the score never resets"   # problems you found while playing
    python3 specialists.py accept-lessons my_game      # add the job's lessons to the rules

The request can be a text file or the request itself in quotes. Add
`--pause none` to run without stopping, or `--pause every_step` to stop after
every specialist. Ctrl+C stops safely; `continue` picks up where it stopped.

## The window

Double-click **Specialists** on the desktop, or run `python3 specialists_window.py`.
It lists your jobs with live progress, and has tabs for the plan, the artist's look
picture, the sounds (click to listen), the latest test screenshot, the play log and
the summary. Buttons: New game, Continue, Report problem, Stop, Play, Accept lessons,
and Folder. It runs the same commands as the terminal, so you can use either.

With `show_terminal: no` in `settings.txt` the window has no terminal. Otherwise a terminal (xterm) sits along the bottom, opened in this folder. Click it to type; drag the
divider above it to resize; **Hide terminal** hides it without stopping what runs in it. Copy and
paste with Ctrl+Shift+C / Ctrl+Shift+V. Closing the window closes the terminal too (it asks first
if something is running there). Needs `sudo apt install xterm`.

## Chat

**Chat** at the top of the window switches to a chat with any AI that Ollama has; **Build** switches back. Add text files,
programs and PNG or JPG pictures with **Add files**, or paste a screenshot with Ctrl+V. Code in an answer can be copied or
saved. Chats are kept in `chats/`, with copies of what you attached. The AI can't open or change files itself.
Tests: `tests/test_chat_tab.py`.

## How a job runs

1. **Planner** writes `plan.md`: stages, everything that changes, and a checklist.
   The job pauses after the plan and look, so you can read or edit them.
   **Artist** then decides the look: style, colour palette, how every object is
   drawn, and a sample program that draws a still picture of the game. The
   sample is test-run and photographed as `look.png`, so you can see the style
   before anything is built. The builder, fixer and reviewer all get this look
   reference. The artist also picks the **sounds** (and music if it suits the
   game) from the sound kit; each one is saved in `sounds/` as a .wav you can
   listen to before the game is built. (Skipped when your request already
   contains drawing code; to turn it off, delete the `artist:` line in the
   recipe. To turn off just the sound, set `sound_kit: no`.)
2. **Builder** writes one stage at a time, following the look.
3. After every stage the program is **tested** in two ways:
   - **Code check** (`tools/codecheck.py`): the code is read, not run, for
     mistakes that only crash when a line is reached, such as a missing
     `global` line or a name that is never defined.
   - **Test run**: started in a sandbox on an invisible screen for 10 seconds,
     with simulated mouse and keyboard input (some clicks aimed at things that
     are moving). The sandbox can't see your files or the internet. Each second
     is written to `play_log.txt`: the text on screen and the colours of what
     appeared or moved.
4. If the test fails, the **fixer** gets the exact error (up to 3 tries per stage).
5. **Reviewer** reads the play log first (did the enemies ever appear? does the
   score or level change sensibly?), then the code against the checklist.
   Problems go back to the fixer (up to 2 rounds).
6. **Lesson writer** proposes rules from what went wrong, in `lessons.md`.
   Nothing is added to the rules until you run `accept-lessons`.

## Big games (several files)

For games too big for one file (role-playing games, adventures), use the
`tkinter_big_game` recipe (or tick "Big game" in the window's New game dialog):

    python3 specialists.py new my_rpg request.txt --recipe tkinter_big_game

The planner lists the files, what each one is for and what it provides to the
others, and which files each stage works on. The game lives in `jobs/NAME/game/`
and starts with `main.py`. Each specialist sees the files it works on in full and
an automatic outline (classes, functions, settings) of the rest; it can ask for
more with `NEED FILES: name.py`. The code check also catches one file using
something another file doesn't have.

## Godot games

Specialists can also make 2D games with **Godot 4**, a free game engine: smoother movement and more effects than
tkinter. In the window, press New game and choose **Godot game**. In a terminal:

    python3 specialists.py new my_game request.txt --recipe godot_game

Godot must be installed once: `winget install --id GodotEngine.GodotEngine --exact`. If it is somewhere unusual, add a
line `godot_path: C:\path\to\Godot.exe` to `settings.txt`. For now Godot games can only be tested on Windows.

- The specialists write only the game's scripts (`.gd` files). `tools/godot_kit.py` makes the rest of the project: the
  window, the controls, and `sounds.gd`, which plays the sounds the artist chose.
- The game lives in `jobs/NAME/game/`. Press **Play** in the window, or open `project.godot` in Godot to change it by
  hand. (`project.godot`, `main.tscn` and `sounds.gd` are written again at every test.)
- Each test reads the scripts first and refuses ones that try to run programs, use the network or reach other files.
  Then the game is played on a hidden desktop, where it can't start other programs. This is meant for code your own AI
  models write. When you press Play, the game runs normally, without that protection.
- The Godot specialists (`planner_godot`, `builder_godot` ...) use the AI you chose for big games, unless you give them
  their own in the Settings tab.
- Tests of all this, without an AI: `tests/test_godot.py`, `tests/test_godot_job.py` and `tests/test_godot_window.py`.

## Online help when stuck

With `online_helper: claude` in `settings.txt`, a Godot game that still fails after all local tries is sent to Claude Code:
the game's scripts, the plan and the error go over the internet and count towards your Claude plan. Claude Code runs with
its tools off, so it can only send text back; the answer is tested like any other. `online_tries_per_stage` and
`online_tries_per_game` limit how often. Write `online_helper: off` to turn it off. Tests: `tests/test_online_helper.py`.

Without Claude Code, any AI chat in the browser can help: **Copy for online AI** copies the scripts, the plan and the problem;
paste that into the chat, copy its whole answer, and press **Paste answer**. It is tested like any other, and then Continue
carries on. In a terminal: `copy-request NAME` and `paste-answer NAME FILE`. What you paste goes to that company.

## Lessons during a game

With `lessons_after_each_stage: yes` in the recipe (on for Godot games), the lesson writer also works after every stage that
needed fixing. Its rules go in the job's `lessons_so_far.md`, which you can edit, and are used for the rest of that game only.
At the end they are considered for `lessons.md`; other games get them only after `accept-lessons`.

With `check_lessons: yes` in `settings.txt`, a stronger online AI checks the final lessons before `accept-lessons` will add them:
Claude Code does it when the game is finished (one request, apart from the limits above), or an AI chat with the Copy and Paste
buttons. The first version is kept as `lessons_unchecked.md`, and `lessons_check.md` says what was changed.

## Folders

- `specialists/` one file per specialist: instructions, plus settings at the top
  (temperature, answer length, thinking on/off, or a different model).
- `recipes/` which specialist does which job, test length, limits, pauses.
- `rules/` rules added to the builder, fixer and reviewer for that kind of program.
- `jobs/` one folder per job: request, plan, program, reviews, lessons, summary,
  screenshot of the last test, earlier versions, and `log/` with exactly what
  each specialist was sent and answered (useful when tuning a specialist).
- `settings.txt` which model to use, how much it can hold at once, processor threads (`cpu_threads`), and a
  different model for one specialist (`model_story_checker: NAME`). The window's Settings tab changes this file.
- `tools/soundkit.py` the sound kit: makes retro sound effects and little tunes
  from simple waves and plays them without freezing the game. Games import it,
  and when a job finishes it is built into one file you can run
  (`jobs/NAME/NAME.py`). You can also use it in any tkinter game of your own:
  see the top of the file.
- `tools/` also holds the test harness, the code checker, and the invisible screen (Xvfb, unpacked from the
  official Ubuntu package because it wasn't installed).

To add a specialist, add a file to `specialists/` and name it in a recipe.

## Windows

Specialists also runs on Windows 10 or 11. GitHub builds the installer: on the repository page,
open **Releases**, then **Specialists for Windows**, and download `Specialists-Setup.exe`. Windows may
warn that the app is unrecognised (it isn't signed): choose **More info**, then **Run anyway**.

The installer puts Specialists in your user folder (`C:\Users\YOU\Specialists`), then runs a setup
window that installs Python and Ollama if they are missing, picks AI models that fit the computer's
memory and graphics card, downloads them if you say yes, and makes the desktop and Start menu
shortcuts. Run **Specialists setup** from the Start menu to do any of that again.

What is different on Windows:
- **Testing games:** Windows has no sandbox like Linux's bubblewrap, so the tester guards the game
  itself: while being tested, a game may only read Python's own files and its scratch folder, may
  only write in its scratch folder (its high score goes there), and may not start programs, use the
  network or call Windows directly. Its window opens on a hidden desktop, so tests never cover your
  windows or take your keyboard. It is meant for code your own AI models write.
- **The terminal** opens as a window of its own (button at the bottom of the Specialists window).
  In it, `specialists status`, `specialists continue NAME` and so on work as on Linux.
- **Sounds** play through Windows' own player. Finished games carry the sound kit inside them, so
  they have sound on Windows too.
- **Stop** asks the job to stop itself (Windows has no Ctrl+C to send); only the step being written is lost.
- Blender Maker isn't included (it needs Linux).

