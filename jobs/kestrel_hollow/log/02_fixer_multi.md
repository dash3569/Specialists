# Step 2: Fixer: fix, stage 1

{"seconds": 642, "prompt_tokens": 10131, "answer_tokens": 165, "cut_off": false}

## Instructions

You are the fixer on a small software team. The program is made of several Python files in one folder. You are given the files the problem is in (in full), a short outline of the other files, and a problem report: either an error from running it or from an automatic code check, or problems a reviewer or the player found.

- Find the real cause, not just the line where it crashed. A crash in one file is often caused by another file (a missing function, wrong arguments, a different name). If the same mistake is made in other places, fix it everywhere.
- Fix only the reported problems. Do not add features, rename things or restyle the code.
- Never hide an error with try/except or by deleting the feature that fails.
- If the report says the program froze or never started its window, the game loop is wrong: it must use root.after() and main.py must end with root.mainloop().
- If you need to see or change a file that is only outlined, answer with only one line: NEED FILES: name.py (one or more names). You will be sent those files in full and asked again.

How to answer:

1. One or two sentences: what the cause was and what you changed.
2. For each file you change, a line

### FILE: name.py

followed by edit blocks for that file (preferred), exactly like this:

<<<<<<< SEARCH
exact lines copied from the current file
=======
the new lines that replace them
>>>>>>> REPLACE

