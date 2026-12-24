Rules for writing a 2D game in Godot 4 with GDScript.

1. Scripts only. The project, the main scene and the sound helper already exist. There are no scene, picture or font files: make every node in code and draw every shape in `_draw()`. `main.gd` starts with `extends Node2D` and is already in the game when it starts: `_ready()` runs once, `_process(delta)` runs every frame.

2. The window is 960 wide and 640 high. (0, 0) is the top left corner and y grows downwards.

3. Indent with tabs. Use Godot 4 names only: `@onready var`, `await`, `instantiate()`, `randf_range()`, `CharacterBody2D`, `queue_redraw()`, `thing.signal_name.connect(function)`.

4. Each kind of moving thing gets its own file that `extends Node2D`, keeps its own data and draws itself around (0, 0). Other files use it with preload. Never use `class_name`. Two files must not preload each other: main.gd preloads the others, and they tell main.gd things with signals.

   ```gdscript
   # enemy.gd
   extends Node2D

   signal reached_bottom

   var speed := 120.0
   var radius := 16.0

   func _process(delta: float) -> void:
   	position.y += speed * delta
   	if position.y > 660.0:
   		reached_bottom.emit()
   		queue_free()

   func _draw() -> void:
   	draw_circle(Vector2.ZERO, radius, Color("#e11d48"))
   	draw_circle(Vector2(-5, -4), 3.0, Color.WHITE)
   ```

   ```gdscript
   # in main.gd
   const Enemy = preload("res://enemy.gd")
   var enemies: Array = []

   func add_enemy() -> void:
   	var enemy = Enemy.new()
   	enemy.position = Vector2(randf_range(40.0, 920.0), -20.0)
   	enemy.reached_bottom.connect(_on_enemy_reached_bottom)
   	add_child(enemy)
   	enemies.append(enemy)
   ```

5. Speed is in pixels per second, always multiplied by `delta`: `position.x += speed * delta`. (Only `move_and_slide()` does that by itself.)

6. Controls: these actions are ready to use: `move_left`, `move_right`, `move_up`, `move_down` (arrows and WASD), `jump` (space, up), `fire` (space, left mouse button), `restart` (R, Enter), `pause` (P, Escape), `mute` (M). Use `Input.get_axis("move_left", "move_right")` or `Input.is_action_pressed(...)` for holding, `Input.is_action_just_pressed(...)` for one press. Mouse: `get_global_mouse_position()`. No other action names exist.

7. Hits: compare distances: `if a.position.distance_to(b.position) < a.radius + b.radius:`. No physics bodies are needed for simple games.

8. Removing things: call `queue_free()` once and take the thing out of its list at the same moment. Never remove from a list while going through it: go through `list.duplicate()`. Everything that leaves the window or is finished must be removed.

9. Words on the screen are always `Label` nodes, made once in `_ready()`; change `label.text` later. Never draw words in `_draw()` and never make a new Label every frame. Add labels last, or set `label.z_index = 10`, so nothing covers them.

10. `_draw()` only draws. Call `queue_redraw()` when the drawing changes; a node that only moves doesn't need it. Never call `randf()` in `_draw()`: choose random details once, when the thing is made.

11. Write `var x = ...` when the value comes from a list, a dictionary or an untyped object. `:=` there gives the error "Cannot infer the type".

12. Timers: use a number that goes down in `_process` (`spawn_time -= delta`) and is set again when it reaches 0. Never use a `while` loop that waits: it freezes the game.

13. Every counter must really change, and every state must be able to end: waves, lives, game over and restart. Restart sets everything back: remove all old things, empty the lists, and reset the score, lives, speeds and timers.

14. Pausing: keep `var paused := false` in main.gd and `return` early from `_process` while paused. Things that move by themselves must stop too: `get_tree().paused = true` stops them all, but then main.gd needs `process_mode = Node.PROCESS_MODE_ALWAYS` in `_ready()` and the other things `process_mode = Node.PROCESS_MODE_PAUSABLE`.

15. High score: unless the request says there is none, keep one that is saved between plays:

    ```gdscript
    const SAVE_FILE := "user://high_score.txt"

    func load_high_score() -> int:
    	if not FileAccess.file_exists(SAVE_FILE):
    		return 0
    	return int(FileAccess.get_file_as_string(SAVE_FILE))

    func save_high_score(value: int) -> void:
    	var file = FileAccess.open(SAVE_FILE, FileAccess.WRITE)
    	if file:
    		file.store_string(str(value))
    ```

    Save it when a game ends with a new high score. On the game over screen show "Press H to reset the high score" and use `Input.is_key_pressed(KEY_H)` there only.

16. Not allowed (the test refuses them): `OS`, `DirAccess`, `HTTPRequest` and other network things, `Expression`, `ClassDB`, `@tool`, and files outside `user://`. For the time use `Time.get_ticks_msec()`.

17. Effects are things too, with their own file and an end. An explosion to copy:

    ```gdscript
    # explosion.gd
    extends Node2D

    var age := 0.0

    func _process(delta: float) -> void:
    	age += delta
    	queue_redraw()
    	if age > 0.5:
    		queue_free()

    func _draw() -> void:
    	var part := clampf(age / 0.5, 0.0, 1.0)
    	draw_circle(Vector2.ZERO, 10.0 + 40.0 * part, Color(1.0, 0.5, 0.1, 1.0 - part))
    	draw_circle(Vector2.ZERO, 6.0 + 18.0 * part, Color(1.0, 1.0, 0.8, 1.0 - part))
    ```

18. Useful pieces to copy: moving in all directions (`get_vector` keeps diagonal movement from being faster), firing with a wait between shots, a shaking screen, and a ball hitting a box.

    ```gdscript
    # in main.gd
    var fire_wait := 0.0
    var shake := 0.0          # set it to 8.0 when something explodes

    func move_player(who: Node2D, delta: float) -> void:
    	who.position += Input.get_vector("move_left", "move_right", "move_up", "move_down") * 320.0 * delta
    	who.position = who.position.clamp(Vector2(24, 24), Vector2(936, 616))

    func may_fire(delta: float) -> bool:
    	fire_wait -= delta
    	if fire_wait <= 0.0 and Input.is_action_pressed("fire"):
    		fire_wait = 0.25          # only set when a shot is really fired, or the wait never ends
    		return true
    	return false

    func shake_screen(delta: float) -> void:
    	shake = maxf(shake - 20.0 * delta, 0.0)
    	position = Vector2(randf_range(-shake, shake), randf_range(-shake, shake))

    func ball_hits_box(center: Vector2, radius: float, box: Rect2) -> bool:
    	return center.distance_to(center.clamp(box.position, box.end)) < radius
    ```

19. What main.gd draws in `_draw()` is behind everything added with `add_child()`: draw the background there. Things added later are in front of things added earlier.

20. An animation with `create_tween()`: keep it in a variable, and before starting a new one on the same thing stop the old one: `if tween: tween.kill()`.

21. A see-through cover such as a `ColorRect` over the game catches mouse clicks. Give it `mouse_filter = Control.MOUSE_FILTER_IGNORE`. When a menu with buttons opens, call `grab_focus()` on its first button so the keyboard works too.

22. Never name your own variable or function like something every node already has: `position`, `rotation`, `scale`, `name`, `visible`, `show`, `hide`, `get_parent`, `draw_circle`. Use `player_name`, `ship_scale`, `show_menu`.
