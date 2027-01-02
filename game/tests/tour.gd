extends Node
## Uses the real interface with synthetic fingers and takes pictures of it.
##   godot --path game --fixed-fps 30 res://tests/tour.tscn -- OUTDIR step step ...
## wait:S  until:live|over|results|rolling  snap:NAME[:FRAMES]  tap:TEXT  type:TEXT  down:ID:X:Y  drag:ID:X:Y:S  up:ID  set:KEY=VALUE  call:METHOD  log  size:WxH  go:X:Y:Z:YAW:PITCH  rich  use:ID
## keep:NAME=EXPRESSION  expect:EXPRESSION (they know m = match, me = own soldier, c = controls, v = kept values)  clock:S (seconds left)
## pilot: a bot plays with the player's own controls from here on, so a real fight can be seen through the player's eyes
## watch:S waits with the 3D picture on; with --write-movie OUT.avi that part is a film with sound, and its place in the film is printed
## @FILE reads steps from a file, one per line; the tours in tests/tours say at the top what they check and how to start them.
## X and Y are shares of the screen (0..1). A failed step ends the run with an error, so this doubles as an interface test.


class Pilot extends Controls:
	var brain: Bot

	func sample(_a: Actor) -> Cmd:
		var k := brain.think(1.0 / 60.0)
		yaw = wrapf(k.yaw, -PI, PI)
		pitch = k.pitch
		ads = k.btn & Cmd.ADS != 0
		return k


var dir := ""
var _at := {}
var _kept := {}


func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	dir = a[0]
	DirAccess.make_dir_recursive_absolute(dir)
	get_window().size = Vector2i(1600, 720)
	App.start()
	var steps: Array[String] = []
	for s in a.slice(1):
		if s.begins_with("@"):
			var path := s.substr(1) if s.begins_with("@/") else "res://tests/tours/%s.txt" % s.substr(1)
			var read := Array(FileAccess.get_file_as_string(path).split("\n", false)).filter(func(l: String) -> bool: return not l.begins_with("#"))
			if read.is_empty():
				printerr("FAIL no steps in ", path)
				get_tree().quit(1)
				return
			steps.append_array(read)
		elif not s.begins_with("--"):
			steps.append(s)
	for s in steps:
		if not await _step(s):
			printerr("FAIL step ", s)
			get_tree().quit(1)
			return
	print("tour done")
	get_tree().quit()


## The 3D picture is only drawn right before a snapshot: on a machine without a GPU everything else would be waiting for it.
func _draw3d(on: bool) -> void:
	get_viewport().disable_3d = not on


func _wait(t: float, draw := false) -> void:
	_draw3d(draw)
	while t > 0.0:
		await get_tree().process_frame
		t -= get_process_delta_time()


