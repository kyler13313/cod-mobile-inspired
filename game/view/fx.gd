class_name Fx
extends Node3D
## Short-lived effects. Three ring buffers (particles, marks, cases), a handful of pooled lights, no node creation during play.

enum { SMOKE, FIRE, FLASH, SPARK, BLOOD, GLOW }
const MARKS := {"metal": 1, "wood": 2, "glass": 3}

var now := 0.0
var field: LightField
var quality := 1
var _p: MultiMesh
var _pm: ShaderMaterial
var _pi := 0
var _m: MultiMesh
var _mm: ShaderMaterial
var _mi := 0
var _c: MultiMesh
var _cm: ShaderMaterial
var _ci := 0
var _lights: Array[OmniLight3D] = []
var _fade: Array[float] = []
var _clouds: Array = []  ## smoke screens: [pos, until, next puff]


func setup(f: LightField, q: int) -> void:
	field = f
	quality = q
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	_pm = ShaderMaterial.new()
	_pm.shader = load("res://shaders/particle.gdshader")
	for n: String in ["smoke", "fire", "flash", "blood", "spark", "glow"]:
		_pm.set_shader_parameter(n + "_tex", load("res://assets/fx/%s.webp" % n))
	_pm.render_priority = 6
	_p = _ring(quad, _pm, [220, 420, 700][q])
	_mm = ShaderMaterial.new()
	_mm.shader = load("res://shaders/mark.gdshader")
	_mm.set_shader_parameter("atlas", load("res://assets/fx/marks.webp"))
	_mm.set_shader_parameter("blood_tex", load("res://assets/fx/blood.webp"))
	_mm.set_shader_parameter("scorch_tex", load("res://assets/fx/scorch.webp"))
	_mm.render_priority = -2
	_m = _ring(quad, _mm, [40, 80, 140][q])
	var shell := CylinderMesh.new()
	shell.top_radius = 0.12
	shell.bottom_radius = 0.15
	shell.height = 1.0
	shell.radial_segments = 6
	shell.rings = 0
	_cm = ShaderMaterial.new()
	_cm.shader = load("res://shaders/casing.gdshader")
	_c = _ring(shell, _cm, 24)
	for i in [1, 2, 4][q]:
		var l := OmniLight3D.new()
		l.light_bake_mode = Light3D.BAKE_DISABLED
		l.omni_attenuation = 1.6
		l.visible = false
		add_child(l)
		_lights.append(l)
		_fade.append(0.0)


func _ring(mesh: Mesh, mat: Material, n: int) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = n
	for i in n:
		mm.set_instance_custom_data(i, Color(-1000, 0.1, 0, 0))
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = mat
	mi.custom_aabb = AABB(Vector3.ONE * -400, Vector3.ONE * 800)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	return mm


func _process(dt: float) -> void:
	now += dt
	_pm.set_shader_parameter("now", now)
	_mm.set_shader_parameter("now", now)
	_cm.set_shader_parameter("now", now)
	for i in _lights.size():
		if _lights[i].visible:
			_lights[i].light_energy *= exp(-_fade[i] * dt)
			if _lights[i].light_energy < 0.03:
				_lights[i].visible = false
	for c: Array in _clouds.duplicate():
		if now > c[1]:
			_clouds.erase(c)
		elif now > c[2]:
			c[2] = now + (0.11 if quality > 0 else 0.2)
			var a := randf() * TAU
			var r := sqrt(randf()) * 2.6
			spawn(SMOKE, c[0] + Vector3(cos(a) * r, randf_range(0.2, 1.9), sin(a) * r), Vector3(cos(a), 0.25, sin(a)) * 0.35, [randf_range(2.4, 3.4), 4.6], randf_range(3.0, 4.2), Color(_lit(c[0]), 0.95), 0.0, 0.3, 0.0, randf_range(-0.2, 0.2))


