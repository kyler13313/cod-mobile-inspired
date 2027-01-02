class_name Fx
extends Node3D
## Short-lived effects. Ring buffers (particles, marks, cases, chips), a handful of pooled lights, no node creation during play.
## Smoke, fire, dust, flames, steam and blood are films out of a fluid simulation and a drop simulation: art/vfx.py.

enum { SMOKE, FIRE, FLASH, SPARK, BLOOD, GLOW, JET, FLARE, FLAME, STEAM, RING }
const MARKS := {"metal": 1, "wood": 2, "glass": 3}
## What a surface is made of inside: colour, how much dust a bullet raises, chips (pieces on High, length, shine)
const STUFF := {
	"concrete": [Color(0.86, 0.83, 0.77), 0.80, 8, 1.2, 0.0],
	"metal": [Color(0.55, 0.55, 0.57), 0.22, 2, 1.6, 1.0],
	"wood": [Color(0.72, 0.54, 0.36), 0.55, 8, 4.0, 0.0],
	"glass": [Color(0.80, 0.90, 0.92), 0.25, 9, 1.0, 2.5],
	"snow": [Color(1.55, 1.62, 1.72), 0.95, 7, 1.0, 0.0],
	"dirt": [Color(0.46, 0.37, 0.28), 0.90, 8, 1.1, 0.0],
	"water": [Color(1.05, 1.15, 1.25), 0.60, 0, 1.0, 0.0],
}

var now := 0.0
var field: LightField
var quality := 1
var wind := Vector3(0.35, 0, 0.1)
var vents: Array = []  ## steady steam: [place, size, opacity, next puff]
var fires: Array = []  ## small fires that burn all the time: [place, size, next flame, next smoke, lamp or null]
var broken: Array[Vector3] = []  ## lamps with a loose contact
var _spark_t := 3.0
var _p: MultiMesh
var _pm: ShaderMaterial
var _m: MultiMesh
var _mm: ShaderMaterial
var _c: MultiMesh
var _b: MultiMesh
var _cm: ShaderMaterial
var _next := {}  ## ring -> last place written
var _lights: Array[OmniLight3D] = []
var _fade: Array[float] = []
var _clouds: Array = []  ## smoke screens: [pos, until, next puff, floor]


func setup(f: LightField, q: int) -> void:
	field = f
	quality = q
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	_pm = ShaderMaterial.new()
	_pm.shader = load("res://shaders/particle.gdshader")
	_pm.set_shader_parameter("books", load("res://assets/fx/books.webp"))
	for n: String in ["spark", "glow"]:
		_pm.set_shader_parameter(n + "_tex", load("res://assets/fx/%s.webp" % n))
	_pm.render_priority = 6
	_p = _ring(quad, _pm, [260, 520, 900][q])
	_mm = ShaderMaterial.new()
	_mm.shader = load("res://shaders/mark.gdshader")
	_mm.set_shader_parameter("atlas", load("res://assets/fx/marks.webp"))
	_mm.set_shader_parameter("blood_tex", load("res://assets/fx/stains.webp"))
	_mm.set_shader_parameter("scorch_tex", load("res://assets/fx/scorch.webp"))
	_mm.render_priority = -2
	_m = _ring(quad, _mm, [50, 100, 170][q])
	var shell := CylinderMesh.new()
	shell.top_radius = 0.12
	shell.bottom_radius = 0.15
	shell.height = 1.0
	shell.radial_segments = 6
	shell.rings = 0
	_cm = ShaderMaterial.new()
	_cm.shader = load("res://shaders/casing.gdshader")
	_c = _ring(shell, _cm, [16, 40, 70][q])
	_b = _ring(_chip(), _cm, [40, 90, 170][q])
	for i in [1, 2, 4][q]:
		var l := OmniLight3D.new()
		l.light_bake_mode = Light3D.BAKE_DISABLED
		l.omni_attenuation = 1.6
		l.visible = false
		add_child(l)
		_lights.append(l)
		_fade.append(0.0)


