"""Pieces that several screens share: portraits, the party along the bottom, the key bar, the map of the wilds.

The main screens use the layout of the mock-ups: a big panel (VIEW), a map panel (MAP), a story panel (STORY), four
character cards, and a bar of keys at the bottom.
"""
import theme
from faces import face

VIEW = (10, 10, 838, 526)
MAP = (848, 10, 1146, 300)
STORY = (848, 308, 1146, 526)
CARDS_TOP = 534
KEYS_TOP = 686
GREEN, AMBER, RED = "#5eaa54", "#d6a032", "#ce4234"
MAGIC = "#8fb8f0"


def small(window, x, y, words, colour=theme.TEXT, width=None, size=14):
    window.text(x, y, words, size, colour, theme.MONO, False, width=width)


def draw_face(window, x, y, look, race, char_class):
    """A framed portrait, 84 x 90."""
    window.box(x, y, x + 84, y + 90, theme.EDGE)
    window.box(x + 2, y + 2, x + 82, y + 88, theme.EDGE_DARK)
    name = f"face {race} {char_class} {sorted(look.items())}"
    window.picture(name, face(look, race, char_class), x + 3, y + 3)


def called(name):
    """A weapon's name for the player: "dart (thrown)" is a handful of darts."""
    return name.replace(" (thrown)", "s")


def full_name(weapon):
    """With its magic: "long sword +1"."""
    return called(weapon["name"]) + (f" +{weapon['magic']}" if weapon["magic"] > 0 else "")


def describe(hero):
    return f"{hero['race'].capitalize()} {hero['class']} {hero['level']}"


def draw_cards(window, heroes, active=None, done=(), effects=None, open_sheet=None):
    """The four characters along the bottom. In a fight: whose turn it is, who has finished for this round, and the
    spells working on them, {id: words}. open_sheet(number) is called when a card is clicked."""
    for i, hero in enumerate(heroes):
        x, y = 10 + i * 286, CARDS_TOP
        window.panel(x, y, x + 278, y + 144)
        if open_sheet:
            window.click_area(x, y, x + 278, y + 144, lambda i=i: open_sheet(i))
        if hero is active:
            for edge in ((x, y, x + 278, y + 4), (x, y + 140, x + 278, y + 144), (x, y, x + 4, y + 144),
                         (x + 274, y, x + 278, y + 144)):
                window.box(*edge, theme.GOLD)
        draw_face(window, x + 12, y + 14, hero["look"], hero["race"], hero["class"])
        window.text_to_fit(x + 106, y + 14, hero["name"], 152, 17, theme.DIM if any(hero is one for one in done) else theme.GOLD)
        window.text_to_fit(x + 106, y + 38, describe(hero), 160, 14, theme.DIM, theme.MONO, False)
        health, most = hero["hit_points"], hero["max_hit_points"]
        dead = hero["condition"] == "dead"
        window.text(x + 106, y + 60, "Dead" if dead else f"HP {health}/{most}", 15, RED if dead else theme.TEXT,
                    theme.MONO)
        window.text(x + 204, y + 60, f"AC {hero.armour_class()}", 15, theme.TEXT, theme.MONO)
        window.box(x + 106, y + 84, x + 260, y + 96, "#100c0c")
        part = 0 if dead else max(0, health) / most
        if part:
            window.box(x + 108, y + 86, x + 108 + 150 * part, y + 94, GREEN if part > 0.7 else AMBER if part > 0.3
                       else RED)
        weapon = hero.weapon_in_hand()
        words = full_name(weapon).capitalize() if weapon else "Empty hands"
        if hero.spell_slots()[0]:
            words += f"   Spells {len(hero['spells_prepared'])}"
        window.text_to_fit(x + 16, y + 106, words, 246, 14, theme.TEXT, theme.MONO, False)
        others = [full_name(other) for other in hero["weapons"] if other is not weapon]
        working = (effects or {}).get(hero["id"])
        if working:
            window.text_to_fit(x + 16, y + 122, working, 246, 12, MAGIC, theme.MONO, False)
        elif others:
            more = f", {len(others) - 2} more" if len(others) > 2 else ""
            window.text_to_fit(x + 16, y + 122, f"Also: {', '.join(others[:2])}{more}", 246, 12, theme.DIM, theme.MONO, False)


