"""The cleric turns the risen dead (no tkinter). Once in a fight for each cleric, instead of an attack."""
import rules_tables as rules
from battle import far
from fight import Harm


def why_not(battle, piece):
    """None if this hero can do it now, else the reason."""
    if piece.body.character["class"] != "cleric":
        return f"Only a cleric can do that. {piece.name} isn't one."
    if not any(foe.body.kind.undead for foe in battle.monsters):
        return "There are no risen dead here. Nobody else is impressed."
    if piece.prayed:
        return f"{piece.name} has tried already. It works once in a fight, or not at all."
    return f"{piece.name} has already attacked." if piece.swings else None


def turn(battle, piece):
    """Hold up the holy sign. The weakest go first, then the nearest. Returns what happened."""
    piece.prayed = True
    battle.stop_chanting(piece)
    numbers = rules.TURN_UNDEAD[min(piece.body.character["level"], max(rules.TURN_UNDEAD))]
    foes = sorted((foe for foe in battle.monsters if foe.body.kind.undead and not battle.falling(foe)),
                  key=lambda foe: (foe.body.kind.undead, far(foe.at, piece.at)))
    die, many = rules.roll("1d20"), {"turned": rules.roll("2d6"), "gone": rules.roll("1d6+6")}
    gone, turned, rolled = [], [], False
    for foe in foes:
        needs = numbers[foe.body.kind.undead - 1] if foe.body.kind.undead <= len(numbers) else None
        if needs == "D" and len(gone) < many["gone"]:
            gone.append(foe)
        elif needs is not None and needs != "D" and len(turned) < many["turned"]:
            rolled = rolled or needs != "T"
            if needs == "T" or die >= needs:
                turned.append(foe)
    rounds = rules.roll("3d4")
    for foe in turned:
        foe.effects["turned"], foe.fleeing, foe.done = rounds + 1, True, foe.done
    words = f"{piece.name} holds up the holy sign. " + (f"Rolled {die}. " if rolled else "")
    if gone:
        words += f"{'One falls' if len(gone) == 1 else f'{len(gone)} of them fall'} to dust! "
    if turned:
        words += f"{'One turns' if len(turned) == 1 else f'{len(turned)} of them turn'} away from the light, for {rounds} rounds."
    if not gone and not turned:
        words += "The dead come on."
    battle.log.append(f"{piece.name} turns the dead: {len(gone) + len(turned)}.")
    piece.swings, piece.steps, piece.last = 1, 0, ("end", None)
    if gone:
        battle.harm([Harm(foe.body, foe.body.hp) for foe in gone])
    battle.finish(piece)
    return words
