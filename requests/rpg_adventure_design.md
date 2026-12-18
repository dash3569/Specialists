# The Sundered Gorge: adventure design for the party RPG (original, frontier-fort style)

## The idea
The party arrives at **Thornwatch**, the last walled waystation on a wild frontier. Half a day's
march away lies the **Sundered Gorge**, a split in the hills whose walls are riddled with caves.
Rival clans of monsters live in them, each in its own lair, and something worse waits at the top.
The party goes out, fights, comes back to Thornwatch to heal, sell loot, level up and buy gear, then
goes out again. Treasure carried home is experience (1 xp per gold piece).

## The party
- **Size:** 4 characters.
- **Making the party:** a new game offers both: roll your own characters (dice, then race, class and name),
  or take a ready-made party of 4 and start right away.
- **Rolling scores:** three dice for each score, and every 1, 2 or 3 is rolled again (the owner, 2026-12-17), so
  scores are 12 to 18. Re-roll the whole set as often as you like.
- **The ready-made party:** Bram Holloway (human fighter), Dorra Flint (dwarf cleric), Ilyen Vale (elf
  magic-user) and Pip Tansy (halfling thief). Their scores are as good as an average rolled hero's (the owner, 2026-12-17), Dorra has a shield, and each has a healing potion:
  the owner found them a little too weak for the warrens (2026-12-16).
- **A new magic-user's spells:** the player picks any two of the four first-level spells. Ready-made Ilyen
  comes with sleep and magic missile, so that party can start right away.
- **Hit points at level 1:** the full hit die, the Constitution bonus and 3 more, so one unlucky blow hurts less.
- **First gear:** each class starts with sensible gear, paid from its rolled starting gold; what is left is kept
  (at least 5 gold). See KITS in party.py. Fighters also carry a short bow, magic-users darts and thieves a sling;
  clerics may only use blunt hand weapons. Ammunition isn't counted for now: decide when the shops are built.
- **Easy or Normal:** chosen when a new game starts, for that whole game. Easy makes monsters weaker; Normal is the full rules.
- **Fights:** the player controls all 4 characters, choosing every move and action. No auto-fight.
- **Fight controls:** click a square to move, click a monster to attack, and one key repeats the last
  action. Keep groups of weak monsters small so easy fights stay quick.
- **First-level spells work in fights from milestone 2** (the later ones come with milestone 4).
- **Running from a fight:** the party retreats the same way it came in. Anybody lying on the floor is dragged along, as
  long as at least one hero gets out.
- **Monsters losing their nerve:** when half of them are down they roll once, and 3 times in 10 they run. Gnawers use this
  ordinary number too (the owner chose it over making them worse cowards).
- **Turning your back:** whoever steps away from an enemy next to them gives that enemy a free swing from behind.
- **Low tunnels:** in the Gnawer warrens humans and elves get -1 to hit; dwarves and halflings fight as usual.
- **Gnawers count as goblin-kind**, so dwarves get their +1 to hit against them.
- **Look:** pixel art in first person: stone walls, torchlight fading into the dark, drawn monsters.
  Not plain lines and flat colours. The owner approved `jobs/sundered_gorge/mockup/mockup.png`: match its
  style, colours and screen layout (view, map, dice and story, four characters, keys along the bottom).
- **Outdoors:** the owner also approved `jobs/sundered_gorge/mockup/mockup_outdoors.png`. The party travels
  on the map of the wilds from place to place, and each place has its own picture. At the gorge, click a
  cave to enter it. The sky changes with the time of day, so the player can see the gates will soon close.
- **Moving (in the caves):** one square at a time, turning in quarter turns, like the old dungeon games.
- **Map:** fills itself in as the party explores; a key shows it.
- **Dice you can see:** rolls show on screen (the d20 to hit, damage, saving throws) with the number
  needed and the bonuses, so the player sees how close it was.
- **Character sheet:** one per character, styled like an old paper sheet: abilities, armour class, hit
  points, experience, spells and gear. The player equips weapons, armour and items from it, and armour
  class and damage update straight away. Gear a class can't use says so.