## A broken piece: a box whose corners do not fit.
static func _chip() -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	var p: Array[Vector3] = []
	for i in 8:
		p.append(Vector3((i & 1) - 0.5, ((i >> 1) & 1) - 0.5, ((i >> 2) & 1) - 0.5) * rng.randf_range(0.55, 1.2))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for q: Array in [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]]:
		for t: Array in [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]:
			st.set_normal((p[t[2]] - p[t[0]]).cross(p[t[1]] - p[t[0]]).normalized())
			for k: int in t:
				st.add_vertex(p[k])
	return st.commit()


func _ring(mesh: Mesh, mat: Material, n: int) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = n
	for i in n:
		mm.set_instance_custom_data(i, Color(-1000, -1000, 0.1, 0))
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = mat
	mi.custom_aabb = AABB(Vector3.ONE * -400, Vector3.ONE * 800)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	_next[mm] = 0
	return mm


func _put(ring: MultiMesh, t: Transform3D, c: Color, data: Color) -> void:
	var i: int = (_next[ring] + 1) % ring.instance_count
	_next[ring] = i
	ring.set_instance_transform(i, t)
	ring.set_instance_color(i, c)
	ring.set_instance_custom_data(i, data)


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
			c[2] = now + (0.10 if quality > 0 else 0.17)
			var a := randf() * TAU
			var r := sqrt(randf()) * 2.5
			spawn(SMOKE, c[0] + Vector3(cos(a) * r, randf_range(0.3, 1.8), sin(a) * r), Vector3(cos(a), 0.25, sin(a)) * 0.35, [3.0, 5.0], randf_range(3.4, 4.6), Color(_lit(c[0]), 1.0), 0.0, 0.3, c[3], randf_range(-0.12, 0.12))
	_idle(dt)


## Things that happen without anybody: steam out of drains and pipes, sparks out of broken lamps. Only near the eye.
func _idle(dt: float) -> void:
	for v: Array in vents:
		if now > v[3]:
			v[3] = now + 2.2
			if v[0].distance_squared_to(Sfx.ear) < 1200.0:
				spawn(STEAM, v[0], wind * 0.5, [v[1], v[1] * 1.15], 4.4, Color(_lit(v[0] + Vector3.UP) * 1.25, v[2]))
	for f: Array in fires:
		var near: bool = f[0].distance_squared_to(Sfx.ear) < 1600.0
		if f[4]:
			f[4].visible = near
			f[4].light_energy = 1.25 + 0.30 * sin(now * 11.0) + 0.22 * sin(now * 17.3 + 1.0) + 0.16 * sin(now * 31.0)
		if not near:
			continue
		if now > f[2]:
			f[2] = now + 1.9  # short turns: a busy fight overwrites old pieces
			spawn(FLAME, f[0], Vector3.ZERO, [f[1], f[1]], 2.7)
		if now > f[3]:
			f[3] = now + 0.45
			spawn(SMOKE, f[0] + Vector3.UP * f[1] * 0.75, Vector3.UP * 0.8 + wind * 0.7, [0.25, 1.5], 3.0, Color(_lit(f[0]) * 0.5, 0.32), -0.05, 0.5, 0.0, randf_range(-0.2, 0.2))
			spawn(GLOW, f[0] + Vector3.UP * f[1] * 0.35, Vector3.ZERO, [f[1] * 2.6, f[1] * 2.4], 0.9, Color(1.0, 0.45, 0.15, 0.30))
			if randf() < 0.5:
				spawn(SPARK, f[0] + Vector3.UP * 0.2, Vector3(randf_range(-0.3, 0.3), 1.4, randf_range(-0.3, 0.3)) + wind, [0.016, 0.006], randf_range(0.8, 1.8), Color(1.0, 0.45, 0.14, 2.4), -0.3, 0.5, 0.012)
	_spark_t -= dt
	if _spark_t < 0.0:
		_spark_t = randf_range(1.4, 5.0)
		var close := broken.filter(func(p: Vector3) -> bool: return p.distance_squared_to(Sfx.ear) < 500.0)
		if close:
			var at: Vector3 = close.pick_random()
			sparks(at, Vector3.DOWN, [7, 14, 24][quality], 2.4)
			flash_light(at + Vector3.DOWN * 0.3, Color(1.0, 0.8, 0.5), 1.4, 5.0, 14.0)
			Sfx.at("arc", at, -17.0, 3.0, 16.0, 1.7)


