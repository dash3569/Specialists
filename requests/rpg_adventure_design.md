# The Sundered Gorge: adventure design for the party RPG (original, frontier-fort style)

## The idea
The party arrives at **Thornwatch**, the last walled waystation on a wild frontier. Half a day's
march away lies the **Sundered Gorge**, a split in the hills whose walls are riddled with caves.
Rival clans of monsters live in them, each in its own lair, and something worse waits at the top.
The party goes out, fights, comes back to Thornwatch to heal, sell loot, train and buy gear, then
goes out again. Treasure carried home is experience (1 xp per gold piece).

## Thornwatch (the safe base)
- Gate and walls: safe resting. The night watch closes the gates at dark.
- Shops: smithy (weapons and armour), general store (rope, torches, oil, rations), healer's chapel
  (paid healing, potions), trainer's yard (level up for gold, see rules_tables.py).
- The Crooked Lamp inn: rumours. Each visit gives one random rumour; some are true, some are lies.
- A traitor lives inside the walls, passing news to the cult. Clues in the gorge can expose them.

## The wilds between
A small outdoor map: the road, the Blackwater ford (a toll gang of deserters camps there),
the Weeping Wood (giant spiders and a lost pilgrim's grave with a magic item), and the reed
marsh (the Mire-folk's mound). Random encounters on the way there and back.

## The Sundered Gorge (the heart of the adventure)
Each lair is its own small grid dungeon (first-person view), entered from the gorge floor.
The lairs are lower near the mouth and more dangerous further up.

1. **The Gnawer warrens** (easiest): small, cowardly rat-folk in large numbers; tunnels too low
   for anyone tall to fight well. Their chief hoards shiny junk and one real gem.
2. **The Grenn caves**: grey-skinned raiders with short bows. They post a lookout, and if raided they
   send runners to their allies. They hate the Gnawers and will pay the party to clear them.
3. **The Tusk hall**: big, slow brutes with clubs, and their pet cave-boar. They feud with the
   Grenn, and a clever party can trick the two clans into fighting each other.
4. **The Coiled Dark**: a twisting cave maze where a blind cave-wyrm hunts by sound. Moving
   quietly matters here; its nest holds an old adventurer's gear.
5. **The Mire-folk mound** (in the marsh, not the gorge): frog-like people who don't want a fight.
   The party can trade with them, or ask them for a guide.
6. **The Shrine of the Drowned Lantern** (hardest, at the top): the cult behind the raids. Its
   members are acolytes, their risen dead (undead, so the cleric's turning matters), and the
   Lantern-Keeper, a priest who casts hold person and keeps the traitor's letters.

## Wandering monsters in the lairs
Every lair has wandering monsters, as well as the random encounters in the wilds.
- **When:** every third turn of exploring, roll 1d6; on a 1, something turns up. Resting inside a lair
  or making noise (fighting, breaking down a door) calls for an extra roll. Moving quietly in the
  Coiled Dark avoids the extra noise rolls.
- **Who:** each lair has its own short list, kept in a table in the code, not spread through it:
  - Gnawer warrens: Gnawer patrols, giant rats.
  - Grenn caves: Grenn scouts, who try to run for help instead of fighting to the death.
  - Tusk hall: a Tusk brute or two, sometimes with the cave-boar until it is killed.
  - The Coiled Dark: cave vermin, or the sound of the wyrm moving closer (a warning, not a fight).
  - Mire-folk mound: Mire-folk sentries, who talk first and only fight if attacked.
  - Shrine of the Drowned Lantern: risen dead (the cleric can turn them), acolytes on their rounds.
- **Numbers are limited:** clan members met wandering come out of that lair's total, so beating them
  thins it out. When none are left, that clan sends no more. Restocking a half-cleared lair refills it.
- **Little treasure:** they carry a few coins at most, so they are a danger to avoid, not a way to farm
  experience.
- **Not always a fight:** the party can talk, hide or run, and Charisma's reaction bonus applies.

## What makes it feel right
- **The clans react.** Clear one lair and the others hear about it: they post more guards,
  move treasure, take hostages, or ask for a truce. A lair the party left half-cleared has
  restocked when they come back.
- **Talking is an option.** Some clans can be bribed, scared or turned against each other.
  Charisma's reaction bonus applies.
- **Retreat is smart.** Spells and hit points run out, so the rhythm is go out, come back, rest.
- **The ending:** defeat the Lantern-Keeper, expose the traitor, and Thornwatch's captain makes the
  party heroes of the frontier, with a reward. No high score and no reset: the characters are what
  you keep.

## Saving, and carrying characters into expansions
This is the first adventure of a series: later expansions will have higher levels and will import
the characters from this one.
- **Save games:** several save slots in ~/.local/share/specialists-games/sundered_gorge/saves/,
  saved from the Thornwatch menu and automatically when the party returns to town.
- **Exporting the party:** after the ending (and from the Thornwatch menu at any time) the game
  writes the party to ~/.local/share/specialists-games/party_export/ as one JSON file per
  character. Expansions read this folder to import them.
- **The character file never changes shape.** It has "format": 1 and holds everything a later game
  needs: name, race, class, level, experience, ability scores (with the 18/xx roll), maximum and
  current hit points, the hit points rolled at each level, armour, weapons, items, gold, spells known
  and prepared, and which adventure it came from. New fields can be added later; existing ones are
  never renamed or removed.
- **Levels in this adventure stop at 6** (as in rules_tables.py). Experience keeps counting past that
  so nothing is lost, and the expansion's training hall lets the character catch up on levels.
- **Imported characters:** this adventure can also import exported characters (for example to
  replay it), but it gives them no experience or treasure beyond what they had, so it can't be
  used to farm.

## Build order (fits the milestones)
- Milestone 1 (party + first-person dungeon): Thornwatch's menu and the Gnawer warrens. The character
  record (every field of the export format above) is defined here, in its own file, so saving and
  exporting later need no changes to it.
- Milestone 2 (grid combat): fights in the warrens, including its wandering monsters. Each later lair
  adds its own wandering monster list when it is built.
- Milestone 3 (items, shop, XP): Thornwatch's shops and trainer, plus the Grenn caves.
- Milestone 4 (spells): the Tusk hall and the Coiled Dark.
- Milestone 5 (story, saving, the rest): the wilds, the Mire-folk, the shrine, the traitor and the ending.
