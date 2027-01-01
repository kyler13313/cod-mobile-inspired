extends Mode
## Team Deathmatch: every elimination scores for the team.


func on_kill(v: Actor, by: Actor, _weapon: String, _head: bool) -> void:
	if by and by != v:
		add_team(by.team, 1)
	elif v.team > 0:
		m.dirty()


func goals(a: Actor) -> Array:
	# the fight drifts: teams contest whichever overlook is between them
	var out := []
	for p in m.map.posts:
		out.append({"pos": p, "weight": 0.35, "kind": "post", "hold": 7.0})
	for id: int in m.actors:
		var o := m.actors[id]
		if o != a and o.team == a.team and o.alive():
			out.append({"pos": o.global_position, "weight": 0.25, "kind": "regroup", "hold": 1.0})
	return out
