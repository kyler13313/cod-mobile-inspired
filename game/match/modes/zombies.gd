extends Mode
## Round-based co-op survival: economy, doors, wall weapons, the supply cache, perks, power, revives, bosses and the facility's secret.

const BLEED := 30.0
const REVIVE := 3.5
const DROPS := ["resupply", "overkill", "windfall", "purge"]
## The secret, in order. Each step only advances from the one before it.
enum Egg { POWER, CORES, TERMINAL, PYLONS, PURGE, BOSS, DONE }

var money := {}
var opened := {}  ## ids of doors already open
var power := false
var perks := {}  ## actor id -> [perk ids]
var bleeding := {}  ## actor id -> seconds left
var revives := {}  ## actor id -> self revives used
var rest := 6.0  ## seconds until the next round begins; 0 while fighting
var box := 0
var box_uses := 0
var box_state := {}  ## {by, weapon, t, open}
var drops := {}
var drop_id := 0
var overkill := 0.0
var windfall := 0.0
var egg := Egg.POWER
var cores := []  ## ids of the cores active this match
var found := 0
var charge := {}  ## pylon id -> kills
var boss_id := 0
var total := 0
var _bot_gear := 0


func setup() -> void:
	round_n = 0
	var all := m.map.uses.filter(func(u: Dictionary) -> bool: return u.kind == "core").map(func(u: Dictionary) -> String: return u.id)
	all.shuffle()
	cores = all.slice(0, 3)
	box = randi() % maxi(1, _boxes().size())


func _boxes() -> Array:
	return m.map.uses.filter(func(u: Dictionary) -> bool: return u.kind == "box")


func time_limit() -> float:
	return 0.0


func spawn_side(_a: Actor) -> int:
	return 1


func on_round() -> void:
	m.horde.open_zones = {"start": true}
	for id: int in m.actors:
		money[id] = money.get(id, 500)


func respawn_delay(_v: Actor) -> float:
	return -1


func loadout_for(a: Actor) -> Dictionary:
	return super(a)


func dress(a: Actor) -> void:
	a.gun.items = [{"id": "warden", "att": {}, "camo": a.loadout.secondary_camo, "ammo": 15, "reserve": 60}, {}]
	a.gun.cur = 0
	a.gun.stats = Data.stats("warden")
	a.gun.lethal = 2
	a.gun.tactical = 1
	a.max_hp = 100
	a.speed_scale = 1.0
	a.gun.haste = 1.0
	a.gun.power = 1.0
	perks[a.id] = []
	m.sync_loadout(a)


func earn(a: Actor, n: int) -> void:
	n *= 2 if windfall > 0 else 1
	money[a.id] = money.get(a.id, 0) + n
	a.score += n
	m.dirty()


func _pay(a: Actor, cost: int) -> bool:
	if money.get(a.id, 0) < cost:
		m.cast_to(a, Match.Ev.POINTS, [0, "poor"])
		return false
	money[a.id] -= cost
	m.dirty()
	return true


func tick(dt: float) -> void:
	super(dt)
	overkill = maxf(overkill - dt, 0)
	windfall = maxf(windfall - dt, 0)
	if rest > 0:
		rest -= dt
		if rest <= 0:
			_start_round()
	elif m.horde.remaining() == 0:
		rest = 9.0
		m.say("round_clear")
		for id: int in m.actors:
			var a := m.actors[id]
			if not a.alive():
				m.respawn(a)
			a.gun.lethal = mini(a.gun.lethal + 1, 3)
		m.dirty()
	_bleed(dt)
	_box_step(dt)
	_drop_step(dt)
	if m.actors.values().all(func(a: Actor) -> bool: return not a.alive() or a.move == Actor.Move.DOWNED):
		m.finish(0, "overrun")


func _start_round() -> void:
	round_n += 1
	rest = 0.0
	var players := m.actors.size()
	total = roundi((5.0 + 2.6 * round_n + 0.11 * round_n * round_n) * (0.75 + 0.35 * players))
	m.horde.wave(round_n, total)
	m.say("round")
	if round_n % 8 == 0:
		m.horde.spawn("brute")
		m.say("boss")
	m.dirty()