or, if the fix touches most of that file, the complete file in one ```python block.

Write nothing else.

# Rules for this kind of program

Rules for writing a game or animation in Python with tkinter.

1. Game loop: never use a while loop for the game. A while loop with root.after(ms), time.sleep() or update_idletasks() freezes the window and ignores the mouse and keyboard. Write one tick() method that updates and draws once, then schedules itself with root.after(16, self.tick). Start it once and call root.mainloop() at the end.

2. Python syntax: keyword arguments such as width=1 or dash=(2, 3) only work in a function call, never inside a tuple or list. To store drawing options, use a dict, e.g. {"width": 1, "dash": (2, 3)}, and pass it with **options.

3. Every moving object needs a start, a goal and an end. A player's shot must explode or vanish when it reaches its target (check the distance to the target each tick), not just fly off screen. Explosions grow, shrink, then are removed. Remove finished objects from their lists.

4. Every counter and timer must actually change. If code waits for a timer to reach 0, something must count it down each tick. Check that every condition can become true: enemy spawning, wave end, wave number going up, bonuses, game over. A condition such as "wave > 1" when the wave starts at 1 never happens.

5. Define every variable on every code path. If one branch of an if sets x and y, the other branch must set them too.

6. Pick random details once, when an object is created (which windows are lit, star positions), and store them. Calling random() while drawing each frame makes the picture flicker.

7. A reference picture or still image shows the style, not the starting state. Start a new game with everything intact and full unless the instructions say otherwise.

8. Score: award points when the player achieves something, and show the score. Bonuses are added, never subtracted.

9. Drawing: draw the static background once with a canvas tag, and each frame delete and redraw only the tagged moving items, so the game stays fast.

10. Before finishing, walk through one game in your head: the window opens, the first input works, the first enemy appears and can be destroyed, the game gets harder, game over appears, and the restart works.

11. High score: every game keeps a high score that is saved between plays, and can be reset. Exception: if the request says the game has no high score (for example a role-playing game that saves its characters instead), follow the request and skip this rule.
   - Save it in a small JSON file in the player's home folder, named after the game, and load it when the game starts:

     ```python
     import json, os
     SAVE_FILE = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "GAME_NAME.json")

     def load_high_score():
         try:
             with open(SAVE_FILE) as f:
                 return int(json.load(f).get("high_score", 0))
         except (OSError, ValueError, AttributeError, TypeError):
             return 0          # no file yet, or a damaged one: start from 0

     def save_high_score(value):
         try:
             os.makedirs(os.path.dirname(SAVE_FILE), exist_ok=True)
             with open(SAVE_FILE, "w") as f:
                 json.dump({"high_score": value}, f)
         except OSError:
             pass              # can't save: the game keeps running
     ```
     Replace GAME_NAME with the game's name in lower case with underscores (for example falling_blocks).
   - Save whenever a game ends with a new high score, and when the window is closed (root.protocol("WM_DELETE_WINDOW", ...): save, then root.destroy()).
   - Reset: on the game over screen, show "Press H to reset the high score". Pressing H there sets the high score to 0, saves it, and shows "High score reset" until the next game starts. H does nothing during play, so it can't be pressed by accident. Mouse-only games bind H on the window too.

<!-- lessons from job crypt_runner -->
Lessons from building 'crypt_runner':

- Level maps: every row must be exactly the same length, with walls all round. Check each map with a flood fill from the start: the exit and every key and item must be reachable, and each door's key must come before the door.
- Use every tile type the request lists (for example locked doors and spawners) in the maps, not just in the code.
- In SOUNDS, put ("volume", n) before the parts it applies to; after them it does nothing.

<!-- lessons from job missile_defense_2 -->
Lessons from building 'missile_defense_2':

1. When replacing a visual element (e.g. a destroyed city, a base that runs out of missiles), delete the old canvas items for that element before drawing the replacement, or the old drawing remains visible underneath and piles up each frame. (from: missile bars never decreased visually and destroyed cities still looked alive)

2. A wave or round must end when its spawn condition is exhausted AND all active entities are gone — not only when the player destroys them. Check both conditions every tick so that a wave where every enemy reaches the ground still advances. (from: game got stuck when all enemy missiles hit the ground without being shot down)

3. Tuning constants (speeds, growth rates, cooldowns) must be chosen so the game is playable: the player's offensive tools must be fast enough to react to threats, and threats must be slow enough to aim at. Test the ratio between enemy speed and player speed on the first wave. (from: enemy missiles fell too fast while player missiles were too slow to intercept)

<!-- lessons from job missile_defense -->
Lessons from building 'missile_defense':

1. **Declare `global` before any use.** In every function that modifies a module-level variable, place the `global` statement as the very first line of the function body, before any read or write of that name. Python raises a `SyntaxError` if the name appears in an expression earlier in the same function, even if the `global` line is syntactically present. (from: `SyntaxError: name 'high_score' is used prior to global declaration`)

## Sent

# The request

Build THE BELLS OF KESTREL HOLLOW, an original party role-playing game in the spirit of the turn-based computer RPGs of the late 1980s: first-person exploring one square at a time, and tactical battles on a grid.

- The player leads four heroes: roll your own, or take the ready-made party.
- From the town of Kestrel Hollow they visit the inn, the shop and three dangerous places, and bring back the three pieces of the Great Bell (Tongue, Yoke, Rim). The third place opens only when the first two pieces are found.
- Exploring: first-person view, a map that fills itself in, doors, chests, things to read, waiting monsters, chance encounters and a master in every lair.
- Battles: the player moves every hero on a 12 x 8 grid, attacks, casts spells, drinks tonics or flees. Dice rolls are shown in the message box.
- Heroes earn experience, gain levels, and buy better gear.
- The game is saved from the town and loaded from the title screen. There is NO high score: skip that rule.
- Everything works with the mouse and the keyboard. One window, 960 x 640, not resizable.
- art.py (all pictures) and world.py (all numbers, maps and story) are already finished. Use them; never copy or rewrite what is in them.


# The plan

## Summary
The player leads four heroes from the town of Kestrel Hollow into three lairs to win back the pieces of a broken bell. Exploring is first person, one square at a time; battles are turn based on a 12 x 8 grid. The game is won when the third piece (Rim) is found. If all four heroes fall they wake at the inn with half their gold.

## Files
- art.py: FINISHED, by the artist. All drawing. See the look reference.
- world.py: FINISHED, by the planner. Provides TITLE, DIRS, DIR_NAMES, START_GOLD, INN_PRICE, XP_FOR_LEVEL, MAX_LEVEL, CLASSES, STATS, READY_PARTY, ITEMS, SHOP_STOCK, SPELLS, MONSTERS, PLACES, INTRO, RUMOURS, ENDING.
- heroes.py: the party and its rules, no tkinter. Provides `roll(dice) -> int` ("2d6+2", "1d8"; "" gives 0), `new_stats() -> dict` (each of STATS: best 3 of 4 six-sided dice), `Hero(name, job, stats)`, `Party(heroes)`, `save_game(party)`, `load_game() -> Party or None`.
  - Hero fields: name, job, stats, level, xp, hp, breath, weapon, armour. Methods: `bonus(stat)`, `hp_max()`, `breath_max()` (0 when the class has 0, else class breath + 2 per level above 1), `attack()` (class attack + level - 1 + Might bonus), `guard()` (class guard + Grace bonus + armour guard), `reach()`, `move()`, `damage() -> int` (weapon dice + Might bonus, at least 1), `spells() -> list of names` (its class, its level or lower), `add_xp(amount) -> list of messages` (levels up, healing by the hit points gained), `to_dict()`, `Hero.from_dict(d)`.
  - hp_max = class hp + (level - 1) * hp_level + Heart bonus * level, at least 4.
  - Party fields: heroes, gold, bag (list of item names; starts with 2 Honey tonic), pieces (list), seen and taken (dicts: place key -> set of (x, y)). Methods: `alive() -> list`, `rest()` (everyone back to full, fallen too), `buy(item) -> message`, `equip(hero, item) -> message` (old item goes to the bag; checks jobs), `drink(hero) -> message`, `to_dict()`, `Party.from_dict(d)` (sets are saved as lists of pairs).
- main.py: starts the game. Provides `App`: root, canvas, party, sounds, `show(screen)`, `say(text)` (adds a line to the message box, which keeps the last 4), `button(x, y, w, h, label, command, on=True)`, `draw_frame()` (background, side panel, hero cards, message box), `redraw()`.
- title.py: Provides `TitleScreen(app)`, `MakePartyScreen(app)`.
- town.py: Provides `TownScreen(app)`, `ShopScreen(app)`, `HeroScreen(app, back)` (gear and bag; back is the screen to return to).
- explore.py: Provides `ExploreScreen(app, place)`, `EndingScreen(app)`.
- battle.py: the battle rules, no tkinter. Provides `Fighter` and `Battle(party, monster_keys)`.
- battle_screen.py: Provides `BattleScreen(app, monster_keys, theme, on_end)`; on_end is called with "won", "fled" or "lost".

How screens work: a screen is a class with `draw()`, `key(keysym)` and `click(x, y)`. App.redraw() does canvas.delete("all"), empties app.buttons, then calls screen.draw(). A click first checks app.buttons (only those that are on), then goes to screen.click(x, y). After every key or click App redraws once. To avoid circular imports, a screen imports another screen inside the method that opens it.

## Things that change
- app.screen: starts as TitleScreen; changed only by app.show().
- app.party: None until a party is chosen or loaded.
- Hero hp and breath: go down in battle; back to full with Party.rest(). A hero with hp 0 or less has fallen and can't act.
- Party.taken[place]: squares whose C, T, m or X is used up; they then count as floor for drawing and for events. (T may be read again: don't add it.)
- Party.seen[place]: the party's own square and its 8 neighbours are added after every step.
- Battle: turn order, whose turn, squares moved, attacked or not, guard bonus, stunned turns; all end with the battle.

## Screens
Title -> Make party or Town (ready-made, or loaded). Town -> Shop, Hero gear, a place, or save. Place -> Battle and back; the E square -> Town. Battle lost -> Town. Rim found -> Ending -> Title.

## Stage 1: The window, the heroes and the title
Files: main.py, heroes.py, title.py
- heroes.py complete as described above (except save_game and load_game: stage 6).
- main.py: the App, with the sounds from the look reference, M to mute, and the loop in root.mainloop().
- TitleScreen: art.draw_title, buttons at y 420 and below, 300 wide and centred: "Start with the ready-made party" and "Roll your own heroes". Keys 1 and 2 do the same.
- MakePartyScreen: for each of the four heroes in turn: pick a class (4 buttons with the class text), see the four stats, "Roll again", type a name (letters, BackSpace, at most 12), "Keep this hero". An empty name gets the ready-made hero's name. After the fourth hero the game begins.
- When the party is ready, say the INTRO lines and show the town. Until stage 2 exists, town.py is a small TownScreen that calls app.draw_frame() and art.draw_town.

## Stage 2: The town
Files: town.py, main.py, heroes.py
- TownScreen: the town picture on the left; in the side panel the gold, the pieces found, and buttons (30 high, one under the other) with number keys: 1 Inn (costs INN_PRICE, free if the party has less; rest, then say a random rumour), 2 Shop, 3 Heroes and gear, 4 to 6 the three places. A place whose needs are not in party.pieces is off and says what is missing.
- ShopScreen: SHOP_STOCK with prices as buttons in the side panel, greyed when too dear; each line shows what the item does. Bought items go in the bag. Escape or "Back" returns.
- HeroScreen: keys 1 to 4 or a click on a card choose a hero. The left area shows the big figure, stats, attack, guard, weapon, armour, experience and what the next level needs. The side panel lists the bag; clicking an item equips it or drinks it.

## Stage 3: Exploring
Files: explore.py, town.py
- ExploreScreen: starts on E facing an open neighbour. Up or w: a step forward; Down or s: a step back; Left, Right, a, d: a quarter turn. The same as four buttons in the side panel under the map. Walls block with a message.
- Draw with art.draw_view and art.draw_map, giving a copy of the map with taken squares turned to '.'. Show the place's name and the facing above the map.
- Entering a square: C: gold from half to all of chest_gold, plus 1 chance in 3 of a Honey tonic; T: the next of the place's notes (by the order of T squares); E: ask with a "Leave" button; m: a random group from groups; X: the boss; any '.' square: a chance encounter with the place's chance.
- Until stage 4 an encounter only says who was met and marks the square taken.
- h opens HeroScreen and returns here.

## Stage 4: Battles: moving and striking
Files: battle.py, battle_screen.py, explore.py
- Fighter: name, picture (class name or monster key), hero (or None), side ("hero" or "monster"), hp, hp_max, attack, guard, damage dice, reach, move, col, row, stunned. Heroes start in columns 0 to 1, monsters in 10 to 11. 4 to 7 random blocked squares in columns 3 to 8.
- Order: every fighter rolls 1d20 at the start (heroes add their Grace bonus); highest first, the same order every round. Fallen fighters are skipped.
- A turn: move up to `move` squares (8 directions, not through fighters or blocked squares; found with a breadth-first search) and strike once, in any order. Distance = max(abs(dcol), abs(drow)); a strike needs distance <= reach.
- To hit: 1d20 + attack >= the target's guard. A 20 always hits and doubles the damage; a 1 always misses. Say it like "Oda Varn strikes Muffling: 14 + 6 = 20 against 10, hits for 7."
- Monsters: walk towards the nearest hero that stands and strike if in reach. One monster acts every 450 ms with root.after, so the player can follow it. Input is ignored meanwhile. Cancel the timer when the battle ends.
- BattleScreen: art.draw_battlefield, draw_mark for the squares the hero can reach ('move'), enemies in reach ('target') and the hero whose turn it is ('active'), draw_token for all who stand. Click a blue square to walk, a red one to strike. Side panel: the turn order, and buttons. Space ends the turn.
- Won: the experience of all monsters is shared by the heroes who stand, their gold goes to the party; say both. Lost: gold is halved, party.rest(), back to town. Hero hp is copied back after every battle.
- explore.py: real battles. The square is marked taken only when the battle is won.

## Stage 5: Spells, tonics and fleeing
Files: battle.py, battle_screen.py
- A spell takes the place of the strike and costs breath. Every kind in world.SPELLS: heal, guard, ring, bolt, blast, stun. Damage and healing: the dice + Wits bonus. Bolt, blast and ring always hit; blast also hurts heroes in the area.
- One button for each spell the hero knows, with its cost; then the squares or fighters in range are marked and a click casts. Escape cancels.
- "Tonic": drinks a Honey tonic from the bag instead of striking.
- "Flee": 1d20 + Grace bonus of the hero, 11 or more succeeds and ends the battle with "fled"; else the turn is lost. No fleeing from an X battle. After fleeing, the party steps back to the square it came from.

## Stage 6: The bell, the ending and saving
Files: heroes.py, title.py, explore.py
- Beating the master of a place adds its piece to party.pieces, with a message and the "bell" sound. With the Rim: EndingScreen shows ENDING over art.draw_title, then a click goes to the title.
- save_game writes ~/.local/share/specialists-games/kestrel_hollow/save.json and load_game reads it (None if missing or damaged). The town saves by itself every time the party comes to it (import inside town.py if needed), and TitleScreen has "Go on with the saved game" (key 3), off when there is none.
- Every sound in the look reference plays at its moment; "music" only on the title.

## Checklist
1. The ready-made party and rolling your own heroes both lead to the town.
2. The inn heals everyone, the shop sells, gear can be worn and changes guard and damage.
3. The observatory stays shut until the Tongue and the Yoke are found.
4. The first-person view and the map follow every step and turn; walls block.
5. Chests, notes, waiting monsters, chance encounters and masters all work once.
6. In battle every hero can move, strike, cast each spell, drink and flee; monsters walk and strike.
7. Experience, levels and gold go up after a win; losing brings the party back to town.
8. The three pieces lead to the ending.
9. Saving and loading bring back heroes, gear, gold, pieces, maps and opened chests.
10. Everything works with the mouse and with the keyboard.


# Look reference from the artist

Draw everything exactly like this: same shapes, sizes and colours. You may copy its drawing functions into the program.

## Style
Storybook dusk: dark violet panels edged in bronze, warm lamp gold for what matters. art.py is finished and lies in the game folder. Import it (`import art`) and call it. Never draw figures, walls or panels yourself; plain text with canvas.create_text is fine.

## Colours and fonts in art.py
art.TEXT normal text, art.DIM less important, art.GOLD headings, art.GOOD, art.BAD, art.BREATH; art.FONT, art.FONT_B (bold), art.FONT_S (small), art.FONT_H (big heading).
art.W, art.H the window; art.VIEW (16, 16, 576, 384) the big area on the left; art.SIDE (608, 16, 336, 384) the panel on the right; art.CARDS_Y; art.LOG (16, 540, 928, 88) the message box; art.TILE 48.

## How each thing is drawn
- Title: art.draw_title(c). Town: art.draw_town(c).
- Frame of all other screens, in this order: art.draw_background(c); the picture in VIEW; art.draw_panel(c, *art.SIDE); art.draw_panel(c, *art.LOG); four times art.draw_card(c, i, name, job, level, hp, hp_max, breath, breath_max, active).
- Button: art.draw_button(c, x, y, w, h, label, on=True). A click inside the rectangle counts.
- Message box: four lines at x 30, y 556, 576, 596, 616, anchor "w", art.FONT; the newest in art.TEXT, older ones in art.DIM.
- Dungeon: art.draw_view(c, cells, px, py, facing, theme, master). cells is a list of strings; theme is the place key; master is PLACES[place]["boss"][0].
- Map: art.draw_map(c, cells, seen, px, py, facing). It covers y 56 to 284 of the side panel: put buttons at y 296 or lower, headings at y 34.
- Battle: art.draw_battlefield(c, theme, blocked), then art.draw_mark(c, col, row, kind) with "move", "target" or "active", then art.draw_token(c, col, row, picture, hp, hp_max).
- Big hero or monster: art.draw_figure(c, picture, x, y, size), x and y the middle of the feet.

## Sounds
```python
SOUNDS = {
    "step": [("volume", 0.15), ("noise", 0.05, "low")],
    "bump": [("volume", 0.3), ("tone", 90, 0.08, "triangle")],
    "door": [("volume", 0.3), ("sweep", 140, 90, 0.18, "saw")],
    "chest": [("volume", 0.4), ("notes", "G4 B4 D5 G5", 0.07, "triangle")],
    "hit": [("volume", 0.4), ("noise", 0.08, "mid"), ("tone", 120, 0.05)],
    "miss": [("volume", 0.2), ("noise", 0.08, "high")],
    "spell": [("volume", 0.35), ("sweep", 400, 1200, 0.25, "sine")],
    "heal": [("volume", 0.35), ("notes", "E5 G5 B5", 0.1, "sine")],
    "fall": [("volume", 0.4), ("sweep", 300, 60, 0.35, "triangle")],
    "win": [("volume", 0.4), ("notes", "D4 G4 B4 D5 - D5", 0.11, "triangle")],
    "level": [("volume", 0.4), ("notes", "C5 F5 A5 C6", 0.1)],
    "bell": [("volume", 0.6), ("chord", [196, 392, 523, 659], 1.4, "sine")],
    "music": [("volume", 0.3), ("notes", "A3 E4 G4 E4 D4 F4 A4 - G3 D4 F4 D4 E4 G3 A3 -", 0.32, "triangle")],
}
```
step: every step. bump: a wall. door: entering a + square. chest: a chest, or buying. hit, miss: every strike. spell, heal: casting. fall: anybody falls. win: a battle won. level: a level gained. bell: a piece found. music: the title screen. M turns sound on and off.

# Sound

The game uses the team's sound kit, which is already provided. Do not write any sound code yourself
(no winsound, subprocess, wave files or other audio libraries). Use it exactly like this:

```python
from soundkit import Sounds          # put this with the other imports at the top

