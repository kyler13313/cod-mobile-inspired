class_name Bot
extends RefCounted
## One bot's mind. It only acts on what it has seen, heard, felt or been told, and drives its soldier through the same Cmd a player uses.
## Layers: senses -> memory -> utility choice of a plan -> movement and aim controllers.

enum Persona { AGGRESSIVE, DEFENSIVE, OBJECTIVE, SUPPORT, FLANKER, CAUTIOUS }

## push: closes distance. hold: patience. goal: cares about objectives. cover: seeks protection. flank: takes side routes. pack: stays with others. nade: throws things.
const TRAITS := {
	Persona.AGGRESSIVE: {"push": 1.0, "hold": 0.2, "goal": 0.7, "cover": 0.35, "flank": 0.35, "pack": 0.3, "nade": 0.6, "picks": ["sable", "corvid", "breaker"]},
	Persona.DEFENSIVE: {"push": 0.25, "hold": 1.0, "goal": 0.9, "cover": 0.9, "flank": 0.15, "pack": 0.5, "nade": 0.4, "picks": ["bulwark", "tessera", "corvid"]},
	Persona.OBJECTIVE: {"push": 0.6, "hold": 0.5, "goal": 1.6, "cover": 0.55, "flank": 0.3, "pack": 0.5, "nade": 0.5, "picks": ["corvid", "sable", "pike"]},
	Persona.SUPPORT: {"push": 0.45, "hold": 0.6, "goal": 0.9, "cover": 0.6, "flank": 0.2, "pack": 1.2, "nade": 0.9, "picks": ["pike", "corvid", "bulwark"]},
	Persona.FLANKER: {"push": 0.7, "hold": 0.35, "goal": 0.6, "cover": 0.45, "flank": 1.3, "pack": 0.1, "nade": 0.5, "picks": ["sable", "tessera", "kestrel"]},
	Persona.CAUTIOUS: {"push": 0.15, "hold": 1.1, "goal": 0.5, "cover": 1.2, "flank": 0.25, "pack": 0.3, "nade": 0.3, "picks": ["meridian", "kestrel", "tessera"]},
}

const VIEW := 0.70  ## cosine of half the angle a bot can see, 45 degrees to each side

var m: Match
var a: Actor
var persona := 0
var trait_: Dictionary
var talent := 0.0  ## individual offset so a squad is not uniform
var skill := 0.5
var rng := RandomNumberGenerator.new()

var mem := {}  ## enemy id -> {pos, vel, t, seen, notice, since}
var target := 0
var plan := "roam"
var plan_t := 0.0  ## seconds until the plan is reconsidered
var goal := {}
var dest := Vector3.ZERO
var danger := Vector3.ZERO  ## where trouble is expected
var path := PackedVector3Array()
var path_i := 0
var repath := 0.0
var heard_tick := 0
var called := {}

var yaw := 0.0
var pitch := 0.0
var yaw_v := 0.0
var pitch_v := 0.0
var err := Vector2.ZERO  ## slowly wandering aim error, radians
var track := 0.0  ## time spent on the current target
var burst := 0
var pause := 0.0
var strafe := 0.0
var strafe_t := 0.0
var look_t := 0.0
var look_off := 0.0
var stuck := 0.0
var wait := 0.0
var nade_cd := 6.0
var low := false
var flat := false
var last_shot := 0
var last_hurt := -99.0
var _sense_t := 0.0
var _jump := false
var _throw := 0
var _visible := {}
var _seq := 0


func _init(match_: Match, actor: Actor, persona_ := -1) -> void:
	m = match_
	a = actor
	rng.seed = hash([int(m.cfg.get("seed", 1)), a.id, "bot"])
	persona = persona_ if persona_ >= 0 else (a.id + int(m.cfg.get("seed", 1))) % 6
	trait_ = TRAITS[persona]
	talent = rng.randf_range(-0.09, 0.09)
	_sense_t = a.id * 0.013
	if a.bot and not a.loadout.get("chosen", false):
		var p: String = trait_.picks[rng.randi() % trait_.picks.size()]
		a.loadout = Data.clean_loadout({"primary": p, "secondary": "warden", "primary_att": ({"optic": "scope"} if p in ["meridian", "kestrel"] else {"optic": ["reflex", "holo"][rng.randi() % 2]}), "lethal": "frag", "tactical": ["flash", "smoke"][rng.randi() % 2]})


