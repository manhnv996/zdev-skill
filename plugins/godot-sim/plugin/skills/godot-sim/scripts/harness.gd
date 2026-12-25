extends Node
## godot-sim harness: the scene the game is launched with. Puts the agent under the root Window so it
## survives scene changes, then hands over to the game's real first scene (or --godot-sim-scene).

func _ready() -> void:
	var agent_script: GDScript = load(get_script().resource_path.get_base_dir() + "/agent.gd")
	var agent: Node = agent_script.new()
	agent.name = "GodotSimAgent"
	get_tree().root.add_child.call_deferred(agent)
	var target: String = agent_script.user_arg("godot-sim-scene", "")
	if target == "":
		target = ProjectSettings.get_setting_with_override("application/run/main_scene")
	get_tree().change_scene_to_file.call_deferred(target)