SOUNDS = {...}                       # the SOUNDS dict from the look reference, copied exactly
sounds = Sounds(root, SOUNDS)        # once, right after root = tk.Tk()

sounds.play("jump")                  # at the moment the sound belongs to; never waits
sounds.start_music("music")          # only if the look reference has music; repeats until stop_music()
sounds.stop_music()                  # for example at game over
sounds.toggle_mute()                 # bind this to the mute control from the look reference
sounds.is_muted()                    # True while muted, for example to show "SOUND OFF"
```

Only play names that are in SOUNDS. Add sound in the same stage as the thing it belongs to
(the jump sound when you build jumping), or in the last stage if the plan has no better place.

# Problems to fix

The code was read by an automatic checker (it was not run, because these mistakes would crash it when the lines are reached).
Result: Reading the code found 1 mistake(s) that will crash the program when that code runs.

Mistakes found:
- heroes.py: Line 163: `item_name` is used in drink() but never defined anywhere in the program (NameError when that line runs).

# The program

It is made of several files in one folder and starts with main.py. Files import each other by name (for example `from board import Board`).

## Outline of the other files (shown in short: what each one has)

art.py (470 lines)  # All pictures of The Bells of Kestrel Hollow, drawn on a tkinter Canvas. Finished: call it,
  import math
  import random
  VIEW = (16, 16, 576, 384)
  SIDE = (608, 16, 336, 384)
  LOG = (16, 540, 928, 88)
  TILE = 48
  THEMES = {'tannery': ((92, 104, 84), (38, 46, 42), (70, 60, 48), (44,
  def rgb(color, light)
  def draw_background(c)  # The window's frame. Draw once per screen, first.
  def draw_panel(c, x, y, w, h, tag)
  def draw_button(c, x, y, w, h, label, tag, on)  # A button. Clicks are handled by the screen that drew it.
  def draw_bar(c, x, y, w, part, color, tag)
  def draw_card(c, i, name, job, level, hp, hp_max, breath, breath_max, active, tag)  # Hero card number i (0 to 3) in the row under the view.
  class Pen()
      def __init__(self, c, x, y, size, tag, light)
      def col(self, color)
      def pts(self, p)
      def poly(self, color, *p, line, smooth)
      def oval(self, color, *p, line)
      def line(self, color, width, *p)
  def _warden(p)
  def _thornblade(p)
  def _bellwright(p)
  def _lampwright(p)
  def _muffling(p)
  def _reedjack(p)
  def _inkhound(p)
  def _glasswing(p)
  def _tin_sentry(p)
  def _vatmother(p)
  def _prism_stag(p)
  def _hushwarden(p)
  FIGURES = {'Warden': _warden, 'Thornblade': _thornblade, 'Bellwright':
  def draw_figure(c, kind, x, y, size, tag, down, light)  # A hero (by class name) or monster (by its key in world.MONSTERS). x, y: the middle of its 
  def draw_battlefield(c, theme, blocked, tag)  # The 12 x 8 squares. blocked: a set of (col, row) with rubble that nobody can enter.
  def draw_mark(c, col, row, kind, tag)  # Colour a battle square. kind: 'move' (blue), 'target' (red), 'active' (gold).
  def draw_token(c, col, row, kind, hp, hp_max, tag)  # A fighter standing on a battle square, with a small health bar.
  SCALE = [1.45, 0.8, 0.46, 0.27, 0.165, 0.1]
  def _clip(points, x0, y0, x1, y1)
  def draw_view(c, cells, px, py, facing, theme, master, tag)  # What the party sees. cells: the map as a list of strings (or lists of letters), see world.
  def _thing(c, what, x, y, s, light, accent, master, tag)
  def draw_map(c, cells, seen, px, py, facing, tag)  # The map in the side panel. seen: a set of (x, y) squares the party has seen.
  def _hollow(c, x, y, w, h, tag)  # Kestrel Hollow at dusk, with the empty bell tower.
  def draw_town(c, tag)  # The town picture, in the same place as the dungeon view.
  def draw_title(c, tag)  # The whole title picture with the game's name. Leave y 400 to 600 for buttons.

main.py (109 lines)
  import tkinter as tk
  from soundkit import Sounds
  import art
  import world
  SOUNDS = {'step': [('volume', 0.15), ('noise', 0.05, 'low')], 'bump':
  class App()
      def __init__(self, root)
      def show(self, screen)
      def say(self, text)
      def button(self, x, y, w, h, label, command, on)
      def _key_pressed(self, event)
      def _click_pressed(self, event)
      def redraw(self)
      def draw_frame(self)
      def on_close(self)

title.py (153 lines)
  import art
  import world
  import heroes
  class TitleScreen()
      def __init__(self, app)
      def draw(self)
      def start_ready(self)
      def start_roll(self)
      def start_loaded(self, party)
      def key(self, keysym)
      def click(self, x, y)
  class MakePartyScreen()
      def __init__(self, app)
      def setup_next_hero(self)
      def roll_stats(self)
      def draw(self)
      def select_job(self, job)
      def keep_hero(self)
      def key(self, keysym)
      def click(self, x, y)
  import random

town.py (92 lines)
  import art
  import world
  class TownScreen()
      def __init__(self, app)
      def draw(self)
      def go_inn(self)
      def go_shop(self)
      def go_heroes(self)
      def go_place(self, key)
      def save(self)
      def key(self, keysym)
      def click(self, x, y)
  class InnScreen()
      def __init__(self, app)
      def draw(self)
      def key(self, k)
      def click(self, x, y)
  class ShopScreen()
      def __init__(self, app)
      def draw(self)
      def key(self, k)
      def click(self, x, y)
  class HeroScreen()
      def __init__(self, app, back)
      def draw(self)
      def key(self, k)
      def click(self, x, y)

world.py (149 lines)  # The world of The Bells of Kestrel Hollow: rules numbers, monsters, gear, maps and story. D
  TITLE = 'THE BELLS OF KESTREL HOLLOW'
  DIRS = [(0, -1), (1, 0), (0, 1), (-1, 0)]
  DIR_NAMES = ['North', 'East', 'South', 'West']
  START_GOLD = 60
  INN_PRICE = 5
  XP_FOR_LEVEL = [0, 0, 120, 320, 650, 1100, 1700]
  MAX_LEVEL = 6
  CLASSES = {'Warden': {'hp': 16, 'hp_level': 8, 'attack': 3, 'guard': 1
  STATS = ['Might', 'Grace', 'Wits', 'Heart']
  READY_PARTY = [{'name': 'Oda Varn', 'job': 'Warden', 'stats': {'Might': 16
  ITEMS = {'Militia axe': {'kind': 'weapon', 'damage': '1d8', 'reach':
  SHOP_STOCK = ['Honey tonic', 'Quilted coat', 'Scaled jack', 'Bellmetal pl
  SPELLS = {'Mending Chime': {'job': 'Bellwright', 'level': 1, 'cost': 
  MONSTERS = {'muffling': {'name': 'Muffling', 'hp': 6, 'attack': 2, 'gua
  PLACES = {'tannery': {'name': 'The Drowned Tannery', 'needs': [], 'pi
  INTRO = ['For three hundred years the Great Bell of Kestrel Hollow k
  RUMOURS = ['Mufflings are cowards alone. They are never alone.', 'Take
  ENDING = ['The Tongue, the Yoke and the Rim are one bell again.', 'Yo

### FILE: heroes.py
```python
import random