func on_spawn() -> void:
	mem.clear()
	target = 0
	plan = "roam"
	plan_t = 0.0
	path.clear()
	yaw = a.yaw
	pitch = 0.0
	yaw_v = 0.0
	pitch_v = 0.0
	stuck = 0.0
	wait = rng.randf() * 0.6
	last_shot = a.gun.shot
	nade_cd = rng.randf_range(4, 14)


func on_hurt(by: Actor, from: Vector3, _amount: float) -> void:
	last_hurt = m.time()
	# a hit gives away a direction and a rough distance, not a position
	var guess := from + Vector3(rng.randfn(), 0, rng.randfn()) * from.distance_to(a.global_position) * 0.10
	if not mem.has(by.id) or not mem[by.id].seen:
		mem[by.id] = {"pos": guess, "vel": Vector3.ZERO, "t": m.time(), "seen": false, "notice": maxf(mem.get(by.id, {}).get("notice", 0.0), 0.55), "since": 0.0, "look": m.time()}
	danger = guess
	if plan in ["roam", "goal", "hunt"]:
		plan_t = minf(plan_t, _reaction() * 0.8)


func _reaction() -> float:
	return lerpf(0.80, 0.26, skill) * rng.randf_range(0.85, 1.2)


func think(dt: float) -> Cmd:
	_seq += 1
	var c := Cmd.new()
	c.seq = _seq
	c.slot = a.gun.cur
	if not a.alive():
		c.yaw = a.yaw
		return c
	skill = m.director.skill_for(self)
	_sense_t -= dt
	if _sense_t <= 0:
		_sense_t = 0.1
		_sense(0.1)
		_listen()
	plan_t -= dt
	if plan_t <= 0:
		_decide()
	nade_cd -= dt
	_recoil()
	_act(c, dt)
	c.yaw = fposmod(yaw, TAU)
	c.pitch = pitch
	return c


# ---------------------------------------------------------------- senses

func _sense(dt: float) -> void:
	_visible.clear()
	if a.flash > 0.25:
		for id: int in mem:
			mem[id].seen = false
		return
	var eye := a.eye_pos()
	var fwd := a.aim_dir()
	for id: int in m.actors:
		var o := m.actors[id]
		if not m.hostile(a, o):
			continue
		if not o.alive():
			if mem.has(id) and mem[id].t < m.time() - 0.6 or mem.has(id) and mem[id].seen:
				mem.erase(id)
			continue
		var to := o.eye_pos() - eye
		var d := to.length()
		var dot := fwd.dot(to / maxf(d, 0.01))
		var sees := false
		# as wide as a player's own screen; somebody already noticed stays in the corner of the eye a little longer
		if d < 85.0 and dot > (0.5 if mem.get(id, {}).get("seen", false) else VIEW) and not m.smoked(eye, o.eye_pos()):
			sees = not a.ray(eye, o.eye_pos()) or not a.ray(eye, o.global_position + Vector3(0, o.height * 0.55, 0))
		var k: Dictionary = mem.get(id, {})
		if sees:
			if not k:
				k = {"pos": o.global_position, "vel": Vector3.ZERO, "t": -99.0, "seen": false, "notice": 0.0, "since": 0.0}
				mem[id] = k
			# noticing takes time: distance, angle, motion and posture all matter
			var gain := 1.0 / _reaction() * clampf(20.0 / maxf(d, 1.0), 0.35, 1.5) * (1.0 if dot > 0.87 else 0.5)
			var sp := o.velocity.length()
			gain *= 1.45 if sp > 5.5 else (1.0 if sp > 1.0 else 0.72)
			gain *= [1.0, 0.72, 0.42][o.stance]
			if o.gun.cool > 0.0:
				gain *= 1.8
			if m.map.struck(eye, o.eye_pos()):
				gain *= 0.5  # dirty glass and reflections
			k.notice = minf(k.notice + gain * dt, 1.6)
			if k.notice >= 1.0:
				if not k.seen:
					k.since = m.time()
				k.seen = true
				k.t = m.time()
				k.look = k.t
				k.pos = o.global_position
				k.vel = o.velocity
				_visible[id] = true
				if m.time() - called.get(id, -9.0) > 3.0:
					called[id] = m.time()
					m.director.call_out(self, id, o.global_position)
		elif k:
			k.seen = false
			k.notice = maxf(k.notice - dt * 0.45, 0.0)
			if m.time() - k.t > 11.0:
				mem.erase(id)
	# teammates talk, but it takes a moment and the position is approximate
	for call: Array in m.director.calls.get(a.team, []):
		var age: float = m.time() - call[2]
		if call[3] != a.id and age > 0.8 and age < 3.0 and not mem.has(call[0]) and m.actors.has(call[0]) and rng.randf() < 0.25:
			mem[call[0]] = {"pos": call[1] + Vector3(rng.randfn(), 0, rng.randfn()) * 2.5, "vel": Vector3.ZERO, "t": call[2], "seen": false, "notice": 0.2, "since": 0.0}


