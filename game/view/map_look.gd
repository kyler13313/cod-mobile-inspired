class_name MapLook
extends Node3D
## Dresses a level for the chosen graphics preset: materials, sky, moonlight, halos, reflections, rain. quality: 0 low, 1 medium, 2 high.

const LAYERS := 20
const METAL := [4, 6]  # steel, treadplate
## Small fires in oil drums and on scorched floor: x, y, a height above it, size
const FIRES := {"coldharbor": [[-3.5, -4.85, 3.0, 0.9], [-15.3, -19.3, 3.0, 0.9]], "frostline": [[27.9, 12.7, 6.0, 1.0]], "sublevel9": [[27.0, 15.6, 2.0, 0.8]]}
## Where steam comes out: x, y, z as in the level script, height of the plume, opacity
const VENTS := {
	"coldharbor": [[-10, 0.5, 0.02, 2.0, 0.34], [12, 2.5, 0.02, 1.7, 0.30], [-24, 3, 0.02, 2.2, 0.34], [24, 4, 0.02, 1.9, 0.30], [21, -12, 0.02, 2.1, 0.34], [3, -4.7, 0.02, 1.4, 0.24]],
	"frostline": [[8.0, -9.0, 4.1, 2.4, 0.40], [8.6, -5.2, 4.1, 1.8, 0.34]],
	"sublevel9": [[0, -6.7, 0.02, 1.7, 0.26], [21.4, 9.2, 0.02, 1.6, 0.26], [17.4, 7.2, 1.0, 1.1, 0.22], [9.6, 9.5, 7.3, 1.5, 0.28], [-9.6, 9.5, 7.3, 1.5, 0.28], [-2.6, 7.6, 0.05, 1.6, 0.24]],
}

var map: GameMap
var quality := 1
var env: Environment
var moon: DirectionalLight3D
var mats: Array[ShaderMaterial] = []

static var _glow_mesh: QuadMesh


static func dress(m: GameMap, q: int) -> MapLook:
	var l := MapLook.new()
	l.name = "Look"
	l.map = m
	l.quality = q
	l._build()
	return l


func _mat(shader: String, params := {}) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/%s.gdshader" % shader)
	for k: String in params:
		m.set_shader_parameter(k, params[k])
	mats.append(m)
	return m


func _build() -> void:
	var look := map.look
	var e: Dictionary = look.env
	var dir := map.scene_file_path.get_base_dir()
	var metal := PackedFloat32Array()
	metal.resize(24)
	for i: int in METAL:
		metal[i] = 1.0
	var wet: float = look.wet
	var snow: float = look.snow
	var shared := {"surf_a": load("res://assets/textures/world_a.webp"), "surf_n": load("res://assets/textures/world_n.webp"), "noise": load("res://assets/textures/noise.webp"),
		"metal": metal, "quality": quality, "gain": look.gain, "wet": wet, "snow": snow}
	# moon: a real light with shadows from Medium up, a cheap term in the shaders on Low
	var mo: Variant = look.moon
	if mo:
		var aim := Vector3(mo.aim[0], mo.aim[1], mo.aim[2]).normalized()
		var c := Color(mo.color[0], mo.color[1], mo.color[2])
		if quality > 0:
			moon = DirectionalLight3D.new()
			moon.light_color = c
			moon.light_energy = float(mo.power) * 3.14159
			moon.light_bake_mode = Light3D.BAKE_DISABLED
			moon.shadow_enabled = true
			moon.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL if quality == 1 else DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
			moon.directional_shadow_max_distance = 34.0 if quality == 1 else 48.0
			moon.directional_shadow_split_1 = 0.28
			moon.directional_shadow_fade_start = 0.8
			moon.shadow_bias = 0.05
			moon.shadow_normal_bias = 1.6
			moon.light_specular = 0.7
			add_child(moon)
			moon.look_at_from_position(-aim * 50, Vector3.ZERO)
		else:
			shared.moon = Vector3(c.r, c.g, c.b) * float(mo.power)
			shared.moon_dir = -aim
	var lm: ShaderMaterial = _mat("snow_lm" if snow > 0 else "world_lm", shared)
	lm.set_shader_parameter("lm_light", load(dir + "/light.webp"))
	lm.set_shader_parameter("lm_dir", load(dir + "/dir.webp"))
	lm.set_shader_parameter("lm_range", look.range)
	var vx: ShaderMaterial = _mat("snow_vx" if snow > 0 else "world_vx", shared)
	for c: MeshInstance3D in map.get_node("Chunks").get_children():
		c.material_override = lm if c.get_meta("lit") == "lm" else vx
		if c.get_meta("zone") == "detail":
			c.visibility_range_end = [16.0, 28.0, 45.0][quality]
			c.visibility_range_end_margin = 2.0
	var thin := {"Decals": ["decal", {"atlas": load("res://assets/textures/decals.webp")}, -3], "Glass": ["glass", {"noise": shared.noise, "quality": quality}, 0], "Mesh": ["mesh", {}, -1]}
	for k: String in thin:
		var mat := _mat(thin[k][0], (thin[k][1] as Dictionary).merged({"gain": look.gain, "wet": wet, "moon": shared.get("moon", Vector3.ZERO), "moon_dir": shared.get("moon_dir", Vector3.UP)}))
		mat.render_priority = thin[k][2]
		if k == "Glass" and map.has_node("Panes"):
			for p: MeshInstance3D in map.get_node("Panes").get_children():  # G: glass that can break, B: uprights of its frame
				p.material_override = mat if p.name.begins_with("G") else vx
		var n: MeshInstance3D = map.get_node_or_null(k)
		if n:
			n.material_override = mat
			n.sorting_offset = -50.0 if k == "Decals" else 0.0
	_sky(e)
	_lamps(look.lamps, float(e.get("haze", 1.0)))
	_reflections(look.reflect)
	if e.has("water"):
		_water(e.water, e.get("glitter", [0.9, 0.5, 0.2]))
	_weather(e)
	Settings.changed.connect(func(_k: String) -> void: _tune())
	_tune()