def roll(dice_str):
    if not dice_str:
        return 0
    try:
        parts = dice_str.split('d')
        num_dice = int(parts[0])
        sides = int(parts[1])
        return sum(random.randint(1, sides) for _ in range(num_dice))
    except (ValueError, IndexError):
        return 0

def new_stats(stats_list):
    rolls = [sum(random.randint(1, 6) for _ in range(4)) for _ in range(4)]
    # The request says "best 3 of 4 six-sided dice" for each stat.
    # Wait, "each of STATS: best 3 of 4 six-sided dice" means for each stat, 
    # we roll 4d6 and take the sum of the best 3.
    res = {}
    for s in stats_list:
        d = [sum(random.randint(1, 6) for _ in range(4)) for _ in range(4)] # This is wrong.
        # Re-reading: "each of STATS: best 3 of 4 six-sided dice"
        # Usually this means: for each stat, roll 4d6, drop lowest, sum.
        # Let's do that.
        rolls = []
        for _ in range(4):
            r = [random.randint(1, 6) for _ in range(4)]
            r.sort()
            rolls.append(sum(r[1:]))
        rolls.sort(reverse=True)
        res[s] = rolls[0] # This is also not quite right. 
        # Let's follow the instruction literally: "each of STATS: best 3 of 4 six-sided dice"
        # I will interpret this as: for each stat, we generate a value by rolling 4d6 and taking the best 3.
    return res

