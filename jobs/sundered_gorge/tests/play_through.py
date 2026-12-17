"""Plays through the warrens from start to end on an invisible 1920 x 1080 screen, and saves pictures to look at.

    python3 jobs/sundered_gorge/tests/play_through.py FOLDER        (FOLDER gets cave, map, town and monster pictures)

Not one of the automatic tests: run it after changing a screen, then look at the pictures. It uses real key presses
and clicks, a real window manager (metacity), and Pillow for the pictures (the game itself never needs Pillow).
Add to PLAY when a new screen is built. No sound comes out, and the owner's home folder is not touched.
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image

sys.dont_write_bytecode = True
GAME = Path(__file__).resolve().parents[1] / "game"
sys.path.insert(0, str(GAME.parents[2]))
import specialists as sp  # noqa: E402

PLAY = '''
import builtins, collections, os, random, subprocess, sys, time
sys.path.insert(0, os.environ["GAME"])
heard = collections.Counter()
builtins._specialists_sound_played = lambda name: heard.update([name])
from title import TitleScreen
from window import Window
random.seed(5)
import rules_tables, saving, wandering
saving.use(os.path.join(os.environ["HOME"], "games"))                 # HOME is a temporary folder here
from warrens import WARRENS
rules_tables.WANDER_UP_TO = 0                                       # nobody wanders by until the script wants it
title = TitleScreen(); w = Window(title); root = w.root

def shot(name):
    root.update(); root.update_idletasks()
    subprocess.run(["xwd", "-root", "-silent", "-out", os.path.join(os.environ["OUT"], name + ".xwd")], check=True)
def wait(seconds):
    end = time.time() + seconds
    while time.time() < end: root.update(); time.sleep(.01)
def keys(*names):
    for name in names:
        w.canvas.focus_force(); w.canvas.event_generate("<KeyPress>", keysym=name); root.update()
        while getattr(w.screen, "coming", None): root.update(); time.sleep(.002)       # a step is being shown
def enabled(name):
    return any(b.name == name and b.enabled for b in w.screen.buttons())
def click(name):
    b = next(b for b in w.screen.buttons() if b.name == name)
    assert b.enabled, name
    w.canvas.event_generate("<Button-1>", x=int(w.x((b.x0 + b.x1) / 2)), y=int(w.y((b.y0 + b.y1) / 2))); root.update()

def painted():
    while w.screen.scene() is None or w.screen.work: root.update(); time.sleep(.01)
    w.redraw()
def lair(number):
    """Straight from the town gate to a lair, and home again when the party walks out of it."""
    w.screen.adventure.place = "The Gorge"; w.redraw(); painted(); click(f"lair {number}"); w.screen.outside = None
rules_tables.ROAD_UP_TO = rules_tables.ROAD_UP_TO_DARK = rules_tables.CAMP_UP_TO = 0
while not title.art: root.update(); time.sleep(.005)
wait(.3)
keys("Return"); shot("0_ready_made"); click("roll")
for job in ("fighter", "cleric", "magic-user", "thief"):
    for tries in range(200):
        w.screen.tumbling = 0; w.redraw()
        race = next((r for r in ("human", "dwarf", "elf", "halfling") if enabled("race " + r)), None)
        if race: click("race " + race)
        if enabled("class " + job): break
        click("roll")
    click("class " + job)
    if job == "magic-user": click("spell sleep"); click("spell shield")
    if job == "magic-user": shot("0_making")
    click("next")
click("easy"); shot("0_party_easy"); click("normal"); shot("0_party"); click("go"); town = w.screen
print("party:", [h["name"] for h in town.adventure.heroes])
keys("c"); shot("13_sheet_fighter"); keys("2"); shot("13_sheet_cleric"); keys("4"); shot("13_sheet_thief")
keys("3"); click("spell shield"); click("weapon 1"); shot("13_sheet_mage"); click("spell sleep"); keys("Escape")
assert w.screen is town
click("inn"); click("gate"); lair(0); cave = w.screen
assert w.sounds.music == "torch"
shot("4_lookout")
keys("Up"); shot("5_gnawers")
keys("Up")                                                          # into the lookout: a fight
fight = w.screen; assert type(fight).__name__ == "FightScreen"; shot("9_fight_starts")
def settle():
    end = time.time() + 20
    while w.screen is fight and (fight.next or fight.battle.turn == "monsters"):
        assert time.time() < end; root.update(); time.sleep(.005)
def square(spot):
    (x, y), half = fight.corner(spot), fight.size * 1.5
    w.canvas.event_generate("<Button-1>", x=int(w.x(x + half)), y=int(w.y(y + half))); root.update()
def play_fight(name):
    """Click on enemies that can be reached, and use Space for the rest."""
    if fight.battle.turn == "start": keys("space"); settle()
    turns = 0; pictures = 0
    if name == "10_lookout":                                        # the fighter starts with the bow
        while fight.battle.active.name != town.adventure.heroes[0]["name"].split()[0]: keys("Tab")
        keys("w"); shot("9_bow"); square(fight.battle.monsters[0].at)
        shot("9_bow_again"); settle()
        b = fight.battle
        if b.turn == "heroes":                                      # turn away from an enemy
            hero, foe = b.active, b.monsters[0]
            hero.at = next(s for s in sorted(b.squares) if not b.standing_at(s) and any(
                b.standing_at(t) is None for t in b.steps_from(s)) and b.ways(hero) is not None)
            foe.at = next(s for s in b.steps_from(hero.at) if not b.standing_at(s)); foe.free = True; w.redraw()
            risky = [s for s, way in b.ways(hero).items() if b.risk(hero, way)]
            shot("9_red_dots")
            if risky: square(risky[0]); shot("9_free_swing")
            settle()
    while fight.battle.turn != "over":
        turns += 1; assert turns < 400
        b, hero = fight.battle, fight.battle.active
        foe = next((m for m in b.monsters if b.way_to(hero, m) is not None), None)
        if pictures == 0 or pictures == 1 and foe and turns > 6: shot(name + ("_first", "_later")[pictures]); pictures += 1
        hits = fight.roll
        if foe: square(foe.at)
        else: hero.last = hero.last or ("attack", b.monsters[0]); keys("space")
        while fight.shown: root.update(); time.sleep(.002)
        if pictures == 2 and fight.roll and fight.roll is not hits and fight.roll[1].hit: shot(name + "_hit"); pictures = 3
        if fight.next: keys("space")
        settle()
    settle(); shot(name + "_over"); return fight.battle.winner
for hero in town.adventure.heroes: hero["hit_points_by_level"] = [60]; hero["max_hit_points"] = hero["hit_points"] = 60
keys("space"); settle()                                             # first run away, one hero after the other
for turns in range(100):
    if fight.battle.turn == "over": break
    b = fight.battle
    if turns == 0: shot("14_ways_out")
    if turns == 1:                                                  # an enemy next to the one who runs
        hero, foe = b.active, b.monsters[0]
        foe.at = next(s for s in b.steps_from(hero.at) if not b.standing_at(s)); foe.free, foe.unaware = True, False
    keys("r")
    if fight.sure: shot("14_run_warning"); keys("r"); shot("14_run_swing")
    settle()
    if turns == 1: shot("14_some_out")
settle(); assert fight.battle.winner == "fled"; shot("14_got_away")
keys("space"); assert w.screen is cave and cave.cave.at == (12, 16); shot("14_back_in_tunnel")
keys("Down"); fight = w.screen; assert type(fight).__name__ == "FightScreen" and len(fight.battle.monsters) == 3
keys("space"); settle()
for foe in fight.battle.monsters: foe.fleeing = True                # and now they run
while fight.battle.turn == "heroes": keys("e")
while fight.battle.turn == "monsters" and not fight.battle.fled: root.update(); time.sleep(.005)
shot("15_monster_runs"); settle()
for foe in fight.battle.monsters: foe.fleeing = False
if fight.battle.turn == "over":
    shot("15_all_ran"); keys("space"); assert w.screen is cave; cave.cave.beaten.clear(); cave.cave.survivors.clear()
    cave.cave.at = (12, 16); cave.cave.facing = 2; cave.stand(); keys("Down"); fight = w.screen
for hero in town.adventure.heroes: hero["hit_points"] = 60
assert play_fight("10_lookout") == "heroes"
keys("space"); assert w.screen is cave and "the lookout" in cave.cave.beaten
shot("16_won"); assert town.adventure.loot and town.adventure.heroes[0]["experience"]
cave.cave.facing = 0; cave.stand(); w.redraw()                      # they came in backwards this time
town.adventure.heroes[0]["hit_points"] = 20
w.canvas.event_generate("<Button-1>", x=int(w.x(400)), y=int(w.y(600))); root.update(); shot("13_sheet_cave"); keys("Escape")
assert w.screen is cave
keys(*["Up"] * 3); shot("1_cave")
keys("Up", "m"); assert w.screen is cave and cave.big_map; shot("2_map"); keys("m")       # one more step is the big den
for at, name in [((21, 9), "6_rats"), ((12, 4), "7_chief"), ((5, 10), "8_nest")]:
    cave.cave.at = at
    cave.cave.look()
    cave.stand()
    cave.look_round(None)
    w.redraw()
    assert w.screen is cave; shot(name)
cave.cave.at = (12, 11); cave.cave.facing = 0; cave.stand(); keys("Up")          # the big den, and lose
fight = w.screen; assert type(fight).__name__ == "FightScreen"
for hero in town.adventure.heroes: hero["hit_points"] = 3
for monster in fight.battle.monsters: monster.body.hp = monster.body.max_hp = 200
keys("space"); settle()                                             # magic first
import spells
b = fight.battle
while b.turn != "over" and not any(p.asleep for p in b.monsters):
    mage = b.heroes[2]; mage.body.character["spells_prepared"] = ["sleep", "magic missile", "shield", "burning hands"]
    if not mage.standing: mage.body.character["hit_points"] = 3; mage.body.bleeding = False
    mage.hurt = False
    if mage.done: keys("e"); settle(); continue
    while b.active is not mage: keys("Tab")
    keys("c"); shot("11_den_spells"); keys("3" if "shield" not in mage.effects else "1")
    if fight.casting:
        spot = max(spells.aims(b, mage, "sleep"), key=lambda s: len(spells.touched(b, mage, "sleep", s)))
        (x, y), half = fight.corner(spot), fight.size * 1.5
        w.canvas.event_generate("<Motion>", x=int(w.x(x + half)), y=int(w.y(y + half))); root.update(); shot("11_den_aim")
        square(spot); shot("11_den_asleep")
    settle()
fight.roll = None
assert play_fight("11_den") == "monsters"
keys("space"); assert w.screen is town and town.adventure.day == 2; shot("12_carried_home")
heroes = town.adventure.heroes
assert all(1 <= hero["hit_points"] < 60 and hero["condition"] == "alive" for hero in heroes)
heroes[0]["condition"], heroes[0]["hit_points"] = "dead", -10; w.redraw()
click("gate"); assert w.screen is town and town.note; shot("16_cannot_go"); keys("Return")
click("beds"); shot("16_rested"); click("chapel"); shot("16_raised"); click("beds")
assert all(hero["hit_points"] == 60 for hero in heroes); day = town.adventure.day
click("gate"); lair(0); cave = w.screen; keys("Down")
assert w.screen is town and town.adventure.day == day + 1 and w.sounds.music is None
click("gate"); lair(0); cave = w.screen; cave.cave.beaten.discard("the chief's den")          # the chief, his hoard, and home
cave.cave.opened.add((12, 5)); cave.cave.at = (12, 5); cave.cave.facing = 0; cave.stand(); keys("Up"); fight = w.screen
keys("space"); settle()
for foe in fight.battle.monsters: foe.body.hp = 1; foe.fleeing = False
assert play_fight("17_chief") == "heroes"; keys("space"); assert w.screen is cave; shot("17_chief_beaten")
cave.cave.at = (20, 7); cave.cave.facing = 0; cave.stand(); keys("Up"); shot("18_jammed")
real = rules_tables.roll; rules_tables.roll = lambda dice: 6
w.canvas.event_generate("<Button-1>", x=int(w.x(140)), y=int(w.y(485))); root.update(); shot("18_holds")
assert cave.cave.jammed_ahead(); rules_tables.roll = lambda dice: 1; rules_tables.WANDER_UP_TO = 1; keys("f"); shot("18_forced")
rules_tables.WANDER_UP_TO = 0; rules_tables.roll = real; assert not cave.cave.jammed_ahead()
cave.cave.at = (10, 12); cave.cave.facing = 1; cave.cave.heard = True; cave.stand()
choices = wandering.choices; wandering.choices = lambda c: [WARRENS.wandering[0]]
keys("Up"); assert cave.band; shot("19_gnawers_come"); keys("f"); fight = w.screen; keys("space"); settle(); shot("19_tunnel_fight")
for foe in fight.battle.monsters: foe.body.hp = 1
assert play_fight("19_wanderers") == "heroes"; keys("space"); assert w.screen is cave; shot("19_won")
wandering.choices = lambda c: [WARRENS.wandering[1]]
cave.cave.at = (12, 13); cave.cave.facing = 0; cave.cave.heard = True; cave.stand(); keys("Up"); shot("19_rats_come")
wandering.hide = lambda: True; keys("h"); assert not cave.band; shot("19_hidden"); wandering.choices = choices
cave.cave.at = (14, 3); cave.cave.facing = 0; cave.refresh(); w.redraw(); shot("20_hoard_seen")
cave.cave.at = (13, 1); cave.cave.facing = 1; cave.stand(); keys("Up"); shot("17_hoard")
cave.cave.at = (21, 12); cave.cave.facing = 2; cave.stand(); w.redraw()                # the junk store
rules_tables.roll = lambda dice: 99 if dice == "1d100" else real(dice); keys("p"); shot("20_lock_holds")
rules_tables.roll = lambda dice: 1; keys("p"); shot("20_lock_opens"); rules_tables.roll = real
assert not cave.cave.locked_ahead(); cave.cave.at = (20, 14); cave.refresh(); w.redraw(); shot("20_junk")
cave.cave.at = (5, 15); cave.cave.facing = 3; cave.cave.heard = False; cave.refresh()
rules_tables.roll = lambda dice: 1; rules_tables.WANDER_UP_TO = 0; keys("s"); shot("20_secret_door"); rules_tables.roll = real
assert (2, 15) in cave.cave.opened; cave.cave.heard = False
import items
items.find(town.adventure.heroes, "potion"); town.adventure.heroes[2]["hit_points"] = 5
keys("c", "3"); shot("20_sheet_items"); click("drink"); shot("20_sheet_drunk"); keys("Escape")
town.adventure.heroes[0]["gold"] = 1234.75
keys("c"); shot("17_sheet"); keys("Escape")
cave.cave.at = (12, 17); cave.cave.facing = 2; cave.stand(); keys("Up"); assert w.screen is town and town.adventure.news
shot("3_town")
click("beds"); shot("21_level_up"); keys("c"); shot("21_sheet_level_2"); keys("Escape")
town.adventure.heroes[1]["hit_points"] = 3
for hero in town.adventure.heroes: hero["gold"] = 100.0
click("smithy"); shot("21_smithy"); click("tab weapons"); w.screen.go_to("buy two-handed sword"); shot("21_weapons")
click("tab sell"); shot("21_sell"); keys("Escape"); assert w.screen is town
click("store"); click("buy flask of oil"); shot("21_store"); keys("Escape"); click("chapel"); shot("21_chapel"); keys("Escape")
# ---- the Grenn caves
for hero in town.adventure.heroes: hero["hit_points"] = hero["max_hit_points"]
click("gate"); shot("22_gate"); lair(1); cave = w.screen; shot("22_grenn_way_in")
keys("Up"); shot("22_scout_button"); keys("Up", "Up"); assert cave.asking; shot("22_ledge_asks"); keys("t"); shot("22_ledge_pays")
assert town.adventure.grenn_paid and not cave.asking
keys("Up", "f"); fight = w.screen; shot("22_ledge_fight"); keys("space"); settle(); shot("22_ledge_runs")
assert play_fight("22_ledge") == "heroes"; keys("space"); assert w.screen is cave; shot("22_ledge_won")
for hero in town.adventure.heroes: hero["hit_points"] = hero["max_hit_points"]
cave.cave.heard = False; cave.cave.at = (20, 9); cave.cave.facing = 3; cave.refresh(); cave.look_round(None); w.redraw(); shot("22_gallery")
keys("m"); shot("22_map"); keys("m")
cave.cave.opened.add((6, 6)); cave.cave.at = (6, 7); cave.cave.facing = 0; cave.refresh(); w.redraw(); shot("22_hall_ahead")
rules_tables.roll = lambda dice: 1 if dice == "1d100" else real(dice); keys("t"); shot("22_scouted"); rules_tables.roll = real
keys("Up", "Up"); fight = w.screen; shot("22_hall_fight"); assert type(fight).__name__ == "FightScreen"; keys("space"); settle()
for foe in fight.battle.monsters: foe.body.hp = min(foe.body.hp, 3)
assert play_fight("22_hall") == "heroes"; keys("space"); shot("22_hall_won")
cave.cave.at = (14, 3); cave.cave.facing = 1; cave.refresh(); w.redraw(); shot("22_strongroom")
# ---- second-level spells
for hero, level in zip(town.adventure.heroes, (4, 4, 4, 4)):
    hero["level"], hero["hit_points_by_level"] = level, [15] * level; hero["max_hit_points"] = hero["hit_points"] = 15 * level
mage, priest = town.adventure.heroes[2], town.adventure.heroes[1]
mage["spells_known"] = [name for name in spells.CHOOSE if rules_tables.SPELLS[name]["class"] == "magic-user"]
for hero in (mage, priest): hero["spells_prepared"] = []; spells.fill(hero, hero["spells_prepared"])
w.show(town); keys("c", "3"); shot("23_sheet_mage_4"); keys("2"); click("spell chant"); shot("23_sheet_cleric_4"); keys("Escape")
town.adventure.back_to_town()
w.show(cave); cave.cave.at = (24, 7); cave.cave.facing = 0; cave.cave.opened.add((24, 6)); cave.refresh(); keys("Up", "Up")
fight = w.screen; assert type(fight).__name__ == "FightScreen"; keys("space"); settle(); b = fight.battle
def magic(number, name, spot=None):
    """Cast with this hero, whatever has happened."""
    piece = b.heroes[number]; character = piece.body.character
    while b.turn != "heroes" or piece.done and not b.active: keys("space"); settle()
    character["spells_prepared"] = [name]; character["hit_points"] = character["max_hit_points"]
    piece.done, piece.hurt, piece.swings = False, False, 0; b.active = piece; b.tied = False
    keys("c", "1")
    if spells.CHOOSE[name]:
        spots = spells.aims(b, piece, name); assert spots, name
        spot = spot or max(sorted(spots), key=lambda s: len(spells.touched(b, piece, name, s)))
        (x, y), half = fight.corner(spot), fight.size * 1.5
        w.canvas.event_generate("<Motion>", x=int(w.x(x + half)), y=int(w.y(y + half))); root.update(); shot("23_aim_" + name.replace(" ", "_"))
        square(spot)
    shot("23_" + name.replace(" ", "_"))
saved = rules_tables.save_needed; rules_tables.save_needed = lambda *a: 99              # nobody resists
for i, foe in enumerate(b.monsters): foe.body.hp = foe.body.max_hp = 99
near = b.heroes[2].at
def gather():
    """The enemies stand together, two squares in front of the mage."""
    free = sorted((s for s in b.squares if not b.standing_at(s) and 2 <= battle_far(s, b.heroes[2].at) <= 3 and b.in_sight(s, b.heroes[2].at)),
                  key=lambda s: s)
    for foe, spot in zip(b.monsters, free): foe.at = spot
from battle import far as battle_far
gather(); magic(2, "mirror image"); gather(); magic(2, "invisibility", b.heroes[3].at if b.heroes[3].at in b.steps_from(b.heroes[2].at) else b.heroes[2].at)
gather(); magic(2, "web"); magic(2, "stinking cloud")
for foe in b.monsters: foe.effects.clear()
magic(1, "chant"); magic(1, "hold person")
for foe in b.monsters: foe.effects.clear()
for hero in b.heroes: hero.body.character["hit_points"] = 60
gather(); magic(2, "haste"); gather(); magic(1, "prayer"); b.heroes[0].effects["hold person"] = 5; magic(1, "dispel magic")
b.heroes[0].effects.pop("hold person", None); gather(); magic(2, "fireball"); gather(); magic(2, "lightning bolt")
b.active, b.active.done, b.active.swings, b.active.hurt = b.heroes[2], False, 0, False
b.heroes[2].body.character["spells_prepared"] = [one for one in spells.CHOOSE if spells.rules.SPELLS[one]["class"] == "magic-user"][:9]
b.heroes[2].done, b.heroes[2].swings, b.heroes[2].hurt = False, 0, False
keys("c"); shot("23_long_list"); keys("Escape")
rules_tables.save_needed = saved
# ---- the Tusk hall
for hero in town.adventure.heroes: hero["hit_points"] = hero["max_hit_points"]
w.show(town); click("gate"); shot("24_gate"); lair(2); cave = w.screen; shot("24_way_in")
keys("Up", "Up"); keys("Up"); shot("24_road")
def stand(at, facing, name):
    cave.cave.at, cave.cave.facing, cave.cave.heard = at, facing, False; cave.refresh(); cave.look_round(None); w.redraw(); shot(name)
stand((13, 13), 0, "24_road_north")
cave.cave.opened |= {(9, 10), (17, 12), (22, 9), (13, 6)}; cave.cave.look()
stand((10, 10), 3, "24_feast_ahead"); stand((17, 12), 1, "24_boar_ahead"); stand((22, 8), 0, "24_pit_ahead"); stand((13, 6), 0, "24_warlord_ahead")
keys("Up"); fight = w.screen; assert type(fight).__name__ == "FightScreen"; keys("space"); settle(); shot("24_warlord_fight")
for foe in fight.battle.monsters: foe.body.hp = min(foe.body.hp, 3)
assert play_fight("24_warlord") == "heroes"; keys("space"); assert w.screen is cave; shot("24_warlord_beaten")
cave.cave.at = (17, 12); cave.cave.facing = 1; cave.stand(); keys("Up"); fight = w.screen; keys("space"); settle(); shot("24_boar_fight")
for foe in fight.battle.monsters: foe.body.hp = 1
assert play_fight("25_boar") == "heroes"; keys("space"); assert w.screen is cave
game = town.adventure; game.broken -= {"The Grenn Caves", "The Tusk Hall"}; game.arrows = True; w.redraw(); shot("25_arrows_button")
keys("l"); assert game.feud == "coming"; shot("25_arrows_left")
grenn = game.caves["The Grenn Caves"]; grenn.beaten.clear(); cave.cave.beaten.clear()
cave.cave.at = (13, 17); cave.cave.facing = 2; cave.stand(); keys("Up"); assert w.screen is town and game.feud == "over"; shot("25_war_news")
game.feud, grenn.angry = None, False; rules_tables.roll = lambda dice: 1 if dice == "1d100" else real(dice)
for hero in game.heroes: hero["hit_points"] = hero["max_hit_points"]
click("gate"); lair(1); cave = w.screen; keys("Up", "Up", "Up"); assert cave.asking; shot("25_lie_button"); keys("l"); shot("25_lie"); rules_tables.roll = real
assert game.feud == "coming" and not cave.asking
# ---- the Coiled Dark
for hero in game.heroes: hero["hit_points"], hero["spells_prepared"] = hero["max_hit_points"], list(game.spells[hero["id"]])
w.show(town); click("gate"); shot("26_gate"); lair(3); cave = w.screen; shot("26_way_in")
keys("q"); shot("26_creeping"); keys("n"); shot("26_noise"); cave.cave.fooled = 0
stand((11, 21), 0, "26_dripping"); cave.cave.noise = 5; stand((3, 13), 1, "26_bone_shelf"); stand((9, 5), 3, "26_crickets_ahead")
cave.cave.at, cave.cave.facing, cave.cave.noise = (1, 12), 0, 7; rules_tables.WYRM_HEARS_STEP = rules_tables.WYRM_HEARS_THIEF = 100
keys("Up"); wait(.5); assert cave.band and cave.band.wander.kind == "cave-wyrm"; shot("26_wyrm_comes")
keys("f"); fight = w.screen; keys("space"); settle(); shot("26_wyrm_tunnel_fight"); w.show(cave)
rules_tables.WYRM_HEARS_STEP, rules_tables.WYRM_HEARS_THIEF = 40, 5; cave.cave.noise = 0
stand((17, 11), 0, "26_coils_ahead"); keys("Up"); fight = w.screen; assert type(fight).__name__ == "FightScreen"; shot("26_wyrm_surprised"); keys("space"); settle(); shot("26_wyrm_fight")
for foe in fight.battle.monsters: foe.body.hp = 1
assert play_fight("26_wyrm") == "heroes"; keys("space"); assert w.screen is cave; shot("26_wyrm_beaten")
w.show(town); w.screen.leaving = False
# ---- the upper shrine
def well():
    for hero in game.heroes: hero["hit_points"], hero["spells_prepared"], hero["condition"] = hero["max_hit_points"], list(game.spells[hero["id"]]), "alive"
well(); click("gate"); lair(4); cave = w.screen; shot("30_way_in"); cave.cave.beaten.add("the porch"); cave.refresh()
percent = rules_tables.percent; rules_tables.percent = lambda chance: True
stand((7, 15), 3, "30_before_trap"); keys("Up"); shot("30_trap_found"); keys("m"); shot("30_trap_map"); keys("m"); real = rules_tables.roll
rules_tables.roll = lambda dice: 99 if dice == "1d100" else real(dice); keys("d"); shot("30_slip"); rules_tables.roll = real; well()
cave.cave.beaten.add("the lantern hall"); cave.cave.opened.update({(8, 3), (18, 3)}); cave.refresh()
stand((8, 3), 3, "30_stairs_door"); keys("Up"); shot("30_stone_found"); keys("l"); shot("30_lured")
if w.screen is not cave: w.show(cave); cave.refresh()
rules_tables.percent = lambda chance: False; stand((19, 3), 1, "30_spear_ahead"); keys("Up"); shot("30_speared"); rules_tables.percent = percent; well(); cave.cave.beaten.discard("the lantern hall"); cave.refresh()
cave.cave.at, cave.cave.facing, cave.cave.visited = (7, 9), 3, set(); cave.stand(); cave.walk("up"); fight = w.screen
wait(.5); fight = w.screen; assert type(fight).__name__ == "FightScreen"; shot("30_chapel"); keys("space"); settle()
for _ in range(40):
    if fight.battle.turn == "heroes" and not fight.next and fight.battle.active.body.character["class"] == "cleric": break
    keys("e") if fight.battle.turn == "heroes" else None; settle()
shot("30_can_turn"); keys("t"); shot("30_turned"); settle(); shot("30_they_run"); w.show(cave)
stand((13, 6), 0, "30_hall"); cave.cave.at, cave.cave.facing = (13, 6), 0; cave.stand(); keys("Up"); shot("30_hall_fight"); w.show(town); w.screen.leaving = False
# ---- talents
well(); click("gate"); lair(4); cave = w.screen; cave.cave.beaten.discard("the bone chapel"); cave.cave.visited.clear(); cave.cave.opened.discard((7, 9)); cave.refresh(); real = rules_tables.roll
stand((8, 9), 3, "34_door"); rules_tables.roll = lambda dice: 5 if dice == "1d100" else real(dice); keys("h"); shot("34_listen"); stand((13, 10), 0, "34_writing")
cave.cave.sensed.clear(); cave.cave.opened.add((7, 9)); cave.refresh(); stand((7, 9), 3, "34_bad_feeling"); keys("t"); shot("34_scouted"); keys("k"); shot("34_pocket"); rules_tables.roll = real; w.show(town); w.screen.leaving = False
# ---- the crypts
from shrine import CRYPTS, FOOT_STAIRS, UPPER_STAIRS
well(); click("gate"); lair(4); cave = w.screen; cave.cave.beaten.update(cave.cave.level.rooms); stand((3, 3), 3, "31_stairs_down")
cave.cave.at = UPPER_STAIRS; cave.refresh(); w.redraw(); shot("31_on_the_stairs"); keys("g"); cave = w.screen; assert cave.cave.level is CRYPTS; shot("31_crypts")
stand((13, 3), 0, "31_stairs_up"); cave.cave.opened.update(CRYPTS.squares("D")); cave.refresh()
stand((13, 5), 2, "31_niches"); stand((5, 5), 0, "31_abbot"); stand((21, 4), 0, "31_knight"); stand((4, 9), 2, "31_merchant"); stand((19, 13), 3, "31_well"); stand((19, 13), 1, "31_candles")
keys("m"); shot("31_map"); keys("m"); cave.cave.at, cave.cave.facing = (19, 13), 3; cave.stand(); keys("Up"); keys("Up"); fight = w.screen; assert type(fight).__name__ == "FightScreen"; keys("space"); settle(); shot("31_prior_fight")
w.show(cave); cave.cave.beaten.update(CRYPTS.rooms); cave.cave.opened.add((8, 16)); cave.refresh(); stand((4, 16), 3, "31_gate_near"); keys("Up", "Left"); shot("31_daylight")
w.show(town); w.screen.leaving = False
# ---- the drowned level
from shrine import DROWNED_LEVEL, LAST_STAIRS, WELL_STAIRS
well(); click("gate"); lair(4); cave = w.screen; cave.window.show(type(cave)(game, CRYPTS, town.come_home, title, None, (WELL_STAIRS, 2, 0))); cave = w.screen
cave.cave.beaten.update(CRYPTS.rooms); cave.refresh(); w.redraw(); keys("g"); cave = w.screen; assert cave.cave.level is DROWNED_LEVEL; shot("32_last_stair")
cave.cave.opened.update(DROWNED_LEVEL.squares("D")); cave.refresh(); stand((12, 3), 2, "32_deep_water"); keys("Up", "Up"); shot("32_too_deep")
stand((6, 3), 3, "32_sluice"); cave.cave.beaten.add("the sluice"); cave.refresh(); stand((3, 3), 3, "32_wheel"); cave.cave.at = (1, 3); cave.refresh(); w.redraw(); shot("32_at_wheel"); keys("g"); shot("32_turned")
stand((18, 3), 1, "32_cages"); stand((12, 6), 2, "32_lake"); keys("Up"); fight = w.screen; assert type(fight).__name__ == "FightScreen"; keys("space"); settle(); shot("32_lake_fight"); w.show(cave)
cave.cave.beaten.add("the black lake"); cave.refresh(); stand((13, 11), 2, None or "32_bell"); cave.cave.traps_gone.add((13, 12)); stand((13, 12), 2, "32_keeper"); keys("Up"); fight = w.screen; assert type(fight).__name__ == "FightScreen"
keeper = next(one for one in fight.battle.monsters if one.body.kind.casts); fight.battle.scouted = False; saves = fight.battle.saves; fight.battle.saves = lambda *a: False; keeper.at = (26, 30)
keys("space")
for _ in range(400):
    if "Stand still" in fight.story[1] and not fight.roll: break
    if fight.battle.turn == "heroes" and not fight.next: keys("e")
    wait(.05)
assert "Stand still" in fight.story[1]; w.redraw(); shot("32_stand_still"); w.show(cave); cave.cave.beaten.add("the last lantern"); cave.refresh(); stand((13, 14), 2, "32_chest")
w.show(town); w.screen.leaving = False
# ---- the wilds
game.place = "Thornwatch"
for hero in game.heroes: hero["hit_points"], hero["spells_prepared"], hero["gold"] = hero["max_hit_points"], list(game.spells[hero["id"]]), 50.0
w.show(town); click("gate"); wild = w.screen; painted(); shot("28_gate"); keys("Return"); painted(); shot("28_toll"); keys("p"); shot("28_paid")
keys("Return"); painted(); shot("28_gorge"); keys("Up"); shot("28_gorge_choice"); click("crack"); shot("36_crack_shut"); game.place = "The Gorge"; wild.come_out(game.enter(CRYPTS)); painted(); shot("28_old_gate")
game.place = "Weeping Wood"; game.hour = 15; wild.arrive(); painted(); shot("28_wood"); click("search"); fight = w.screen; shot("28_spiders"); keys("space"); settle(); shot("28_spiders_fight")
for foe in fight.battle.monsters: foe.body.hp = 1
assert play_fight("28_spiders") == "heroes"; keys("space"); assert w.screen is wild; painted(); shot("28_grave"); click("pray"); shot("28_prayed")
game.place, game.hour = "Marsh", 19; wild.arrive(); painted(); shot("28_marsh")
from level import Wander
click("mound"); cave = w.screen; shot("29_way_in"); keys("Up"); shot("29_sentries"); keys("t"); shot("29_guests")
cave.cave.at, cave.cave.facing = (10, 4), 0; cave.stand(); keys("Up"); shot("29_elder"); keys("t"); shot("29_trade"); click("guide"); shot("29_guide"); keys("Escape"); assert w.screen is cave
cave.cave.at, cave.cave.facing = (17, 9), 1; cave.stand(); keys("Up"); shot("29_store"); keys("p"); shot("29_thieves"); w.show(wild)
wild.band = Wander("wolf", "1", None, "wolf", None, False), 4; wild.face_band(); shot("28_wolves"); wild.band = Wander("deserter", "1", None, "deserter sword", "1", True), 3; wild.face_band(); shot("28_deserters"); keys("f"); keys("space"); settle(); shot("28_night_fight"); w.show(wild); wild.band = None
game.place, game.hour = "Thornwatch", 21; wild.arrive(); painted(); shot("28_gate_shut"); click("bribe"); assert w.screen is town
w.redraw(); shot("27_town"); click("people"); shot("33_people"); keys("Escape"); game.done.update(("clue ink", "letters", "clue hand")); click("people"); shot("33_priest")
import traitor
game.day += 1; click(game.traitor); shot("33_suspect"); rolls = rules_tables.roll; rules_tables.roll = lambda dice: 1 if dice == "1d100" else rolls(dice); click("search"); shot("33_found"); rules_tables.roll = rolls
click("accuse"); shot("33_exposed"); game.broken.add("The Drowned Level"); click("back"); assert type(w.screen).__name__ == "Ending"; painted(); shot("33_ending"); keys("Return"); assert w.screen is town; shot("33_after")
click("export"); shot("27_export"); keys("Return")
click("save"); shot("27_save"); click("3"); keys("Return"); shot("27_saved"); click("1"); assert w.screen.sure == 1; shot("27_replace"); click("back")
keys("Escape"); assert w.screen is title; shot("27_title"); click_title = title.load(); shot("27_load"); click("3")
assert type(w.screen).__name__ == "Thornwatch" and w.screen.adventure is not game and w.screen.adventure.broken == game.broken; shot("27_loaded")
# ---- levels past six
town = w.screen; high = town.adventure
for hero in high.heroes: hero["experience"] = max(hero["experience"], 600000)
while high.ready_to_rise(): high.level_up()
for hero in high.heroes:
    hero["hit_points"] = hero["max_hit_points"]
    if hero["class"] == "magic-user": hero["spells_known"] = [name for name, one in rules_tables.SPELLS.items() if one["class"] == "magic-user"]
keys("c"); sheet = w.screen
for n, hero in enumerate(high.heroes, 1):
    keys(str(n)); shot(f"35_sheet_{hero['class']}")
keys("Escape"); assert w.screen is town
# ---- the rolled cave: one with a wyrm at its end, three floors down
import rolled_cave, wilds, random as dice
from wilds_screen import Wilds
seed = next(n for n in range(5000) if len(plan := rolled_cave.roll(7, n)) == 3 and "cinder-wyrm" in str(plan[-1]))
high.done.add("heroes"); high.rolled = None; high.place, high.hour = wilds.GORGE, 9; out = Wilds(high, town, title); out.came_from = wilds.FORD; w.show(out); out.arrive(); painted()
shot("36_gorge"); first = rolled_cave.roll(7, seed); real_roll = rolled_cave.roll; rolled_cave.roll = lambda *a, **b: first
click("crack"); rolled_cave.roll = real_roll; hole = w.screen; assert hole.cave.level.name == dict(first[0])["name"]; shot("36_way_in")
for n, floor in enumerate(rolled_cave.levels(first), 1):
    hole = w.screen; assert hole.cave.level is floor
    hole.cave.seen.update(floor.squares("ED.TJLS")); hole.cave.visited.update(floor.rooms); hole.cave.opened.update(floor.squares("DJ"))
    for room in list(floor.rooms.values())[1:4]:
        x0, y0, x1, y1 = room.corners; hole.cave.at = (x0 + x1) // 2, y1; hole.cave.facing = 0; hole.refresh(); hole.story = (room.name, room.arrive); w.redraw(); settle(); shot(f"36_floor{n}_{room.name.replace(' ', '_')}")
    keys("m"); settle(); shot(f"36_floor{n}_map"); keys("m")
    if floor.master: break
    down = next(at for at, to in floor.stairs.items() if to[3] == "down"); hole.cave.beaten.update(floor.rooms); hole.cave.at = down; hole.stand(); shot(f"36_floor{n}_stairs"); keys("g"); settle(); assert w.screen is not hole; shot(f"36_floor{n + 1}_arrive")
from battle import ways_out
from fight_screen import FightScreen
room = floor.rooms[floor.master.room]; x0, y0, x1, y1 = room.corners
door = next((x, y) for x in range(x0 - 1, x1 + 2) for y in range(y0 - 1, y1 + 2) if not (x0 <= x <= x1 and y0 <= y <= y1) and (x in range(x0, x1 + 1) or y in range(y0, y1 + 1)) and floor.tile(x, y) != "#")
inner = min(((x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)), key=lambda one: abs(one[0] - door[0]) + abs(one[1] - door[1]))
hole.cave.at = door; hole.cave.facing = [(0, -1), (1, 0), (0, 1), (-1, 0)].index((inner[0] - door[0], inner[1] - door[1])); hole.refresh(); hole.stand(); w.redraw(); root.update(); shot("36_lair"); keys("Up"); settle(); shot("36_master")
assert type(w.screen).__name__ == "FightScreen", type(w.screen); fight = w.screen; keys("space"); settle(); shot("36_fight")
wyrm = next(one for one in fight.battle.monsters if one.body.kind.breath)
for _ in range(60):
    if wyrm.spells_left < 3 or fight.battle.turn == "over": break
    if fight.battle.turn == "heroes" and not fight.next: fight.battle.end(fight.battle.active); fight.carry_on()
    elif fight.next: keys("space")
    settle()
assert wyrm.spells_left < 3; shot("36_breath")
w.show(out); high.broken.discard(floor.name); out.at_crack = False; click("crack"); shot("36_crack_again"); click("other way"); shot("36_give_up"); keys("Escape"); w.show(town); high.place = wilds.TOWN
keys("Escape"); assert w.screen is title; title.new_game(); click("friends"); friends = w.screen
for hero in friends.all[:2]: click(hero["id"])
shot("27_friends"); click("go"); shot("27_friends_party"); w.show(title)
assert w.screen is title
print("sounds played:", dict(heard)); w.close(); print("ALL WELL")
'''


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    number = next(n for n in range(120, 190) if not os.path.exists(f"/tmp/.X11-unix/X{n}"))
    home, started = tempfile.mkdtemp(), []
    env = {"PATH": os.environ["PATH"], "HOME": home, "XDG_RUNTIME_DIR": home, "DISPLAY": f":{number}",
           "PYTHONDONTWRITEBYTECODE": "1", "GAME": str(GAME), "OUT": str(out)}
    quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    try:
        started.append(subprocess.Popen([sp.find_xvfb(), f":{number}", "-screen", "0", "1920x1080x24", "-nolisten", "tcp"],
                                        **quiet))
        time.sleep(1.5)
        started.append(subprocess.Popen(["dbus-run-session", "--", "metacity"], env=env, **quiet))
        time.sleep(2.5)
        done = subprocess.run(["timeout", "360", sys.executable, "-c", PLAY], env=env)
    finally:
        for process in reversed(started):
            process.terminate()
            process.wait()
        shutil.rmtree(home, ignore_errors=True)
    for path in out.glob("*.xwd"):
        data = path.read_bytes()
        head = struct.unpack(">25I", data[:100])
        Image.frombuffer("RGB", (head[4], head[5]), data[head[0] + head[19] * 12:], "raw",
                         "BGRX" if head[11] == 32 else "BGR", head[12], 1).save(path.with_suffix(".png"))
        path.unlink()
    sys.exit(done.returncode)


if __name__ == "__main__":
    main()
