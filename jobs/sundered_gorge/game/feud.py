"""The feud between the Grenn and the Tusks: tricking them into a war (no tkinter).

Two ways to start it, and only one war a game:
- Talk: while the Grenn on the ledge still talk, tell them that the Tusks are coming for them. One try, see lie().
- Proof: the bow-maker's cave holds a quiver of grey Grenn arrows. Leave it beside the Tusks' dead boar, see plant().
The war is fought while the party is back in town: war() takes fighters out of both lairs, for good (Cave.lost).
"""
import rules_tables as rules
import wandering
from creatures import residents
from fight import Monster

GRENN, TUSKS, PEN = "The Grenn Caves", "The Tusk Hall", "the boar's pen"
ARROWS = "grenn arrows"          # the name of the quiver in a Find's items
FOUND = "A quiver of grey-feathered arrows. Everybody in the gorge knows whose those are. You take it along."
# Who falls: (lair, room, how many at most). One of each room's people is always left, and never a leader falls.
FALLEN = ((GRENN, "the sleeping cave", 2), (GRENN, "the captain's hall", 2),
          (TUSKS, "the feasting hall", 1), (TUSKS, "the sleeping pit", 1), (TUSKS, "the warlord's seat", 1))
LEADERS = ("grenn captain", "tusk warlord")


def possible(game):
    """There is still a war to be had."""
    return not game.feud and not {GRENN, TUSKS} & game.broken


def lie_chance(game):
    """How often, in 100, the Grenn believe it. They trust a party they have paid."""
    return min(95, wandering.talk_chance(game.heroes) + (rules.FEUD_TRUST if game.grenn_paid else 0))


def lie(game, cave):
    """Tell the Grenn that the Tusks are coming. Returns (believed, the roll, the chance)."""
    rolled, chance = rules.roll("1d100"), lie_chance(game)
    if rolled <= chance:
        game.feud = "coming"
    else:
        cave.angry = True
    return rolled <= chance, rolled, chance


def can_plant(game, cave):
    room = cave.room()
    return bool(game.arrows and possible(game) and cave.level.name == TUSKS and room and room.name == PEN
                and PEN in cave.beaten)


def plant(game):
    game.arrows, game.feud = False, "coming"


def war(game, lairs):
    """The fight itself, while the party is away. lairs: {name: Level}. Returns a line of words for the news."""
    game.feud, worth = "over", 0
    for name, room, most in FALLEN:
        cave = game.cave_of(lairs[name])
        if room in cave.beaten:
            continue
        people, here = residents(cave.level, room), cave.present(room)
        plain = [n for n in here if people[n][0] not in LEADERS]
        for n in plain[:min(most, len(here) - 1)]:
            cave.lost.add((room, n))
            worth += Monster(people[n][0], cave.easy).xp * rules.FLED_XP
    learned = f" Experience for a clever trick: {game.learn(worth)}." if worth else ""
    return f"All night there were drums in the gorge. The Grenn and the Tusks have been at each other's throats, and both are " \
           f"fewer now.{learned}"
