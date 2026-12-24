"""The world of The Bells of Kestrel Hollow: rules numbers, monsters, gear, maps and story. Data only."""

TITLE = "THE BELLS OF KESTREL HOLLOW"
DIRS = [(0, -1), (1, 0), (0, 1), (-1, 0)]      # facing 0 north, 1 east, 2 south, 3 west: (dx, dy)
DIR_NAMES = ["North", "East", "South", "West"]
START_GOLD = 60
INN_PRICE = 5
XP_FOR_LEVEL = [0, 0, 120, 320, 650, 1100, 1700]   # XP_FOR_LEVEL[3] is the experience needed for level 3
MAX_LEVEL = 6

# hp: at level 1; hp_level: more each level; attack grows by 1 a level; move: battle squares a turn
CLASSES = {
    "Warden": {"hp": 16, "hp_level": 8, "attack": 3, "guard": 11, "move": 4, "breath": 0,
               "weapon": "Militia axe", "armour": "Quilted coat", "text": "Shield-bearer. Tough, stands in front."},
    "Thornblade": {"hp": 12, "hp_level": 6, "attack": 4, "guard": 12, "move": 6, "breath": 0,
                   "weapon": "Hooked knife", "armour": "Quilted coat", "text": "Quick knife-fighter. Moves far, strikes true."},
    "Bellwright": {"hp": 12, "hp_level": 6, "attack": 2, "guard": 11, "move": 4, "breath": 6,
                   "weapon": "Striker mallet", "armour": "Quilted coat", "text": "Heals and protects with a hand bell."},
    "Lampwright": {"hp": 9, "hp_level": 5, "attack": 1, "guard": 11, "move": 4, "breath": 7,
                   "weapon": "Lamp pole", "armour": "Work smock", "text": "Throws fire and light from a lantern."},
}
STATS = ["Might", "Grace", "Wits", "Heart"]       # bonus = (score - 10) // 2
# Might: attack and weapon damage. Grace: guard. Wits: added to every spell's dice. Heart: hp each level.

READY_PARTY = [
    {"name": "Oda Varn", "job": "Warden", "stats": {"Might": 16, "Grace": 11, "Wits": 9, "Heart": 15}},
    {"name": "Fenn Sallow", "job": "Thornblade", "stats": {"Might": 14, "Grace": 16, "Wits": 11, "Heart": 12}},
    {"name": "Brother Tam", "job": "Bellwright", "stats": {"Might": 12, "Grace": 11, "Wits": 16, "Heart": 13}},
    {"name": "Isket Rue", "job": "Lampwright", "stats": {"Might": 9, "Grace": 14, "Wits": 17, "Heart": 11}},
]

# kind weapon: damage dice, reach in squares; kind armour: guard bonus; kind potion: heals its dice
ITEMS = {
    "Militia axe": {"kind": "weapon", "damage": "1d8", "reach": 1, "price": 15, "jobs": ["Warden"]},
    "Tower hammer": {"kind": "weapon", "damage": "2d6", "reach": 1, "price": 90, "jobs": ["Warden"]},
    "Hooked knife": {"kind": "weapon", "damage": "1d6", "reach": 1, "price": 10, "jobs": ["Thornblade"]},
    "Twin sickles": {"kind": "weapon", "damage": "2d5", "reach": 1, "price": 85, "jobs": ["Thornblade"]},
    "Striker mallet": {"kind": "weapon", "damage": "1d6", "reach": 1, "price": 10, "jobs": ["Bellwright"]},
    "Bronze striker": {"kind": "weapon", "damage": "1d10", "reach": 1, "price": 70, "jobs": ["Bellwright"]},
    "Lamp pole": {"kind": "weapon", "damage": "1d4", "reach": 2, "price": 8, "jobs": ["Lampwright"]},
    "Coil thrower": {"kind": "weapon", "damage": "1d8", "reach": 5, "price": 80, "jobs": ["Lampwright"]},
    "Work smock": {"kind": "armour", "guard": 0, "price": 4, "jobs": ["Lampwright", "Bellwright", "Thornblade", "Warden"]},
    "Quilted coat": {"kind": "armour", "guard": 1, "price": 15, "jobs": ["Lampwright", "Bellwright", "Thornblade", "Warden"]},
    "Scaled jack": {"kind": "armour", "guard": 3, "price": 60, "jobs": ["Bellwright", "Thornblade", "Warden"]},
    "Bellmetal plate": {"kind": "armour", "guard": 5, "price": 150, "jobs": ["Warden", "Bellwright"]},
    "Honey tonic": {"kind": "potion", "heal": "2d6+2", "price": 12, "jobs": []},
}
SHOP_STOCK = ["Honey tonic", "Quilted coat", "Scaled jack", "Bellmetal plate", "Tower hammer", "Twin sickles",
              "Bronze striker", "Coil thrower"]

