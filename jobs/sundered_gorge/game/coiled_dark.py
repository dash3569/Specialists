"""The Coiled Dark: the fourth lair (no tkinter). See level.py for what the letters mean.

A maze of rings inside rings, coiled up like the thing that lives in it. The wyrm is blind and hunts by sound: see `hunter` in level.py and
wandering.py. Creeping along (Q) keeps it asleep, and a party that comes to its coils quietly takes it by surprise. The long
way round is open to everybody. A thief's way: the locked door of the old camp, with a secret door from there towards the coils.
"""
from level import Find, Group, Level, Master, Room, Thing, Wander

#        0         1         2
#        01234567890123456789012345678
ROWS = ("#############################",     # 0
        "#...........................#",     # 1
        "#.##################.######.#",     # 2
        "#.#......####.............#.#",     # 3   the cricket cave
        "#.#......####.###########.#.#",     # 4
        "#.#...........#.......###.#.#",     # 5   the wyrm's coils
        "#.#......####.#.......###.#.#",     # 6
        "#........####.#.......###.#.#",     # 7
        "#.###########.#.......S.#.#.#",     # 8
        "#.#...........#.......#.#.#.#",     # 9
        "#.#.#########.#.......#.#.#.#",     # 10
        "#.#.#########.###.#####.#...#",     # 11
        "#.#.#.......#.###.#...#.#.#.#",     # 12  the bone shelf
        "#.#.........#.....#...#.#.#.#",     # 13                     the old camp
        "#.#.#.......#######.....#.#.#",     # 14
        "#.#.#.......#######...###.#.#",     # 15
        "#.#.#################L###.#.#",     # 16
        "#.#.......................#.#",     # 17
        "#.#########.###############.#",     # 18
        "#.........#.#...............#",     # 19
        "#########.#.#.###############",     # 20
        "########......###############",     # 21  the dripping hall
        "########......###############",     # 22
        "########......###############",     # 23
        "###########E#################",     # 24
        "#############################")     # 25

ROOMS = (
    Room("the dripping hall", (8, 21, 13, 23),
         "Drops fall from far above, each one as loud as a footstep. Then you notice how loud your footsteps are.\n\nQ: creep "
         "along, slow and quiet."),
    Room("the cricket cave", (3, 3, 8, 7),
         "Pale things cling to the walls, all legs and feelers. They have no eyes. As one, they turn towards you."),
    Room("the bone shelf", (5, 12, 11, 15),
         "Bones, licked clean and sorted by length. Something down here has a great deal of time."),
    Room("the old camp", (19, 12, 21, 15),
         "A bedroll, a cold lamp, and a door wedged shut from the inside. On the wall somebody scratched: IT CAN'T SEE. IT HEARS."),
    Room("the wyrm's coils", (15, 5, 21, 10),
         "The floor is smooth as glass, and it goes up and down, slowly. It isn't the floor. A white head without eyes comes up "
         "out of the dark, and listens."),
)
GROUPS = (
    Group("the cricket cave", "cave cricket", 4),
    Group("the wyrm's coils", "cave-wyrm", 1),
)
WANDERING = (Wander("cave cricket", "1d3", None, "cricket", None, False),
             Wander("giant rat", "1d4+1", None, "rat", None, False))
HUNTER = Wander("cave-wyrm", "1d1", "the wyrm's coils", None, None, False)
THINGS = (
    Thing((5, 15), "bones", "A row of skulls, from smallest to largest. There is a gap in the row, about your size."),
    Thing((20, 12), "journal", "The last page of a journal: \"Third night. If I throw a stone, it follows the stone. If I could throw "
                               "my voice I might yet see the sun.\""),
)
FINDS = (
    Find("the cricket cave", "Something shines under the droppings", "2d100+50", "coins", (3.5, 6.5)),
    Find((5, 15), "Among the bones, rings and buckles", "2d100+100", "junk", (5.5, 15.4), ("potion",)),
    Find((20, 12), "The old adventurer's pack", "1d100+100", "pack", (20.5, 12.4), ("scroll 2", "potion", "potion")),
    Find("the wyrm's coils", "The gear of an old adventurer, all that the wyrm couldn't swallow", "3d100+300", "hoard", (20.6, 5.6), ("blade", "armour")),
)
MASTER = Master("the wyrm's coils", 5, "The wyrm is gone, and for the first time it is really quiet down here.")

COILED_DARK = Level("The Coiled Dark", ROWS, 0, ROOMS, GROUPS, THINGS, (), WANDERING, finds=FINDS, master=MASTER, roof=1.5,
                    stone=(88, 116, 118), hunter=HUNTER,
                    hello="The tunnel goes down, and round, and down. Nobody wants to be the first to speak.",
                    tunnels="The walls are smooth, as if something had been polishing them for years by squeezing past.")