# ---------------------------------------------------------------- going down and getting up

func on_lethal(v: Actor, _by: Actor, _weapon: String) -> bool:
	if v.move == Actor.Move.DOWNED:
		return true
	v.hp = 1
	v.move = Actor.Move.DOWNED
	bleeding[v.id] = BLEED
	v.deaths += 1
	for p: String in perks.get(v.id, []):
		if p != "second_wind":
			_undo_perk(v, p)
	perks[v.id] = perks.get(v.id, []).filter(func(p: String) -> bool: return p == "second_wind")
	m.cast(Match.Ev.DOWN, [v.id])
	m.say("down")
	m.dirty()
	return true


func scale_damage(v: Actor, _by: Actor, amount: float) -> float:
	return 0.0 if v.move == Actor.Move.DOWNED else amount


func _bleed(dt: float) -> void:
	for id: int in bleeding.keys():
		var a: Actor = m.actors.get(id)
		if a == null:
			bleeding.erase(id)
			continue
		bleeding[id] -= dt
		if "second_wind" in perks.get(id, []) and bleeding[id] < BLEED - 6.0 and revives.get(id, 0) < 3 and _standing() == 0:
			revives[id] = revives.get(id, 0) + 1
			perks[id] = []
			_raise(a)
		elif bleeding[id] <= 0:
			bleeding.erase(id)
			a.move = Actor.Move.IDLE
			m.kill(a, null, "bleed", false, a.global_position)
			m.dirty()


func _standing() -> int:
	return m.actors.values().filter(func(a: Actor) -> bool: return a.alive() and a.move != Actor.Move.DOWNED).size()


func _raise(a: Actor) -> void:
	bleeding.erase(a.id)
	a.move = Actor.Move.IDLE
	a.hp = a.max_hp
	a.spawn_guard = 2.0
	m.cast(Match.Ev.REVIVE, [a.id])
	m.dirty()


# ---------------------------------------------------------------- objects

func uses(a: Actor) -> Array:
	var out := []
	for id: int in bleeding:
		if id != a.id and m.actors.has(id):
			out.append({"key": "revive:%d" % id, "pos": m.actors[id].global_position, "r": 1.9, "text": "Revive " + m.actors[id].display, "hold": REVIVE * (0.5 if "second_wind" in perks.get(a.id, []) else 1.0)})
	var boxes := _boxes()
	for u: Dictionary in m.map.uses:
		var e := {"key": u.id, "pos": u.pos, "r": u.get("r", 1.9), "hold": 0.25, "text": "", "cost": 0}
		match u.kind:
			"door":
				if opened.has(u.id):
					continue
				e.cost = u.cost
				e.text = "%s  [%d]" % [u.text, u.cost]
			"wall":
				var w: Dictionary = Data.weapons[u.weapon]
				var own := _slot_of(a, u.weapon)
				e.cost = int(w.price) / (2 if own >= 0 else 1)
				e.text = "%s %s  [%d]" % ["Ammo for" if own >= 0 else "Take", w.name, e.cost]
			"power":
				if power:
					continue
				e.text = "Restore power"
				e.hold = 1.2
			"perk":
				var p: Dictionary = Data.meta.perks[u.perk]
				if u.perk in perks.get(a.id, []):
					continue
				e.cost = p.price
				e.text = "%s  [%d]   %s" % [p.name, p.price, p.desc] if power else "%s needs power" % p.name
				if not power:
					e.hold = 999.0
			"box":
				if boxes.find(u) != box:
					continue
				if box_state:
					if not box_state.open or box_state.by != a.id:
						continue
					e.text = "Take " + Data.weapons[box_state.weapon].name
				else:
					e.cost = 950
					e.text = "Open supply cache  [950]"
			"core":
				if egg != Egg.CORES or not u.id in cores:
					continue
				e.text = "Take data core"
				e.r = 1.5
			"terminal":
				if egg == Egg.TERMINAL:
					e.text = "Insert data cores"
				elif egg == Egg.PURGE:
					e.text = "Release Subject Zero"
				else:
					continue
				e.hold = 2.0
			_:
				continue
		out.append(e)
	return out