func _step(s: String) -> bool:
	var p := s.split(":")
	match p[0]:
		"wait":
			await _wait(float(p[1]))
		"until":
			_draw3d(false)
			for i in 9000:
				await get_tree().process_frame
				var m := App.match_
				if m and ((p[1] == "live" and m.phase == Match.Phase.LIVE and App.screen == App.hud) or (p[1] == "over" and m.phase == Match.Phase.OVER) or (p[1] == "rolling" and m.me().move == Actor.Move.ROLL)):
					return true
				if p[1] == "results" and App.screen is ResultsScreen:
					return true
			return false
		"snap":
			_draw3d(true)
			for i in int(p[2]) if p.size() > 2 else 3:
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/%s.png" % [dir, p[1]])
			print("snap ", p[1], "  fps-time ", "%.1f ms" % (Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0), "  draws ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
		"tap":
			var b := _find(get_tree().root, s.trim_prefix("tap:").to_lower())
			if b == null:
				return false
			var at := b.get_global_rect().get_center()
			_touch(9, at, true)
			await get_tree().process_frame
			await get_tree().process_frame
			_touch(9, at, false)
			await _wait(0.5)
		"type":  # into the first visible text field
			for l: LineEdit in get_tree().root.find_children("*", "LineEdit", true, false):
				if l.is_visible_in_tree():
					l.text = s.trim_prefix("type:")
					l.text_changed.emit(l.text)
					return true
			return false
		"down":
			_at[int(p[1])] = get_viewport().get_visible_rect().size * Vector2(float(p[2]), float(p[3]))
			_touch(int(p[1]), _at[int(p[1])], true)
			await get_tree().process_frame
		"drag":
			var i := int(p[1])
			var from: Vector2 = _at[i]
			var to := get_viewport().get_visible_rect().size * Vector2(float(p[2]), float(p[3]))
			var t := 0.0
			while t < 1.0:
				await get_tree().process_frame
				t = minf(t + get_process_delta_time() / maxf(float(p[4]), 0.01), 1.0)
				var e := InputEventScreenDrag.new()
				e.index = i
				e.position = _px(from.lerp(to, t))
				e.relative = e.position - _px(_at[i])
				_at[i] = from.lerp(to, t)
				Input.parse_input_event(e)
		"up":
			_touch(int(p[1]), _at[int(p[1])], false)
			await get_tree().process_frame
		"set":
			var kv := s.trim_prefix("set:").split("=")
			Settings.put(kv[0], str_to_var(kv[1]))
		"go":  # go:X:Y:Z:YAW:PITCH in level coordinates (x east, y north, z up, degrees, 0 looks north); only works for the host
			var a := App.match_.me()
			a.global_position = Vector3(float(p[1]), float(p[3]) + 0.05, -float(p[2]))
			a.prev_pos = a.global_position
			App.controls.yaw = deg_to_rad(float(p[4]))
			App.controls.pitch = deg_to_rad(float(p[5])) if p.size() > 5 else 0.0
			App.match_.mode.set("rest", 9999.0)
			await _wait(0.4)
		"use":
			App.match_.mode.use(App.match_.me(), p[1])
			await _wait(1.5)
		"keep":
			var k := s.trim_prefix("keep:").split("=", true, 1)
			_kept[k[0]] = _calc(k[1])
		"expect":
			var e := s.trim_prefix("expect:")
			if _calc(e) != true:
				return false
			print("ok ", e)
		"pilot":
			var m := App.match_
			App.controls.set_script(Pilot)
			App.controls.brain = (Buddy if m.horde else Bot).new(m, m.me())
			App.controls.brain.on_spawn()
			m.brains[m.local_id] = App.controls.brain
		"watch":
			var from := Engine.get_process_frames()
			await _wait(float(p[1]), true)
			print("watched frames ", from, " to ", Engine.get_process_frames())
		"clock":
			App.match_.clock = float(p[1])
		"rich":
			App.match_.mode.money[App.match_.local_id] = 50000
		"call":
			App.call(p[1])
			await _wait(0.5)
		"size":
			get_window().size = Vector2i(int(p[1].get_slice("x", 0)), int(p[1].get_slice("x", 1)))
			await _wait(0.2)
		"log":
			var me := App.match_.me() if App.match_ else null
			print("log phase ", App.match_.phase if App.match_ else -1, "  me ", me.global_position if me else Vector3.ZERO, "  move ", me.move if me else -1, "  ammo ", me.gun.item() if me else {}, "  score ", App.match_.team_score if App.match_ else {})
			print("log picture: ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " draw calls, ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1000, " k triangles")
		_:
			printerr("unknown step ", s)
			return false
	return true


func _calc(t: String) -> Variant:
	var e := Expression.new()
	if e.parse(t, ["m", "me", "c", "v", "profile", "tree"]) != OK:
		printerr(e.get_error_text())
		return null
	return e.execute([App.match_, App.match_.me(), App.controls, _kept, Profile.v, get_tree()], self)


func _px(at: Vector2) -> Vector2:
	return get_viewport().get_final_transform() * at


func _touch(i: int, at: Vector2, on: bool) -> void:
	var e := InputEventScreenTouch.new()
	e.index = i
	e.position = _px(at)
	e.pressed = on
	Input.parse_input_event(e)


## The topmost visible button that carries this text itself or in a label inside it, or shows the icon of that name.
func _find(n: Node, text: String) -> Button:
	for i in range(n.get_child_count() - 1, -1, -1):
		var b := _find(n.get_child(i), text)
		if b:
			return b
	if n is Button and n.is_visible_in_tree() and not n.disabled:
		if n.text.to_lower() == text or (n.icon and n.icon.resource_path.get_file() == text + ".svg"):
			return n
		for l: Label in n.find_children("*", "Label", true, false):
			if l.text.to_lower() == text:
				return n
	return null
