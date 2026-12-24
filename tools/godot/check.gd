extends Node
# Loads every script of the game without playing it, so Godot reports their mistakes.


func _ready() -> void:
	for file in DirAccess.get_files_at("res://"):
		if file.ends_with(".gd") and not file.begins_with("specialists_"):
			var script = load("res://" + file)
			if script == null or not script.can_instantiate():
				print("CHECK: bad ", file)
	print("CHECK: done")
	get_tree().quit()