func use(a: Actor, key: String) -> void:
	if key.begins_with("revive:"):
		var v: Actor = m.actors.get(int(key.get_slice(":", 1)))
		if v and bleeding.has(v.id):
			_raise(v)
			earn(a, 100)
		return
	var u: Dictionary = {}
	for x: Dictionary in m.map.uses:
		if x.id == key:
			u = x
	if not u:
		return
	match u.kind:
		"door":
			if not opened.has(u.id) and _pay(a, int(u.cost)):
				opened[u.id] = true
				m.map.open_gate(u.id)
				for z: String in u.zones:
					m.horde.open_zones[z] = true
				m.cast(Match.Ev.FX, ["door", u.pos, [u.id], a.id])
		"wall":
			var own := _slot_of(a, u.weapon)
			var w := Data.stats(u.weapon)
			if _pay(a, int(Data.weapons[u.weapon].price) / (2 if own >= 0 else 1)):
				if own >= 0:
					a.gun.items[own].reserve = int(w.reserve)
				else:
					_hand(a, u.weapon)
				m.sync_loadout(a)
		"power":
			power = true
			m.say("power")
			if egg == Egg.POWER:
				egg = Egg.CORES
			m.cast(Match.Ev.FX, ["power", u.pos, [], a.id])
		"perk":
			if power and not u.perk in perks.get(a.id, []) and _pay(a, int(Data.meta.perks[u.perk].price)):
				perks.get_or_add(a.id, []).append(u.perk)
				_do_perk(a, u.perk)
				m.cast_to(a, Match.Ev.POINTS, [0, "perk"])
		"box":
			if box_state and box_state.open and box_state.by == a.id:
				_hand(a, box_state.weapon)
				m.sync_loadout(a)
				box_state = {}
			elif not box_state and _pay(a, 950):
				var pool: Array = Data.meta.box.filter(func(w: String) -> bool: return _slot_of(a, w) < 0)
				var w: String = pool.pick_random()
				if w == "nullarc" and randf() < 0.55:
					w = pool.pick_random()
				box_state = {"by": a.id, "weapon": w, "t": 3.6, "open": false}
				m.cast(Match.Ev.FX, ["box", u.pos, [w], a.id])
		"core":
			cores.erase(u.id)
			found += 1
			m.cast(Match.Ev.FX, ["core", u.pos, [], a.id])
			if not cores:
				egg = Egg.TERMINAL
				m.say("egg_cores")
		"terminal":
			if egg == Egg.TERMINAL:
				egg = Egg.PYLONS
				for x: Dictionary in m.map.uses:
					if x.kind == "pylon":
						charge[x.id] = 0
				m.say("egg_pylons")
			elif egg == Egg.PURGE:
				egg = Egg.BOSS
				var z := m.horde.spawn("zero", m.map.snap(u.get("release", u.pos + Vector3(3, 0, 3))))
				boss_id = z.id
				m.say("egg_boss")
	m.dirty()


func _slot_of(a: Actor, w: String) -> int:
	for i in 2:
		if a.gun.items[i].get("id", "") == w:
			return i
	return -1


func _hand(a: Actor, w: String) -> void:
	var slot := a.gun.cur
	if not a.gun.items[1 - a.gun.cur]:
		slot = 1 - a.gun.cur
	a.gun.give(slot, w, Data.weapons[w].get("default", {}))
	a.gun.cur = slot
	a.gun.stats = Data.stats(w, a.gun.items[slot].att)
	a.gun.state = Arsenal.RAISE
	a.gun.t = 0.34


func _do_perk(a: Actor, p: String) -> void:
	match p:
		"stoic":
			a.max_hp = 250
			a.hp = 250
		"quickhand": a.gun.haste = 2.0
		"doublet": a.gun.power = 1.6
		"longstride": a.speed_scale = 1.14


func _undo_perk(a: Actor, p: String) -> void:
	match p:
		"stoic": a.max_hp = 100
		"quickhand": a.gun.haste = 1.0
		"doublet": a.gun.power = 1.0
		"longstride": a.speed_scale = 1.0