- **No level limits by race:** dwarves, elves and halflings can go as high as humans in any class they may take.
- **Humans learn fast:** they get 10% extra experience on their share, since they lost their old advantage when
  level limits went. It adds to the bonus for a high main ability score.
- **Death:** a character who dies can be brought back at Thornwatch's chapel at no cost.
- **Experience:** shared equally by all 4, including anyone who died on the trip.
  Monsters that ran away give some too, but less than beaten ones (half, unless the owner says otherwise).
- **Healing in town:** wounds heal slowly, 1 hit point a day, faster with the party's cleric. "Beds at the inn" rests
  until everybody is well, and the day counter moves on. The chapel brings the dead back with 1 hit point.
- **Beating a lair's master** gives a one-time experience reward, so the party reaches level 2 after the Gnawer
  warrens. Treasure stays modest, so gold keeps its worth in the shops.
- **If all 4 die:** the Thornwatch guards carry them back and they are revived, but they lose half the
  treasure they found on that trip. Gold and gear they already had are safe.

## The thief gets plenty to do
The player's favourite class. Use the thief skill chances in rules_tables.py. A failed roll should
usually make things more interesting (noise, a chase, a worse position), not just stop the party.
- **Scout ahead:** the thief can sneak on alone, look at the next room and come back to report. If the
  roll fails, the thief is alone until the party catches up.
- **Backstab (OUR RULE, looser than the book):** the thief must be behind the target, and the target must
  either not know the thief is there or be busy fighting another party member. Bonus and damage as in
  rules_tables.py. So a fighter holding a monster's attention sets up the thief.
- **Pick pockets:** keys from sleeping guards, letters from people at the inn. Getting caught has
  consequences.
- **Where the traps are:** only from the Shrine of the Drowned Lantern on (the owner chose this on 2026-12-17). The early
  caves stay free of them.
- **Traps:** once one is found, the player chooses: disarm it, go around it, or lure a monster into it.
- **Listen at doors:** hear what is on the other side before opening. It takes time but makes no noise.
- **A thief's way through:** every lair has at least one secret way in or hidden stash that only a thief is
  likely to find. The adventure can still be finished without it.
- **The traitor:** one way to expose them is for the thief to sneak into a room at Thornwatch and find the
  cult's letters.

## What the other classes get
These come on top of what rules_tables.py already gives each class.
- **Fighter:** many attacks against the weakest monsters (one per level, in the rules).
  - Hold the line: monsters can't simply walk past a fighter to reach the characters behind.
  - Force doors: break down stuck doors. It makes noise, so it calls for a wandering monster roll.
- **Cleric:** healing, blessing, turning undead (in the rules).
  - Sense evil: a bad feeling near the cult's places and things.
  - Respected: some people at Thornwatch tell a priest things they won't tell anyone else.
- **Magic-user:** sleep, magic missile and the rest (in the rules).
  - Read the strange stuff: old writing, magic items and the cult's books.
  - Find new spells: copy spells from scrolls into the spell book.
