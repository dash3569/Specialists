# Step 4: Quest writer: tasks 1 to 4

{"seconds": 200, "prompt_tokens": 2371, "answer_tokens": 490, "cut_off": false}

## Instructions

You are the quest writer for a fantasy role-playing game set in the small town of Millbrook. You are given the world, the story plan, and what to write now. You write the words the player reads.

How to write:
- Short and concrete. What a hero would see, hear and smell. Two or three sentences for a description, never more than four.
- People talk like people: plain, each with their own way of speaking, sometimes funny. A line of speech is one to three sentences.
- Speak to the player as "you". There are six heroes; never say what they think or feel, and never decide what they do.
- Follow the plan exactly: the same names, places, things and reasons. Don't add new important people, places or things.
- Never give away the twist or the villain's secret before the plan does. Hints are fine.
- No stock phrases such as "little do they know", "a chill runs down your spine" or "the air is thick with".

Answer only with what was asked for, in exactly the format that was asked for.

## Sent

# The world

# The world of Trouble at Millbrook

A small farming and milling town on a stream, at the edge of a forest. One road leads out through the forest, past ruins, to the old tunnels.
The heroes are six newcomers looking for paid work. Simple medieval fantasy: people, dwarves, elves and halflings live together; magic is rare.

## Places in the town
- town hall
- tavern
- general store
- blacksmith
- church
- town square
- water mill

## Places outdoors
- forest road
- deep forest
- old ruins
- campsite
- lake shore
- stone bridge

## Places in the dungeon
- dungeon gate
- upper halls
- flooded tunnels
- old crypt
- deepest chamber

## Creatures that may be met (for heroes of a low level)
bandits, wolves, wild boars, giant rats, giant spiders, bats, goblins, walking skeletons, walking dead, cultists, hired thugs, a ghost, a troll (only one, and only late)


# The story plan

{
 "title": "The Black Stream Sabotage",
 "idea": "A smuggler is poisoning the town's water to drive people away so he can excavate a lost relic from the old tunnels. The relic is actually a cursed, worthless trinket that is driving him mad.",
 "start": "Mayor Bramble tells the heroes that the stream has turned black and the water mill has stopped working, threatening the town's food supply; he needs them to find the source immediately.",
 "villain": {
  "name": "Kaelen Voss",
  "what": "A disgraced former merchant turned smuggler",
  "wants": "To clear the area around the old tunnels to dig up a legendary stone",
  "why": "He believes it is an infinite source of wealth to restore his family name",
  "weakness": "He is physically weakened by the same black sludge he uses to poison the water"
 },
 "twist": "The 'legendary stone' is a hollow, cursed vessel that contains nothing but dark sludge; Voss knows this but is too far gone by its madness to care.",
 "people": [
  {
   "name": "Bramble",
   "job": "Mayor",
   "place": "town hall",
   "wants": "to restore the mill and peace to Millbrook",
   "secret": "none"
  },
  {
   "name": "Elara",
   "job": "Miller",
   "place": "water mill",
   "wants": "to fix the water wheel",
   "secret": "she saw a man in a dark cloak near the stream"
  },
  {
   "name": "Finn",
   "job": "Blacksmith",
   "place": "blacksmith",
   "wants": "to find his lost dog, Pip",
   "secret": "Pip always follows the black stream upriver"
  },
  {
   "name": "Mila",
   "job": "General Store Owner",
   "place": "general store",
   "wants": "to keep her supplies dry",
   "secret": "none"
  },
  {
   "name": "Silas",
   "job": "Priest",
   "place": "church",
   "wants": "to cleanse the town of the dark corruption",
   "secret": "none"
  }
 ],
 "tasks": [
  {
   "number": 1,
   "title": "The Stopped Wheel",
   "place": "water mill",
   "asked_by": "Elara",
   "why_now": "The Mayor sent them to find why the water is black",
   "goal": "Inspect the mill wheel for damage",
   "obstacle": "search",
   "obstacle_is": "finding the cause of the blockage",
   "other_way": "repairing the wheel manually with tools",
   "needs": [],
   "gives": [
    "a bandit's signet cloth"
   ]
  },
  {
   "number": 2,
   "title": "The Missing Hound",
   "place": "town square",
   "asked_by": "Finn",
   "why_now": "They need to find information about who has been near the stream",
   "goal": "Find Finn's dog, Pip",
   "obstacle": "talk",
   "obstacle_is": "convincing the townspeople to help search",
   "other_way": "tracking the dog's scent",
   "needs": [],
   "gives": [
    "a clue about the forest road"
   ]
  },
  {
   "number": 3,
   "title": "Tracing the Stench",
   "place": "forest road",
   "asked_by": "none",
   "why_now": "The clue from the town square points toward the forest",
   "goal": "Follow the path of the black sludge",
   "obstacle": "journey",
   "obstacle_is": "the thick, choking fog of the sludge",
   "other_way": "using a mask or cloth to filter the air",
   "needs": [
    "a clue about the forest road"
   ],
   "gives": [
    "a map of the tunnels"
   ]
  },
  {
   "number": 4,
   "title": "The Bandit Toll",
   "place": "old ruins",
   "asked_by": "none",
   "why_now": "The sludge leads directly through the ruins",
   "goal": "Pass through the ruins to reach the tunnels",
   "obstacle": "fight",
   "obstacle_is": "bandits camping in the ruins",
   "other_way": "using the bandit's signet cloth to impersonate a leader",
   "needs": [
    "a bandit's signet cloth"
   ],
   "gives": [
    "a map of the tunnels"
   ]
  },
  {
   "number": 5,
   "title": "The Tunnel Entrance",
   "place": "dungeon gate",
   "asked_by": "none",
   "why_now": "The map leads to the entrance of the old tunnels",
   "goal": "Enter the dungeon",
   "obstacle": "puzzle",
   "obstacle_is": "a heavy stone door with a mechanism",
   "other_way": "finding a side entrance through the rocks",
   "needs": [
    "a map of the tunnels"
   ],
   "gives": [
    "the key to the upper halls"
   ]
  },
  {
   "number": 6,
   "title": "The Drowned Passage",
   "place": "flooded tunnels",
   "asked_by": "none",
   "why_now": "The key opens the way into the dungeon interior",
   "goal": "Navigate the flooded levels",
   "obstacle": "sneak",
   "obstacle_is": "giant spiders lurking in the ceiling",
   "other_way": "wading through the water carefully",
   "needs": [
    "the key to the upper halls"
   ],
   "gives": [
    "a heavy iron lever"
   ]
  },
  {
   "number": 7,
   "title": "The Crypt Guard",
   "place": "old crypt",
   "asked_by": "none",
   "why_now": "The flooded tunnels lead into the crypt area",
   "goal": "Reach the deepest chamber",
   "obstacle": "fight",
   "obstacle_is": "walking skeletons",
   "other_way": "using the heavy iron lever to drop a ceiling trap on them",
   "needs": [
    "a heavy iron lever"
   ],
   "gives": [
    "the key to the upper halls"
   ]
  },
  {
   "number": 8,
   "title": "The Smuggler's Madness",
   "place": "deepest chamber",
   "asked_by": "none",
   "why_now": "The crypt leads to the final chamber where the source is",
   "goal": "Defeat Kaelen Voss and stop the sludge",
   "obstacle": "fight",
   "obstacle_is": "Kaelen Voss and a large troll",
   "other_way": "tricking the troll into attacking Voss",
   "needs": [
    "the key to the upper halls"
   ],
   "gives": [
    "peace in Millbrook"
   ]
  }
 ],
 "ending": "With Voss defeated and the sludge source plugged, the stream runs clear again. The mill is repaired, Finn's dog Pip returns home, and Millbrook recovers its prosperity."
}

