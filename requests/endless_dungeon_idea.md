# Endless dungeon: idea for a later game (after The Sundered Gorge)

Status: an idea only, not a request ready to build. Finish the RPG in `rpg_adventure_design.md` first.

## The idea
A dungeon that is different every time. The player brings heroes exported from The Sundered Gorge,
goes as deep as they dare, and tries to get out alive with the loot. Deeper levels are more dangerous
and pay better.

## Where it comes from
The OSRIC rules, "Random Dungeon Generation" and "Using the Random Dungeon Generator for Solo Play",
pages 163-167, with the random encounter tables following on from page 167. In
`references/osric/osric.txt`, search for `RANDOM DUNGEON GENERATION` and `GENERATOR FOR SOLO PLAY`.

The book says OSRIC is not really designed for solo play, but that the generator can be used for it.
The tables cover:
- **Layout:** room and chamber sizes, unusual shapes, exits, side passages, dead ends, secret doors.
- **Caves:** from 40 x 60 ft up to a 300 x 400 ft cavern (the book suggests them for the lowest levels).
- **Room contents (1d20):** 1-7 empty, 8-11 monster, 12-17 monster and treasure, 18 stairs,
  19 trick or trap, 20 treasure.
- **Treasure:** containers, hiding places, traps on them, and amounts multiplied by dungeon level.
- **Oddities:** magic pools, lakes, streams, rivers, chasms.
- **Monsters:** encounter tables by dungeon level, with numbers adjusted for depth.

## What can be reused from The Sundered Gorge
- The party export files (`~/.local/share/specialists-games/party_export/`, "format": 1).
- The first-person dungeon view, grid combat, spells, shops and wandering monsters.

## Problems to solve
- **Fitting the map:** the tables can give rooms that overlap or don't fit. The book tells the GM to
  resize or reroll; the game has to do that itself.
- **A way down and a way out:** every level needs stairs that can be reached.
- **Balance:** treasure, including the number of magic items, is multiplied by dungeon level, so it
  needs limits.
- **Higher levels:** `rules_tables.py` stops at level 6. Deep dungeons need more levels, spells and
  monsters.
- **License:** if the game is ever shared, check the OSRIC license first, since it would use their tables.

## Still to decide
- One hero, or the whole party?
- Is each level made all at once, or bit by bit as the player explores (as in the book)?
- Can the player save inside the dungeon, or only back in town?
- If heroes die, are they gone for good?
- Is there a bottom with a final enemy, or does it go on forever?