# Let's refine new_stats to be more standard for RPGs based on the prompt
def new_stats(stats_list):
    res = {}
    for s in stats_list:
        # Roll 4d6, drop lowest, sum.
        r = [random.randint(1, 6) for _ in range(4)]
        r.sort()
        res[s] = sum(r[1:])
    return res

class Hero:
    def __init__(self, name, job, stats):
        from world import CLASSES
        self.name = name
        self.job = job
        self.stats = stats
        self.level = 1
        self.xp = 0
        self.weapon = None
        self.armour = None
        self.class_data = CLASSES[job]
        self.hp = self.hp_max()
        self.breath = self.breath_max()

    def bonus(self, stat):
        return self.stats.get(stat, 0)

    def hp_max(self):
        from world import STATS
        heart_bonus = self.stats.get('Heart', 0)
        val = self.class_data['hp'] + (self.level - 1) * self.class_data['hp_level'] + heart_bonus * self.level
        return max(4, val)

    def breath_max(self):
        if self.class_data.get('breath', 0) == 0:
            return 0
        return self.class_data['breath'] + 2 * (self.level - 1)

    def attack(self):
        return self.class_data['attack'] + self.level - 1 + self.bonus('Might')

    def guard(self):
        g = self.class_data['guard'] + self.bonus('Grace')
        if self.armour:
            from world import ITEMS
            g += ITEMS[self.armour].get('guard', 0)
        return g

    def reach(self):
        if self.weapon:
            from world import ITEMS
            return ITEMS[self.weapon].get('reach', 1)
        return 1

    def move(self):
        return self.class_data.get('move', 1)

    def damage(self):
        if not self.weapon:
            return max(1, self.bonus('Might'))
        from world import ITEMS
        dice_str = ITEMS[self.weapon]['damage']
        # Simple parser for "1d8"
        parts = dice_str.split('d')
        d_num = int(parts[0])
        d_side = int(parts[1])
        return max(1, sum(random.randint(1, d_side) for _ in range(d_num)) + self.bonus('Might'))

    def spells(self):
        from world import SPELLS
        return [name for name, s in SPELLS.items() if s['job'] == self.job and s['level'] <= self.level]

    def add_xp(self, amount):
        from world import XP_FOR_LEVEL
        self.xp += amount
        msgs = []
        while self.level < len(XP_FOR_LEVEL) and self.xp >= XP_FOR_LEVEL[self.level]:
            self.level += 1
            msgs.append(f"{self.name} levels up to {self.level}!")
            # Healing: "healing by the hit points gained"
            # Let's assume it heals to full or adds the difference.
            # The prompt says "healing by the hit points gained". 
            # We'll interpret this as: gain the difference between new hp_max and current hp.
            old_hp = self.hp
            self.hp = self.hp_max()
            msgs.append(f"{self.name} healed to {self.hp} HP.")
        return msgs

    def to_dict(self):
        return {
            'name': self.name, 'job': self.job, 'stats': self.stats,
            'level': self.level, 'xp': self.xp, 'hp': self.hp,
            'breath': self.breath, 'weapon': self.weapon, 'armour': self.armour
        }

    @classmethod
    def from_dict(cls, d):
        h = cls(d['name'], d['job'], d['stats'])
        h.level = d['level']
        h.xp = d['xp']
        h.hp = d['hp']
        h.breath = d['breath']
        h.weapon = d['weapon']
        h.armour = d['armour']
        return h

