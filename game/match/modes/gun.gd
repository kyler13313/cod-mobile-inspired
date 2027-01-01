extends Mode
## Gun Game: one weapon list, one step per elimination. A knife kill takes a step away from the victim.

var steps := {}  ## actor id -> index in the list


func list() -> Array:
	return Data.meta.gungame


func loadout_for(a: Actor) -> Dictionary:
	return super(a)


func dress(a: Actor) -> void:
	_hand(a)


func _hand(a: Actor) -> void:
	var id: String = list()[steps.get(a.id, 0)]
	a.gun.items = [{"id": id, "att": Data.weapons.get(id, {}).get("default", {}), "camo": "none", "ammo": int(Data.stats(id).mag), "reserve": int(Data.stats(id).reserve) * 2}, {}]
	a.gun.cur = 0
	a.gun.stats = Data.stats(id, a.gun.items[0].att)
	a.gun.state = Arsenal.RAISE
	a.gun.t = 0.3
	a.gun.lethal = 0
	a.gun.tactical = 0
	m.sync_loadout(a)


func on_kill(v: Actor, by: Actor, weapon: String, _head: bool) -> void:
	if by == null or by == v:
		return
	if weapon == "knife" and steps.get(v.id, 0) > 0:
		steps[v.id] -= 1
		m.cast_to(v, Match.Ev.POINTS, [0, "demoted"])
	var s: int = steps.get(by.id, 0) + 1
	if s >= list().size():
		steps[by.id] = s
		m.finish(by.id, "list")
		return
	steps[by.id] = s
	m.dirty()
	if by.alive():
		_hand(by)
	if s == list().size() - 1:
		m.say("final_weapon")


func rank_value(a: Actor) -> int:
	return steps.get(a.id, 0) * 1000 + a.kills


func state() -> Dictionary:
	return {"steps": steps}


func load_state(s: Dictionary) -> void:
	steps = s.get("steps", {})


func goals(_a: Actor) -> Array:
	return Array(m.map.posts).map(func(p: Vector3) -> Dictionary: return {"pos": p, "weight": 0.25, "kind": "post", "hold": 3.0})