# kind heal: one friend; guard: +2 guard for all friends this battle; ring: every enemy within `area` of the caster;
# bolt: one enemy; blast: every enemy within `area` of the target square; stun: one enemy misses 2 turns
SPELLS = {
    "Mending Chime": {"job": "Bellwright", "level": 1, "cost": 2, "kind": "heal", "range": 5, "area": 0, "dice": "2d6"},
    "Steady Note": {"job": "Bellwright", "level": 1, "cost": 2, "kind": "guard", "range": 0, "area": 0, "dice": ""},
    "Bright Toll": {"job": "Bellwright", "level": 3, "cost": 4, "kind": "ring", "range": 0, "area": 2, "dice": "2d6"},
    "Spark": {"job": "Lampwright", "level": 1, "cost": 1, "kind": "bolt", "range": 6, "area": 0, "dice": "1d8"},
    "Dazzle": {"job": "Lampwright", "level": 1, "cost": 2, "kind": "stun", "range": 5, "area": 0, "dice": ""},
    "Flare": {"job": "Lampwright", "level": 2, "cost": 4, "kind": "blast", "range": 6, "area": 1, "dice": "3d6"},
}

# every key is also the picture's name in art.draw_figure
MONSTERS = {
    "muffling": {"name": "Muffling", "hp": 8, "attack": 4, "guard": 10, "damage": "1d5", "move": 4, "reach": 1, "xp": 14, "gold": 4},
    "reedjack": {"name": "Reedjack", "hp": 11, "attack": 5, "guard": 12, "damage": "1d6", "move": 5, "reach": 2, "xp": 22, "gold": 6},
    "inkhound": {"name": "Inkhound", "hp": 16, "attack": 6, "guard": 12, "damage": "1d8", "move": 6, "reach": 1, "xp": 32, "gold": 5},
    "glasswing": {"name": "Glasswing", "hp": 14, "attack": 7, "guard": 14, "damage": "1d6+1", "move": 5, "reach": 4, "xp": 38, "gold": 9},
    "tin_sentry": {"name": "Tin Sentry", "hp": 30, "attack": 7, "guard": 15, "damage": "1d10", "move": 3, "reach": 1, "xp": 55, "gold": 14},
    "vatmother": {"name": "The Vatmother", "hp": 54, "attack": 7, "guard": 12, "damage": "1d10+1", "move": 3, "reach": 2, "xp": 160, "gold": 60},
    "prism_stag": {"name": "The Prism Stag", "hp": 76, "attack": 9, "guard": 14, "damage": "2d6", "move": 6, "reach": 1, "xp": 260, "gold": 90},
    "hushwarden": {"name": "The Hushwarden", "hp": 118, "attack": 10, "guard": 16, "damage": "2d6+2", "move": 4, "reach": 3, "xp": 600, "gold": 0},
}