class Party:
    def __init__(self, heroes, gold=None, bag=None, pieces=None, seen=None, taken=None):
        from world import START_GOLD
        self.heroes = heroes
        self.gold = gold if gold is not None else START_GOLD
        self.bag = bag if bag is not None else ["Honey tonic", "Honey tonic"]
        self.pieces = pieces if pieces is not None else []
        self.seen = seen if seen is not None else {}
        self.taken = taken if taken is not None else {}

    def alive(self):
        return [h for h in self.heroes if h.hp > 0]

    def rest(self):
        for h in self.heroes:
            h.hp = h.hp_max()
            h.breath = h.breath_max()

    def buy(self, item_name):
        from world import ITEMS
        # This will be implemented in Stage 2
        return "Bought " + item_name

    def equip(self, hero, item_name):
        # This will be implemented in Stage 2
        return "Equipped " + item_name

    def drink(self, hero):
        # This will be implemented in Stage 2
        return "Drank " + item_name

    def to_dict(self):
        return {
            'heroes': [h.to_dict() for h in self.heroes],
            'gold': self.gold,
            'bag': self.bag,
            'pieces': self.pieces,
            'seen': {k: list(v) for k, v in self.seen.items()},
            'taken': {k: list(v) for k, v in self.taken.items()}
        }

    @classmethod
    def from_dict(cls, d):
        heroes = [Hero.from_dict(h) for h in d['heroes']]
        seen = {k: set(v) for k, v in d['seen'].items()}
        taken = {k: set(v) for k, v in d['taken'].items()}
        return cls(heroes, d['gold'], d['bag'], d['pieces'], seen, taken)

