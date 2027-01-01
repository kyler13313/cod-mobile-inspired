extends Mode
## Search & Destroy: one life per round, one charge, two sites. Sides swap at half time.

enum { CARRIED, DROPPED, PLANTED, DONE }

const PLANT := 4.0
const DEFUSE := 6.0
const FUSE := 40.0
const SITE_R := 3.2

var attackers := 1
var bomb := CARRIED
var carrier := 0
var bomb_pos := Vector3.ZERO
var site := -1
var fuse := 0.0
var beep := 0.0
var outcome := ""


func on_round() -> void:
	bomb = CARRIED
	site = -1
	outcome = ""
	var ids := m.actors.keys().filter(func(i: int) -> bool: return m.actors[i].team == attackers)
	var people := ids.filter(func(i: int) -> bool: return not m.actors[i].bot)
	carrier = (people if people else ids).pick_random() if ids else 0
	m.say("attack", attackers)
	m.say("defend", 3 - attackers)


func can_respawn(_a: Actor) -> bool:
	return false


func respawn_delay(_v: Actor) -> float:
	return -1


func spawn_side(a: Actor) -> int:
	return 1 if a.team == attackers else 2


func alive(team: int) -> int:
	var n := 0
	for id: int in m.actors:
		if m.actors[id].team == team and m.actors[id].alive():
			n += 1
	return n


func tick(dt: float) -> void:
	super(dt)
	if bomb == CARRIED:
		var c: Actor = m.actors.get(carrier)
		if c == null or not c.alive():
			bomb = DROPPED
			bomb_pos = m.map.snap(c.global_position if c else bomb_pos)
			m.say("bomb_dropped", attackers)
			m.dirty()
		else:
			bomb_pos = c.global_position
	elif bomb == DROPPED:
		for id: int in m.actors:
			var a := m.actors[id]
			if a.team == attackers and a.alive() and a.global_position.distance_to(bomb_pos) < 1.4:
				bomb = CARRIED
				carrier = id
				m.cast_to(a, Match.Ev.POINTS, [0, "bomb_taken"])
				m.dirty()
				break
	elif bomb == PLANTED:
		fuse -= dt
		m.clock = fuse
		beep -= dt
		if beep <= 0:
			beep = clampf(fuse / FUSE, 0.08, 1.0)
			m.cast(Match.Ev.SOUND, ["beep", bomb_pos, 0], false)
		if fuse <= 0:
			bomb = DONE
			m.cast(Match.Ev.BOOM, [-1, "charge", bomb_pos])
			m.explode(bomb_pos, 9.0, 400, null, "charge")
			_end_round(attackers, "detonated")
			return
	if alive(3 - attackers) == 0:
		_end_round(attackers, "eliminated")
	elif alive(attackers) == 0 and bomb != PLANTED:
		_end_round(3 - attackers, "eliminated")


func on_time() -> void:
	if bomb != PLANTED:
		_end_round(3 - attackers, "time")


func _end_round(team: int, why: String) -> void:
	if m.phase != Match.Phase.LIVE:
		return
	outcome = why
	m.team_score[team] += 1
	m.dirty()
	if m.team_score[team] >= score_limit():
		m.finish(team, why)
		return
	m.phase = Match.Phase.BREAK
	m.clock = 5.0 if not m.cfg.get("fast", false) else 0.2
	m.say("round_won", team)
	m.say("round_lost", 3 - team)


func next_round() -> void:
	round_n += 1
	if round_n == score_limit():
		attackers = 3 - attackers
		m.say("sides")
	m.phase = Match.Phase.COUNTDOWN
	m.clock = 4.0 if not m.cfg.get("fast", false) else 0.2
	for id: int in m.actors:
		m.respawn(m.actors[id])
	on_round()
	m.dirty()


func uses(a: Actor) -> Array:
	if bomb == CARRIED and carrier == a.id:
		for i in 2:
			if a.global_position.distance_to(m.map.bombs[i]) < SITE_R:
				return [{"key": "plant%d" % i, "pos": m.map.bombs[i], "r": SITE_R, "text": "Plant charge", "hold": PLANT}]
	elif bomb == PLANTED and a.team != attackers:
		return [{"key": "defuse", "pos": bomb_pos, "r": 2.0, "text": "Defuse charge", "hold": DEFUSE}]
	return []


func use(a: Actor, key: String) -> void:
	if key == "defuse" and bomb == PLANTED:
		bomb = DONE
		m.points(a, 200, "defuse")
		_end_round(3 - attackers, "defused")
	elif key.begins_with("plant") and bomb == CARRIED:
		site = int(key[-1])
		bomb = PLANTED
		bomb_pos = m.map.snap(a.global_position + a.flat_dir() * 0.6)
		fuse = FUSE
		m.clock = FUSE
		m.points(a, 200, "plant")
		m.say("planted")
	m.dirty()


func goals(a: Actor) -> Array:
	var out := []
	if a.team == attackers:
		if bomb == PLANTED:
			return [{"pos": bomb_pos, "weight": 1.0, "kind": "guard", "hold": 12.0, "radius": 9.0}]
		if bomb == DROPPED:
			out.append({"pos": bomb_pos, "weight": 1.2, "kind": "fetch", "hold": 0.5})
		var pick: int = (round_n + m.team_score[1]) % 2
		for i in 2:
			out.append({"pos": m.map.bombs[i], "weight": 1.0 if i == pick else 0.3, "kind": "plant" if a.id == carrier else "site", "hold": PLANT + 1.0, "radius": 1.6 if a.id == carrier else 6.0})
	else:
		if bomb == PLANTED:
			return [{"pos": bomb_pos, "weight": 2.0, "kind": "defuse", "hold": DEFUSE + 1.0, "radius": 1.2}]
		for i in 2:
			out.append({"pos": m.map.bombs[i], "weight": 0.8 if (a.id + i) % 2 == 0 else 0.35, "kind": "guard", "hold": 14.0, "radius": 8.0})
	return out


func state() -> Dictionary:
	return {"att": attackers, "bomb": bomb, "car": carrier, "pos": bomb_pos, "site": site, "round": round_n, "why": outcome}


func load_state(s: Dictionary) -> void:
	attackers = s.att
	bomb = s.bomb
	carrier = s.car
	bomb_pos = s.pos
	site = s.site
	round_n = s.round
	outcome = s.why


func restore(d: Dictionary) -> void:
	super(d)
	on_round()
