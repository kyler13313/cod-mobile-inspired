class_name Tags
extends Control
## Marks pinned to places and people in the world: objectives, allies, grenades about to go off.

var m: Match
var stage: Stage
var _names := {}  ## enemy id -> seconds its name stays readable


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE


func _process(dt: float) -> void:
	for id: int in _names.keys():
		_names[id] -= dt
		if _names[id] <= 0.0:
			_names.erase(id)
	queue_redraw()


## Keeps an enemy's name visible after they were hit.
func name_enemy(id: int) -> void:
	_names[id] = 1.2


## Screen position; points off screen are held at the edge of an ellipse.
func _spot(p: Vector3, pin: bool) -> Vector2:
	var cam := stage.view.cam
	var back := cam.is_position_behind(p)
	if back and not pin:
		return Vector2.INF
	var v := cam.get_viewport().get_visible_rect().size
	if absf(cam.to_local(p).z) < 0.01:  # a point right beside the lens has no place on the screen
		p += cam.global_basis.z * 0.02
	var q := cam.unproject_position(p) * size / v
	if not pin:
		return q
	var o := size * 0.5
	var d := q - o
	if back:
		d = -d
		if d.length() < 1.0:
			d = Vector2(0, 1)
		d = d.normalized() * size.x
	var lim := Vector2(size.x * 0.40, size.y * 0.36)
	var k := (d / lim).length()
	return o + (d / k if k > 1.0 else d)


func _draw() -> void:
	var a := m.me()
	if a == null or stage.view == null or m.phase == Match.Phase.OVER:
		return
	_people(a)
	match m.cfg.mode:
		"dom":
			for i in 3:
				var own: int = m.mode.owners[i]
				var col := Kit.BONE if own == 0 else (Kit.ally() if own == a.team else Kit.foe())
				var tk: int = m.mode.taking[i]
				_goal(m.map.flags[i] + Vector3(0, 2.4, 0), "ABC"[i], col, m.mode.prog[i] if tk else 0.0, Kit.ally() if tk == a.team else Kit.foe(), m.mode.contested[i])
		"snd":
			_bomb(a)
	for id: int in stage.shells:
		var s: Dictionary = stage.shells[id][1]
		if s.kind == "frag" and s.pos.distance_to(a.global_position) < 8.0 and a.alive():
			var q := _spot(s.pos + Vector3(0, 0.3, 0), true)
			var blink := 0.6 + 0.4 * sin(Time.get_ticks_msec() * 0.02)
			draw_circle(q, 24, Color(Kit.INK, 0.6))
			draw_arc(q, 24, 0, TAU, 28, Color(Kit.foe(), blink), 2.5, true)
			Kit.glyph(self, "frag", q, 28, Color(1, 1, 1, blink))


func _people(a: Actor) -> void:
	var eye := stage.view.cam.global_position
	var mid := size * 0.5
	for id: int in m.actors:
		var o := m.actors[id]
		if o == a or not o.alive():
			continue
		var p := o.prev_pos.lerp(o.global_position, Engine.get_physics_interpolation_fraction()) + Vector3(0, o.height + 0.28, 0)
		var d := eye.distance_to(p)
		if m.hostile(a, o):
			if _names.has(id) and not a.ray(eye, p - Vector3(0, 0.5, 0)):
				var q := _spot(p, false)
				if q != Vector2.INF:
					Kit.write(self, Kit.head, q, o.display, 19, Color(Kit.foe().lightened(0.2), minf(_names[id] * 2.0, 1.0)), 1)
			continue
		if a.team == 0:
			continue
		var q := _spot(p, o.move == Actor.Move.DOWNED)
		if q == Vector2.INF:
			continue
		if o.move == Actor.Move.DOWNED:
			var left: float = m.mode.bleeding.get(id, 0.0) / m.mode.BLEED
			draw_circle(q, 21, Color(Kit.INK, 0.6))
			draw_arc(q, 21, -PI * 0.5, -PI * 0.5 + TAU * left, 32, Kit.foe(), 4.0, true)
			Kit.glyph(self, "revive", q, 24, Kit.BONE)
			Kit.write(self, Kit.head, q + Vector2(0, 42), "%s  %d m" % [o.display, d], 18, Kit.BONE, 1)
			continue
		var close := clampf(1.0 - q.distance_to(mid) / 260.0, 0.0, 1.0)
		var fade := clampf(1.25 - d / 55.0, 0.3, 1.0)
		var col := Color(Kit.ally(), fade)
		draw_colored_polygon(PackedVector2Array([q + Vector2(-7, -9), q + Vector2(7, -9), q + Vector2(0, 0)]), col)
		if close > 0.05 or d < 9.0:
			Kit.write(self, Kit.head, q + Vector2(0, -14), o.display, 18, Color(Kit.BONE, maxf(close, 0.55 if d < 9.0 else 0.0) * fade), 1)


func _goal(p: Vector3, s: String, col: Color, k: float, kc: Color, alert := false) -> void:
	var q := _spot(p, true)
	var d := stage.view.cam.global_position.distance_to(p)
	var fade := 0.95 if q.distance_to(size * 0.5) > 90.0 else 0.45
	if alert and fmod(Time.get_ticks_msec() * 0.001, 0.5) < 0.25:
		fade *= 0.5
	Kit.diamond(self, q, 23, Color(Kit.INK, 0.62 * fade), Color(col, fade), 2.4)
	if k > 0.0:
		# the capture runs around the diamond
		var pts := [Vector2(0, -29), Vector2(29, 0), Vector2(0, 29), Vector2(-29, 0), Vector2(0, -29)]
		var line := PackedVector2Array([q + pts[0]])
		var t := k * 4.0
		for i in 4:
			if t <= 0.0:
				break
			line.append(q + pts[i].lerp(pts[i + 1], minf(t, 1.0)))
			t -= 1.0
		if line.size() > 1:
			draw_polyline(line, kc, 4.0, true)
	Kit.write(self, Kit.title, q + Vector2(0, 10), s, 28, Color(col, fade), 1)
	if d > 7.0:
		Kit.write(self, Kit.head, q + Vector2(0, 46), "%d m" % d, 17, Color(Kit.BONE, fade * 0.85), 1)


func _bomb(a: Actor) -> void:
	var s: Object = m.mode
	var mine: bool = a.team == s.attackers
	if s.bomb == s.PLANTED:
		_goal(s.bomb_pos + Vector3(0, 1.3, 0), "AB"[s.site], Kit.foe() if not mine or fmod(m.clock, 1.0) < 0.5 else Kit.COPPER, 0.0, Color.WHITE)
		return
	if s.bomb == s.DONE:
		return
	for i in 2:
		_goal(m.map.bombs[i] + Vector3(0, 1.6, 0), "AB"[i], Kit.COPPER if mine else Kit.ally(), 0.0, Color.WHITE)
	if mine and s.bomb == s.DROPPED:
		var q := _spot(s.bomb_pos + Vector3(0, 0.8, 0), true)
		draw_circle(q, 22, Color(Kit.INK, 0.65))
		draw_arc(q, 22, 0, TAU, 28, Kit.COPPER, 2.4, true)
		Kit.glyph(self, "bomb", q, 26, Kit.BONE)
	elif mine and s.bomb == s.CARRIED and s.carrier != a.id and m.actors.has(s.carrier):
		var q := _spot(m.actors[s.carrier].global_position + Vector3(0, 2.3, 0), false)
		if q != Vector2.INF:
			Kit.glyph(self, "bomb", q + Vector2(0, -34), 24, Kit.COPPER)
