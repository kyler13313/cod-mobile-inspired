class_name Radar
extends Control
## Minimap. Shows allies always, enemies only for a moment after an unsuppressed shot.

const RANGE := 27.0  ## metres from the centre to the edge

var m: Match
var c: Controls
var seen := {}  ## enemy id -> [position, time]
var _pic := TextureRect.new()
var _mat := ShaderMaterial.new()
var _over := Control.new()


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	_mat.shader = load("res://shaders/radar.gdshader")
	_pic.texture = m.map.radar
	_pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_pic.material = _mat
	_pic.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(Kit.fill(_pic))
	_over.mouse_filter = MOUSE_FILTER_IGNORE
	_over.draw.connect(_marks)
	add_child(Kit.fill(_over))


func spotted(id: int, at: Vector3) -> void:
	seen[id] = [at, Time.get_ticks_msec()]


func _process(_dt: float) -> void:
	var a := m.me()
	if a == null or m.map.radar == null:
		return
	var b := m.map.bounds
	var p := a.global_position
	_mat.set_shader_parameter("centre", Vector2((p.x - b.position.x) / b.size.x, (p.z - b.position.z) / b.size.z))
	_mat.set_shader_parameter("span", Vector2(RANGE * 2.0 / b.size.x, RANGE * 2.0 / b.size.z))
	_mat.set_shader_parameter("turn", -c.yaw)
	_over.queue_redraw()


## World position -> point on the radar. pin: keep it at the edge when it lies outside.
func _at(p: Vector3, pin := false) -> Vector2:
	var a := m.me()
	var d := (Basis(Vector3.UP, c.yaw).inverse() * (p - a.global_position)) / RANGE
	var q := Vector2(d.x, d.z)
	var k := maxf(maxf(absf(q.x), absf(q.y)), (absf(q.x) + absf(q.y)) * 0.74)
	if k > 0.9:
		if not pin:
			return Vector2.INF
		q *= 0.9 / k
	return size * 0.5 + q * size * 0.5


func _arrow(at: Vector2, face: float, r: float, col: Color) -> void:
	var f := Vector2(sin(face), -cos(face))
	var s := Vector2(-f.y, f.x)
	_over.draw_colored_polygon(PackedVector2Array([at + f * r * 1.35, at - f * r * 0.8 + s * r * 0.85, at - f * r * 0.35, at - f * r * 0.8 - s * r * 0.85]), col)


func _marks() -> void:
	var a := m.me()
	if a == null:
		return
	match m.cfg.mode:
		"dom":
			for i in 3:
				_letter("ABC"[i], m.map.flags[i], _team(m.mode.owners[i]))
		"snd":
			for i in 2:
				_letter("AB"[i], m.map.bombs[i], Kit.COPPER)
			if m.mode.bomb != m.mode.CARRIED and (a.team == m.mode.attackers or m.mode.bomb == m.mode.PLANTED):
				Kit.glyph(_over, "bomb", _at(m.mode.bomb_pos, true), 20, Kit.COPPER)
	for id: int in m.actors:
		var o := m.actors[id]
		if o == a or not o.alive() or m.hostile(a, o) or a.team == 0:
			continue
		var q := _at(o.global_position, o.move == Actor.Move.DOWNED)
		if q != Vector2.INF:
			if o.move == Actor.Move.DOWNED:
				Kit.glyph(_over, "revive", q, 18, Kit.FOE[0])
			else:
				_arrow(q, c.yaw - o.yaw, 6.0, Kit.ally())
	var now := Time.get_ticks_msec()
	for id: int in seen.keys():
		var age: float = (now - seen[id][1]) * 0.001
		if age > 1.8 or not m.actors.has(id) or not m.actors[id].alive():
			seen.erase(id)
			continue
		var q := _at(seen[id][0])
		if q != Vector2.INF:
			_over.draw_circle(q, 5.0, Color(Kit.foe(), clampf(2.4 - age * 1.3, 0.0, 1.0)))
	if m.horde:
		for z: Object in m.horde.zeds.values():
			var q := _at(z.pos)
			if q != Vector2.INF and z.pos.distance_to(a.global_position) < 15.0:
				_over.draw_circle(q, 3.2, Color(Kit.foe(), 0.85))
	_arrow(size * 0.5, 0.0, 7.0, Kit.BONE)


func _team(t: int) -> Color:
	return Kit.FOG if t == 0 else (Kit.ally() if t == m.me().team else Kit.foe())


func _letter(s: String, p: Vector3, col: Color) -> void:
	var q := _at(p, true)
	Kit.diamond(_over, q, 11, Color(Kit.INK, 0.8), col, 1.6)
	Kit.write(_over, Kit.title, q + Vector2(0, 5.5), s, 16, col, 1, 0.0)
