# Step 5: Quest writer: tasks 5 to 8

{"seconds": 203, "prompt_tokens": 2387, "answer_tokens": 473, "cut_off": false}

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

The words for tasks 5 to 8. For each task write:

### Task NUMBER: TITLE
**Arriving:** what you see
**NAME:** "what the person who asks says" (leave this line out if nobody asks)
**In the way:** what happens at the obstacle
**Done:** what you find or learn, with everything in "gives"
**Hint:** one line for a player who is stuck

After the last task add:

### The end
three to five sentences

## Answer

### Task 5: The Tunnel Entrance
**Arriving:** A massive stone door is built into the side of a rocky cliff. Rusted gears and strange grooves are carved into the rock around the entrance.
**In the way:** The stone door is locked tight by a complex mechanical weight system.
**Done:** You find a heavy iron key tucked into a crevice near the mechanism.
**Hint:** Look for a way to move the stones or find another way through the rocks.

### Task 6: The Drowned Passage
**Arriving:** Knee-deep, murky water fills the narrow tunnel. The ceiling is lost in darkness, and the air smells of wet stone and decay.
**In the way:** Giant spiders cling to the damp ceiling, waiting for anything to move through the water.
**Done:** You find a heavy iron lever lying in the silt at the bottom of the passage.
**Hint:** Move quietly through the water to avoid drawing attention from above.

### Task 7: The Crypt Guard
**Arriving:** Rows of ancient stone sarcophagi line the walls of this cold chamber. Dust dances in the dim light, and the air is deathly still.
**In the way:** Walking skeletons rise from their resting places, their bones rattling as they brandish rusted blades.
**Done:** You recover the key to the upper halls from the remains of a fallen guardian.
**Hint:** Use the heavy iron lever to trigger the mechanism in the ceiling.

### Task 8: The Smuggler's Madness
**Arriving:** The chamber is vast and stained with thick, black sludge. Kaelen Voss stands near a glowing relic, his eyes wild and his skin pale.
**In the way:** Voss fights with desperate fury, backed by a massive, hulking troll.
**Done:** The sludge stops flowing, and peace returns to Millbrook.
**Hint:** Try to turn the troll against Voss to end the fight quickly.

### The end
The black sludge stops flowing, and the stream runs clear once more. The water mill begins to turn, and the sound of the rushing water brings life back to the town. Finn's dog Pip runs through the streets to greet his master, and Millbrook slowly recovers its prosperity.