# What to write now

The words for tasks 1 to 4. For each task write:

### Task NUMBER: TITLE
**Arriving:** what you see
**NAME:** "what the person who asks says" (leave this line out if nobody asks)
**In the way:** what happens at the obstacle
**Done:** what you find or learn, with everything in "gives"
**Hint:** one line for a player who is stuck

## Answer

### Task 1: The Stopped Wheel
**Arriving:** The water mill sits silent by the stream, which flows with a thick, oily black liquid. The massive wooden wheel is jammed and motionless against the dark sludge.
**Elara:** "The wheel won't budge, and this black muck is ruining everything. Please, find out what's clogging it up."
**In the way:** The blockage is wedged deep within the gears, hidden under a layer of sticky, dark grime.
**Done:** You pull a scrap of bandit's signet cloth from the sludge.
**Hint:** You might want to look closer at the gears to see what is stuck.

### Task 2: The Missing Hound
**Arriving:** The town square is busy with people, but a heavy tension hangs over the cobbles. A blacksmith stands by his anvil, looking distraught.
**Finn:** "I can't find Pip anywhere! He's a good dog, but he's gone missing near the stream."
**In the way:** The townspeople are distracted by the water crisis and are reluctant to stop their work to help you search.
**Done:** You learn that someone has been seen lurking near the forest road.
**Hint:** Try talking to the locals to see if anyone saw a dog or a stranger.

### Task 3: Tracing the Stench
**Arriving:** The forest road is swallowed by a thick, choking fog that smells of rot and old oil. The black sludge coats the roots of the trees along the path.
**In the way:** The sludge creates a heavy, suffocating mist that makes it nearly impossible to see the trail.
**Done:** You find a map of the old tunnels tucked into a hollow log.
**Hint:** Use a cloth over your face to breathe more easily through the fog.

### Task 4: The Bandit Toll
**Arriving:** Crumbling stone walls and broken arches mark the old ruins. A small campfire flickers near a collapsed doorway, surrounded by crates.
**In the way:** A group of bandits has set up camp among the ruins, blocking the path to the tunnels.
**Done:** You find a map of the tunnels.
**Hint:** You could try to fight your way through, or use that signet cloth you found to trick them.