## The engine stores these four numbers with 11 bits each. The time in two parts stays exact to 2 ms for more than two hours.
static func _born(t: float, life: float, rest: float) -> Color:
	var part := floorf(t * 0.25)
	return Color(part, t - part * 4.0, life, rest)


## Burns on whatever is below this point.
func fire(above: Vector3, size: float) -> void:
	var at := Vector3(above.x, _ground(above) - 0.03, above.z)
	var l: OmniLight3D = null
	if quality > 0:
		l = OmniLight3D.new()
		l.light_bake_mode = Light3D.BAKE_DISABLED
		l.light_color = Color(1.0, 0.52, 0.22)
		l.omni_range = 6.0
		l.omni_attenuation = 1.4
		l.light_specular = 0.4
		add_child(l)
		l.position = at + Vector3.UP * (size * 0.5 + 0.25)
	fires.append([at, size, 0.0, 0.0, l])


## size: [first, last]
func spawn(kind: int, at: Vector3, vel: Vector3, size: Array, life: float, c := Color.WHITE, gravity := 0.0, drag := 0.0, stretch := 0.0, spin := 0.0, delay := 0.0) -> void:
	_put(_p, Transform3D(vel, Vector3(gravity, drag, spin), Vector3(size[0], size[1], stretch), at), c, _born(now + delay, life, kind + randf() * 0.95))


## Something solid: it flies, bounces and lies there.
func _toss(ring: MultiMesh, at: Vector3, vel: Vector3, size: float, long: float, ground: float, c: Color, life: float, bounce: float) -> void:
	_put(ring, Transform3D(vel, _rand().normalized() * randf_range(3, 11), Vector3(size, ground, long), at), c, _born(now, life, bounce))


## Ambient light at a place, for things that do not glow.
func _lit(at: Vector3) -> Color:
	if field == null:
		return Color(0.3, 0.3, 0.32)
	var s := field.sample(at)
	return Color(s[0].w + 0.01, s[1].w + 0.01, s[2].w + 0.012) * 1.15


func _ray(from: Vector3, to: Vector3) -> Dictionary:
	return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, 1))


## The floor a cloud stands on, packed into the stretch of a particle; the shader lets smoke thin out towards it.
static func _low(y: float) -> float:
	return -1000.0 - y


func _ground(at: Vector3) -> float:
	var hit := _ray(at, at - Vector3(0, 7, 0))
	return hit.position.y if hit else at.y - 7.0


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


func sparks(at: Vector3, n: Vector3, count: int, speed := 4.0, c := Color(1.0, 0.62, 0.26, 2.6)) -> void:
	for i in count:
		var v := (n + _rand() * 0.9).normalized() * randf_range(0.4, 1.6) * speed
		spawn(SPARK, at, v, [0.014, 0.005], randf_range(0.15, 0.75), c, 10.0, 0.9, 0.016)
	spawn(GLOW, at + n * 0.03, Vector3.ZERO, [0.42, 0.14], 0.10, Color(c.r, c.g, c.b, 0.9))


