extends Node3D
## Inspection renders with the game's own shaders and textures.
##   godot --path game res://tools/shot.tscn -- weapons out.png corvid sable ...
##   godot --path game res://tools/shot.tscn -- soldier out.png vesper [clip time]
##   godot --path game res://tools/shot.tscn -- shapes                 writes the weapon silhouettes of the interface
##   godot --path game res://tools/shot.tscn -- map out coldharbor quality x,y,z,tx,ty,tz ...     level coordinates; writes out_0.png ...
## Needs a display; on a server use xvfb-run.


func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	get_window().size = Vector2i(1600, 900) if OS.get_environment("SHOT") == "" else Vector2i(int(OS.get_environment("SHOT")), int(OS.get_environment("SHOT")) * 9 / 16)
	if a[0] in ["map", "view", "body", "zeds", "shapes"]:
		await call("_" + a[0], a)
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
		for small: bool in [true, false]:  # reflections and shaders get ready on small, cheap frames
			get_viewport().scaling_3d_scale = 0.2 if small else 1.0
			for f in (7 if i == 0 else 1) if small else 1:
				await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s_%d.png" % [a[1], i])
		print("%d: %d draw calls, %d k triangles" % [i, RenderingServer.viewport_get_render_info(get_viewport().get_viewport_rid(), RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME), RenderingServer.viewport_get_render_info(get_viewport().get_viewport_rid(), RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME) / 1000])


func _stand_in(weapon: String, att := {}) -> Actor:
	var a := Actor.new()
	a.match_ = self
	a.id = 1
	a.loadout = {"lethal": "frag", "tactical": "flash"}
	add_child(a)
	a.set_physics_process(false)
	a.global_position = Vector3(0, 100, 0)
	a.gun.give(0, weapon, att)
	a.gun.state = Arsenal.READY
	a.muted = true
	return a


func _stage(bright := 1.0) -> Camera3D:
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.16, 0.18, 0.20)
	e.tonemap_mode = Environment.TONE_MAPPER_AGX
	e.tonemap_exposure = 1.5 * bright
	var w := WorldEnvironment.new()
	w.environment = e
	add_child(w)
	var l := DirectionalLight3D.new()
	l.rotation_degrees = Vector3(-50, 40, 0)
	l.light_energy = 0.9
	add_child(l)
	var c := Camera3D.new()
	c.fov = 78
	add_child(c)
	c.make_current()
	get_viewport().msaa_3d = Viewport.MSAA_2X
	return c


## view out.png weapon att(json) pose pose ...     pose: hip ads run tac slide reload:0.4 empty:0.7 inspect:0.3 melee:0.3 throw:0.3 shot:0.1 raise:0.5 prone
func _view(a: PackedStringArray) -> void:
	var cam := _stage()
	var out := []
	for p: String in a.slice(4):
		var att: Dictionary = JSON.parse_string(a[3])  # attachments, and "camo" and "who" (the faction whose arms are shown)
		var act := _stand_in(a[2], att)
		act.gun.items[0].camo = att.get("camo", "none")
		var vm := Viewmodel.new()
		cam.add_child(vm)
		vm.setup(act, att.get("who", "vesper"))
		var g := act.gun
		var n := p.get_slice(":", 0)
		var t := float(p.get_slice(":", 1)) if p.contains(":") else 0.0
		match n:
			"ads": g.ads = 1.0
			"run": act.move = Actor.Move.SPRINT
			"tac": act.move = Actor.Move.TAC
			"slide": act.move = Actor.Move.SLIDE
			"prone": act.stance = Actor.FLAT
			"empty":
				g.items[0].ammo = 0
		var st: int = {"reload": Arsenal.RELOAD, "empty": Arsenal.RELOAD, "inspect": Arsenal.INSPECT, "melee": Arsenal.MELEE, "throw": Arsenal.THROW, "raise": Arsenal.RAISE, "lower": Arsenal.LOWER}.get(n, Arsenal.READY)
		g.state = st
		g.span = 1.0
		g.t = 1.0 - t
		g.throwing = "frag"
		for f in 30:
			vm.update(0.033, Vector2.ZERO, 6.0 if n in ["run", "tac"] else 0.0)
		if n == "shot":
			vm.kick()
			vm.update(0.001, Vector2.ZERO, 0)
			vm._shot_t = t
			vm.update(0.001, Vector2.ZERO, 0)
		vm.light([Vector4(0.05, 0.25, 0.05, 0.13), Vector4(0.05, 0.25, 0.05, 0.13), Vector4(0.05, 0.25, 0.05, 0.145)])
		for f in 3:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		out.append(get_viewport().get_texture().get_image())
		vm.queue_free()
		act.queue_free()
	_sheet(out, a[1])