## size: [first, last]
func spawn(kind: int, at: Vector3, vel: Vector3, size: Array, life: float, c := Color.WHITE, gravity := 0.0, drag := 0.0, stretch := 0.0, spin := 0.0, delay := 0.0) -> void:
	_pi = (_pi + 1) % _p.instance_count
	_p.set_instance_transform(_pi, Transform3D(vel, Vector3(gravity, drag, spin), Vector3(size[0], size[1], stretch), at))
	_p.set_instance_color(_pi, c)
	_p.set_instance_custom_data(_pi, Color(now + delay, life, kind, randf()))


## Ambient light at a place, for things that do not glow.
func _lit(at: Vector3) -> Color:
	if field == null:
		return Color(0.3, 0.3, 0.32)
	var s := field.sample(at)
	return Color(s[0].w + 0.01, s[1].w + 0.01, s[2].w + 0.012) * 1.15


func flash_light(at: Vector3, c: Color, energy: float, reach: float, fade: float) -> void:
	var best := 0
	for i in _lights.size():
		if not _lights[i].visible:
			best = i
			break
		if _lights[i].light_energy < _lights[best].light_energy:
			best = i
	var l := _lights[best]
	l.global_position = at
	l.light_color = c
	l.light_energy = energy
	l.omni_range = reach
	l.visible = true
	_fade[best] = fade


## near: the local player's own weapon, drawn larger than life because it sits in front of the eye.
func muzzle(at: Vector3, dir: Vector3, w: Dictionary, silent: bool, near: bool) -> void:
	var cls: String = w.get("class", "ar")
	var c := Color(1.0, 0.78, 0.5)
	if cls == "wonder":
		c = Color(0.4, 0.8, 1.0)
	if not silent:
		var s: float = {"pistol": 0.20, "smg": 0.24, "shotgun": 0.42, "sniper": 0.46, "launcher": 0.5}.get(cls, 0.30) * (0.62 if near else 1.25)
		spawn(FLASH, at + dir * s * 0.15, Vector3.ZERO, [s, s * 1.15], 0.045, c)
		spawn(GLOW, at, Vector3.ZERO, [s * 2.6, s * 2.0], 0.07, c * 0.5)
		if near or quality > 0:
			flash_light(at + dir * 0.25, c, 2.6, 7.5, 30.0)
	var g := _lit(at)
	for i in 2 if near else 1:
		spawn(SMOKE, at, dir * randf_range(0.6, 1.4) + Vector3(0, 0.2, 0), [0.05, 0.34 if near else 0.5], randf_range(0.3, 0.55), Color(g, 0.16), -0.3, 2.0, 0.0, randf_range(-1, 1))


func casing(at: Vector3, right: Vector3, shell: bool) -> void:
	_ci = (_ci + 1) % _c.instance_count
	var v := right * randf_range(1.5, 2.2) + Vector3(0, randf_range(1.3, 1.9), 0)
	_c.set_instance_transform(_ci, Transform3D(v, Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)).normalized() * randf_range(14, 26), Vector3(0.055 if shell else 0.026, 0, 0), at))
	_c.set_instance_color(_ci, _lit(at) * (Color(1.1, 0.16, 0.10) if shell else Color(1.5, 1.05, 0.45)))
	_c.set_instance_custom_data(_ci, Color(now, 0.75, 0, 0))


func tracer(from: Vector3, to: Vector3, c := Color(1.0, 0.72, 0.38)) -> void:
	var d := to - from
	var l := d.length()
	if l < 4.0:
		return
	var v := 170.0
	d /= l
	spawn(SPARK, from + d * 1.5, d * v, [0.030, 0.030], maxf((l - 2.5) / v, 0.012), Color(c, 2.2), 0.0, 0.0, 0.012)