## near: the local player's own weapon, drawn larger than life because it sits in front of the eye.
func muzzle(at: Vector3, dir: Vector3, w: Dictionary, silent: bool, near: bool) -> void:
	var cls: String = w.get("class", "ar")
	var c := Color(1.0, 0.86, 0.66)
	if cls == "wonder":
		c = Color(0.30, 0.72, 1.0)
	var s: float = {"pistol": 0.26, "smg": 0.30, "shotgun": 0.50, "sniper": 0.60, "launcher": 0.7, "lmg": 0.42}.get(cls, 0.36)
	var g := _lit(at)
	if not silent:
		var k := s * (0.72 if near else 1.5)
		spawn(FLASH, at + dir * 0.02, Vector3.ZERO, [k, k * 1.1], 0.05, Color(c, 0.8 if near else 1.0))
		spawn(FLARE, at, dir * 0.01, [k * 1.3, k * 1.7], 0.055, c)
		spawn(GLOW, at + dir * k * 0.3, Vector3.ZERO, [k * 3.0, k * 2.0], 0.07, Color(c, 0.45))
		if cls in ["shotgun", "sniper", "lmg"]:
			for i in 2 + 2 * quality:
				spawn(SPARK, at, (dir + _rand() * 0.22).normalized() * randf_range(5, 16), [0.010, 0.004], randf_range(0.05, 0.16), Color(c, 2.2), 6.0, 2.0, 0.014)
		if near or quality > 0:
			flash_light(at + dir * 0.25, c, 2.8, 8.0, 30.0)
	for i in (2 if near else 1) + (1 if s > 0.4 else 0):
		spawn(SMOKE, at, dir * randf_range(0.8, 2.6) + Vector3(0, 0.25, 0) + _rand() * 0.25, [0.06, 0.55 if near else 0.9], randf_range(0.5, 1.0), Color(g * 1.1, 0.17 if near else 0.3), -0.3, 2.6, 0.0, randf_range(-0.5, 0.5))


## A hot barrel smokes for a moment after the last shot.
func barrel(at: Vector3, heat: float) -> void:
	spawn(SMOKE, at, Vector3(randf_range(-0.05, 0.05), 0.35, randf_range(-0.05, 0.05)) + wind * 0.2, [0.015, 0.24], 1.1, Color(_lit(at) * 1.2, 0.20 * heat), -0.1, 1.0, 0.0, randf_range(-0.6, 0.6))


func casing(at: Vector3, right: Vector3, shell: bool) -> void:
	var v := right * randf_range(1.5, 2.3) + Vector3(0, randf_range(1.2, 1.9), 0) + _rand() * 0.25
	_toss(_c, at, v, 0.055 if shell else 0.026, 1.0, _ground(at), _lit(at) * (Color(1.1, 0.16, 0.10, 0.3) if shell else Color(1.5, 1.05, 0.45, 1.0)), 5.0, 0.38)


func tracer(from: Vector3, to: Vector3, c := Color(1.0, 0.72, 0.38)) -> void:
	var d := to - from
	var l := d.length()
	if l < 4.0:
		return
	var v := 170.0
	d /= l
	spawn(SPARK, from + d * 1.5, d * v, [0.030, 0.030], maxf((l - 2.5) / v, 0.012), Color(c, 2.2), 0.0, 0.0, 0.012)


func chips(at: Vector3, n: Vector3, kind: String, count: int, speed := 3.0, size := 0.016) -> void:
	var s: Array = STUFF.get(kind, STUFF.concrete)
	var c := _lit(at + n * 0.2) * (s[0] as Color) * 0.95
	c.a = s[4]
	var ground := _ground(at + n * 0.05)
	for i in count:
		_toss(_b, at + n * 0.02, (n * 1.1 + _rand()).normalized() * randf_range(0.4, 1.5) * speed + Vector3(0, 0.8, 0), size * randf_range(0.45, 1.5), s[3] * randf_range(0.7, 1.4), ground, c * randf_range(0.7, 1.15), randf_range(2.0, 5.0), 0.3)