func _sheet(im: Array, path: String) -> void:
	var w: int = im[0].get_width()
	var h: int = im[0].get_height()
	var cols := 1 if im.size() == 1 else (2 if im.size() < 5 else 3)
	var s := Image.create(w * cols, h * ceili(im.size() / float(cols)), false, im[0].get_format())
	for i in im.size():
		s.blit_rect(im[i], Rect2i(0, 0, w, h), Vector2i((i % cols) * w, (i / cols) * h))
	s.save_png(path)


## body out.png faction weapon pose ...     pose: stand walk run sprint back left right crouch crawl air slide reload:0.4 melee:0.3 throw:0.5 die:0.8 roll:0.3 up down ads
func _body(a: PackedStringArray) -> void:
	var cam := _stage()
	cam.fov = 38
	var n := a.size() - 4
	for i in n:
		var p: String = a[4 + i].get_slice(":", 0)
		var t := float(a[4 + i].get_slice(":", 1)) if a[4 + i].contains(":") else 0.0
		var act := _stand_in(a[3])
		act.yaw = PI + 0.9
		var v: Vector2 = {"walk": Vector2(0, 2.4), "run": Vector2(0, 4.8), "sprint": Vector2(0, 6.7), "back": Vector2(0, -2.5), "left": Vector2(-2.6, 0), "right": Vector2(2.6, 0), "crawl": Vector2(0, 1.0)}.get(p, Vector2.ZERO)
		act.velocity = Basis(Vector3.UP, act.yaw) * Vector3(v.x, 0, -v.y)
		match p:
			"sprint": act.move = Actor.Move.SPRINT
			"crouch": act.height = 1.25
			"crawl": act.height = 0.66
			"air": act.move = Actor.Move.AIR
			"slide": act.move = Actor.Move.SLIDE
			"up": act.pitch = 0.7
			"down": act.pitch = -0.7
			"ads": act.gun.ads = 1.0
			"reload": act.gun.state = Arsenal.RELOAD
			"melee": act.gun.state = Arsenal.MELEE
			"throw": act.gun.state = Arsenal.THROW
		act.gun.span = 1.0
		act.gun.t = 1.0 - t
		var b := BodyView.new()
		add_child(b)
		b.setup(act, a[2])
		b._sh = [Vector4(0.05, 0.25, 0.05, 0.32), Vector4(0.05, 0.25, 0.05, 0.33), Vector4(0.05, 0.25, 0.05, 0.36)]
		var at := Vector3((i % 6 - (mini(n, 6) - 1) * 0.5) * 1.5, -2.3 * (i / 6), 0)
		for f in 40:
			b.update(0.033, at, null, Vector3.ZERO)
		if p == "roll":
			act.move = Actor.Move.ROLL
			for f in int(t * 30):
				b.update(0.033, at, null, Vector3.ZERO)
		if p == "die":
			act.move = Actor.Move.DEAD
			b.die(Vector3(0, 0, 1), false)
			for f in int(t * 30):
				b.update(0.033, at, null, Vector3.ZERO)
		b._light_now()
	cam.look_at_from_position(Vector3(0, 1.3 - 1.15 * ((n - 1) / 6), 7.2 if n <= 6 else 8.5), Vector3(0, 0.95 - 1.15 * ((n - 1) / 6), 0))
	for f in 4:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(a[1])


