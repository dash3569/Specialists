"""Traps in the shrine (no tkinter): noticing them, and what can be done about one that was found.

A thief may notice a trap just before the party walks into it, or while searching. Once found, the player chooses: disarm it,
edge past it, or lure somebody into it. One that goes off is used up.
"""
import items
import rules_tables as rules
import wandering
from fight import Hero
from level import WAYS


def armed(cave, spot):
    """The Trap at a square if it can still go off, else None."""
    return None if spot in cave.traps_gone else cave.level.traps.get(spot)


def ahead(cave):
    """The trap in front of the party, if it has been found and is still armed."""
    return armed(cave, cave.ahead()) if cave.ahead() in cave.traps_known else None


def thief(heroes):
    """The best at traps of the thieves on their feet, or None."""
    able = [hero for hero in heroes if Hero(hero).standing and hero.thief_skill("find traps")]
    return max(able, key=lambda hero: hero.thief_skill("find traps"), default=None)


def chance(hero):
    return min(95, hero.thief_skill("find traps") + rules.TRAP_BONUS)


def notice(cave, heroes, spots):
    """Does a thief see one of these traps? Each trap gets one look while walking. Returns (hero, the trap), or None."""
    hero = thief(heroes)
    for spot in spots:
        if hero and armed(cave, spot) and spot not in cave.traps_known and rules.percent(chance(hero)):
            cave.traps_known.add(spot)
            return hero, armed(cave, spot)
    return None


def near(cave):
    """The squares that a search looks at: this one, and two along each way."""
    (x, y) = cave.at
    return [(x + dx * n, y + dy * n) for dx, dy in WAYS for n in (1, 2)]


# ---------- what can be done ----------
def disarm(cave, heroes):
    """Returns (hero, the roll, the chance, "done", "fails" or "sprung", lines of words), or None if nobody can."""
    hero, spot = thief(heroes), cave.ahead()
    if not hero:
        return None
    rolled, needs = rules.roll("1d100"), chance(hero)
    if rolled <= needs:
        cave.traps_gone.add(spot)
        return hero, rolled, needs, "done", []
    if rolled > needs + rules.TRAP_SLIP:
        return hero, rolled, needs, "sprung", spring(cave, heroes, spot, hero)
    return hero, rolled, needs, "fails", []


def careful(heroes):
    """(the clumsiest hero on their feet, what they need on a d20, whether there is a rope)"""
    hero = min((one for one in heroes if Hero(one).standing), key=lambda one: one["abilities"]["DEX"])
    rope = items.count(heroes, "rope") > 0
    return hero, min(19, hero["abilities"]["DEX"] + rules.ROPE_BONUS * rope), rope


def edge_past(cave, heroes):
    """Everybody goes round it, one at a time. The clumsiest decides it. Returns (hero, the roll, what it needed, words)."""
    (hero, needs, _), spot = careful(heroes), cave.ahead()
    rolled = rules.roll("1d20")
    return hero, rolled, needs, [] if rolled <= needs else spring(cave, heroes, spot, hero)


def spring(cave, heroes, spot, who=None):
    """It goes off. who: the one it is for, else whoever walks in front. Some hit everybody. Returns lines of words."""
    trap = cave.level.traps[spot]
    cave.traps_gone.add(spot)
    cave.traps_known.add(spot)
    up = [hero for hero in heroes if Hero(hero).standing]
    words = [trap.sprung]
    for hero in up if trap.all else [who or up[0]]:
        harm, body = rules.roll(trap.damage), Hero(hero)
        saved = rules.roll(rules.SAVE_DIE) >= rules.save_needed(hero["class"], hero["level"], rules.TRAP_SAVE)
        harm = max(1, harm // 2) if saved else harm
        body.wound(harm)
        line = f"{items.first_name(hero)} {'jumps clear of the worst: ' if saved else 'is hit for '}{harm}"
        if not body.standing:
            body.bleeding = False                # there is time to bandage them
            line += " and goes down"
        words.append(line + ".")
    return words


def lure(cave, heroes):
    """Make a little noise and wait. Returns (the Band that came, the Battle with those the trap left standing, words), or None if
    nobody comes."""
    spot = cave.ahead()
    band = wandering.turn_up(cave)
    if not band:
        return None
    trap = cave.level.traps[spot]
    cave.traps_gone.add(spot)
    battle, hurt = wandering.fight(cave, band, heroes), 0
    for piece in list(battle.monsters) if trap.all else battle.monsters[:1]:
        harm = rules.roll(trap.damage) * rules.TRAP_ON_MONSTERS
        hurt += harm
        piece.body.wound(harm)
    fallen = [piece for piece in battle.monsters if not piece.body.standing]
    battle.beaten += fallen
    battle.monsters = [piece for piece in battle.monsters if piece.body.standing]
    battle.scouted = True
    words = f"{band.name[0].upper()}{band.name[1:]} {'comes' if len(band.members) == 1 else 'come'} to see what that was. {trap.sprung} " + (
        "Nobody is left standing." if not battle.monsters else f"{len(fallen)} of them will not get up again. The rest never saw you." if fallen
        else "It only wounds them, but they never saw you.")
    if not battle.monsters:
        battle.turn, battle.winner = "over", "heroes"
    return band, battle, words