## dir: where the bullet was going, when known
func impact(at: Vector3, n: Vector3, kind: String, dir := Vector3.ZERO) -> void:
	if kind == "flesh":
		blood(at, n, dir)
		return
	if kind == "" or n == Vector3.ZERO:
		return
	var s: Array = STUFF.get(kind, STUFF.concrete)
	var g := _lit(at + n * 0.3) * (s[0] as Color)
	var close := at.distance_squared_to(Sfx.ear) < 420.0
	var big: float = {"snow": 1.25, "dirt": 1.15, "metal": 0.55, "glass": 0.6, "wood": 0.8}.get(kind, 1.0)
	if kind == "water":
		splash(at, 0.7)
		return
	if kind == "metal":
		sparks(at, (n + (dir.bounce(n) if dir else n)).normalized(), [4, 9, 16][quality], 6.0)
	elif kind == "glass":
		sparks(at, n, [2, 4, 7][quality], 2.2, Color(g, 0.9))
	elif randf() < 0.25 and kind == "concrete":
		sparks(at, n, 2 + quality, 4.0)
	spawn(JET, at, (n + _rand() * 0.12).normalized(), [0.34 * big, 0.95 * big], randf_range(0.55, 0.8), Color(g, s[1]))
	spawn(SMOKE, at + n * 0.08, n * randf_range(0.5, 1.0) + wind * 0.3, [0.16, 1.0 * big], randf_range(0.9, 1.5), Color(g, s[1] * 0.42), 0.12, 1.8, 0.0, randf_range(-0.4, 0.4))
	if close:
		chips(at, n, kind, int(ceilf(s[2] * [0.3, 0.6, 1.0][quality])), 2.6 if kind != "snow" else 1.8, 0.016 if kind != "snow" else 0.024)
	mark(at, n, MARKS.get(kind, 0), {"metal": 0.085, "wood": 0.13, "glass": 0.24}.get(kind, randf_range(0.14, 0.19)), 24.0)


func splash(at: Vector3, size: float) -> void:
	var g := _lit(at + Vector3.UP * 0.3)
	spawn(JET, at, Vector3.UP, [0.25 * size, 0.9 * size], 0.45, Color(g * 1.4, 0.55))
	spawn(RING, at + Vector3(0, 0.012, 0), Vector3.UP, [0.1 * size, 1.5 * size], 0.8, Color(g * 1.5, 0.5))
	for i in [2, 4, 7][quality]:
		spawn(SPARK, at, Vector3(randf_range(-1, 1), randf_range(1.6, 3.4), randf_range(-1, 1)) * sqrt(size), [0.016, 0.010], randf_range(0.25, 0.5), Color(g * 1.5, 1.0), 9.8, 0.3, 0.008)


func mark(at: Vector3, n: Vector3, cell: int, size: float, life: float, a := 1.0, grow := 0.0) -> void:
	var x := n.cross(Vector3(0.31, 0.77, 0.53)).normalized().rotated(n, randf() * TAU)
	if absf(n.y) < 0.5 and cell > 3 and cell < 8:  # blood on a wall runs down
		x = Vector3.UP.cross(n).normalized()
	_put(_m, Transform3D(Basis(x * size, n.cross(x) * size, n * size), at + n * 0.004), Color(_lit(at + n * 0.25), a), Color(cell, now, life, grow))


