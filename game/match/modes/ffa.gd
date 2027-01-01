extends Mode
## Free-for-All: individual score, first to the limit.


func on_kill(_v: Actor, by: Actor, _weapon: String, _head: bool) -> void:
	m.dirty()
	if by and by.kills >= score_limit():
		m.finish(by.id, "score")


func goals(_a: Actor) -> Array:
	return Array(m.map.posts).map(func(p: Vector3) -> Dictionary: return {"pos": p, "weight": 0.3, "kind": "post", "hold": 5.0})
