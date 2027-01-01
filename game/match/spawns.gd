class_name Spawns
extends RefCounted
## Chooses where someone comes back: away from enemies and their sight lines, near friends, never the same corner twice in a row.

var m: Match
var used := {}  ## spawn index -> time it was last used


func _init(match_: Match) -> void:
	m = match_


func pick(a: Actor) -> Transform3D:
	var side := m.mode.spawn_side(a)
	var best := -1
	var top := -INF
	for i in m.map.spawns.size():
		var s: Array = m.map.spawns[i]
		if side > 0 and s[2] != side:
			continue
		var v := rate(a, s, i, side > 0)
		if v > top:
			top = v
			best = i
	if best < 0:
		best = 0
	used[best] = m.time()
	var s: Array = m.map.spawns[best]
	return Transform3D(Basis(Vector3.UP, s[1]), s[0] + Vector3(0, 0.05, 0))


func rate(a: Actor, s: Array, i: int, fixed: bool) -> float:
	var p: Vector3 = s[0]
	var v := m.rng.randf() * 5.0 - maxf(0.0, 5.0 - (m.time() - used.get(i, -99.0))) * 9.0
	var ally := 99.0
	for id: int in m.actors:
		var o := m.actors[id]
		if o == a or not o.alive():
			continue
		var d := o.global_position.distance_to(p)
		if d < 1.3:
			v -= 400
		if fixed:
			continue
		if m.hostile(a, o):
			v -= 900.0 / maxf(d * d * 0.35, 1.0)
			if d < 14:
				v -= 70
			if d < 48 and not a.ray(o.eye_pos(), p + Vector3(0, 1.5, 0)):
				v -= 55
		else:
			ally = minf(ally, d)
	if not fixed and a.team > 0:
		v += 16.0 if ally < 14 else (7.0 if ally < 26 else 0.0)
		if s[2] != 0:
			v += 6.0 if s[2] == a.team else -6.0
	return v
