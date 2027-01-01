class_name Arsenal
extends RefCounted
## Weapon handling for one actor: firing, aiming, reloading, switching, melee and throwables.

enum { READY, RAISE, LOWER, RELOAD, MELEE, THROW, INSPECT }

const SWAP := [0.22, 0.34]
const MELEE_TIME := 0.62
const THROW_TIME := 0.72

var a: Actor
var items: Array = [{}, {}]  ## {id, att, camo, ammo, reserve}
var cur := 0
var stats: Dictionary = Data.stats("warden")
var state := READY
var t := 0.0  ## time left in the current state
var span := 1.0  ## full length of the current state
var cool := 0.0
var ads := 0.0
var bloom := 0.0
var shot := 0  ## shots fired since spawn; seeds the spread so client and host agree
var chained := 0  ## consecutive shots, for the recoil pattern
var lethal := 1
var tactical := 2
var throwing := ""
var haste := 1.0  ## perk: shorter reloads and swaps
var power := 1.0  ## perk: more damage


func _init(actor: Actor) -> void:
	a = actor


func give(slot: int, id: String, att: Dictionary = {}, camo := "none") -> void:
	var s := Data.stats(id, att)
	items[slot] = {"id": id, "att": s.att, "camo": camo, "ammo": int(s.mag), "reserve": int(s.reserve)}
	if slot == cur:
		stats = s
		_begin(RAISE, SWAP[1])


func equip(l: Dictionary) -> void:
	cur = 0
	give(1, l.secondary, l.secondary_att, l.secondary_camo)
	give(0, l.primary, l.primary_att, l.primary_camo)
	lethal = int(Data.meta.equipment[l.lethal].count)
	tactical = int(Data.meta.equipment[l.tactical].count)
	cool = 0
	ads = 0
	bloom = 0
	shot = 0


func item() -> Dictionary:
	return items[cur]


func ammo() -> int:
	return items[cur].get("ammo", 0)


func refill(part := 1.0) -> void:
	for it: Dictionary in items:
		if it:
			it.reserve = mini(int(it.reserve + Data.stats(it.id, it.att).reserve * part), int(Data.stats(it.id, it.att).reserve))


func allows_sprint() -> bool:
	return state not in [MELEE, THROW]


func busy() -> bool:
	return state != READY and state != INSPECT


func _begin(s: int, time: float) -> void:
	state = s
	t = time
	span = maxf(time, 0.001)


## 0..1 through the current state.
func phase() -> float:
	return clampf(1.0 - t / span, 0, 1)


func step(c: Cmd, dt: float) -> void:
	cool = maxf(cool - dt, 0)
	bloom = maxf(bloom - dt * 2.6, 0)
	if state != READY:
		var before := t
		t -= dt
		_progress(before, c)
	if state in [READY, INSPECT, RAISE, RELOAD] and c.slot != cur and items[c.slot]:
		_begin(LOWER, SWAP[0] / haste)
		_note("swap")
	var can_ads: bool = c.has(Cmd.ADS) and a.may(Actor.MAY_ADS) and a.ready_t <= 0.05 and state in [READY, INSPECT, RELOAD] and not (state == RELOAD and stats.style != "shell")
	ads = move_toward(ads, 1.0 if can_ads else 0.0, dt / (stats.ads if can_ads else stats.ads * 0.8))
	if state == INSPECT and (c.btn & (Cmd.FIRE | Cmd.ADS | Cmd.RELOAD | Cmd.SPRINT | Cmd.MELEE)):
		state = READY
	var trigger := c.has(Cmd.FIRE) if stats.fire == "auto" else a.pressed(c, Cmd.FIRE)
	if not c.has(Cmd.FIRE):
		chained = 0
	if a.pressed(c, Cmd.MELEE) and a.may(Actor.MAY_FIRE) and state in [READY, INSPECT, RELOAD] or (stats.style == "knife" and trigger and state == READY):
		_begin(MELEE, MELEE_TIME)
		_note("melee")
		return
	if state in [READY, INSPECT] and a.may(Actor.MAY_THROW):
		if a.pressed(c, Cmd.LETHAL) and lethal > 0:
			throwing = a.loadout.get("lethal", "frag")
			_begin(THROW, THROW_TIME)
			_note("throw")
			return
		if a.pressed(c, Cmd.TACTICAL) and tactical > 0:
			throwing = a.loadout.get("tactical", "flash")
			_begin(THROW, THROW_TIME)
			_note("throw")
			return
	if a.pressed(c, Cmd.INSPECT) and state == READY:
		_begin(INSPECT, 3.2)
	if stats.style == "knife":
		return
	var it := item()
	if state == RELOAD and stats.style == "shell" and trigger and it.ammo > 0:
		state = READY  # shells can be interrupted to fire
	if state in [READY, INSPECT]:
		if trigger and it.ammo > 0 and cool <= 0 and a.ready_t <= 0 and a.may(Actor.MAY_FIRE):
			_fire(it)
		elif (a.pressed(c, Cmd.RELOAD) or (it.ammo <= 0 and cool <= 0)) and it.ammo < int(stats.mag) and it.reserve > 0 and a.may(Actor.MAY_RELOAD):
			_begin(RELOAD, (stats.reload_empty if it.ammo <= 0 else stats.reload) / haste)
			_note("reload")
		elif a.pressed(c, Cmd.FIRE) and it.ammo <= 0 and it.reserve <= 0:
			_note("dry")


