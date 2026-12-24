extends Node
# The team's sound helper for Godot games. Every script can use it as "Sounds":
#   Sounds.play("jump")      Sounds.start_music()      Sounds.stop_music()
#   Sounds.toggle_mute()     Sounds.is_muted()
# It plays the .wav files in the game's sounds folder.

var _players := {}
var _muted := false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if not DirAccess.dir_exists_absolute("res://sounds"):
		return
	for file in DirAccess.get_files_at("res://sounds"):
		if not file.ends_with(".wav"):
			continue
		var player := AudioStreamPlayer.new()
		player.stream = AudioStreamWAV.load_from_file("res://sounds/" + file)
		player.max_polyphony = 4
		add_child(player)
		_players[file.get_basename()] = player


func play(sound: String) -> void:
	var player := _find(sound)
	if player and not _muted:
		player.play()


func start_music(sound: String = "music") -> void:
	var player := _find(sound)
	if player == null or player.playing:
		return
	var wav := player.stream as AudioStreamWAV
	wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
	wav.loop_end = int(wav.get_length() * wav.mix_rate)
	player.max_polyphony = 1
	player.volume_db = -80.0 if _muted else 0.0
	player.play()


func stop_music(sound: String = "music") -> void:
	if _players.has(sound):
		_players[sound].stop()


func toggle_mute() -> bool:
	_muted = not _muted
	for player in _players.values():
		player.volume_db = -80.0 if _muted else 0.0
	return _muted


func is_muted() -> bool:
	return _muted


func _find(sound: String) -> AudioStreamPlayer:
	if _players.has(sound):
		if Engine.has_meta("specialists_tester"):
			Engine.get_meta("specialists_tester").sound_played(sound)
		return _players[sound]
	if not _players.is_empty():
		push_error("There is no sound called '%s'. The sounds are: %s" % [sound, ", ".join(_players.keys())])
	return null