func _listen() -> void:
	for i in range(m.noises.size() - 1, -1, -1):
		var n: Array = m.noises[i]
		if n[3] <= heard_tick:
			break
		var o: Actor = m.actors.get(n[2])
		if o == null or not m.hostile(a, o):
			continue
		var d := a.global_position.distance_to(n[0])
		var reach: float = n[1] * lerpf(0.7, 1.0, skill)
		if a.ray(a.eye_pos(), n[0] + Vector3(0, 1.2, 0)):
			reach *= 0.6
		var loud: bool = n[1] >= 30.0
		if not loud and a.aim_dir().dot((n[0] - a.eye_pos()).normalized()) < 0.0:
			reach *= 0.45  # steps behind one's back drown in one's own
		if d < reach and not (mem.has(o.id) and mem[o.id].seen):
			var k: Dictionary = mem.get_or_add(o.id, {"pos": n[0], "vel": Vector3.ZERO, "t": -99.0, "seen": false, "notice": 0.0, "since": 0.0})
			k.pos = n[0] + Vector3(rng.randfn(), 0, rng.randfn()) * maxf(d * 0.22, 1.0)
			k.t = m.time()
			if (loud or d < reach * 0.5) and k.t - float(k.get("look", -9.0)) > 2.0:
				k.look = k.t + _reaction()  # turns round after a moment, not at the sound
			k.notice = maxf(k.notice, 0.35)
	heard_tick = m.tick


# ---------------------------------------------------------------- decisions

func _pick_target() -> int:
	var best := 0
	var top := -INF
	for id: int in mem:
		var k: Dictionary = mem[id]
		var d: float = a.global_position.distance_to(k.pos)
		var v: float = (40.0 if k.seen else 0.0) - d * 0.55 - (m.time() - k.t) * 4.0
		if id == target:
			v += 9.0  # stay on one enemy instead of flickering between two
		var o: Actor = m.actors.get(id)
		if o and k.seen and o.aim_dir().dot((a.eye_pos() - o.eye_pos()).normalized()) > 0.97:
			v += 10.0
		if v > top:
			top = v
			best = id
	return best


func _ideal_range() -> float:
	return {"shotgun": 5.0, "smg": 9.0, "pistol": 10.0, "ar": 20.0, "lmg": 24.0, "marksman": 34.0, "sniper": 42.0}.get(a.gun.stats["class"], 15.0)