def draw_keys(window, keys):
    """The bar at the bottom: (("Arrows", "move"), ("M", "map"))"""
    window.panel(10, KEYS_TOP, 1146, KEYS_TOP + 50)
    x, right = 28, 1132
    wide = sum(window.text_width(key, 15, theme.MONO) + window.text_width(words, 14, theme.MONO, False) + 20 for key, words in keys)
    gap = min(22, max(4, (right - x - wide) / max(1, len(keys) - 1)))        # closer together when there are many
    for key, words in keys:
        wide = window.text_width(key, 15, theme.MONO)
        window.box(x, KEYS_TOP + 13, x + wide + 12, KEYS_TOP + 37, theme.KEY_BACK)
        window.text(x + 6, KEYS_TOP + 25, key, 15, theme.KEY_TEXT, theme.MONO, anchor="w")
        x += wide + 20
        window.text(x, KEYS_TOP + 25, words, 14, theme.TEXT, theme.MONO, False, anchor="w")
        x += window.text_width(words, 14, theme.MONO, False) + gap


def draw_story(window, title, words, top=STORY[1], colour=theme.TEXT):
    """The box with words. top: where it starts, for somebody who needs a taller one."""
    window.panel(STORY[0], top, *STORY[2:])
    window.text_to_fit(STORY[0] + 20, top + 12, title, 262, 17, theme.GOLD)
    for size in (14, 13, 12, 11, 10, 9):                # a long story is written smaller
        item = window.text(STORY[0] + 20, top + 42, words, size, colour, theme.MONO, False, width=262)
        box = window.canvas.bbox(item)
        if not box or size == 9 or box[3] <= window.y(STORY[3] - 8):
            break
        window.canvas.delete(item)


PLACES = {"Thornwatch": (43, 226), "Blackwater": (98, 190), "Weeping Wood": (170, 215), "Marsh": (50, 98),
          "The Gorge": (228, 94)}


def draw_wilds(window, party_at):
    """The old paper map of the wilds. party_at: a name from PLACES, marked in red."""
    left, ink = MAP[0], theme.INK
    window.panel(*MAP, theme.PARCHMENT)
    window.text(left + 18, 18, "The Wilds", 22, "#50341e")

    def at(*points):
        return [(left + x, y) for x, y in points]
    river = at((110, 60), (104, 100), (116, 140), (102, 190), (92, 240), (98, 290))
    window.line(river, "#608296", 9, True)
    window.line(river, "#8cacb8", 4, True)
    road = at((46, 236), (76, 214), (104, 196), (140, 182), (172, 150), (206, 124), (226, 106))
    for (x0, y0), (x1, y1) in zip(road, road[1:]):
        for k in range(4):
            x, y = x0 + (x1 - x0) * k / 4, y0 + (y1 - y0) * k / 4
            window.box(x - 2, y - 2, x + 2, y + 2, ink)
    for x0, y0, x1, y1 in ((30, 232, 56, 250), (30, 226, 36, 234), (39, 226, 45, 234), (48, 226, 54, 234)):
        window.box(left + x0 - 1, y0 - 1, left + x1 + 1, y1 + 1, ink)
    for x0, y0, x1, y1 in ((30, 232, 56, 250), (30, 226, 36, 234), (39, 226, 45, 234), (48, 226, 54, 234)):
        window.box(left + x0 + 1, y0 + 1, left + x1 - 1, y1 - 1, "#967048")
    for k in range(9):
        x, y = 142 + k % 3 * 17 + k // 3 * 5, 216 + k // 3 * 14
        window.polygon(at((x, y - 13), (x - 7, y + 3), (x + 7, y + 3)), "#687646", ink)
    for x, y in ((206, 92), (232, 80), (250, 104), (214, 70)):
        window.line(at((x - 13, y + 10), (x, y - 10), (x + 13, y + 10)), ink, 3)
    for k in range(7):
        x, y = 34 + k % 4 * 14, 112 + k // 4 * 14 + k % 2 * 4
        for lean in (-1, 0, 1):
            window.line(at((x + lean * 3, y), (x + lean * 4, y - 9 + 3 * abs(lean))), ink)
    for words, x, y in (("Thornwatch", 9, 254), ("Blackwater", 152, 184), ("Weeping Wood", 140, 256),
                        ("Marsh", 34, 132), ("The Gorge", 212, 126)):
        window.text(left + x, y, words, 12, ink)
    x, y = PLACES[party_at]
    window.polygon(at((x, y - 10), (x - 7, y + 6), (x + 7, y + 6)), "#b02c22", "#ffecc8", 1)