func blood(at: Vector3, n: Vector3, dir := Vector3.ZERO, much := 1.0) -> void:
	var g := _lit(at) + Color(0.03, 0.03, 0.03)
	var back := dir if dir else -n
	spawn(BLOOD, at + n * 0.04, n * 0.9 + back * 0.5, [0.34 * much, 0.80 * much], 0.36, Color(g * 1.15, 1.0), 2.4, 2.4, 0.0, 0.0)
	spawn(SMOKE, at, n * 0.6 + back * 0.8, [0.12, 0.85 * much], 0.65, Color(g.r * 0.42, g.g * 0.028, g.b * 0.022, 0.55), 0.7, 2.2, 0.0, randf_range(-0.5, 0.5))
	for i in [1, 4, 8][quality]:
		spawn(SPARK, at, (back * randf_range(-0.7, 1.0) + _rand() * 0.7).normalized() * randf_range(1.2, 4.2), [0.015, 0.009], randf_range(0.25, 0.55), Color(g.r * 0.34, 0.004, 0.003, 1.0), 9.8, 0.6, 0.010)
	if at.distance_squared_to(Sfx.ear) > 900.0:
		return
	var wall := _ray(at + back * 0.35, at + back * 2.3) if absf(back.y) < 0.8 else {}
	if wall:
		mark(wall.position, wall.normal, 4 + randi() % 4, randf_range(0.5, 0.95) * much, 30.0, 0.95)
	elif randf() < 0.5:
		var floor_ := _ray(at + back * 0.4, at + back * 0.6 - Vector3(0, 2.1, 0))
		if floor_ and floor_.normal.y > 0.6:
			mark(floor_.position, floor_.normal, 4 + randi() % 4, randf_range(0.35, 0.7) * much, 30.0, 0.9)


## Under somebody who stays down.
func pool(at: Vector3) -> void:
	var hit := _ray(at + Vector3(0, 0.6, 0), at - Vector3(0, 0.8, 0))
	if hit and hit.normal.y > 0.6:
		mark(hit.position, hit.normal, 4 + randi() % 4, randf_range(1.0, 1.35), 26.0, 0.95, 5.0)


## Dust, snow or water kicked up by feet and bodies. much: 1 is a landing.
func scuff(at: Vector3, kind: String, much: float, along := Vector3.ZERO) -> void:
	if kind == "water":
		splash(at, 0.55 + 0.9 * much)
		return
	if kind in ["metal", "wood", "glass"] and much < 0.6:
		return
	var s: Array = STUFF.get(kind, STUFF.concrete)
	var c := Color(_lit(at + Vector3.UP * 0.4) * (s[0] as Color), (0.75 if kind in ["snow", "dirt"] else 0.30) * minf(0.5 + much * 0.5, 1.0))
	var n := 1 + int(much * 4.0)
	var low := _low(at.y)
	for i in n:
		var a := randf() * TAU
		var v := Vector3(cos(a), 0, sin(a)) * (0.5 + much) + along * 0.35 + Vector3(0, 0.4, 0)
		spawn(SMOKE, at + Vector3(0, 0.05, 0), v, [0.10 + 0.1 * much, 0.55 + 0.75 * much], randf_range(0.6, 1.1), c, 0.5, 2.4, low + 0.12, randf_range(-0.4, 0.4))
	if kind in ["snow", "dirt"] and quality > 0:
		chips(at + Vector3(0, 0.04, 0), (Vector3.UP + along.normalized() * 0.6).normalized(), kind, 1 + int(much * 4.0), 1.2 + much, 0.014)


## Warm breath in cold air.
func breath(at: Vector3, dir: Vector3) -> void:
	for i in 2:
		spawn(SMOKE, at + dir * 0.06 * i, dir * (0.75 - 0.25 * i) + wind * 0.4 + Vector3(0, 0.08, 0), [0.05, 0.42], 1.3, Color(_lit(at) * 1.4, 0.17), -0.12, 1.7, 0.0, randf_range(-0.3, 0.3), 0.12 * i)


