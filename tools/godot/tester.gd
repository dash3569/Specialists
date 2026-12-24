extends Node
# Plays the game during a Specialists test: presses keys and clicks, writes the play log (one "watch" line a
# second), takes a picture, then ends the game. Only ever added to a scratch copy, never to the real game.

const HOLD_KEYS := [KEY_LEFT, KEY_RIGHT, KEY_UP, KEY_DOWN, KEY_A, KEY_D, KEY_W, KEY_S]
const TAP_KEYS := [KEY_SPACE, KEY_SPACE, KEY_SPACE, KEY_ENTER, KEY_X, KEY_Z, KEY_1, KEY_2]
const MAX_START_CLICKS := 3

var seconds := 10.0
var began := -1.0
var next_poke := 0.4
var next_watch := 1.0
var next_start := 1.2
var watch_number := 0
var held := {}               # key -> when to let go
var next_look := 0.25
var places := {}             # id -> [group, place] a quarter of a second ago
var movers := {}             # id -> group: everything that moved since the last watch line
var before := {}             # what was in the game at the last watch line: id -> [group, place]
var pixels_before: Image
var pictures := 0
var flat_pictures := 0
var moving: Array[Vector2] = []
var sounds_now := {}
var sounds_all := {}
var clicked: Array[String] = []
var start_clicks := {}
var pictured := false
var paused_it := false
var finished := false


func _enter_tree() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Engine.set_meta("specialists_tester", self)
	var arguments := OS.get_cmdline_user_args()
	if not arguments.is_empty():
		seconds = float(arguments[0])


func _exit_tree() -> void:
	if not finished:
		print("HARNESS: closed early")


func sound_played(sound: String) -> void:
	sounds_now[sound] = sounds_now.get(sound, 0) + 1
	sounds_all[sound] = sounds_all.get(sound, 0) + 1


func _process(_delta: float) -> void:
	var clock := Time.get_ticks_msec() / 1000.0
	if began < 0.0:
		began = clock
		print("HARNESS: started")
	var now := clock - began
	for key in held.keys():
		if now >= held[key]:
			held.erase(key)
			_key(key, false)
	if now >= next_poke:
		next_poke = now + 0.08
		_poke(now)
	if now >= next_start:
		next_start = now + 1.5
		_press_start()
	if not paused_it and now >= seconds * 0.45:
		paused_it = true                       # pause and carry on again: a quick look at whether that works
		_tap(KEY_P, now)
		get_tree().create_timer(0.4, true, false, true).timeout.connect(func(): _tap(KEY_P, Time.get_ticks_msec() / 1000.0 - began))
	if now >= next_look:
		next_look = now + 0.25
		_look_for_movement()
	if now >= next_watch and now < seconds:
		next_watch += 1.0
		_watch()
	if not pictured and now >= seconds * 0.7:
		pictured = true
		get_viewport().get_texture().get_image().save_png("res://screenshot.png")
	if now >= seconds and not finished:
		_finish()


func _finish() -> void:
	finished = true
	if not sounds_all.is_empty():
		print("HARNESS: sounds played: ", _tally(sounds_all))
	if pictures > 0 and flat_pictures == pictures:
		print("HARNESS: empty screen")
	print("HARNESS: finishing")
	get_tree().quit()


# ---------- playing ----------

