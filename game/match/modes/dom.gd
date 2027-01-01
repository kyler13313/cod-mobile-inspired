extends Mode
## Domination: three positions, captured by standing on them, paying score while held.

const RADIUS := 3.4
const CAPTURE := 7.0  ## seconds for one player to take a neutral position
const PAY_EVERY := 5.0

var owners := [0, 0, 0]
var prog := [0.0, 0.0, 0.0]  ## 0..1 towards `taking`
var taking := [0, 0, 0]
var contested := [false, false, false]
var pay := PAY_EVERY


func tick(dt: float) -> void:
	super(dt)
	for i in 3:
		var n := [0, 0, 0]
		for id: int in m.actors:
			var a := m.actors[id]
			if a.alive() and a.global_position.distance_to(m.map.flags[i]) < RADIUS and absf(a.global_position.y - m.map.flags[i].y) < 2.0:
				n[a.team] += 1
		var was: bool = contested[i]
		contested[i] = n[1] > 0 and n[2] > 0
		if contested[i] != was:
			m.dirty()
		if contested[i]:
			continue
		var t := 1 if n[1] > 0 else (2 if n[2] > 0 else 0)
		if t == 0 or t == owners[i]:
			if prog[i] > 0 and t == owners[i] or t == 0 and prog[i] > 0:
				prog[i] = maxf(prog[i] - dt / CAPTURE * 1.5, 0)
				m.dirty()
			continue
		if taking[i] != t:
			taking[i] = t
			prog[i] = 0.0
		prog[i] += dt / CAPTURE * (1.0 + 0.5 * (mini(n[t], 4) - 1)) * (1.0 if owners[i] == 0 else 0.75)
		m.dirty()
		if prog[i] >= 1.0:
			prog[i] = 0.0
			owners[i] = t
			m.say("captured_%s" % "abc"[i], t)
			m.say("lost_%s" % "abc"[i], 3 - t)
			for id: int in m.actors:
				var a := m.actors[id]
				if a.team == t and a.alive() and a.global_position.distance_to(m.map.flags[i]) < RADIUS:
					m.points(a, 150, "capture")
	pay -= dt
	if pay <= 0:
		pay = PAY_EVERY
		for t in [1, 2]:
			if owners.count(t) > 0:
				add_team(t, owners.count(t))


func on_kill(v: Actor, by: Actor, _weapon: String, _head: bool) -> void:
	m.dirty()
	if by == null or by == v:
		return
	for i in 3:
		if v.global_position.distance_to(m.map.flags[i]) < RADIUS * 1.6:
			m.points(by, 50, "defend" if owners[i] == by.team else "assault")


func goals(a: Actor) -> Array:
	var out := []
	var held: int = owners.count(a.team)
	for i in 3:
		var w := 1.0 if owners[i] != a.team else (0.55 if taking[i] != 0 and taking[i] != a.team and prog[i] > 0 else 0.22)
		if held >= 2 and owners[i] != a.team:
			w *= 0.5  # two positions win the match: hold rather than overreach
		out.append({"pos": m.map.flags[i], "weight": w, "kind": "flag", "hold": 9.0 if owners[i] == a.team else CAPTURE + 1.0, "radius": RADIUS * 0.8})
	return out


func state() -> Dictionary:
	return {"own": owners, "prog": prog, "take": taking, "con": contested}


func load_state(s: Dictionary) -> void:
	owners = s.own
	prog = s.prog
	taking = s.take
	contested = s.con
