"""Checks that Godot games are tested properly: good ones pass, and each kind of fault is caught.

    python -X utf8 tests/test_godot.py          (needs Godot; no AI model is used; about a minute)
"""
import json
import re
import shutil
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HOME), str(HOME / "tools")]
import godot_kit as kit  # noqa: E402
import soundkit  # noqa: E402

try:
    kit.find_godot()
except kit.GodotMissing as missing:          # such as GitHub's test computer
    raise unittest.SkipTest(str(missing))

BALL = '''extends Node2D

var speed := 220.0


func _process(delta: float) -> void:
	position.y += speed * delta


func _draw() -> void:
	draw_circle(Vector2.ZERO, 12.0, Color("#facc15"))
'''

MAIN = '''extends Node2D

const Ball = preload("res://ball.gd")

var score := 0
var misses := 0
var over := false
var paddle_x := 480.0
var ball: Node2D
var label: Label


func _ready() -> void:
	label = Label.new()
	label.position = Vector2(16, 12)
	add_child(label)
	new_ball()
	show_score()


func new_ball() -> void:
	if is_instance_valid(ball):
		ball.queue_free()
	ball = Ball.new()
	ball.speed = 500.0 + score * 20.0
	ball.position = Vector2(randf_range(40, 920), 0)
	add_child(ball)


func show_score() -> void:
	label.text = "Score: %d   Misses: %d" % [score, misses]
	if over:
		label.text += "   Game over: press R"


func _process(delta: float) -> void:
	if over:
		if Input.is_action_just_pressed("restart"):
			score = 0
			misses = 0
			over = false
			new_ball()
			show_score()
		return
	paddle_x = clampf(paddle_x + Input.get_axis("move_left", "move_right") * 600.0 * delta, 60, 900)
	if ball.position.y > 590.0 and absf(ball.position.x - paddle_x) < 70.0:
		score += 1
		Sounds.play("catch")
		new_ball()
		show_score()
	elif ball.position.y > 640.0:
		misses += 1
		Sounds.play("miss")
		over = misses >= 3
		if not over:
			new_ball()
		show_score()
	queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(0, 0, 960, 640), Color("#101828"))
	draw_rect(Rect2(paddle_x - 60, 600, 120, 14), Color("#38bdf8"))
'''


def swap(old, new, source=MAIN):
    assert source.count(old) == 1, old
    return source.replace(old, new)


def game(**changed):
    return {"main.gd": MAIN, "ball.gd": BALL, **{f"{k}.gd": v for k, v in changed.items()}}


SCRIPT = "extends Node2D\n\n\nfunc _ready() -> void:\n"


def rules_game():
    """A game made of the example code in rules/godot_games.md, so the examples are known to work."""
    rules = (HOME / "rules" / "godot_games.md").read_text(encoding="utf-8")
    enemy, using, saving, explosion, pieces = [re.sub(rf"^{indent}", "", code, flags=re.M)
                            for indent, code in re.findall(r"^( +)```gdscript\n(.*?)^ +```", rules, re.S | re.M)]
    main = "extends Node2D\n\nconst Explosion = preload(\"res://explosion.gd\")\n" + using + saving + pieces + '''
var paused := false
var spawn_time := 0.0
var missed := 0
var shots := 0
var label: Label
var player: Node2D


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	label = Label.new()
	add_child(label)
	save_high_score(load_high_score() + 7)
	label.text = "High score %d" % load_high_score()
	player = Enemy.new()
	player.speed = 0.0
	player.position = Vector2(480, 500)
	add_child(player)
	print("HITS: ", ball_hits_box(Vector2(5, -3), 4.0, Rect2(0, 0, 10, 10)), ball_hits_box(Vector2(5, -5), 4.0, Rect2(0, 0, 10, 10)))


func _on_enemy_reached_bottom() -> void:
	missed += 1


func _process(delta: float) -> void:
	if Input.is_action_just_pressed("pause"):
		paused = not paused
		get_tree().paused = paused
	if paused:
		return
	move_player(player, delta)
	shake_screen(delta)
	if may_fire(delta):
		shots += 1
		label.text = "High score 7, shots %d" % shots
		shake = 8.0
		var bang = Explosion.new()
		bang.position = player.position
		add_child(bang)
	spawn_time -= delta
	if spawn_time <= 0.0:
		spawn_time = 0.5
		add_enemy()
		enemies[-1].process_mode = Node.PROCESS_MODE_PAUSABLE
'''
    return {"main.gd": main, "enemy.gd": enemy, "explosion.gd": explosion}


