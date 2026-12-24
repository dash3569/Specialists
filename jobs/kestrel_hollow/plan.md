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
- Entering a square: C: gold from half to all of chest_gold, plus 1 chance in 3 of a Honey tonic; T: the next of the place's notes (by the order of T squares); E: ask with a "Leave" button; m: a random group from groups; X: the boss; any '.' square: a chance encounter with the place's chance, but not in the first 8 steps after arriving or after a battle.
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
- Won: every standing hero gets the experience of all the monsters (fallen heroes half), their gold goes to the party; say both. Lost: gold is halved, party.rest(), back to town. Hero hp is copied back after every battle.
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