func _decide() -> void:
	var was := target
	target = _pick_target()
	if target != was:
		track = 0.0
	plan_t = rng.randf_range(0.28, 0.5)
	low = false
	flat = false
	var now := m.time()
	var k: Dictionary = mem.get(target, {})
	var w := a.gun.stats
	var hurt := a.hp < lerpf(30.0, 55.0, trait_.cover * 0.8) and now - last_hurt < 3.5
	var dry: bool = a.gun.ammo() <= w.mag * 0.25
	if k and k.seen:
		var d: float = a.global_position.distance_to(k.pos)
		danger = k.pos
		if (hurt and rng.randf() < 0.35 + trait_.cover * 0.45) or (a.gun.state == Arsenal.RELOAD and d > 6.0 and rng.randf() < 0.7):
			if _to_cover(k.pos):
				plan = "cover"
				plan_t = rng.randf_range(1.2, 2.2)
				return
		plan = "fight"
		var want := _ideal_range()
		if d > want * 1.35 and trait_.push > 0.5 and a.hp > 55:
			_go(k.pos)
		elif d < want * 0.35 and trait_.push < 0.4:
			_go(m.map.snap(a.global_position + (a.global_position - k.pos).normalized() * 5.0))
		else:
			path.clear()
		low = d > 14.0 and rng.randf() < 0.30 * trait_.hold and a.stance == Actor.STAND or (a.stance == Actor.LOW and rng.randf() < 0.6)
		flat = d > 30.0 and w["class"] in ["sniper", "lmg"] and rng.randf() < 0.25
		return
	if k and now - k.t < 7.0:
		danger = k.pos
		if hurt or (dry and now - k.t < 2.5):
			if _to_cover(k.pos):
				plan = "cover"
				plan_t = rng.randf_range(1.6, 3.2)
				return
		var d: float = a.global_position.distance_to(k.pos)
		if nade_cd <= 0 and a.gun.lethal > 0 and d > 8.0 and d < 27.0 and now - k.t < 4.0 and rng.randf() < 0.25 + 0.5 * trait_.nade + (0.3 if m.director.habit(target) == "camping" else 0.0):
			plan = "throw"
			plan_t = 1.3
			_throw = Cmd.LETHAL
			nade_cd = rng.randf_range(14, 26)
			return
		if rng.randf() < 0.35 + 0.6 * trait_.push:
			plan = "hunt"
			plan_t = rng.randf_range(1.0, 2.0)
			var flank: float = trait_.flank + (0.5 if m.director.habit(target) in ["camping", "sniping"] else 0.0)
			_go(k.pos, rng.randf() < flank * 0.6)
			return
		if d < 35.0:
			plan = "hold"
			plan_t = rng.randf_range(0.8, 1.2 + 2.2 * trait_.hold)
			path.clear()
			low = rng.randf() < 0.5
			return
	# nothing to fight: objective, overlook, teammates or a walk through the map
	if plan in ["goal", "roam"] and path and a.global_position.distance_to(dest) > 2.5 and rng.randf() < 0.9:
		plan_t = 0.5
		return
	if plan == "wait" and wait > 0:
		plan_t = 0.4
		return
	var best := {}
	var top := 0.0
	for g: Dictionary in m.mode.goals(a):
		var d: float = a.global_position.distance_to(g.pos)
		var v: float = g.weight * (trait_.goal if g.kind in ["flag", "plant", "site", "guard", "defuse", "fetch"] else (trait_.pack if g.kind == "regroup" else trait_.hold)) * rng.randf_range(0.6, 1.3) / (1.0 + d * 0.012)
		if g.kind in ["plant", "defuse", "fetch"]:
			v += 2.0
		if v > top:
			top = v
			best = g
	if best and (top > 0.9 or rng.randf() < clampf(top, 0.15, 0.85)):
		goal = best
		plan = "goal"
		var r: float = best.get("radius", 1.5)
		var at: Vector3 = best.pos + Vector3(rng.randfn() * 0.4, 0, rng.randfn() * 0.4) * r
		if a.global_position.distance_to(best.pos) < r + 0.8 and best.kind != "regroup":
			plan = "wait"
			wait = best.hold * rng.randf_range(0.7, 1.2)
			_settle(best)
			return
		_go(at, best.kind != "defuse" and rng.randf() < trait_.flank * 0.4)
	else:
		goal = {}
		plan = "roam"
		_go(_wander(), rng.randf() < 0.3)
	plan_t = 0.6


## Take a sensible position around an objective instead of standing on it.
func _settle(g: Dictionary) -> void:
	path.clear()
	if g.kind in ["plant", "defuse"]:
		return
	var best := -1
	var near := 7.0
	for i in m.map.covers.size():
		var d := m.map.covers[i].distance_to(g.pos)
		if d < near and rng.randf() < 0.6:
			near = d
			best = i
	if best >= 0 and g.kind != "flag":
		_go(m.map.covers[best])
	look_off = rng.randf_range(-1, 1)