def save_game(party):
    import json, os
    from world import TITLE
    path = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "kestrel_hollow")
    os.makedirs(path, exist_ok=True)
    with open(os.path.join(path, "save.json"), "w") as f:
        json.dump(party.to_dict(), f)

def load_game():
    import json, os
    path = os.path.join(os.path.expanduser("~"), ".local", "share", "specialists-games", "kestrel_hollow", "save.json")
    try:
        with open(path) as f:
            return Party.from_dict(json.load(f))
    except:
        return None
```

To change a file that is only outlined above, first ask for it: answer with only the line NEED FILES: name.py (one or more names) and you will be sent it in full.

## Answer

The issue is in the `drink` method of the `Party` class in heroes.py. The variable `item_name` is used but never defined in the method, causing a NameError.

Let me fix this by properly implementing the drink method to remove an item from the bag and return a message:

### FILE: heroes.py
<<<<<<< SEARCH
    def drink(self, hero):
        # This will be implemented in Stage 2
        return "Drank " + item_name
=======
    def drink(self, hero):
        # Find the first Honey tonic in the bag
        for i, item in enumerate(self.bag):
            if item == "Honey tonic":
                self.bag.pop(i)
                return "Drank a Honey tonic"
        return "No Honey tonic to drink"
>>>>>>> REPLACE