func _progress(before: float, _c: Cmd) -> void:
	match state:
		LOWER:
			if t <= 0:
				cur = 1 - cur
				stats = Data.stats(items[cur].id, items[cur].att)
				ads = 0
				_begin(RAISE, SWAP[1] / haste)
				_note("raise")
		RELOAD:
			if not a.may(Actor.MAY_RELOAD):
				state = READY
			elif t <= 0:
				var it := item()
				if stats.style == "shell":
					it.ammo += 1
					it.reserve -= 1
					state = READY
					if it.ammo < int(stats.mag) and it.reserve > 0:
						_begin(RELOAD, stats.reload / haste)
						_note("reload")
				else:
					var n: int = mini(int(stats.mag) - it.ammo, it.reserve)
					it.ammo += n
					it.reserve -= n
					state = READY
		MELEE:
			var at := MELEE_TIME - 0.17
			if before > at and t <= at and not a.muted:
				a.match_.melee(a)
			if t <= 0:
				state = READY
		THROW:
			var at := THROW_TIME - 0.36
			if before > at and t <= at:
				if Data.meta.equipment[throwing].kind == "lethal":
					lethal -= 1
				else:
					tactical -= 1
				if not a.muted:
					a.match_.throw_item(a, throwing)
			if t <= 0:
				state = READY
		_:
			if t <= 0:
				state = READY


func _fire(it: Dictionary) -> void:
	state = READY
	it.ammo -= 1
	cool = stats.interval
	shot += 1
	chained += 1
	if not a.muted:
		a.match_.fire(a, shot)
	bloom = minf(bloom + stats.bloom, 2.5)


## Cone half-angle in degrees right now.
func spread() -> float:
	var s: float = lerpf(stats.hip, stats.aim, ads * ads)
	if ads < 0.9:
		s *= [1.0, 0.8, 0.65][a.stance]
		if a.move == Actor.Move.AIR:
			s *= 1.6
		elif a.move == Actor.Move.SLIDE:
			s *= 1.3
		elif Vector2(a.velocity.x, a.velocity.z).length() > 1.5:
			s *= 1.2
	s += bloom * (0.35 if ads > 0.9 else 1.0)
	if a.move == Actor.Move.MOUNT:
		s *= 0.5
	return s


## Directions of every pellet of shot number n. Same inputs, same result, on every machine.
func directions(n: int) -> PackedVector3Array:
	var out := PackedVector3Array()
	var b := Basis.from_euler(Vector3(a.pitch, a.yaw, 0))
	var cone := deg_to_rad(spread())
	for i in int(stats.get("pellets", 1)):
		var h := hash([a.id, n, i])
		var r := sqrt(float(h & 0xffff) / 65535.0) * tan(cone)
		var ang := float((h >> 16) & 0xffff) / 65535.0 * TAU
		out.append((b * Vector3(cos(ang) * r, sin(ang) * r, -1)).normalized())
	return out


## How much the view climbs for the shot just fired, in radians: (pitch, yaw).
func recoil() -> Vector2:
	var h := hash([a.id, shot, "r"])
	var side := float(h & 0xffff) / 65535.0 * 2.0 - 1.0
	var drift := sin(chained * 0.55) * 0.55
	var k := 1.0 if chained < 9 else 0.72
	if a.move == Actor.Move.MOUNT:
		k *= 0.3
	elif a.stance == Actor.FLAT:
		k *= 0.6
	elif a.stance == Actor.LOW:
		k *= 0.85
	k *= lerpf(0.75, 1.0, ads)
	return Vector2(deg_to_rad(stats.recoil[0]) * k, deg_to_rad(stats.recoil[1]) * k * (side * 0.6 + drift))


func _note(what: String) -> void:
	if not a.muted:
		a.match_.gun_event(a, what)


func save_state() -> Array:
	return [cur, state, t, span, cool, ads, bloom, shot, chained, lethal, tactical, throwing, haste, power, items.duplicate(true)]


func load_state(s: Array) -> void:
	cur = s[0]
	state = s[1]
	t = s[2]
	span = s[3]
	cool = s[4]
	ads = s[5]
	bloom = s[6]
	shot = s[7]
	chained = s[8]
	lethal = s[9]
	tactical = s[10]
	throwing = s[11]
	haste = s[12]
	power = s[13]
	items = s[14].duplicate(true)
	stats = Data.stats(items[cur].id, items[cur].att) if items[cur] else stats
