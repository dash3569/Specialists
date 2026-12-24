# kestrel_hollow

- Result: **finished**
- Program: `jobs/kestrel_hollow/game` (9 files, starts with main.py)
- Play it: `python3 /home/al/Projects/Specialists/jobs/kestrel_hollow/game/main.py`
- Look picture from the artist: `jobs/kestrel_hollow/look.png`
- Sounds from the artist, to listen to: `jobs/kestrel_hollow/sounds`
- Model time: 37 min 32 s over 2 steps, 1 test runs
- Problems found and fixed along the way: 17

Claude did the plan, the maps and the art, fixed stage 1 and, at the owner's request, wrote stages 2 to 6. The steps below are only the local models' part.

## Steps

| # | Specialist | Task | Time | Tokens written |
|---|---|---|---|---|
| 1 | Builder | stage 1 | 26 min 50 s | 6,566 |
| 2 | Fixer | fix, stage 1 | 10 min 42 s | 165 |

## Problems

- Stage 1 (test): Reading the code found 1 mistake(s) that will crash the program when that code runs. `heroes.py: Line 163: `item_name` is used in drink() but never defined anywhere in the program (NameError when that line runs).`
- Review (reviewer): main.py, App.button: it only stores the button, so every button is invisible. It must also call art.draw_button(self.canvas, x, y, w, h, label, on=on).
- Review (reviewer): title.py, TitleScreen.start_ready: passes the plain dicts of world.READY_PARTY to Party, so the town crashes. Build heroes.Hero(d["name"], d["job"], dict(d["stats"])) for each.
- Review (reviewer): heroes.py, Hero.bonus: returns the raw score. It must return (score - 10) // 2. hp_max must use self.bonus("Heart"), not the raw score.
- Review (reviewer): heroes.py, Hero.__init__: weapon and armour are None. They must start as CLASSES[job]["weapon"] and CLASSES[job]["armour"].
- Review (reviewer): heroes.py, roll: "2d6+2" gives 0. It must add the number after "+". Hero.damage must use roll(...) instead of its own parser.
- Review (reviewer): heroes.py, Hero.add_xp: off by one, and it can pass MAX_LEVEL. Use: while self.level < MAX_LEVEL and self.xp >= XP_FOR_LEVEL[self.level + 1]. On each level, hp grows by new hp_max() minus old hp_max() (not a full heal).
- Review (reviewer): heroes.py, new_stats: defined twice. Delete the first one with its notes, and make it new_stats() with no argument, using world.STATS. title.py, roll_stats: use heroes.new_stats() instead of rolling itself.
- Review (reviewer): heroes.py, Party.from_dict: seen and taken come back from JSON as lists of lists, so set(v) fails and the save is lost. Use {tuple(p) for p in v}.
- Review (reviewer): main.py, draw_frame: it draws a panel over VIEW, which hides the town picture. Remove that panel. All cards are highlighted: pass active=(i == getattr(self.screen, "active_hero", -1)). Remove the unused y_pos.
- Review (reviewer): main.py, _key_pressed: M also mutes while a name is typed. Skip the mute when getattr(self.screen, "typing", False) is true. MakePartyScreen.typing must be True once a class is picked and False before.
- Review (reviewer): main.py, on_close: it must not save. Only destroy the window.
- Review (reviewer): title.py: the music must start in TitleScreen.__init__ (app.sounds.start_music("music")) and stop with app.sounds.stop_music() when the town is shown. Do not start it anywhere else. TitleScreen.draw reads the save file on every redraw: load it once in __init__.
- Review (reviewer): title.py, MakePartyScreen: names come out in capitals and can't have spaces. Add the letter as typed (keysym as it is), and a space for keysym "space". Return keeps the hero. Before a class is picked, keys 1 to 4 pick it. Show each class's text from world.CLASSES[job]["text"] under its button.
- Review (reviewer): title.py, MakePartyScreen.draw: everything is off centre and crosses the panel's edge at x 592. Keep it all between x 40 and x 570, centred on x 304. Show the picked class with art.draw_figure(canvas, job, 480, 260, 150).
- Review (reviewer): town.py, TownScreen.draw: call app.draw_frame() first and art.draw_town second, or the background covers the picture. The Save button at y 580 lies on the message box: move it to y 340. All side panel buttons: x 624, width 304.
- Review (reviewer): town.py, TownScreen.key: "forest" doesn't exist, and key 6 skips the lock. Use list(world.PLACES)[int(keysym) - 4], and go only when every piece in its "needs" is in party.pieces. Until stage 3, go_place must only say "The road there is not open yet." (explore does not exist, so importing it crashes). Until stage 2, the shop and heroes buttons must only say that they open later: their empty screen

## Proposed lessons

No new lessons: the 8 from this game are already in rules/tkinter_games.md.

To add these to the rules, edit lessons.md if you like, then run: `python3 specialists.py accept-lessons kestrel_hollow`