RUN = {      # name: (files, should pass, words the result must have)
    "good": (game(), True, "no errors"),
    "rules_examples": (rules_game(), True, "High score 7"),
    "crash": (game(main=swap("score += 1\n", "score += 1\n").replace("\tqueue_redraw()\n", "\tball.wobble()\n\tqueue_redraw()\n")),
              False, "wobble"),
    "null": (game(main=swap("\tlabel = Label.new()\n\tlabel.position = Vector2(16, 12)\n\tadd_child(label)\n", "")), False, "main.gd line"),
    "freeze": (game(main=swap("\tqueue_redraw()\n", "\twhile score >= 0:\n\t\tpaddle_x += 1\n")), False, "froze"),
    "stuck_start": (game(main=swap("\tnew_ball()\n\tshow_score()\n\n\nfunc new_ball", "\twhile not over:\n\t\tpass\n\n\nfunc new_ball")),
                    False, "never got going"),
    "blank": ({"main.gd": "extends Node2D\n\nvar n := 0\n\n\nfunc _process(_delta: float) -> void:\n\tn += 1\n"}, False, "Nothing can be seen"),
    "leak": (game(main=swap("\tqueue_redraw()\n", "\tqueue_redraw()\n\tfor i in 5:\n\t\tadd_child(Ball.new())\n")), False, "piling up"),
    "bad_action": (game(main=swap('"restart"', '"restart"').replace("\tqueue_redraw()\n", '\tif Input.is_action_pressed("boost"):\n\t\tscore += 1\n\tqueue_redraw()\n')),
                   False, "boost"),
    "no_sound": (game(main=MAIN.replace('Sounds.play("catch")', 'Sounds.play("boom")').replace('Sounds.play("miss")', 'Sounds.play("boom")')),
                 False, "no sound called 'boom'"),
}
LOAD = {     # caught before the game is run
    "syntax": (game(main=swap("var over := false", "var over := = false")), "main.gd line 7"),
    "unknown_name": (game(main=swap("score = 0\n", "scoer = 0\n")), "scoer"),
    "taken_name": (game(ball=BALL.replace("var speed", "var rotation := 1.0\nvar speed")), "Choose another name"),
    "second_file": (game(ball=BALL.replace("position.y +=", "positoin.y +=")), "ball.gd line 7"),
}
READ = {     # refused by reading alone: these must never be run
    "run_program": (game(main=SCRIPT + '\tOS.execute("cmd.exe", [])\n'), "OS.execute"),
    "alias": (game(main=SCRIPT + '\tvar o = OS\n\to.call("execute", "cmd.exe", [])\n'), "`OS` is not allowed"),
    "singleton": (game(main=SCRIPT + '\tEngine.get_singleton("OS")\n'), "get_singleton"),
    "network": (game(main=SCRIPT + "\tadd_child(HTTPRequest.new())\n"), "HTTPRequest"),
    "own_files": (game(main=SCRIPT + '\tFileAccess.open("C:/Users/x.txt", FileAccess.READ)\n'), "only uses res://"),
    "climb_out": (game(main=SCRIPT + '\tFileAccess.open("user://../../x.txt", FileAccess.READ)\n'), "only uses res://"),
    "delete": (game(main=SCRIPT + '\tDirAccess.remove_absolute("user://x")\n'), "DirAccess"),
    "made_code": (game(main=SCRIPT + "\tvar s = GDScript.new()\n"), "GDScript"),
    "godot3": (game(main="extends Node2D\n\nonready var x = 1\n"), "Godot 3"),
    "py_def": (game(main="extends Node2D\n\ndef go():\n\tpass\n"), "Write `func`"),
    "py_none": (game(main=SCRIPT + "\tvar a = None\n"), "`null` here"),
    "py_fstring": (game(main=SCRIPT + '\tprint(f"Score {1}")\n'), "f-strings"),
    "py_random": (game(main=SCRIPT + "\tvar a = random.randint(1, 5)\n"), "randi_range"),
    "py_list": (game(main=SCRIPT + "\tvar a = [x * 2 for x in [1, 2]]\n"), "List comprehensions"),
    "py_plus": (game(main=SCRIPT + "\tvar a = 1\n\ta++\n"), "x += 1"),
    "missing_file": (game(main=swap("res://ball.gd", "res://enemy.gd")), "there is no file res://enemy.gd"),
    "no_main": ({"ball.gd": BALL}, "main.gd is missing"),
}
RESULTS = {}
KEEP = []


