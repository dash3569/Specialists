"""The Shrine of the Drowned Lantern (no tkinter): the last and hardest lair, three levels deep. See level.py for the letters.

The upper shrine: the cult's halls. Here are the first traps of the adventure. From the porch, the straight way goes through the
nave; a side passage (with a trap) reaches the bone chapel, where a secret door comes out beside the stairs.
"""
from level import Find, Group, Level, Master, Room, Thing, Trap, Wander

#        0         1         2
#        012345678901234567890123456
UPPER = ("###########################",     # 0
         "#########.........#########",     # 1   the lantern hall
         "#....####.........###.....#",     # 2   the stairs, the reading room
         "#....D.TD.........D.T.....#",     # 3
         "#....####.........###.....#",     # 4
         "###.#####.........###.....#",     # 5
         "###.#########D#########D###",     # 6
         "###S#########.#########.###",     # 7
         "##.....#...........##.....#",     # 8   the bone chapel, the nave, the sleeping cells
         "##.....D...........D......#",     # 9
         "##.....#...........##.....#",     # 10
         "##.....#...........##.....#",     # 11
         "####.########D#############",     # 12
         "####.########.#############",     # 13
         "####.#####.......####...###",     # 14  the porch, the wax store
         "####..T..........S.T....###",     # 15
         "##########.......####...###",     # 16
         "#############E#############",     # 17
         "###########################")     # 18

PORCH, NAVE, CHAPEL, CELLS, HALL, READING, STAIRS, WAX = (
    "the porch", "the nave", "the bone chapel", "the sleeping cells", "the lantern hall", "the reading room", "the stairs", "the wax store")
ROOMS = (
    Room(PORCH, (10, 14, 16, 16),
         "Wet footprints on old marble, all of them going in. Three robed figures put down their buckets, and pick up iron."),
    Room(NAVE, (8, 8, 18, 11),
         "Pillars like drowned trees. A row of people kneels with their backs to you. Two of them have no flesh on their hands."),
    Room(CHAPEL, (2, 8, 6, 11),
         "Shelves of bones, sorted and labelled. Then a label moves. They climb down one by one, and are in no hurry."),
    Room(CELLS, (21, 8, 25, 11),
         "Straw beds, and a damp robe on every hook. Acolytes sit up and blink at the torch. \"You are not the relief,\" says one."),
    Room(HALL, (9, 1, 17, 5),
         "An iron lantern as big as a cart hangs on a chain, burning green. Under it stands a tall man with a ring of keys. "
         "\"The tide takes everybody,\" he says. \"You are early.\""),
    Room(READING, (21, 2, 25, 5),
         "Books swollen with water, chained to their desks. The ink has run, and it has run uphill."),
    Room(STAIRS, (1, 2, 4, 4),
         "Broad steps go down into the dark, worn hollow in the middle. The air that comes up smells of dust and old flowers."),
    Room(WAX, (21, 14, 23, 16),
         "A hidden store: candles in boxes, and under the candles what the candles are paid with."),
)
GROUPS = (Group(PORCH, "acolyte", 2), Group(PORCH, "lantern guard", 1), Group(NAVE, "acolyte", 2), Group(NAVE, "risen guard", 4),
          Group(CHAPEL, "risen", 8), Group(CELLS, "acolyte", 6), Group(HALL, "acolyte", 2), Group(HALL, "lantern guard", 4),
          Group(HALL, "shrine warden", 1))
PEOPLE = {
    PORCH: (("acolyte", 11.6, 14.6), ("lantern guard", 13.5, 14.4), ("acolyte hook", 15.4, 14.6)),
    NAVE: (("acolyte", 11.5, 8.6), ("risen guard", 12.6, 8.9), ("risen guard", 14.4, 8.9), ("acolyte hook", 15.5, 8.6),
           ("risen guard", 10.5, 9.3), ("risen guard", 16.5, 9.3)),
    CHAPEL: (("risen", 3.5, 8.5), ("risen", 5.5, 8.6), ("risen", 2.6, 9.4), ("risen", 4.5, 9.5), ("risen", 2.6, 10.7), ("risen", 5.4, 10.7),
             ("risen", 4.4, 8.4), ("risen", 3.6, 10.4)),
    CELLS: (("acolyte", 22.5, 8.6), ("acolyte hook", 24.5, 8.5), ("acolyte", 23.6, 10.6), ("acolyte hook", 25.3, 10.4),
            ("acolyte", 23.4, 8.9), ("acolyte", 25.2, 9.3)),
    HALL: (("acolyte", 10.6, 2.4), ("lantern guard", 12, 2.7), ("shrine warden", 13.5, 2.0), ("lantern guard", 15, 2.7),
           ("acolyte hook", 16.4, 2.4), ("lantern guard", 11.2, 3.6), ("lantern guard", 15.8, 3.6)),
}
WANDERING = (Wander("acolyte", "1d3", CELLS, None, "2d6", True), Wander("risen", "1d4", CHAPEL, None, None, False),
             Wander("giant rat", "1d6", None, "rat", None, False))
TRAPS = (
    Trap((6, 15), "a tripwire", "A wet cord, at the height of a shin. It goes up the wall to a net full of stones.",
         "A net opens, and stones come down on everybody!", "2d6", True),
    Trap((7, 3), "a pressing stone", "One flagstone is cleaner than the rest. There are small round holes in the wall beside it.",
         "The stone clicks, and darts fly out of the wall!", "2d6"),
    Trap((20, 3), "a spear trap", "The carved fish in the wall has no teeth. It has a spear.",
         "The stone fish spits out a spear!", "2d8"),
    Trap((19, 15), "a jar on a string", "A jar is balanced over the passage, and it is smoking a little.",
         "The jar bursts, and burning oil splashes over everybody!", "2d6", True),
)
THINGS = (
    Thing((24, 3), "books", "The desks stand in rows, like in a school. On the last one somebody has scratched: I WANT TO GO HOME."),
    Thing((13, 3), "lantern", "The lantern is full of water, and the flame burns at the bottom of it."),
)
FINDS = (
    Find(PORCH, "The poor box", "4d10+20", "coins", (16.4, 14.5)),
    Find(NAVE, "Offerings, in a font", "2d100+50", "coins", (17.6, 8.4)),
    Find(CHAPEL, "Rings on the fingers of the risen", "2d100+60", "ring", (6.4, 8.5)),
    Find(CELLS, "What the acolytes brought with them", "1d100+60", "pack", (21.5, 8.5), ("potion", "potion")),
    Find(HALL, "The warden's strongbox", "2d100+300", "chest", (16.5, 1.5), ("scroll 3", "potion")),
    Find(READING, "A dry page between wet ones", None, "pack", (25.4, 2.5), ("scroll 2",)),
    Find((22, 15), "The candle money", "3d100+250", "hoard", (22.5, 15.5), ("potion", "potion")),
)

UPPER_SHRINE = Level(
    "The Drowned Lantern", UPPER, 0, ROOMS, GROUPS, THINGS, TRAPS, WANDERING, finds=FINDS,
    master=Master(HALL, 5, "The warden is beaten, and the halls of the cult are quiet."), roof=1.6, stone=(104, 132, 126), people=PEOPLE,
    hello="The doors stand open. Water runs down the steps, out of a shrine on top of a mountain. Mind your feet: these people set traps.",
    tunnels="Dressed stone, slick with water. Green light moves on the roof, as if you walked under a river.")