func _wander() -> Vector3:
	# somewhere a good walk away, or an overlook, which patient characters like best
	var opts: Array = []
	for i in 4:
		opts.append(m.map.random_point(rng))
	if m.map.posts:
		opts.append(m.map.posts[rng.randi() % m.map.posts.size()])
	var best: Vector3 = opts[0]
	var top := -INF
	for i in opts.size():
		var p: Vector3 = opts[i]
		var v := -absf(p.distance_to(a.global_position) - 22.0) + rng.randf() * 10.0
		if i == 4:
			v += 9.0 * float(trait_.hold)
		if v > top:
			top = v
			best = p
	return best


func _to_cover(threat: Vector3) -> bool:
	var best := -1
	var top := -INF
	for i in m.map.covers.size():
		var p := m.map.covers[i]
		var d := p.distance_to(a.global_position)
		if d > 16.0:
			continue
		var facing := m.map.cover_dirs[i].dot((threat - p).normalized())
		if facing < 0.35:
			continue
		var v := facing * 8.0 - d + (3.0 if p.distance_to(threat) > a.global_position.distance_to(threat) else 0.0)
		if v > top:
			top = v
			best = i
	if best < 0:
		return false
	_go(m.map.covers[best])
	low = true
	return true


# ---------------------------------------------------------------- movement

func _go(to: Vector3, flank := false) -> void:
	dest = to
	var direct := m.map.path(a.global_position, to)
	path_i = 1
	path = direct
	if flank and m.map.posts and direct.size() > 1:
		var line := (to - a.global_position).normalized()
		var best := PackedVector3Array()
		var top := 0.0
		for i in 3:
			var via := m.map.posts[rng.randi() % m.map.posts.size()]
			var one := m.map.path(a.global_position, via)
			var two := m.map.path(via, to)
			if one.size() < 2 or two.size() < 2:
				continue
			var side := absf(line.cross((via - a.global_position).normalized()).y)
			if side > top and _length(one) + _length(two) < _length(direct) * 1.9 + 8.0:
				top = side
				one.append_array(two.slice(1))
				best = one
		if best:
			path = best


static func _length(p: PackedVector3Array) -> float:
	var l := 0.0
	for i in range(1, p.size()):
		l += p[i].distance_to(p[i - 1])
	return l


func _steer(dt: float) -> Vector3:
	while path_i < path.size() and Vector2(path[path_i].x - a.global_position.x, path[path_i].z - a.global_position.z).length() < (0.55 if path_i < path.size() - 1 else 0.45):
		path_i += 1
	if path_i >= path.size():
		stuck = 0.0
		return Vector3.ZERO
	var d := path[path_i] - a.global_position
	d.y = 0
	var moving := Vector2(a.velocity.x, a.velocity.z).length()
	stuck = stuck + dt if moving < 0.7 else maxf(stuck - dt * 2, 0.0)
	if stuck > 0.45 and fmod(stuck, 0.5) < dt:
		_jump = true
	if stuck > 1.6:
		stuck = 0.0
		_go(m.map.random_point(rng) if rng.randf() < 0.5 else dest)
	return d.normalized()