func impact(at: Vector3, n: Vector3, kind: String) -> void:
	if kind == "flesh":
		blood(at, n)
		return
	if kind == "" or n == Vector3.ZERO:
		return
	var g := _lit(at + n * 0.3)
	match kind:
		"metal":
			for i in [3, 5, 8][quality]:
				spawn(SPARK, at, (n + _rand() * 0.9).normalized() * randf_range(2.5, 8.0), [0.012, 0.006], randf_range(0.12, 0.38), Color(1.0, 0.66, 0.3, 2.4), 12.0, 1.0, 0.018)
			spawn(GLOW, at + n * 0.03, Vector3.ZERO, [0.30, 0.12], 0.08, Color(1.0, 0.7, 0.35, 0.8))
			spawn(SMOKE, at, n * 0.6, [0.05, 0.32], 0.35, Color(g, 0.22), 0.0, 2.5)
		"wood":
			for i in [2, 3, 5][quality]:
				spawn(SPARK, at, (n + _rand() * 0.8).normalized() * randf_range(1.5, 4.0), [0.014, 0.010], randf_range(0.3, 0.55), Color(g * Color(0.75, 0.5, 0.3), 1.0), 9.0, 1.0, 0.012)
			spawn(SMOKE, at, n * 0.9, [0.08, 0.5], 0.5, Color(g * Color(0.8, 0.62, 0.45), 0.5), 0.3, 2.5)
		"glass":
			for i in [3, 5, 8][quality]:
				spawn(SPARK, at, (n + _rand() * 0.9).normalized() * randf_range(1.0, 4.0), [0.016, 0.010], randf_range(0.3, 0.6), Color(g * 1.6, 1.2), 9.0, 0.5, 0.006)
		"snow":
			spawn(SMOKE, at, n * 1.6, [0.10, 0.9], 0.7, Color(g * 1.5, 0.9), 1.5, 2.0)
			spawn(SMOKE, at, n * 0.8 + _rand() * 0.5, [0.06, 0.5], 0.5, Color(g * 1.5, 0.9), 2.0, 2.0)
		"water":
			spawn(SMOKE, at, Vector3(0, 2.4, 0), [0.08, 0.5], 0.5, Color(g * 1.3, 0.7), 7.0, 0.5)
		_:
			var tone := Color(0.85, 0.82, 0.76) if kind != "dirt" else Color(0.5, 0.42, 0.34)
			spawn(SMOKE, at, n * randf_range(1.2, 2.0), [0.08, 0.62], 0.6, Color(g * tone, 0.75), 0.4, 2.6, 0.0, randf_range(-1, 1))
			spawn(SMOKE, at, (n + _rand() * 0.5) * 0.8, [0.05, 0.4], 0.45, Color(g * tone, 0.6), 0.6, 2.4)
			for i in [1, 3, 5][quality]:
				spawn(SPARK, at, (n + _rand() * 0.8).normalized() * randf_range(1.5, 4.5), [0.016, 0.012], randf_range(0.25, 0.5), Color(g * tone * 0.8, 1.0), 10.0, 0.8, 0.004)
	if kind != "water":
		mark(at, n, MARKS.get(kind, 0), randf_range(0.09, 0.13) if kind != "metal" else 0.065, 18.0)


func mark(at: Vector3, n: Vector3, cell: int, size: float, life: float, a := 1.0) -> void:
	_mi = (_mi + 1) % _m.instance_count
	var x := n.cross(Vector3(0.31, 0.77, 0.53)).normalized().rotated(n, randf() * TAU)
	_m.set_instance_transform(_mi, Transform3D(Basis(x * size, n.cross(x) * size, n * size), at + n * 0.004))
	_m.set_instance_color(_mi, Color(_lit(at + n * 0.25), a))
	_m.set_instance_custom_data(_mi, Color(cell, now, life, 0))


func blood(at: Vector3, n: Vector3) -> void:
	var g := _lit(at)
	var c := Color(g.r * 1.5 + 0.04, g.g * 0.8, g.b * 0.8)
	spawn(BLOOD, at, n * 0.8, [0.10, 0.42], 0.24, Color(c, 0.9), 2.0, 2.0, 0.0, randf_range(-2, 2))
	spawn(SMOKE, at, n * 0.7, [0.08, 0.55], 0.4, Color(c.r * 0.55, c.g * 0.10, c.b * 0.08, 0.6), 0.5, 2.5)
	for i in quality + 1:
		spawn(SPARK, at, (n + _rand() * 0.8).normalized() * randf_range(1.0, 3.2), [0.016, 0.010], randf_range(0.25, 0.45), Color(c.r * 0.4, 0.004, 0.003, 1.0), 9.0, 0.6, 0.010)