## The parts of the picture a player can change while it is running.
func _tune() -> void:
	var e: Dictionary = map.look.env
	env.tonemap_exposure = float(e.get("exposure", 1.4)) * float(Settings.v.brightness)
	env.glow_enabled = Settings.v.bloom
	env.glow_intensity = float(e.get("glow", 0.7)) * float(Settings.v.bloom_strength)


func _sky(e: Dictionary) -> void:
	env = Environment.new()
	env.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	if e.has("sky"):
		env.background_mode = Environment.BG_SKY
		env.sky = Sky.new()
		env.sky.radiance_size = Sky.RADIANCE_SIZE_128 if quality < 2 else Sky.RADIANCE_SIZE_256
		env.sky.process_mode = Sky.PROCESS_MODE_QUALITY
		var p := PanoramaSkyMaterial.new()
		p.panorama = load("res://assets/textures/sky_%s.webp" % e.sky)
		p.energy_multiplier = float(e.get("sky_power", 1.0))
		env.sky.sky_material = p
		env.sky_rotation = Vector3(0, PI, 0)
		env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	else:
		env.background_mode = Environment.BG_COLOR
		env.background_color = Color(e.fog[0], e.fog[1], e.fog[2])
		env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	env.fog_light_color = Color(e.fog[0], e.fog[1], e.fog[2])
	env.fog_light_energy = 1.0
	env.fog_density = float(e.get("fog_density", 0.01))
	env.fog_sky_affect = float(e.get("fog_sky", 0.25))
	env.fog_aerial_perspective = 0.0
	env.glow_normalized = false
	env.glow_strength = 0.9
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.1
	env.glow_hdr_scale = 1.6
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
	for i in 7:
		env.set_glow_level(i, [0.0, 0.5, 0.8, 0.7, 0.5, 0.0, 0.0][i])
	env.adjustment_enabled = true
	env.adjustment_contrast = float(e.get("contrast", 1.06))
	env.adjustment_saturation = float(e.get("saturation", 1.08))
	var w := WorldEnvironment.new()
	w.environment = env
	add_child(w)


func _lamps(lamps: Array, haze: float) -> void:
	var halos: Array = lamps.filter(func(l: Dictionary) -> bool: return float(l.glow) > 0)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = QuadMesh.new()
	(mm.mesh as QuadMesh).size = Vector2.ONE
	mm.instance_count = halos.size()
	for i in halos.size():
		var l: Dictionary = halos[i]
		mm.set_instance_transform(i, Transform3D(Basis().scaled(Vector3.ONE * float(l.glow)), Vector3(l.pos[0], l.pos[1], l.pos[2])))
		mm.set_instance_color(i, Color(l.color[0], l.color[1], l.color[2]))
		mm.set_instance_custom_data(i, Color(float(l.flicker), 0, 0))
	var mi := MultiMeshInstance3D.new()
	mi.name = "Halos"
	mi.multimesh = mm
	mi.material_override = _mat("glow", {"tex": load("res://assets/fx/glow.webp"), "haze": haze})
	mi.material_override.render_priority = 3
	mi.custom_aabb = AABB(Vector3(-400, -50, -400), Vector3(800, 200, 800))
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	var cones: Array = lamps.filter(func(l: Dictionary) -> bool: return float(l.cone) > 0)
	if quality == 0 or cones.is_empty():
		return
	var cm := MultiMesh.new()
	cm.transform_format = MultiMesh.TRANSFORM_3D
	cm.use_colors = true
	cm.mesh = _cone()
	cm.instance_count = cones.size()
	for i in cones.size():
		var l: Dictionary = cones[i]
		var y := -Vector3(l.aim[0], l.aim[1], l.aim[2]).normalized()
		var x := y.cross(Vector3(0.31, 0.1, 0.9)).normalized()
		var r := tan(deg_to_rad(minf(float(l.angle), 100.0) * 0.5)) * float(l.cone) * 0.72
		cm.set_instance_transform(i, Transform3D(Basis(x * r, y * float(l.cone), x.cross(y) * r), Vector3(l.pos[0], l.pos[1], l.pos[2])))
		cm.set_instance_color(i, Color(l.color[0], l.color[1], l.color[2]))
	var ci := MultiMeshInstance3D.new()
	ci.name = "Shafts"
	ci.multimesh = cm
	ci.material_override = _mat("shaft", {"power": 0.05 * haze})
	ci.material_override.render_priority = 2
	ci.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(ci)


