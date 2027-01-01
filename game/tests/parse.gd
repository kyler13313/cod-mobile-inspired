extends SceneTree
## Loads every script and shader in the project; any parse error is printed by the engine and counted here.


func _initialize() -> void:
	var bad := 0
	for f in _walk("res://"):
		var r := ResourceLoader.load(f)
		if r == null or (r is GDScript and not r.can_instantiate()):
			bad += 1
			printerr("FAILED ", f)
	print("parse: %d problems" % bad)
	quit(1 if bad else 0)


func _walk(dir: String) -> Array:
	var out := []
	for f in DirAccess.get_files_at(dir):
		if f.get_extension() in ["gd", "gdshader"]:
			out.append(dir.path_join(f))
	for d in DirAccess.get_directories_at(dir):
		if not d.begins_with("."):
			out.append_array(_walk(dir.path_join(d)))
	return out