func explosion(at: Vector3, big := 1.0) -> void:
	flash_light(at + Vector3(0, 0.6, 0), Color(1.0, 0.62, 0.3), 14.0 * big, 17.0, 6.5)
	spawn(GLOW, at + Vector3(0, 0.5, 0), Vector3.ZERO, [9.0 * big, 5.0], 0.20, Color(1.0, 0.7, 0.4, 2.0))
	var g := _lit(at + Vector3(0, 1, 0))
	for i in [5, 8, 12][quality]:
		var d := (_rand() + Vector3(0, 0.7, 0)).normalized()
		spawn(FIRE, at + d * 0.4, d * randf_range(2.0, 6.0), [0.8, randf_range(1.9, 2.9) * big], randf_range(0.28, 0.55), Color(1, 1, 1), -1.0, 3.5, 0.0, randf_range(-2, 2))
	for i in [6, 10, 16][quality]:
		var d := (_rand() + Vector3(0, 0.8, 0)).normalized()
		spawn(SMOKE, at + d * 0.5, d * randf_range(1.5, 5.0), [1.2, randf_range(3.0, 4.6) * big], randf_range(1.2, 2.6), Color(g * 0.55 + Color(0.012, 0.011, 0.010), 0.85), -0.35, 2.2, 0.0, randf_range(-0.5, 0.5), 0.05)
	for i in [8, 16, 28][quality]:
		spawn(SPARK, at, (_rand() + Vector3(0, 0.6, 0)).normalized() * randf_range(6.0, 19.0), [0.035, 0.012], randf_range(0.35, 1.0), Color(1.0, 0.6, 0.25, 3.0), 11.0, 0.9, 0.012)
	var ground := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(at + Vector3(0, 0.3, 0), at - Vector3(0, 1.2, 0), 1))
	if ground:
		mark(ground.position, ground.normal, 8, 3.8 * sqrt(big), 30.0)


func stun(at: Vector3) -> void:
	flash_light(at + Vector3(0, 0.3, 0), Color(0.9, 0.95, 1.0), 20.0, 16.0, 12.0)
	spawn(GLOW, at, Vector3.ZERO, [11.0, 3.0], 0.16, Color(0.9, 0.95, 1.0, 3.0))
	for i in 12:
		spawn(SPARK, at, _rand() * randf_range(4, 12), [0.03, 0.01], randf_range(0.2, 0.5), Color(0.9, 0.95, 1, 3), 8.0, 1.0, 0.012)
	for i in 4:
		spawn(SMOKE, at, _rand() * 1.5, [0.5, 1.8], 1.0, Color(_lit(at), 0.5), -0.2, 2.0)


func smoke_screen(at: Vector3, seconds: float) -> void:
	_clouds.append([at, now + seconds, now])
	for i in 9:
		var a := i / 9.0 * TAU
		spawn(SMOKE, at + Vector3(0, 0.4, 0), Vector3(cos(a) * 3.4, randf_range(0.3, 1.6), sin(a) * 3.4), [0.5, 4.2], 3.4, Color(_lit(at + Vector3(0, 1, 0)), 0.95), 0.0, 1.5)


func arc(from: Vector3, pts: Array) -> void:
	var a := from
	for q: Vector3 in pts:
		var n := 9
		var last := a
		for i in range(1, n + 1):
			var p := a.lerp(q, i / float(n)) + (_rand() * 0.16 if i < n else Vector3.ZERO)
			var d := p - last
			# one stretched spark per segment: no speed, the length comes from the stretch factor
			spawn(SPARK, (p + last) * 0.5, d.normalized() * 0.01, [d.length() * 0.0 + 0.055, 0.02], 0.16, Color(0.35, 0.75, 1.0, 4.0), 0.0, 0.0, d.length() * 50.0)
			last = p
		spawn(GLOW, q, Vector3.ZERO, [1.3, 0.4], 0.2, Color(0.35, 0.75, 1.0, 1.4))
		flash_light(q, Color(0.4, 0.75, 1.0), 3.0, 6.0, 12.0)
		a = q


static func _rand() -> Vector3:
	return Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1))