func _act(c: Cmd, dt: float) -> void:
	var dir := Vector3.ZERO
	var k: Dictionary = mem.get(target, {})
	var engaged: bool = k and k.seen and plan in ["fight", "cover", "hold", "throw"] or _visible.has(target)
	pause = maxf(pause - dt, 0)
	wait = maxf(wait - dt, 0)
	if path:
		dir = _steer(dt)
	if engaged and not path and plan == "fight":
		strafe_t -= dt
		if strafe_t <= 0:
			strafe_t = rng.randf_range(0.35, 1.25)
			strafe = [-1.0, -0.6, 0.0, 0.6, 1.0][rng.randi() % 5] * (0.5 + trait_.push * 0.5)
			if low:
				strafe *= 0.4
		dir = a.global_basis.x.rotated(Vector3.UP, a.yaw) * strafe
		if dir and a.ray(a.global_position + Vector3(0, 0.8, 0), a.global_position + Vector3(0, 0.8, 0) + dir.normalized() * 0.9):
			strafe = -strafe
			dir = -dir
	var w := a.gun.stats
	var far := a.global_position.distance_to(k.pos) if k else 99.0
	# where to look
	var aim := Vector3.ZERO
	if engaged and m.actors.has(target):
		var o := m.actors[target]
		track += dt
		var lag := lerpf(0.16, 0.05, skill)
		var at := o.global_position - o.velocity * lag
		var head: bool = skill > 0.55 and (target + a.gun.shot / 6) % 3 == 0 and far < 30.0
		aim = at + Vector3(0, o.height * (0.90 if head else 0.66), 0)
	elif plan == "throw" and k:
		aim = k.pos
	elif k and m.time() >= k.get("look", INF) and m.time() - k.look < lerpf(1.2, 3.5, skill) and (not path or a.global_position.distance_to(k.pos) < 20.0):
		# only what this soldier saw, felt or clearly heard draws the eyes; a call over the radio does not
		aim = k.pos + Vector3(0, 1.25, 0)
	elif path and path_i < path.size():
		var ahead := path[mini(path_i + (1 if a.global_position.distance_to(path[path_i]) < 3.0 else 0), path.size() - 1)]
		look_t -= dt
		if look_t <= 0:
			look_t = rng.randf_range(0.7, 2.4)
			look_off = rng.randf_range(-0.7, 0.7) if rng.randf() < 0.45 else 0.0
		aim = a.eye_pos() + (ahead - a.global_position).normalized().rotated(Vector3.UP, look_off) * 8.0
		aim.y = lerpf(a.eye_pos().y, ahead.y + 1.4, 0.6)
	else:
		look_t -= dt
		if look_t <= 0:
			look_t = rng.randf_range(0.9, 2.6)
			look_off = rng.randf_range(-1.1, 1.1)
		var base := danger - a.global_position if danger else a.flat_dir()
		base.y = 0
		aim = a.eye_pos() + base.normalized().rotated(Vector3.UP, look_off) * 8.0
	if not engaged:
		track = 0.0
	_turn(aim, far if engaged else 12.0, engaged, dt)
	# feet
	if dir:
		var l := dir.rotated(Vector3.UP, -yaw)
		c.mx = l.x
		c.my = -l.z
	var clear: bool = not engaged and (not k or m.time() - k.t > 1.5 or plan == "cover")
	if clear and dir and c.my > 0.6 and path and _length(path.slice(maxi(path_i - 1, 0))) > 7.0:
		c.btn |= Cmd.SPRINT
		if skill > 0.5 and plan in ["goal", "roam"] and rng.randf() < 0.9 and (a.id + int(m.time() / 4.0)) % 3 == 0:
			c.btn |= Cmd.TAC
	if flat and not dir:
		c.btn |= Cmd.PRONE
	elif low and (not dir or plan != "cover"):
		c.btn |= Cmd.CROUCH
	if _jump:
		c.btn |= Cmd.JUMP
		_jump = false
	# hands
	if engaged:
		_shoot(c, k, far)
	else:
		burst = 0
		var calm: bool = not k or m.time() - k.t > lerpf(1.2, 3.0, skill)
		if (a.gun.ammo() < w.mag * 0.55 and calm) or a.gun.ammo() <= 0:
			c.btn |= Cmd.RELOAD
		if plan in ["hold", "wait"] and w["class"] in ["sniper", "marksman", "lmg", "ar"] and k:
			c.btn |= Cmd.ADS
		if a.gun.cur == 1 and a.gun.items[0].get("ammo", 0) + a.gun.items[0].get("reserve", 0) > 0 and calm:
			c.slot = 0
	if a.gun.ammo() <= 0 and a.gun.cur == 0 and far < 14.0 and engaged and a.gun.items[1].get("ammo", 0) > 0:
		c.slot = 1
	if plan == "throw" and _throw and k:
		var flat_d := a.global_position.distance_to(k.pos)
		if absf(angle_difference(yaw, _yaw_to(k.pos))) < 0.12:
			pitch = clampf(0.5 * asin(clampf(14.0 * flat_d / (17.5 * 17.5), -1, 1)) - 0.16, -0.4, 0.75)
			c.btn |= _throw
			_throw = 0
	if plan == "wait" and goal.get("kind", "") in ["plant", "defuse"]:
		c.btn |= Cmd.USE | Cmd.CROUCH
		c.mx = 0
		c.my = 0
	elif m.mode.best_use(a) and goal.get("kind", "") in ["plant", "defuse"] and not engaged:
		plan = "wait"
		wait = 8.0
		path.clear()
		c.btn |= Cmd.USE