func explosion(at: Vector3, big := 1.0, kind := "concrete") -> void:
	var s: Array = STUFF.get(kind, STUFF.concrete)
	var g := _lit(at + Vector3(0, 1, 0))
	var soot := g * 0.42 + Color(0.010, 0.009, 0.008)
	var dust := g * (s[0] as Color)
	var up := Vector3.UP
	var hit := _ray(at + up * 0.3, at - up * 1.6)
	var low := _low(hit.position.y) if hit else 0.0
	flash_light(at + up * 0.7, Color(1.0, 0.66, 0.34), 16.0 * big, 19.0, 5.5)
	if quality > 0:
		flash_light(at + up * 1.4, Color(1.0, 0.45, 0.16), 5.0 * big, 13.0, 2.2)
	spawn(GLOW, at + up * 0.5, Vector3.ZERO, [11.0 * big, 6.0], 0.16, Color(1.0, 0.74, 0.46, 2.2))
	spawn(FIRE, at + up * 1.15 * big, up * 0.5, [3.0 * big, 5.2 * big], 1.7, Color(soot, 0.97), 0.0, 0.8, low)
	for i in [1, 3, 5][quality]:
		var d := (_rand() + up * 0.6).normalized()
		spawn(FIRE, at + (d * 0.8 + up * 0.5) * big, d * randf_range(1.5, 3.2), [1.5 * big, randf_range(2.4, 3.6) * big], randf_range(0.8, 1.4), Color(soot, 0.9), -0.3, 2.4, low, 0.0, randf_range(0.0, 0.07))
	for i in [2, 4, 6][quality]:  # what stays in the air
		var d := Vector3(randf_range(-1, 1), randf_range(0.2, 1.0), randf_range(-1, 1))
		spawn(SMOKE, at + (d + up) * 0.9 * big, d * 0.9 + up * 0.4 + wind, [2.2 * big, randf_range(4.0, 6.0) * big], randf_range(2.8, 4.8), Color(soot * 1.25, 0.62), -0.12, 0.9, low, randf_range(-0.15, 0.15), 0.25)
	for i in [3, 6, 10][quality]:  # glowing flakes that take their time
		spawn(SPARK, at + up * 0.6, (_rand() + up * 1.3).normalized() * randf_range(2.5, 6.5), [0.024, 0.008], randf_range(1.0, 2.6), Color(1.0, 0.42, 0.12, 2.6), 0.9, 1.3, 0.010)
	sparks(at + up * 0.2, up * 0.5, [10, 22, 40][quality], 11.0, Color(1.0, 0.62, 0.28, 3.0))
	if hit.is_empty():
		return
	var q: Vector3 = hit.position
	var n: Vector3 = hit.normal
	if kind == "water":
		splash(q, 4.5 * big)
		return
	mark(q, n, 8, 4.4 * sqrt(big), 40.0)
	spawn(JET, q, n, [2.0 * big, 5.4 * big], 1.25, Color(dust * 0.8, 0.9))
	if quality > 0:
		spawn(RING, q + n * 0.06, n, [1.0, 10.0 * big], 0.28, Color(dust * 1.3, 0.35))
	var k: int = [6, 10, 16][quality]
	for i in k:  # dust the blast drives over the ground
		var d := Vector3(cos(i * TAU / k), 0.10, sin(i * TAU / k))
		spawn(SMOKE, q + d * 0.5 + n * 0.25, d * randf_range(6.0, 10.0) * big, [0.7, randf_range(2.0, 3.2) * big], randf_range(1.1, 1.9), Color(dust * 0.9, 0.62), -0.05, 3.3, low + 0.1, randf_range(-0.3, 0.3))
	chips(q + n * 0.1, n, kind if kind != "metal" else "concrete", [7, 16, 34][quality], 7.5 * big, 0.045)
	for i in [1, 3, 5][quality]:  # larger pieces draw a thread of smoke behind them
		var v := (_rand() * Vector3(1, 0, 1) + up * randf_range(0.7, 1.6)).normalized() * randf_range(6.0, 10.5)
		spawn(SPARK, q + up * 0.3, v, [0.06, 0.03], 0.8, Color(1.0, 0.5, 0.18, 2.4), 9.8, 0.2, 0.01)
		for j in 7:
			var t := 0.06 + j * 0.10
			spawn(SMOKE, q + up * 0.3 + v * t - up * 4.9 * t * t, v * 0.05 + wind * 0.5, [0.10, 0.75], randf_range(0.9, 1.5), Color(soot * 1.5, 0.45 * (1.0 - j * 0.1)), -0.1, 1.5, 0.0, 0.0, t)
	if kind != "snow":
		for i in [1, 3, 5][quality]:  # small fires that go out by themselves
			var p := q + Vector3(randf_range(-1.5, 1.5), 0.5, randf_range(-1.5, 1.5)) * big
			var down := _ray(p, p - up * 1.4)
			if down:
				spawn(FLAME, down.position, Vector3.ZERO, [randf_range(0.35, 0.75), 0.3], randf_range(2.0, 4.5), Color(1, 1, 1, 1))