# Map letters: # wall, . floor, + door, E way out, C chest, T something to read, m monsters waiting, X the lair's master
PLACES = {
    "tannery": {
        "name": "The Drowned Tannery", "needs": [], "piece": "Tongue", "chance": 0.03, "chest_gold": 30,
        "text": "Half sunk in the mill pond. Something stirs the old vats at night.",
        "map": ["################",
                "#E...#...C#...T#",
                "####.#.####.##.#",
                "#C.#.+...m..##.#",
                "#.##.#####.###.#",
                "#.+..m...#.....#",
                "#.##.###.####+##",
                "#....#T#...#...#",
                "#.####.###.+.m.#",
                "#.#C.+...#.#...#",
                "#...##.m...#..X#",
                "################"],
        "notes": ["Chalk on the wall: 'She took the Tongue down with her. She hums to it.'",
                  "A tanner's ledger. The last page only says: quiet, quiet, quiet."],
        "groups": [["muffling", "muffling"], ["muffling", "muffling", "muffling"], ["reedjack", "muffling"]],
        "boss": ["vatmother", "muffling", "muffling"]},
    "orchard": {
        "name": "The Glass Orchard", "needs": [], "piece": "Yoke", "chance": 0.035, "chest_gold": 50,
        "text": "Lightning turned every tree to glass. Harder than the tannery.",
        "map": ["################",
                "#C..m.....#...T#",
                "#.###.###.#.##.#",
                "#.#T..#C#.+.#..#",
                "#.#.###.#.#.#.##",
                "#...#...m...#..#",
                "###.#.#####.##.#",
                "#E..+.#X..#..m.#",
                "#.###.##.m####.#",
                "#.#C..##.#C...T#",
                "#.....m+..##.###",
                "################"],
        "notes": ["Names are scratched into a glass trunk. The newest one is still warm.",
                  "A picker's sign: 'Do not sing under the trees. The Stag comes to songs.'",
                  "Every fruit holds a tiny frozen sound. One of them is a laugh."],
        "groups": [["reedjack", "reedjack"], ["glasswing", "reedjack"], ["inkhound", "inkhound"], ["glasswing", "glasswing"]],
        "boss": ["prism_stag", "glasswing", "glasswing"]},
    "observatory": {
        "name": "The Shut Observatory", "needs": ["Tongue", "Yoke"], "piece": "Rim", "chance": 0.04, "chest_gold": 80,
        "text": "Its dome has not opened in ninety years. The silence starts here.",
        "map": ["################",
                "#T..m.....+...C#",
                "#.######.####.##",
                "#.#C...#.#.m..T#",
                "#.####.#.#.###.#",
                "#.m....+...#C#.#",
                "#.##.#####.#.#.#",
                "#.#..#X..#.+...#",
                "#.#.##.m.#.###.#",
                "#.+..#+###...m.#",
                "#E#C.......#...#",
                "################"],
        "notes": ["The astronomer's diary: 'The stars make a noise. I only wanted it to stop.'",
                  "A brass plate: 'What was rung cannot be unrung.' Someone has tried to file it away."],
        "groups": [["inkhound", "inkhound", "inkhound"], ["tin_sentry", "glasswing"], ["tin_sentry", "inkhound"]],
        "boss": ["hushwarden", "tin_sentry", "inkhound", "inkhound"]},
}

INTRO = ["For three hundred years the Great Bell of Kestrel Hollow kept the Hush away:",
         "a grey fog that eats sound first, and then the people who made it.",
         "Last winter the bell was broken in the night and its three pieces carried off.",
         "The fog is at the garden walls. You four are the only ones who answered."]
RUMOURS = ["Mufflings are cowards alone. They are never alone.",
           "Take the tannery first. The orchard has buried better folk than you.",
           "A Lampwright who can throw a Flare is worth two axes, if nobody stands too close.",
           "The Stag of the orchard was a real stag once. It still looks for its herd.",
           "Tin Sentries are slow. My gran outwalked one with a goose under each arm.",
           "Rest here before a lair's master. It costs less than a funeral."]
ENDING = ["The Tongue, the Yoke and the Rim are one bell again.",
          "You ring it at dawn. The Hush tears like wet paper,",
          "and the first sound anybody hears is a dog, very far away, barking at nothing.",
          "Kestrel Hollow has its voice back. Thank you for playing."]
