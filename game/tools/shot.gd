extends Node3D
## Inspection renders with the game's own shaders and textures.
##   godot --path game res://tools/shot.tscn -- weapons out.png corvid sable ...
##   godot --path game res://tools/shot.tscn -- soldier out.png vesper [clip time]
##   godot --path game res://tools/shot.tscn -- map out coldharbor quality x,y,z,tx,ty,tz ...     level coordinates; writes out_0.png ...
## Needs a display; on a server use xvfb-run.


func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	get_window().size = Vector2i(1600, 900) if OS.get_environment("SHOT") == "" else Vector2i(int(OS.get_environment("SHOT")), int(OS.get_environment("SHOT")) * 9 / 16)
	if a[0] == "map":
		await _map(a)
		get_tree().quit()
		return
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	var sky := ProceduralSkyMaterial.new()
	sky.sky_top_color = Color(0.16, 0.22, 0.32)
	sky.sky_horizon_color = Color(0.55, 0.58, 0.62)
	sky.ground_bottom_color = Color(0.05, 0.05, 0.06)
	sky.ground_horizon_color = Color(0.25, 0.22, 0.20)
	env.sky.sky_material = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.1
	env.glow_enabled = true
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	for l: Array in [[Vector3(-40, 50, 0), 1.6, Color(1, 0.93, 0.84)], [Vector3(-10, -120, 0), 0.5, Color(0.6, 0.75, 1)]]:
		var d := DirectionalLight3D.new()
		d.rotation_degrees = l[0]
		d.light_energy = l[1]
		d.light_color = l[2]
		add_child(d)
	var cam := Camera3D.new()
	cam.near = 0.01
	add_child(cam)
	match a[0]:
		"weapons":
			var ids := a.slice(2)
			var cols := 2 if ids.size() > 1 else 1
			var rows := ceili(ids.size() / float(cols))
			for l: Node in find_children("*", "DirectionalLight3D", false, false):
				l.light_energy *= 1.6
			for i in ids.size():
				var w := Models.weapon(ids[i], {}, "none", 0)
				w.position = Vector3((i % cols - (cols - 1) * 0.5) * 1.15, ((rows - 1) * 0.5 - i / cols) * 0.42, 0)
				w.rotation_degrees = Vector3(0, -90, 0)
				w.rotate_object_local(Vector3.FORWARD, 0.0)
				w.rotate_x(0.22)
				add_child(w)
			cam.fov = 30
			cam.position = Vector3(0, 0, maxf(rows * 0.42, 0.62 * cols) / (2 * tan(deg_to_rad(15))) * 1.0)
		"soldier":
			var s := Models.soldier(a[2])
			add_child(s)
			s.rotation_degrees.y = 25
			cam.fov = 34
			cam.position = Vector3(0, 1.05, 3.3)
	for i in 8:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(a[1])
	get_tree().quit()


func _map(a: PackedStringArray) -> void:
	var m: GameMap = (load("res://maps/%s/%s.scn" % [a[2], a[2]]) as PackedScene).instantiate()
	add_child(m)
	m.add_child(MapLook.dress(m, int(a[3])))
	var cam := Camera3D.new()
	cam.near = 0.05
	cam.far = 500
	cam.fov = 62
	add_child(cam)
	get_viewport().msaa_3d = Viewport.MSAA_2X
	for i in a.size() - 4:
		var v := a[4 + i].split_floats(",")
		cam.look_at_from_position(Vector3(v[0], v[2], -v[1]), Vector3(v[3], v[5], -v[4]))
		if a[1] == "-":
			continue
		for f in 8 if i == 0 else 2:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s_%d.png" % [a[1], i])
		print("%d: %d draw calls, %d k triangles" % [i, RenderingServer.viewport_get_render_info(get_viewport().get_viewport_rid(), RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME), RenderingServer.viewport_get_render_info(get_viewport().get_viewport_rid(), RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME) / 1000])
