# Trouble at Millbrook: the design

Everything here was decided by the owner on 2026-12-18 unless it says otherwise. Don't change or drop anything without asking.
A completely different game from The Sundered Gorge: its own town, heroes, story and saves. Only code may be reused (rules, fights).

## The game
- **Heroes:** six, starting at level 1, rolled or ready-made. Fighter, cleric, magic-user and thief; more classes later.
- **New games:** heroes who finished a game can start a new one at the level they reached. Everything is matched to their level.
- **Rules:** OSRIC, with all the OUR RULE changes of The Sundered Gorge (`references/rpg_rules/rules_tables.py`), free revival too.
- **View:** first person everywhere, with Blender pictures. A small map in the corner, the six heroes along the bottom.
- **The look:** the owner loved `jobs/trouble_at_millbrook/samples/tavern.png`: match it (warm light, beams, people to click on).
  To improve: more varied faces and clothes, a better fire. `town_views.png` shows the town; the owner chose view 3.
  `tavern.py` and `town.py` are the Blender scripts that made them.
- **Fights:** the click-to-move grid of The Sundered Gorge, made bigger for six.
- **Ending:** the game ends when the main quest is done. Side quests are optional.

## Three maps, the same in every game
1. **Millbrook, the town**, to walk around in: tavern (eat, drink, rumours from patrons, rent a room to rest), general store (supplies),
   blacksmith (weapons and armour), church (healing), town hall (the local government; the main quest starts here), and residents
   with small side quests. Ideas by Claude, not yet confirmed: a water mill and a bridge.
2. **The outdoors and the forest road:** forest, ruins, campsites, water, the road from town to the main quest.
3. **One big dungeon.** Different parts can be open or blocked in each game.

## Different in every game
The story, the villain, the tasks, where the quests happen, rumours, monsters, treasure, and what is locked.
- **Medium length:** six to eight tasks and obstacles, in an order that makes sense, before the main quest can be finished.
- **Random encounters:** outdoors and in the dungeon (some can be talked to or avoided), small ones in town.
- The game must check that every story can be finished.
- **The blend (the owner chose this on 2026-12-18, instead of mixing loose story parts):** the Specialists write whole main stories
  ahead of time (`story_maker.py`) and they ship with the game as files. No AI runs while playing. Each new game picks one main story,
  one not played yet if there is one, and never cuts up or mixes main stories. Around it the game shuffles side quests, rumours,
  random encounters, monsters, treasure and which dungeon parts are blocked. A story can also have details with several versions,
  all written ahead (who has the secret, which of two places hides a clue); the game picks one of each.
  The game checks that the chosen mix can be finished. `story_maker.py` doesn't write such versions yet.

## Who does what
The Specialists write the stories, quests, rumours and townsfolk. Claude or Codex makes the program, the maps and the pictures.

## Steps: stop after each one, and go on only when the owner says so
1. The story roles and one sample story for the owner to read
2. A town to walk around in
3. Six heroes, shops, tavern, church, saving
4. The outdoor map, encounters and fights
5. The dungeon and the main quest
6. More stories, side quests, rumours and townsfolk