## zeds out.png infected0:walk:0.5 brute:slam:0.8 ...
func _zeds(a: PackedStringArray) -> void:
	var cam := _stage()
	cam.fov = 38
	var n := a.size() - 2
	for i in n:
		var p := a[2 + i].split(":")
		var v := ZedView.new()
		v.key = p[0]
		v._make()
		add_child(v)
		v.scale = Vector3.ONE * {"brute": 1.38, "zero": 1.5, "bloater": 1.12}.get(p[0], 1.0)
		v.position = Vector3((i % 6 - (mini(n, 6) - 1) * 0.5) * 1.9, -3.0 * (i / 6), 0)
		v.rotation.y = PI + 0.6
		v._play(p[1])
		v.ap.seek(float(p[2]) if p.size() > 2 else 0.5, true)
		for m in v._meshes:
			m.set_instance_shader_parameter("sh_r", Vector4(0.05, 0.25, 0.05, 0.22))
			m.set_instance_shader_parameter("sh_g", Vector4(0.05, 0.25, 0.05, 0.24))
			m.set_instance_shader_parameter("sh_b", Vector4(0.05, 0.25, 0.05, 0.28))
			m.set_instance_shader_parameter("ember", 1.0)
	var mid := 1.25 - 1.5 * ((n - 1) / 6)
	cam.look_at_from_position(Vector3(0, mid + 0.2, 6.0 if n <= 6 else 9.6), Vector3(0, mid, 0))
	for f in 20:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(a[1])


const CONTOUR := """shader_type spatial;
render_mode unshaded, cull_disabled;
varying float z;
void vertex() { z = -(MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).z; }
void fragment() { ALBEDO = vec3(NORMAL.xy * 0.5 + 0.5, (z - 0.85) / 0.3); }"""
const CUTOUT := """shader_type canvas_item;
void fragment() {
	vec4 c = texture(TEXTURE, UV);
	float e = 0.0;
	for (int i = 0; i < 8; i++) {
		vec4 q = texture(TEXTURE, UV + vec2(cos(float(i) * 0.7854), sin(float(i) * 0.7854)) * TEXTURE_PIXEL_SIZE * 2.0);
		if (q.a > 0.5) e = max(e, length(q.rg - c.rg) * 0.8 + abs(q.b - c.b) * 9.0);
	}
	COLOR = vec4(1.0, 1.0, 1.0, c.a * (1.0 - 0.75 * smoothstep(0.22, 0.6, e)));
}"""


## Side view, muzzle to the right, white with the inner contours cut out.
func _shapes(_a: PackedStringArray) -> void:
	var big := Vector2i(2304, 1152)
	# one shader for all: it is compiled in the background, and until then things are drawn without it
	var mat := ShaderMaterial.new()
	mat.shader = Shader.new()
	mat.shader.code = CONTOUR
	var cut := ShaderMaterial.new()
	cut.shader = Shader.new()
	cut.shader.code = CUTOUT
	var first := 30
	for id: String in Data.weapons:
		var vp := SubViewport.new()
		vp.size = big
		vp.transparent_bg = true
		vp.own_world_3d = true
		add_child(vp)
		var w := Models.weapon(id, Data.weapons[id].get("default", {}), "none", 1)
		vp.add_child(w)
		var box := AABB()
		for g: MeshInstance3D in w.find_children("*", "MeshInstance3D", true, false):
			g.material_override = mat
			var b := g.global_transform * g.get_aabb()
			box = b if box.size == Vector3.ZERO else box.merge(b)
		var cam := Camera3D.new()
		cam.projection = Camera3D.PROJECTION_ORTHOGONAL
		cam.keep_aspect = Camera3D.KEEP_WIDTH
		cam.size = maxf(box.size.z, box.size.y * 2.0) * 1.02
		vp.add_child(cam)
		cam.look_at_from_position(box.get_center() + Vector3(1, 0, 0), box.get_center(), Vector3.UP)
		var out := SubViewport.new()
		out.size = big
		out.transparent_bg = true
		add_child(out)
		var t := TextureRect.new()
		t.texture = vp.get_texture()
		t.material = cut
		t.size = big
		out.add_child(t)
		for v: SubViewport in [vp, out]:
			v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		for i in 4 + first:
			await get_tree().process_frame
		first = 0
		await RenderingServer.frame_post_draw
		var img := out.get_texture().get_image()
		img.convert(Image.FORMAT_RGBA8)
		img = img.get_region(img.get_used_rect())
		var k := minf(640.0 / img.get_width(), 250.0 / img.get_height())
		img.resize(int(img.get_width() * k), int(img.get_height() * k), Image.INTERPOLATE_LANCZOS)
		img.save_webp("res://ui/shapes/%s.webp" % id)
		print(id, " ", img.get_size())
		vp.queue_free()
		out.queue_free()