func _box_step(dt: float) -> void:
	if not box_state:
		return
	box_state.t -= dt
	if box_state.t > 0:
		return
	if not box_state.open:
		box_uses += 1
		if box_uses > 4 and randf() < 0.3 and _boxes().size() > 1:
			# the cache seals itself and another one lights up elsewhere; the price is returned
			box_uses = 0
			box = (box + 1 + randi() % (_boxes().size() - 1)) % _boxes().size()
			money[box_state.by] = money.get(box_state.by, 0) + 950
			box_state = {}
			m.say("box_moved")
		else:
			box_state.open = true
			box_state.t = 9.0
	else:
		box_state = {}
	m.dirty()


func on_zed(z: Horde.Zed, _by: Actor) -> void:
	if z.id == boss_id and egg == Egg.BOSS:
		egg = Egg.DONE
		m.say("egg_done")
		for id: int in m.actors:
			var a := m.actors[id]
			if a.alive():
				earn(a, 5000)
				_hand(a, "nullarc")
				m.sync_loadout(a)
				for p: String in Data.meta.perks:
					if not p in perks.get(id, []):
						perks.get_or_add(id, []).append(p)
						_do_perk(a, p)
	elif egg == Egg.PYLONS:
		for u: Dictionary in m.map.uses:
			if u.kind == "pylon" and u.pos.distance_to(z.pos) < 6.0 and charge.get(u.id, 0) < 10:
				charge[u.id] = charge.get(u.id, 0) + 1
				m.cast(Match.Ev.FX, ["soul", z.pos + Vector3.UP, [u.pos + Vector3(0, 1.6, 0)], 0], false)
				if charge.values().all(func(n: int) -> bool: return n >= 10):
					egg = Egg.PURGE
					m.say("egg_ready")
				m.dirty()
				break
	if z.k.has("boss") or randf() < 0.028:
		drop_id += 1
		drops[drop_id] = {"kind": "resupply" if z.k.has("boss") else DROPS.pick_random(), "pos": z.pos, "t": 26.0}
		m.dirty()


func _drop_step(dt: float) -> void:
	for id: int in drops.keys():
		var d: Dictionary = drops[id]
		d.t -= dt
		if d.t <= 0:
			drops.erase(id)
			m.dirty()
			continue
		for i: int in m.actors:
			var a := m.actors[i]
			if a.alive() and a.move != Actor.Move.DOWNED and a.global_position.distance_to(d.pos) < 1.3:
				drops.erase(id)
				match d.kind:
					"resupply":
						for j: int in m.actors:
							m.actors[j].gun.refill()
							m.actors[j].gun.lethal = 3
							m.sync_loadout(m.actors[j])
					"overkill": overkill = 25.0
					"windfall": windfall = 25.0
					"purge":
						m.horde.purge()
						for j: int in m.actors:
							earn(m.actors[j], 400)
				m.say("drop_" + d.kind)
				m.dirty()
				break


func state() -> Dictionary:
	return {"n": round_n, "money": money, "open": opened, "zones": m.horde.open_zones.keys(), "power": power, "perks": perks, "bleed": bleeding, "rest": rest, "box": box, "bs": box_state, "drops": drops, "ok": overkill, "wf": windfall, "egg": egg, "cores": cores, "found": found, "charge": charge, "left": m.horde.remaining() if m.host else 0, "total": total}


func load_state(s: Dictionary) -> void:
	round_n = s.n
	money = s.money
	opened = s.open
	for id: String in opened:
		m.map.open_gate(id)
	power = s.power
	perks = s.perks
	bleeding = s.bleed
	rest = s.rest
	box = s.box
	box_state = s.bs
	drops = s.drops
	overkill = s.ok
	windfall = s.wf
	egg = s.egg
	cores = s.cores
	found = s.found
	charge = s.charge
	total = s.total
	m.horde.left = s.left
	for z: String in s.zones:
		m.horde.open_zones[z] = true


func restore(d: Dictionary) -> void:
	load_state(d.state)
	round_n = maxi(d.round - 1, 0)
	rest = 8.0
	box_state = {}


func summary() -> Dictionary:
	return {"round": round_n, "egg": egg == Egg.DONE}


func goals(_a: Actor) -> Array:
	return []