## Open cone from a small ring at y = 0 to radius 1 at y = -1.
static func _cone() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 20
	for i in n:
		for t: Array in [[i, 0], [i + 1, 0], [i + 1, 1], [i, 0], [i + 1, 1], [i, 1]]:
			var a := TAU * float(t[0]) / n
			var r := 0.06 if t[1] == 0 else 1.0
			st.set_normal(Vector3(cos(a), 0.9, sin(a)).normalized())
			st.set_uv(Vector2(float(t[0]) / n, t[1]))
			st.add_vertex(Vector3(cos(a) * r, -float(t[1]), sin(a) * r))
	return st.commit()


func _reflections(rooms: Array) -> void:
	for r: Dictionary in rooms:
		var p := ReflectionProbe.new()
		p.size = Vector3(r.size[0], r.size[2], r.size[1]) + Vector3.ONE * 0.4
		p.position = Vector3(r.pos[0], r.pos[2], -r.pos[1])
		var eye: Array = r.get("eye", [0, 0, 0])  # where the picture is taken, away from the middle when something stands there
		p.origin_offset = Vector3(eye[0], eye[2], -eye[1])
		p.box_projection = bool(r.inside)
		p.interior = bool(r.inside)
		p.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
		p.update_mode = ReflectionProbe.UPDATE_ONCE
		p.cull_mask = 1
		p.max_distance = 90.0 if not r.inside else 40.0
		p.blend_distance = 0.8
		p.enable_shadows = false
		p.mesh_lod_threshold = 4.0
		add_child(p)


func _water(w: Array, g: Array) -> void:
	var p := PlaneMesh.new()
	p.size = Vector2(w[1] - w[0], w[3] - w[2])
	p.subdivide_width = 12
	p.subdivide_depth = 12
	var mi := MeshInstance3D.new()
	mi.name = "Water"
	mi.mesh = p
	mi.position = Vector3((w[0] + w[1]) * 0.5, w[4], -(w[2] + w[3]) * 0.5)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.material_override = _mat("water", {"noise": load("res://assets/textures/noise.webp"), "glitter": Vector3(g[0], g[1], g[2])})
	add_child(mi)


## Falling, hitting the ground, drifting along it, and the dust in every room: four kinds of the same shader.
func _weather(e: Dictionary) -> void:
	var snow: float = e.get("snowfall", 0.0)
	var rain: float = e.get("rain", 0.0)
	if snow > 0.0:
		_flakes("Weather", 1, int([260, 500, 1100][quality] * snow), {"speed": 1.3, "alpha": 0.2, "tint": Color(0.85, 0.9, 0.97)})
		if quality > 0:
			_flakes("Drift", 3, [0, 16, 34][quality], {"speed": 0.34, "alpha": 0.34, "tint": Color(0.40, 0.49, 0.62), "box": Vector3(30, 12, 30)})
	elif rain > 0.0:
		_flakes("Weather", 0, int([260, 500, 1100][quality] * rain), {"speed": 15.0, "alpha": 0.16, "tint": Color(0.62, 0.70, 0.80)})
		_flakes("Splashes", 2, int([70, 190, 420][quality] * rain), {"speed": 3.2, "alpha": 0.5, "tint": Color(0.50, 0.58, 0.68), "box": Vector3(15, 12, 15)})
	if quality > 0:
		_flakes("Motes", 4, [0, 90, 220][quality], {"speed": 0.035, "alpha": 0.16, "tint": Color(0.9, 0.84, 0.72), "box": Vector3(9, 5, 9)})


func _flakes(title: String, kind: int, n: int, p: Dictionary) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for i in n:
		var at := Vector3(rng.randf(), rng.randf(), rng.randf())
		for uv: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
			st.set_uv(uv)
			st.add_vertex(at)
	var mi := MeshInstance3D.new()
	mi.name = title
	mi.mesh = st.commit()
	mi.custom_aabb = AABB(Vector3(-500, -500, -500), Vector3(1000, 1000, 1000))
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.material_override = _mat("rain", p.merged({"roof": map.look.roof, "area": map.look.roof_area, "flake": float(kind), "noise": load("res://assets/textures/noise.webp")}))
	mi.material_override.render_priority = 4
	add_child(mi)
