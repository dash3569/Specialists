"""The Gnawer warrens: the first lair (no tkinter). See level.py for what the letters mean.

There are three ways to the chief: through the big den (a fight), through the bone hall behind a jammed door (strong
and noisy), and the old crawl behind the well cave (a thief's way: secret doors and a pit).
"""
from level import Find, Group, Level, Master, Room, Thing, Trap, Wander

#        0         1         2
#        0123456789012345678901234
ROWS = ("#########################",     # 0
        "##########.....##########",     # 1   the chief's den
        "#........S.....###.....##",     # 2   the crawl's far end           the bone hall
        "#.########.....D.......##",     # 3
        "#.S.######.....###.....##",     # 4   a hidden hole off the crawl
        "#.##########D#######.####",     # 5
        "#.##########.#######J####",     # 6
        "#.#....#.........#.....##",     # 7   the nest, the big den, the larder
        "#.#....D.........D.....##",     # 8
        "#T#....#.........#.....##",     # 9
        "#.#....#.........####D###",     # 10
        "#.##.#######T########.###",     # 11
        "#.##..................###",     # 12  the long tunnel
        "#.##.#######.########L###",     # 13
        "#.#....####...#####....##",     # 14  the well cave, the lookout, the junk store
        "#.S....####...#####....##",     # 15
        "###....#####.######....##",     # 16
        "############E############",     # 17
        "#########################")     # 18

ROOMS = (
    Room("the lookout", (11, 14, 13, 15),
         "The tunnel widens. Gnawed bones, a smoky lamp, and a game of knuckle-stones left in a hurry."),
    Room("the well cave", (3, 14, 6, 16),
         "Water drips into a black well. The air smells clean here, as if it came from somewhere else."),
    Room("the junk store", (19, 14, 22, 16),
         "Heaps and heaps of shiny rubbish: spoons, buckles, broken glass. Some of it might not be rubbish."),
    Room("the nest", (3, 7, 6, 10),
         "Rags and straw, warm and crowded. Small eyes stare up at you. These ones are too old or too young to fight."),
    Room("the big den", (8, 7, 16, 10),
         "A low, wide cave, thick with smoke and the smell of wet fur. Dozens of beds. A great many of them are in use."),
    Room("the larder", (18, 7, 22, 9),
         "Stolen hams and sacks of turnips hang from the roof. Something big is eating in the dark."),
    Room("the bone hall", (18, 2, 22, 4),
         "The floor is all bones, heaped against the walls. In the middle they have been chewed quite small."),
    Room("the chief's den", (10, 1, 14, 4),
         "A throne made of pots and a broken cartwheel. The Gnawer on it is the fattest you have ever seen, and wears "
         "a lady's hat."),
    Room("the hidden hole", (3, 4, 3, 4),
         "A hole no bigger than a cupboard. Somebody hid here once, and left in a hurry."),
)

# Fights are kept small, so they stay quick. Wandering Gnawers come out of the big den's number.
GROUPS = (
    Group("the lookout", "gnawer", 3),
    Group("the big den", "gnawer", 8),
    Group("the larder", "giant rat", 3),
    Group("the bone hall", "giant rat", 2),
    Group("the chief's den", "gnawer guard", 2),
    Group("the chief's den", "gnawer chief", 1),
    Group("the nest", "gnawer young and old", 6, False),
)
WANDERING = (Wander("gnawer", "1d3+1", "the big den", None, "1d4", True), Wander("giant rat", "1d3", None, "rat", None, False))

THINGS = (
    Thing((3, 16), "well", "An old stone well. It is a long way down."),
    Thing((20, 16), "junk", "A heap of shiny junk, taller than a halfling."),
    Thing((14, 1), "hoard", "The chief's own heap. One thing in it shines more than the rest."),
    Thing((3, 4), "stash", "A dusty pack, with a name scratched on the buckle."),
    Thing((22, 7), "food", "Hams, turnips and one very worried chicken."),
)

# Modest on purpose: most of the experience comes from beating the chief.
FINDS = (
    Find("the lookout", "The stakes of their game", "3d6", "coins", (13.3, 14.4)),
    Find("the big den", "A chest under the biggest bed", "10d10", "chest", (15.4, 7.5)),
    Find("the larder", "Somebody's pack, behind the hams", None, "pack", (22.4, 7.4), ("potion",)),
    Find("the bone hall", "A silver ring, still on its bone", "2d20+10", "ring", (21.3, 2.7), ("scroll",)),
    Find((14, 1), "A sack of coins and cups", "1d100+100", "hoard", (14.5, 1.5), ("weapon",)),
    Find((14, 1), "A real gem, under the lady's gloves", "1d100+200"),
    Find((20, 16), "Some real silver among the rubbish", "1d100+50", "junk", (20.5, 16.5), ("potion",)),
    Find((3, 4), "A purse in the dusty pack", "1d100+50", "pack", (3.5, 4.5), ("potion",)),
)
MASTER = Master("the chief's den", 2, "Their chief is beaten, and the warrens are broken.")

TRAPS = (
    Trap((12, 11), "a tripwire", "A thin cord is stretched across the tunnel, at ankle height.",
         "Something snaps, and stones come down from the roof!", "1d4"),
    Trap((1, 9), "a pit", "The floor here is only straw over sticks. There is a hole beneath it.",
         "The floor gives way, and you drop into a pit!", "1d6"),
)

WARRENS = Level("The Gnawer Warrens", ROWS, 0, ROOMS, GROUPS, THINGS, TRAPS, WANDERING, low_roof=True,
                finds=FINDS, master=MASTER)
