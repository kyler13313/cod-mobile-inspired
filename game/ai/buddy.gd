class_name Buddy
extends Bot
## Co-op teammate for Zombies. Keeps its distance from the horde, stays near the humans, revives people and grows its kit with the rounds.

var foe := 0
var step_t := 0.0
var heading := Vector3.ZERO


func think(dt: float) -> Cmd:
	_seq += 1
	var c := Cmd.new()
	c.seq = _seq
	c.slot = a.gun.cur
	c.yaw = a.yaw
	if not a.alive():
		return c
	skill = m.director.skill_for(self)
	_recoil()
	_kit()
	var h := m.horde
	plan_t -= dt
	if plan_t <= 0:
		plan_t = 0.25
		var best := 0
		var top := INF
		for z: Horde.Zed in h.zeds.values():
			var d := z.pos.distance_to(a.global_position) * (0.8 if z.id == foe else 1.0)
			if d < top and d < 34.0 and (d < 3.0 or not a.ray(a.eye_pos(), z.pos + Vector3(0, z.height() * 0.8, 0))):
				top = d
				best = z.id
		if best != foe:
			foe = best
			track = 0.0
			pause = _reaction() * 0.5
	pause = maxf(pause - dt, 0)
	step_t -= dt
	if step_t <= 0:
		step_t = 0.3
		heading = _safest()
	var fallen: Actor = null
	for id: int in m.mode.get("bleeding"):
		if id != a.id and m.actors.has(id):
			fallen = m.actors[id]
	if fallen and h.zeds.values().filter(func(z: Horde.Zed) -> bool: return z.pos.distance_to(fallen.global_position) < 2.5).size() < 3:
		if a.global_position.distance_to(fallen.global_position) < 1.6:
			c.btn |= Cmd.USE | Cmd.CROUCH
			heading = Vector3.ZERO
		else:
			repath -= dt
			if repath <= 0:
				repath = 0.5
				_go(fallen.global_position)
			heading = _steer(dt)
	var z: Horde.Zed = h.zeds.get(foe)
	if z:
		track += dt
		var d := z.pos.distance_to(a.global_position)
		var head := skill > 0.3 and d < 16.0
		_turn(z.pos + Vector3(0, z.height() * (0.92 if head else 0.68), 0) + z.vel * 0.05, d, true, dt)
		var off := Basis.from_euler(Vector3(pitch, yaw, 0)).z.dot(-(z.pos + Vector3(0, z.height() * 0.8, 0) - a.eye_pos()).normalized())
		if d > 7.0:
			c.btn |= Cmd.ADS
		if d < 1.7 and a.gun.state == Arsenal.READY and rng.randf() < 0.2:
			c.btn |= Cmd.MELEE
		elif a.gun.ammo() <= 0:
			c.btn |= Cmd.RELOAD
		elif pause <= 0 and off > cos(atan(0.3 / maxf(d, 1.0)) + 0.02) and not (a.gun.stats.fire != "auto" and a.prev_btn & Cmd.FIRE):
			c.btn |= Cmd.FIRE
	else:
		if a.gun.ammo() < a.gun.stats.mag * 0.7:
			c.btn |= Cmd.RELOAD
		_turn(a.eye_pos() + (heading if heading else a.flat_dir()) * 6.0, 10.0, false, dt)
	if heading:
		var l := heading.rotated(Vector3.UP, -yaw)
		c.mx = l.x
		c.my = -l.z
		if not z and a.global_position.distance_to(_leader()) > 9.0:
			c.btn |= Cmd.SPRINT
	c.yaw = fposmod(yaw, TAU)
	c.pitch = pitch
	return c


func _leader() -> Vector3:
	for id: int in m.actors:
		if not m.actors[id].bot and m.actors[id].alive():
			return m.actors[id].global_position
	return a.global_position


## Samples eight directions and walks toward the most open one.
func _safest() -> Vector3:
	var lead := _leader()
	var best := Vector3.ZERO
	var top := _danger(a.global_position) + a.global_position.distance_to(lead) * 0.22 - 0.3
	for i in 8:
		var d := Vector3(sin(i * TAU / 8), 0, cos(i * TAU / 8))
		var p := a.global_position + d * 2.4
		var s := m.map.snap(p)
		if s.distance_to(p) > 0.9 or a.ray(a.global_position + Vector3(0, 0.6, 0), p + Vector3(0, 0.6, 0)):
			continue
		var v := _danger(s) + s.distance_to(lead) * 0.22
		if v < top:
			top = v
			best = d
	if not best and a.global_position.distance_to(lead) > 7.0:
		repath -= 0.3
		if repath <= 0:
			repath = 0.9
			_go(lead)
		return _steer(0.016)
	return best


func _danger(p: Vector3) -> float:
	var v := 0.0
	for z: Horde.Zed in m.horde.zeds.values():
		v += 7.0 / maxf(z.pos.distance_squared_to(p), 0.5)
	return v


func _kit() -> void:
	var n: int = m.mode.round_n
	var want: String = "warden" if n < 2 else ("sable" if n < 5 else ("corvid" if n < 9 else ("tessera" if n < 14 else "bulwark")))
	if a.gun.items[0].get("id", "") != want:
		a.gun.cur = 0
		a.gun.give(0, want)
		m.sync_loadout(a)
	if a.gun.items[0].reserve < 20:
		a.gun.items[0].reserve = int(Data.stats(want).reserve)
	a.gun.power = 1.0 + n * 0.05