func stun(at: Vector3) -> void:
	flash_light(at + Vector3(0, 0.3, 0), Color(0.9, 0.95, 1.0), 22.0, 18.0, 10.0)
	spawn(GLOW, at, Vector3.ZERO, [13.0, 4.0], 0.20, Color(0.9, 0.95, 1.0, 3.2))
	spawn(FLASH, at + Vector3(0, 0.2, 0), Vector3.ZERO, [1.8, 2.6], 0.08, Color(1.4, 1.5, 1.6))
	sparks(at, Vector3.UP * 0.4, [10, 20, 34][quality], 8.0, Color(0.9, 0.95, 1, 3))
	var g := _lit(at)
	for i in 5:
		spawn(SMOKE, at, _rand() * 2.0 + Vector3.UP * 0.6, [0.5, 2.3], randf_range(1.4, 2.2), Color(g * 1.2, 0.5), -0.1, 2.0, 0.0, randf_range(-0.3, 0.3))


func smoke_screen(at: Vector3, seconds: float) -> void:
	var low := _low(_ground(at + Vector3.UP * 0.3))
	_clouds.append([at, now + seconds, now, low])
	var g := _lit(at + Vector3(0, 1, 0))
	spawn(JET, at, Vector3.UP, [0.8, 2.6], 1.0, Color(g, 0.9))
	for i in 10:
		var a := i / 10.0 * TAU
		spawn(SMOKE, at + Vector3(0, 0.4, 0), Vector3(cos(a) * 3.6, randf_range(0.3, 1.8), sin(a) * 3.6), [0.8, 4.8], 3.8, Color(g, 1.0), 0.0, 1.5, low)


func arc(from: Vector3, pts: Array) -> void:
	var blue := Color(0.35, 0.75, 1.0)
	var a := from
	for q: Vector3 in pts:
		_bolt(a, q, 0.16, 0.085, 5.0)
		for i in 1 + quality:  # side branches that find nothing
			var p := a.lerp(q, randf_range(0.2, 0.85))
			_bolt(p, p + (_rand() + (q - a).normalized()).normalized() * randf_range(0.4, 1.1), 0.12, 0.035, 3.0)
		spawn(GLOW, q, Vector3.ZERO, [1.6, 0.5], 0.22, Color(blue, 1.5))
		sparks(q, Vector3.UP * 0.4, [4, 8, 14][quality], 3.6, Color(blue, 3.0))
		spawn(SMOKE, q, Vector3(0, 0.7, 0), [0.2, 0.9], 0.9, Color(_lit(q), 0.3), -0.2, 1.0)
		flash_light(q, Color(0.4, 0.75, 1.0), 3.4, 7.0, 12.0)
		a = q


func _bolt(a: Vector3, b: Vector3, wild: float, wide: float, bright: float) -> void:
	var n := 4 + int(a.distance_to(b) * 2.0)
	n = mini(n, 12)
	var last := a
	for i in range(1, n + 1):
		var p := a.lerp(b, i / float(n)) + (_rand() * wild if i < n else Vector3.ZERO)
		var d := p - last
		# one stretched spark per segment: no speed, the length comes from the stretch factor
		spawn(SPARK, (p + last) * 0.5, d.normalized() * 0.01, [wide, wide * 0.4], 0.16, Color(0.35, 0.75, 1.0, bright), 0.0, 0.0, d.length() * 50.0)
		last = p


static func _rand() -> Vector3:
	return Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1))
