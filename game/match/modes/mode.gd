class_name Mode
extends RefCounted
## Rules of one game type. The match asks; the mode decides. Everything here runs on the host except state display helpers.

var m: Match
var round_n := 1
var holding := {}  ## actor id -> [interactable key, seconds held]


static func create(id: String, match_: Match) -> Mode:
	var r: Mode = load("res://match/modes/%s.gd" % id).new()
	r.m = match_
	return r


func setup() -> void:
	pass


func on_round() -> void:
	pass


func tick(dt: float) -> void:
	_uses(dt)


func time_limit() -> float:
	return m.cfg.get("time", m.rules().time)


func score_limit() -> int:
	return int(m.cfg.get("score", m.rules().score))


func on_time() -> void:
	m.finish(leader(), "time")


func next_round() -> void:
	pass


## Whether players may move between rounds.
func free_break() -> bool:
	return false


func can_respawn(_a: Actor) -> bool:
	return true


func respawn_delay(_v: Actor) -> float:
	return m.rules().respawn


func spawn_side(a: Actor) -> int:
	return a.team if m.phase == Match.Phase.COUNTDOWN and a.team > 0 else 0


func loadout_for(a: Actor) -> Dictionary:
	return Data.clean_loadout(a.loadout)


## Last adjustments after equipping: perks, health, special weapons.
func dress(_a: Actor) -> void:
	pass


func scale_damage(_v: Actor, _by: Actor, amount: float) -> float:
	return amount


## Return true to stop a lethal hit from killing (used for going down instead of dying).
func on_lethal(_v: Actor, _by: Actor, _weapon: String) -> bool:
	return false


func on_kill(_v: Actor, _by: Actor, _weapon: String, _head: bool) -> void:
	pass


## Winning team, or winning actor id when there are no teams. 0 is a draw.
func leader() -> int:
	if m.rules().teams == 2:
		return 0 if m.team_score[1] == m.team_score[2] else (1 if m.team_score[1] > m.team_score[2] else 2)
	var best := 0
	var top := -1
	for id: int in m.actors:
		var v := rank_value(m.actors[id])
		if v > top:
			top = v
			best = id
		elif v == top:
			best = 0
	return best


func rank_value(a: Actor) -> int:
	return a.kills


func add_team(team: int, n: int) -> void:
	m.team_score[team] += n
	m.dirty()
	if score_limit() > 0 and m.team_score[team] >= score_limit():
		m.finish(team, "score")


## Where bots should be: [{pos, weight, kind, hold}]
func goals(_a: Actor) -> Array:
	return []


func state() -> Dictionary:
	return {}


func load_state(_s: Dictionary) -> void:
	pass


func save() -> Dictionary:
	return {"round": round_n, "state": state()}


func restore(d: Dictionary) -> void:
	round_n = d.round
	load_state(d.state)


func summary() -> Dictionary:
	return {}


# ---------------------------------------------------------------- hold-to-use objects

## [{key, pos, r, text, hold}] currently usable by this actor.
func uses(_a: Actor) -> Array:
	return []


func use(_a: Actor, _key: String) -> void:
	pass


func best_use(a: Actor) -> Dictionary:
	var best := {}
	var top := INF
	for u: Dictionary in uses(a):
		var d := a.global_position.distance_to(u.pos)
		if d < u.r and d < top:
			top = d
			best = u
	return best


func _uses(dt: float) -> void:
	for id: int in m.actors:
		var a := m.actors[id]
		if not a.alive() or a.move == Actor.Move.DOWNED or a.prev_btn & Cmd.USE == 0:
			holding.erase(id)
			continue
		var u := best_use(a)
		if not u:
			holding.erase(id)
			continue
		var h: Array = holding.get_or_add(id, [u.key, 0.0])
		if h[0] != u.key:
			holding[id] = [u.key, 0.0]
			continue
		if h[1] < 0:
			continue  # already used; the button must be released first
		h[1] += dt
		if h[1] >= u.hold:
			h[1] = -1.0
			use(a, u.key)