func _key(key: Key, down: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = key
	event.physical_keycode = key
	event.pressed = down
	if key < 128:
		event.unicode = String.chr(key).to_lower().unicode_at(0)
	Input.parse_input_event(event)


func _tap(key: Key, now: float, length := 0.08) -> void:
	if not held.has(key):
		held[key] = now + length
		_key(key, true)


func _mouse_to(place: Vector2) -> void:
	var event := InputEventMouseMotion.new()
	event.position = place
	event.global_position = place
	Input.parse_input_event(event)


func _click(place: Vector2, button := MOUSE_BUTTON_LEFT) -> void:
	_mouse_to(place)
	for down in [true, false]:
		var event := InputEventMouseButton.new()
		event.position = place
		event.global_position = place
		event.button_index = button
		event.pressed = down
		Input.parse_input_event(event)


func _poke(now: float) -> void:
	var size := get_viewport().get_visible_rect().size
	var anywhere := Vector2(randf() * size.x, randf() * size.y)
	var roll := randf()
	if roll < 0.08 and not moving.is_empty():
		_click(moving.pick_random())
	elif roll < 0.3:
		_mouse_to(anywhere)
	elif roll < 0.36:
		_click(anywhere)
	elif roll < 0.37:
		_click(anywhere, MOUSE_BUTTON_RIGHT)
	elif roll < 0.65:
		_tap(HOLD_KEYS.pick_random(), now, randf_range(0.15, 0.7))
	elif roll < 0.85:
		_tap(TAP_KEYS.pick_random(), now)


func _press_start() -> void:
	var words := " ".join(_texts()).to_lower()
	var over := words.contains("game over") or words.contains("you win") or words.contains("you lose") or words.contains("you won") \
			or words.contains("you lost") or words.contains("you died")
	for node in _everything():
		if node is Button and node.is_visible_in_tree() and not node.disabled:
			var text: String = node.text.strip_edges().to_lower()
			var again: bool = text.contains("again") or text.contains("restart") or text.contains("new game") or text.contains("retry")
			var start: bool = text.begins_with("start") or text.begins_with("play") or text.begins_with("begin") \
					or text.begins_with("continue") or text.begins_with("resume") or text.begins_with("new game")
			if ((start and not again) or (again and (over or text.begins_with("new game")))) and start_clicks.get(text, 0) < MAX_START_CLICKS:
				start_clicks[text] = start_clicks.get(text, 0) + 1
				clicked.append(node.text)
				_click(node.get_global_transform_with_canvas() * (node.size / 2.0))
				return
	if over and start_clicks.get("R", 0) < 2:
		start_clicks["R"] = start_clicks.get("R", 0) + 1
		clicked.append("the R key, to restart")
		_tap(KEY_R, Time.get_ticks_msec() / 1000.0 - began)


# ---------- the play log ----------

func _everything() -> Array[Node]:
	var found: Array[Node] = []
	var waiting: Array[Node] = [get_tree().root]
	while not waiting.is_empty():
		var node: Node = waiting.pop_back()
		if node == self or node.name == "Sounds":
			continue
		found.append(node)
		waiting.append_array(node.get_children())
	return found


func _texts() -> Array[String]:
	var found: Array[String] = []
	for node in _everything():
		if (node is Label or node is Button or node is RichTextLabel) and node.is_visible_in_tree():
			var text: String = " ".join(node.text.split("\n", false)).strip_edges()
			if text != "":
				found.append(text)
	return found


func _group(node: Node) -> String:
	# What kind of thing it is: its script's name, or its own name without numbers
	var script = node.get_script()
	if script and script.resource_path != "":
		return script.resource_path.get_file().get_basename()
	var plain := String(node.name)
	if plain.begins_with("@"):
		return node.get_class()
	return plain.rstrip("0123456789")


func _tally(counts: Dictionary) -> String:
	var parts: Array[String] = []
	var keys := counts.keys()
	keys.sort_custom(func(a, b): return counts[a] > counts[b])
	for key in keys.slice(0, 8):
		parts.append("%s x%d" % [key, counts[key]])
	return ", ".join(parts) + (" ..." if keys.size() > 8 else "")


func _look_for_movement() -> void:
	var now := {}
	var window := get_viewport().get_visible_rect()
	moving.clear()
	for node in _everything():
		if node is Node2D and node.is_visible_in_tree() and node != get_tree().current_scene:
			var id := node.get_instance_id()
			var place: Vector2 = node.get_global_transform_with_canvas().origin
			now[id] = [_group(node), place]
			if places.has(id) and places[id][1].distance_to(place) > 1.0:
				movers[id] = now[id][0]
				if window.has_point(place):
					moving.append(place)
	places = now


func _watch() -> void:
	watch_number += 1
	var now := {}
	var here := {}
	var moved := {}
	var new_ones := {}
	var gone := {}
	var outside := 0
	var everything := _everything()
	var window := get_viewport().get_visible_rect()
	for id in movers:
		moved[movers[id]] = moved.get(movers[id], 0) + 1
	movers.clear()
	for node in everything:
		if not (node is Node2D) or not node.is_visible_in_tree() or node == get_tree().current_scene:
			continue
		var place: Vector2 = node.get_global_transform_with_canvas().origin
		var group := _group(node)
		var id := node.get_instance_id()
		now[id] = [group, place]
		here[group] = here.get(group, 0) + 1
		var inside := window.grow(40.0).has_point(place)
		if not inside:
			outside += 1
		if not before.has(id):
			new_ones[group] = new_ones.get(group, 0) + 1
	for id in before:
		if not now.has(id):
			gone[before[id][0]] = gone.get(before[id][0], 0) + 1
	before = now

	var parts: Array[String] = ["%d things in the game" % everything.size()]
	if not here.is_empty():
		parts.append("on screen or near it: " + _tally(here) + (" (%d of them outside the window)" % outside if outside else ""))
	parts.append("moved in the last second: " + (_tally(moved) if not moved.is_empty() else "nothing"))
	if not new_ones.is_empty():
		parts.append("new: " + _tally(new_ones))
	if not gone.is_empty():
		parts.append("removed: " + _tally(gone))
	parts.append(_picture())
	var texts := _texts()
	if not texts.is_empty():
		parts.append("text: \"" + " | ".join(texts).left(240) + "\"")
	if get_tree().paused:
		parts.append("the game is paused")
	if not clicked.is_empty():
		parts.append("the tester pressed: " + ", ".join(clicked))
		clicked.clear()
	if not sounds_now.is_empty():
		parts.append("sounds: " + _tally(sounds_now))
		sounds_now.clear()
	print("HARNESS: watch %ds: %s" % [watch_number, "; ".join(parts)])


func _picture() -> String:
	# How much of the picture changed since the last second, and its main colours
	var image := get_viewport().get_texture().get_image()
	image.convert(Image.FORMAT_RGB8)
	var step := maxi(4, image.get_width() / 160)
	var colours := {}
	var changed := 0
	var total := 0
	var compare := pixels_before != null and pixels_before.get_size() == image.get_size()
	for y in range(step / 2, image.get_height(), step):
		for x in range(step / 2, image.get_width(), step):
			var c := image.get_pixel(x, y)
			total += 1
			var name := "#" + c.to_html(false)
			colours[name] = colours.get(name, 0) + 1
			if compare and not pixels_before.get_pixel(x, y).is_equal_approx(c):
				changed += 1
	pixels_before = image
	pictures += 1
	var keys := colours.keys()
	keys.sort_custom(func(a, b): return colours[a] > colours[b])
	if colours[keys[0]] == total:
		flat_pictures += 1
		return "the whole picture is one flat colour (%s)" % keys[0]
	var top: Array[String] = []
	for key in keys.slice(0, 5):
		var share: float = 100.0 * colours[key] / total
		top.append("%s %s" % [key, "under 1%" if share < 1.0 else "%d%%" % floori(share)])
	return "%.1f%% of the picture changed; main colours: %s" % [100.0 * changed / total, ", ".join(top)]