- **Each class has a place to shine:** fighter in the Gnawer warrens (crowds of weak rat-folk), thief in the
  Grenn caves (past the lookout), magic-user in the Coiled Dark (magic to fool the wyrm's hearing), cleric
  in the Shrine of the Drowned Lantern (the risen dead). None of these is the only way through.

## Thornwatch (the safe base)
- Gate and walls: safe resting. The night watch closes the gates at dark.
- Shops: smithy (weapons and armour), general store (rope, torches, oil, rations), healer's chapel
  (paid healing, potions, and bringing the dead back for free), no trainer is needed.
- **Levelling up is free:** rest at Thornwatch with enough experience and the character goes up a level.
- **Look:** plain menus first, so the game gets playable sooner. Pictures of the inn, the gate and the shops
  are added later.
- The Crooked Lamp inn: rumours. Each visit gives one random rumour; some are true, some are lies.
- A traitor lives inside the walls, passing news to the cult. Clues in the gorge can expose them.
  **Different every game** (the owner chose this on 2026-12-17): picked at random from a few townsfolk when a new game
  starts, and the clues change to match. It is part of the save game.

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

### The later caves must feel bigger than the warrens (the owner asked for this on 2026-12-16)
The owner finds the warrens cramped. They are meant to be low and narrow; the caves after them are not.
- **Higher ceilings:** each cave sets its own ceiling height in the first-person view, so the Tusk hall towers over
  the party. Today `cave_art.py` draws every cave equally high (`TALL`), and `low_roof` only changes the fights.
  Build this at the start of the Grenn caves (milestone 3).
- **Wider tunnels and bigger rooms:** two or three squares across instead of one. The Coiled Dark may still twist.
- **A look of its own for each cave**, such as its own stone colour.

### The shrine is the major dungeon: three levels deep
Too big to clear in one trip; the party goes in, falls back to Thornwatch and returns.
1. **The upper shrine:** the cult's halls, with acolytes on their rounds.
2. **The crypts:** the risen dead, traps, and old tombs worth robbing (cleric and thief both busy).
3. **The drowned level:** half-flooded caves and black water, with the Lantern-Keeper at the bottom.
A shortcut, once found, lets the party skip the upper level on later trips.

### The random cave (only after the main quest)
- A crack in the gorge wall that stays shut until the Lantern-Keeper is beaten and the traitor exposed.
  The ending opens it. Before that the party can see the crack but not get in.
- The whole cave is rolled when the party first walks in (the owner agreed to this on 2026-12-16, instead of bit by
  bit while exploring), using the solo dungeon tables (see endless_dungeon_idea.md). The player still only sees what
  has been explored. It then stays the same (layout, map, cleared rooms, treasure left behind) when the party goes
  home and returns.
- A new cave is rolled only when this one is cleared, or when the player chooses to give up on it. The
  current cave is part of the save game.
- The six main lairs are designed by hand, not rolled.
- Optional: treasure, fights and experience for a party that wants to keep playing. No story clues in it.
- **Levelling goes on here:** once the main quest is done, characters can go past level 6 (still free, by
  resting at Thornwatch). Each new cave is rolled to suit the party's level: tougher monsters, better
  treasure. A cave keeps the level it was rolled at until it is cleared or given up.
- To do before building it: rules_tables.py stops at level 6 and spell level 3. Add the higher levels
  (experience, hit points, attacks, saves, thief skills, turning, spells) and higher monsters.
- Also a tryout for the endless dungeon game.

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
- **Forcing a jammed door:** the strongest hero on their feet rolls 1d6, and needs a higher Strength for better odds. They
  may try again and again, but every try makes noise.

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
- **Levels stop at 6 during the main quest** (as in rules_tables.py); the random cave afterwards goes
  higher. Experience keeps counting past 6
  so nothing is lost, and the expansion's training hall lets the character catch up on levels.
- **Imported characters:** this adventure can also import exported characters (for example to
  replay it). Heroes who have already finished this adventure are guests: they get no experience or
  treasure beyond what they had, so it can't be used to farm. Heroes who haven't finished it earn both as
  usual (the owner's choice, 2026-12-18).

## Build order (fits the milestones)
- Milestone 1 (party + first-person dungeon): Thornwatch's menu and the Gnawer warrens. The character
  record (every field of the export format above) is defined here, in its own file, so saving and
  exporting later need no changes to it.
- Milestone 2 (grid combat): fights in the warrens, including its wandering monsters. Each later lair
  adds its own wandering monster list when it is built.
- Milestone 3 (items, shop, XP): Thornwatch's shops and levelling up, plus the Grenn caves.
- Milestone 4 (spells): the Tusk hall and the Coiled Dark.
- Milestone 5 (story, saving, the rest): the wilds, the Mire-folk, the shrine (three levels, one at a time), the
  traitor and the ending.
- Milestone 6 (after the ending): the random cave.