func _yaw_to(p: Vector3) -> float:
	var d := p - a.eye_pos()
	return atan2(-d.x, -d.z)


## A slightly underdamped spring turns the view, so fast flicks overshoot and settle the way a thumb does.
func _turn(at: Vector3, dist: float, hot: bool, dt: float) -> void:
	var d := at - a.eye_pos()
	var ty := atan2(-d.x, -d.z)
	var tp := atan2(d.y, Vector2(d.x, d.z).length())
	if hot:
		var s := deg_to_rad(lerpf(3.4, 0.75, skill)) * (1.0 + 2.2 * exp(-track * lerpf(1.3, 3.0, skill)))
		s *= clampf(1.15 - dist * 0.006, 0.7, 1.15) * (1.25 if a.velocity.length() > 2.0 else 1.0) * (1.6 if m.time() - last_hurt < 0.4 else 1.0)
		err += -err * 3.0 * dt + Vector2(rng.randfn(), rng.randfn() * 0.7) * s * sqrt(dt) * 2.4
		ty += err.x
		tp += err.y
	var stiff := lerpf(70.0, 210.0, skill) if hot else 45.0
	var damp := 2.0 * sqrt(stiff) * (0.72 if hot else 0.95)
	# a person looking around turns much slower than one who has an enemy in sight
	var top := deg_to_rad(lerpf(220.0, 560.0, skill) if hot else (240.0 if m.time() - last_hurt < 1.0 else 130.0))
	yaw_v = clampf(yaw_v + (angle_difference(yaw, ty) * stiff - yaw_v * damp) * dt, -top, top)
	pitch_v = clampf(pitch_v + ((tp - pitch) * stiff - pitch_v * damp) * dt, -top, top)
	yaw = wrapf(yaw + yaw_v * dt, -PI, PI)
	pitch = clampf(pitch + pitch_v * dt, -1.3, 1.3)


func _recoil() -> void:
	if a.gun.shot != last_shot:
		last_shot = a.gun.shot
		var r := a.gun.recoil() * (1.0 - lerpf(0.25, 0.8, skill))
		pitch += r.x
		yaw += r.y


func _shoot(c: Cmd, k: Dictionary, far: float) -> void:
	var w := a.gun.stats
	var o: Actor = m.actors.get(target)
	if o == null or not _visible.has(target):
		return
	if far > 6.5 and w["class"] != "shotgun" or w["class"] in ["sniper", "marksman"]:
		c.btn |= Cmd.ADS
	if far < 1.9 and a.gun.state != Arsenal.MELEE and rng.randf() < 0.08:
		c.btn |= Cmd.MELEE
		return
	if a.gun.ammo() <= 0:
		c.btn |= Cmd.RELOAD
		return
	if pause > 0 or m.time() - k.since < (lerpf(0.16, 0.04, skill) if o.bot else lerpf(0.60, 0.12, skill)):
		return
	var to := (o.global_position + Vector3(0, o.height * 0.66, 0) - a.eye_pos()).normalized()
	var off := Basis.from_euler(Vector3(pitch, yaw, 0)).z.dot(-to)
	var cone := atan(0.42 / maxf(far, 1.0)) * lerpf(2.0, 1.15, skill) + deg_to_rad(a.gun.spread()) * 0.5
	if off < cos(cone):
		return
	if w["class"] in ["sniper"] and a.gun.ads < 0.95:
		return
	if not m.director.may_attack(self, o):
		strafe_t = minf(strafe_t, 0.1)
		return
	if w.fire == "auto":
		if burst <= 0:
			burst = 99 if far < 9.0 else rng.randi_range(4, 9) if far < 25.0 else rng.randi_range(2, 5)
		c.btn |= Cmd.FIRE
		if a.gun.shot != last_shot or a.gun.cool > 0:
			if a.gun.cool >= w.interval - 0.02:
				burst -= 1
				if burst <= 0:
					pause = rng.randf_range(0.12, 0.4) * lerpf(1.3, 0.7, skill)
	elif a.gun.cool <= 0 and not (a.prev_btn & Cmd.FIRE):
		c.btn |= Cmd.FIRE
		pause = rng.randf_range(0.02, 0.16) * lerpf(1.8, 0.6, skill)

