class_name Reticle
extends Control
## Centre of the screen: crosshair, hit confirmation, where damage came from, injury and scope overlays.

var m: Match
var c: Controls
var stage: Stage
var _hit := 0.0
var _hit_kind := 0  ## 0 body, 1 head, 2 kill
var _from: Array = []  ## [world position, time left]
var _hurt := 0.0
var _gap := 20.0
var _veil := ColorRect.new()
var _mat := ShaderMaterial.new()


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	_mat.shader = load("res://shaders/screen.gdshader")
	_veil.material = _mat
	_veil.mouse_filter = MOUSE_FILTER_IGNORE
	_veil.show_behind_parent = true
	add_child(Kit.fill(_veil))


func mark(killed: bool, head: bool) -> void:
	_hit = 1.0
	_hit_kind = 2 if killed else (1 if head else 0)


func struck(from: Vector3, amount: float) -> void:
	_hurt = minf(_hurt + amount / 70.0, 1.0)
	if from.is_finite():
		_from.append([from, 1.6])
		if _from.size() > 5:
			_from.pop_front()


func _process(dt: float) -> void:
	_hit = maxf(_hit - dt * 3.6, 0.0)
	_hurt = maxf(_hurt - dt * 0.9, 0.0)
	for f: Array in _from:
		f[1] -= dt
	_from = _from.filter(func(f: Array) -> bool: return f[1] > 0.0)
	var a := m.me()
	if a == null:
		return
	var low: float = (1.0 - a.hp / a.max_hp) if a.alive() else 0.0
	var h := maxf(_hurt * 0.8, smoothstep(0.35, 0.95, low) * (0.85 + 0.15 * sin(Time.get_ticks_msec() * 0.007)))
	var blind := smoothstep(0.0, 1.0, clampf(stage.dark / 1.3, 0.0, 1.0))
	var down := 1.0 if a.move == Actor.Move.DOWNED else 0.0
	_veil.visible = h > 0.01 or blind > 0.0 or c.scoped or down > 0.0
	if _veil.visible:
		_mat.set_shader_parameter("hurt", h)
		_mat.set_shader_parameter("blind", blind)
		_mat.set_shader_parameter("scope", 1.0 if c.scoped else 0.0)
		_mat.set_shader_parameter("downed", down)
		_mat.set_shader_parameter("aspect", size.x / size.y)
	queue_redraw()


func _draw() -> void:
	var a := m.me()
	if a == null or stage.view == null:
		return
	var o := size * 0.5
	var cam := stage.view.cam
	if a.alive() and not a.move in [Actor.Move.DOWNED]:
		var g := a.gun
		var px: float = tan(deg_to_rad(g.spread())) / tan(deg_to_rad(cam.fov * 0.5)) * size.y * 0.5
		_gap = lerpf(_gap, px + 5.0, 0.35)
		var vis := (1.0 - smoothstep(0.35, 0.75, g.ads)) * (0.0 if a.move == Actor.Move.TAC or g.state in [Arsenal.INSPECT] else (0.35 if a.move == Actor.Move.SPRINT else 1.0))
		if vis > 0.02:
			_cross(o, a, vis)
	if _hit > 0.0:
		var col: Color = [Color.WHITE, Kit.COPPER, Kit.foe()][_hit_kind]
		col.a = minf(_hit * 1.6, 1.0)
		var near := 8.0 + (1.0 - _hit) * 7.0 + (3.0 if _hit_kind == 2 else 0.0)
		var far := near + (13.0 if _hit_kind == 2 else 9.0)
		for d: Vector2 in [Vector2(1, 1), Vector2(1, -1), Vector2(-1, 1), Vector2(-1, -1)]:
			draw_line(o + d * near * 0.72, o + d * far * 0.72, Color(0, 0, 0, col.a * 0.5), 4.5, true)
			draw_line(o + d * near * 0.72, o + d * far * 0.72, col, 2.6, true)
	for f: Array in _from:
		var d: Vector3 = f[0] - cam.global_position
		var ang: float = angle_difference(c.yaw, atan2(-d.x, -d.z))
		var k := minf(f[1], 1.0)
		var mid := -ang - PI * 0.5
		draw_arc(o, 138.0, mid - 0.26, mid + 0.26, 18, Color(Kit.foe(), 0.85 * k), 9.0 * k, true)
		draw_arc(o, 147.0, mid - 0.10, mid + 0.10, 8, Color(1, 0.75, 0.65, 0.8 * k), 3.0, true)


func _cross(o: Vector2, a: Actor, vis: float) -> void:
	var w := Color(1, 1, 1, 0.92 * vis)
	var k := Color(0, 0, 0, 0.45 * vis)
	var cls: String = a.gun.stats.get("class", "")
	var aim := _enemy_ahead(a)
	if aim:
		w = Color(Kit.foe().lightened(0.25), 0.95 * vis)
	if a.gun.stats.get("style", "") == "knife" or cls == "sniper":
		draw_circle(o, 3.0, k)
		draw_circle(o, 2.0, w)
		return
	if cls == "shotgun":
		for i in 4:
			var t := i * PI * 0.5 + 0.35
			draw_arc(o, _gap + 4.0, t, t + PI * 0.5 - 0.7, 10, w, 2.2, true)
		draw_circle(o, 1.8, w)
		return
	var l := 11.0
	for d: Vector2 in [Vector2.RIGHT, Vector2.LEFT, Vector2.DOWN, Vector2.UP]:
		if cls == "pistol" and d == Vector2.UP:
			continue
		draw_line(o + d * _gap, o + d * (_gap + l), k, 4.0)
		draw_line(o + d * (_gap + 0.5), o + d * (_gap + l - 0.5), w, 2.0)
	draw_circle(o, 1.4, w)


## True when the next shot would meet an enemy the player can see.
func _enemy_ahead(a: Actor) -> bool:
	var eye := stage.view.cam.global_position
	var dir := -stage.view.cam.global_basis.z
	for id: int in m.actors:
		var o := m.actors[id]
		if o == a or not o.alive() or not m.hostile(a, o):
			continue
		var p := o.global_position + Vector3(0, o.height * 0.6, 0)
		var d := (p - eye).dot(dir)
		if d > 0.0 and d < 70.0 and (eye + dir * d).distance_to(p) < 0.55 and not a.ray(eye, p) and not m.smoked(eye, p):
			return true
	return false