def setUpModule():
    global scratch
    scratch = tempfile.TemporaryDirectory(prefix="test_godot_")
    sounds = Path(scratch.name) / "sounds"
    sounds.mkdir()
    for name in ("catch", "miss"):
        soundkit.write_wav(sounds / f"{name}.wav", soundkit.make_samples(name, [("tone", 440, 0.1)]))

    def run(item):
        name, files = item
        RESULTS[name] = kit.test_game(files, name, 6, sounds, Path(scratch.name) / f"{name}.png")
        print(f"  {name}: {RESULTS[name]['reason'][:110]}", flush=True)
    with ThreadPoolExecutor(3) as pool:       # 3 small games at a time: light enough not to upset the timing
        list(pool.map(run, [(n, v[0]) for n, v in {**RUN, **LOAD}.items()]))


def tearDownModule():
    if KEEP:
        for picture in Path(scratch.name).glob("*.png"):
            shutil.copy(picture, KEEP[0])
        Path(KEEP[0], "results.json").write_text(json.dumps(RESULTS, indent=1))
    scratch.cleanup()


class Games(unittest.TestCase):
    def test_games_that_run(self):
        for name, (_, passes, words) in RUN.items():
            with self.subTest(name):
                r = RESULTS[name]
                self.assertEqual(r["passed"], passes, r)
                self.assertIn(words, r["reason"] + r["output"] + r.get("report", ""))

    def test_mistakes_found_before_running(self):
        for name, (_, words) in LOAD.items():
            with self.subTest(name):
                self.assertEqual(RESULTS[name].get("kind"), "codecheck", RESULTS[name])
                self.assertIn(words, RESULTS[name]["output"])

    def test_refused_by_reading(self):
        for name, (files, words) in READ.items():
            with self.subTest(name):
                self.assertIn(words, "\n".join(kit.read_check(files)))
        self.assertEqual(kit.read_check(game()), [])
        fine = SCRIPT + '\t# None, True // def\n\tvar a = "None // f import"\n\tfor x in [1, 2]:\n\t\ta += str(x)\n\tvar b = randf() * sin(1.0)\n\tvar c = 3 - -2\n'
        self.assertEqual(kit.read_check({"main.gd": fine}), [])
        self.assertEqual(kit.read_check(rules_game()), [])

    def test_play_log_and_picture(self):
        log = RESULTS["good"]["output"]
        for words in ("moved in the last second: ball x", "Score: ", "Misses: ", "sounds: ", "#101828"):
            self.assertIn(words, log)
        self.assertGreater((Path(scratch.name) / "good.png").stat().st_size, 1000)

    def test_example_pieces(self):
        """The pieces in the rules do what they say: shots are fired with a wait, explosions end."""
        log = RESULTS["rules_examples"]["output"]
        shots = [int(n) for n in re.findall(r"shots (\d+)", log)]
        self.assertTrue(shots and 1 <= shots[-1] <= 24, log)
        self.assertIn("explosion", log)
        # They end: at some moment fewer are on the screen than were made (one shot makes one)
        seconds = [(int(m.group(1)), int(n.group(1)) if (n := re.search(r"on screen[^;]*explosion x(\d+)", line)) else 0)
                   for line in log.splitlines() if (m := re.search(r"shots (\d+)", line))]
        self.assertTrue(any(there < made for made, there in seconds), log)

    def test_cannot_start_programs(self):
        """Even a script that slips past the reading check can't start another program or write to the real folders."""
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            work, home = Path(tmp) / "game", Path(tmp) / "home"
            work.mkdir()
            (work / "main.gd").write_text(SCRIPT + '\tvar out := []\n\tprint("TRY: ", OS.execute("cmd.exe", ["/c", "echo escaped"], out), out)\n'
                                          '\tprint("TRY: ", OS.create_process("cmd.exe", ["/c", "exit"]))\n'
                                          '\tprint("TRY: ", ProjectSettings.globalize_path("user://"))\n\tget_tree().quit()\n')
            kit.write_project(work, "escape")
            code, log = kit.run_godot(kit.find_godot(), work, home, ["--headless"], 30)
            tries = [l for l in log.splitlines() if l.startswith("TRY: ")]
            self.assertEqual(len(tries), 3, log)
            self.assertNotIn("escaped", tries[0])          # what the program printed, if it ran
            self.assertIn("-1", tries[0])
            self.assertIn("-1", tries[1])
            self.assertIn(Path(tmp).name, tries[2])

    def test_tabs(self):
        self.assertEqual(kit.tabs("if x:\n    a = 1\n\t    b = 2\n"), "if x:\n\ta = 1\n\t\tb = 2\n")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--keep":        # keep the pictures and results in this folder
        KEEP.append(sys.argv[2])
        del sys.argv[1:3]
    unittest.main(verbosity=2)
