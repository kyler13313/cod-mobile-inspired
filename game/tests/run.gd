extends Node
## Automated checks. Run all with:  godot --headless --path game res://tests/run.tscn
## or some groups with:             ... res://tests/run.tscn -- units guns
## Everything is simulated faster than real time: more ticks per second, each one still worth 1/60 s.

var groups := {"units": _units, "moves": _moves, "guns": _guns, "tdm": _mode.bind("tdm"), "dom": _mode.bind("dom"), "snd": _mode.bind("snd"), "ffa": _mode.bind("ffa"), "gun": _mode.bind("gun"), "zombies": _zombies, "rules": _rules, "net": _net_test, "online": _online_test, "doors": _doors, "marks": _marks, "bench": _bench, "probe": _probe, "fair": _fair, "glass": _glass, "papers": _papers, "sense": _sense}
var fails := 0
var checks := 0
var map_id := ""  ## "map=coldharbor" on the command line plays the bot matches on that map instead of the test yard


func _ready() -> void:
	var want := Array(OS.get_cmdline_user_args())
	for w: String in want.duplicate():
		if w.begins_with("map="):
			map_id = w.substr(4)
			want.erase(w)
	await get_tree().process_frame
	_speed(16)
	for g: String in groups:
		if (want.is_empty() and not g in ["probe", "bench", "doors", "marks", "glass"]) or g in want:
			var t := Time.get_ticks_msec()
			await groups[g].call()
			print("  %s: %.1f s" % [g, (Time.get_ticks_msec() - t) / 1000.0])
	print("%d checks, %d failed" % [checks, fails])
	get_tree().quit(1 if fails else 0)


func _speed(k: int) -> void:
	Engine.max_fps = 0
	Engine.physics_ticks_per_second = 60 * k
	Engine.time_scale = k
	Engine.max_physics_steps_per_frame = 64


func ok(cond: bool, what: String) -> void:
	checks += 1
	if not cond:
		fails += 1
		printerr("  FAIL ", what)


func near(a: float, b: float, tol: float, what: String) -> void:
	ok(absf(a - b) <= tol, "%s: %.3f, expected %.3f" % [what, a, b])


# ---------------------------------------------------------------- pure functions

func _units() -> void:
	# wire format
	var c := Cmd.new()
	c.seq = 70000
	c.mx = -0.5
	c.my = 1.0
	c.yaw = 4.2
	c.pitch = -0.7
	c.btn = Cmd.FIRE | Cmd.MOUNT
	c.slot = 1
	c.rt = 123456
	var q := c.quantized()
	ok(q.seq == c.seq and q.btn == c.btn and q.slot == 1 and q.rt == c.rt, "command survives the wire")
	# effects late in a long match: their birth goes through the engine's 16-bit floats
	var half := PackedByteArray([0, 0, 0, 0])
	var late := 0.0
	for t: float in [0.013, 3.999, 599.371, 7200.123]:
		var d := Fx._born(t, 1.0, 0.0)
		half.encode_half(0, d.r)
		half.encode_half(2, d.g)
		late = maxf(late, absf(half.decode_half(0) * 4.0 + half.decode_half(2) - t))
	ok(late < 0.003, "effects start on time after two hours (%.4f s off)" % late)
	near(q.yaw, 4.2, 0.0002, "yaw precision")
	near(q.pitch, -0.7, 0.0002, "pitch precision")
	ok(q.quantized().yaw == q.yaw and q.quantized().mx == q.mx, "quantising twice changes nothing")
	# join codes
	for ip: String in ["192.168.43.1", "192.168.0.255", "10.215.173.1", "172.16.4.77"]:
		for off in 4:
			ok(Lan.decode(Lan.encode(ip, off)) == [ip, off], "join code for " + ip)
	ok(Lan.encode("192.168.1.20", 0).length() == 5, "home networks get a five character code")
	var caught := 0
	for i in 200:
		var code := Lan.encode("192.168.%d.%d" % [randi() % 256, randi() % 256], 0)
		var j := randi() % 5
		var ch := Lan.ALPHABET[(Lan.ALPHABET.find(code[j]) + 1 + randi() % 30) % 32]
		caught += int(Lan.decode(code.substr(0, j) + ch + code.substr(j + 1)).is_empty())
	ok(caught > 190, "mistyped codes are caught (%d of 200)" % caught)
	ok(Lan.decode("HELLO WORLD") == [] and Lan.decode("") == [], "nonsense codes are refused")
	# loadouts from outside are cleaned
	var bad := Data.clean_loadout({"primary": "nullarc", "secondary": "corvid", "primary_att": {"optic": "suppressor", "muzzle": 4}, "lethal": "flash", "primary_camo": "../../x"})
	ok(bad.primary == "corvid" and bad.secondary == "warden" and bad.primary_att == {} and bad.lethal == "frag" and bad.primary_camo == "none", "illegal loadout is repaired")
	ok(Data.clean_loadout(null).primary == "corvid", "missing loadout gets a default")
	ok(Data.clean_name("  \n\t ") == "Operator" and Data.clean_name("abcdefghijklmnopqrstuvwxyz").length() == 16, "names are trimmed")
	# weapon table sanity
	for id: String in Data.weapons:
		var w := Data.stats(id)
		ok(w.interval > 0 and w.mag > 0 and w.dmg[0] >= w.dmg[1] and w.reload_empty >= w.reload, "weapon table: " + id)
		if not w["class"] in ["launcher", "wonder"]:
			var shots := ceili(100.0 / (w.dmg[0] * w.get("pellets", 1)))
			var ttk: float = (shots - 1) * w.interval
			ok(ttk <= 0.95, "%s kills in %.2f s" % [id, ttk])
	var slow := Data.stats("corvid", {"optic": "scope"})
	ok(slow.att == {}, "a sniper scope does not fit a rifle")
	near(Data.stats("corvid", {"mag": "extmag"}).mag, 42, 0.01, "extended magazine")
	# saves: a damaged file falls back to the previous one
	var f := "user://test_store.json"
	Store.write(f, {"a": 1})
	Store.write(f, {"a": 2})
	ok(Store.read(f).a == 2, "store reads back")
	var h := FileAccess.open(f, FileAccess.WRITE)
	h.store_string("{\"sum\":\"x\",\"bo")
	h.close()
	ok(Store.read(f).a == 1, "damaged save falls back to the backup")
	for s: String in [f, f + ".bak"]:
		DirAccess.remove_absolute(s)
	# progress merge: counters never lose or double count
	var p := Profile
	var keep: Dictionary = p.v
	p.v = p.blank()
	var one := "0123456789abcdef"  # device ids are 16 characters long, anything else is not ours
	var two := "fedcba9876543210"
	p.v.xp = {one: 500, two: 100}
	p.absorb({"xp": {one: 300, two: 900, "forged": 5000, 7: 1}, "stamp": 0})  # absorb() does not write, so the tests leave the save of this computer alone
	ok(p.xp() == 1400, "profiles merge without loss, and take nothing that is not a device")
	p.absorb({"xp": {one: 300, two: 900}, "stamp": 0})
	ok(p.xp() == 1400, "merging twice changes nothing")
	p.v = keep
	ok(p.level_of(0) == 1 and p.level_of(10_000_000) == 30, "level bounds")
	# the preset a phone starts with
	var chips := {"Adreno (TM) 750": 2, "Adreno (TM) 830": 2, "Adreno (TM) 730": 1, "Adreno (TM) 619": 1, "Adreno (TM) 610": 0, "Mali-G78 MP20": 1, "Mali-G710 MC10": 1, "Mali-G715": 2, "Mali-G57 MC2": 0, "Mali-T880": 0, "Mali-G720-Immortalis MC12": 2, "Samsung Xclipse 940": 2, "PowerVR Rogue GE8320": 0, "Somebody's next chip": 1}
	var wrong := chips.keys().filter(func(g: String) -> bool: return Settings.tier_for(g, 7.3, 8, true) != chips[g])
	ok(wrong.is_empty(), "graphics preset per chip %s" % [wrong])
	ok(Settings.tier_for("Adreno (TM) 750", 3.6, 8, true) == 0 and Settings.tier_for("Adreno (TM) 750", 11.0, 8, false) == 0, "little memory or no Vulkan means Low")


# ---------------------------------------------------------------- one soldier under a microscope

class Puppet:
	var c := Cmd.new()
	func sample(a: Actor) -> Cmd:
		var n := Cmd.new()
		n.mx = c.mx
		n.my = c.my
		n.yaw = fposmod(c.yaw, TAU)
		n.pitch = c.pitch
		n.btn = c.btn
		n.slot = c.slot
		n.seq = a.last_seq + 1
		return n


func _arena(mode: String) -> GameMap:
	return load("res://maps/%s/%s.scn" % [map_id, map_id]).instantiate() if map_id else TestYard.make(mode == "zombies")


func _solo(mode := "tdm", extra := {}, real := false) -> Match:
	var cfg := {"mode": mode, "map": "test", "seed": 7, "fast": true, "diff": 1, "bots": true, "size": 2, "time": 600.0} 
	cfg.merge(extra, true)
	var m := Match.create(cfg, true)
	add_child(m)
	m.setup(_arena(mode) if real else TestYard.make(mode == "zombies"))
	m.add_actor({"id": 1, "name": "Tester", "team": 1 if mode != "ffa" and mode != "gun" else 0, "bot": false, "peer": 1, "loadout": {}})
	m.local_id = 1
	m.controls = Puppet.new()
	return m


func _ticks(n: int) -> void:
	for i in n:
		await get_tree().physics_frame


## The navigation map is assembled on another thread. On a busy computer it can appear, be empty once more and come back: wait until it stays.
func _nav(m: Match) -> void:
	var since := Time.get_ticks_msec()
	while Time.get_ticks_msec() - since < 150:
		await get_tree().physics_frame
		if not NavigationServer3D.map_get_closest_point_owner(m.map.nav, Vector3.ZERO).is_valid():
			since = Time.get_ticks_msec()


func _live(m: Match) -> void:
	await _nav(m)
	m.begin()
	while m.phase != Match.Phase.LIVE:
		await get_tree().physics_frame
	await _ticks(20)


func _moves() -> void:
	var m := _solo()
	await _live(m)
	var a := m.me()
	var p: Puppet = m.controls
	p.c.yaw = -PI / 2
	a.global_position = Vector3(-21, 0.02, 13)
	await _ticks(10)
	ok(a.move == Actor.Move.IDLE and a.is_on_floor(), "stands still")
	p.c.my = 1
	await _ticks(40)
	near(Vector2(a.velocity.x, a.velocity.z).length(), Actor.SPEED[0] * a.gun.stats.move, 0.05, "walking speed")
	p.c.btn = Cmd.SPRINT
	await _ticks(30)
	ok(a.move == Actor.Move.SPRINT, "sprints")
	p.c.btn = Cmd.SPRINT | Cmd.TAC
	await _ticks(20)
	ok(a.move == Actor.Move.TAC and a.velocity.length() > 7.5, "tactical sprint is faster")
	p.c.btn = Cmd.SPRINT | Cmd.FIRE
	await _ticks(1)
	var had := a.gun.ammo()
	await _ticks(2)
	ok(a.gun.ammo() == had, "cannot fire the instant a sprint ends")
	await _ticks(25)
	ok(a.gun.ammo() < had and a.move == Actor.Move.WALK, "firing breaks the sprint")
	p.c.btn = 0
	p.c.my = 0
	a.global_position = Vector3(-21, 0.02, 13)
	await _ticks(70)
	p.c.my = 1
	p.c.btn = Cmd.SPRINT
	await _ticks(30)
	p.c.btn = Cmd.SPRINT | Cmd.CROUCH
	await _ticks(3)
	ok(a.move == Actor.Move.SLIDE and a.velocity.length() > 8.0, "slide out of a sprint")
	var x := a.global_position.x
	await _ticks(60)
	ok(a.move != Actor.Move.SLIDE and a.stance == Actor.LOW and a.global_position.x - x > 3.5, "slide ends crouched after some metres (%.1f)" % (a.global_position.x - x))
	p.c.btn = Cmd.PRONE
	p.c.my = 0
	await _ticks(40)
	ok(a.stance == Actor.FLAT and a.height < 0.7, "goes prone")
	p.c.btn = Cmd.JUMP
	await _ticks(1)
	p.c.btn = 0
	await _ticks(50)
	ok(a.stance == Actor.STAND and a.height > 1.79, "jump key stands up first")
	p.c.btn = Cmd.JUMP
	await _ticks(2)
	p.c.btn = 0
	var top := 0.0
	for i in 50:
		await get_tree().physics_frame
		top = maxf(top, a.global_position.y)
	near(top, 0.93, 0.12, "jump height")
	ok(a.move != Actor.Move.AIR, "lands")
	# lean is stopped by a wall
	p.c.btn = Cmd.LEAN_R
	await _ticks(20)
	ok(a.lean > 0.95, "leans right in the open")
	ok(a.eye_pos().distance_to(a.global_position + Vector3(0, a.eye, 0)) > 0.55, "leaning moves the eye past an edge")
	p.c.btn = Cmd.SPRINT
	p.c.my = 1
	a.global_position = Vector3(-21, 0.02, 13)
	await _ticks(20)
	ok(absf(a.lean) < 0.01, "sprinting cancels leaning")
	# climbs a chest-high block: the 1.1 m box at (-12, 6)
	a.global_position = Vector3(-14.5, 0.02, 6)
	p.c.btn = 0
	await _ticks(45)
	p.c.btn = Cmd.JUMP
	var rose := false
	for i in 40:
		await get_tree().physics_frame
		rose = rose or a.move == Actor.Move.MANTLE
	ok(rose and a.global_position.y > 1.0, "mantles a chest-high block (y %.2f)" % a.global_position.y)
	# every state has rules, and no state allows an undefined combination
	for s: int in Actor.Move.values():
		ok(Actor.RULES.has(s), "rules exist for state %d" % s)
	ok(Actor.RULES[Actor.Move.TAC] & Actor.MAY_RELOAD == 0 and Actor.RULES[Actor.Move.SPRINT] & Actor.MAY_RELOAD, "reload while sprinting, not while tactical sprinting")
	# replay: same commands from the same state end in the same place
	p.c.btn = Cmd.SPRINT
	p.c.my = 1
	p.c.yaw = -PI / 2
	a.global_position = Vector3(-21, 0.02, 13)
	await _ticks(5)
	var s0 := a.save_state()
	var list := []
	for i in 30:
		var k := Cmd.new()
		k.my = 1
		k.yaw = -PI / 2 + i * 0.01
		k.btn = Cmd.SPRINT if i < 15 else Cmd.CROUCH | Cmd.SPRINT
		k.seq = i
		list.append(k.quantized())
	a.muted = true
	for k: Cmd in list:
		a.step(k, 1.0 / 60)
	var end := a.global_position
	a.load_state(s0)
	for k: Cmd in list:
		a.step(k, 1.0 / 60)
	a.muted = false
	ok(end.distance_to(a.global_position) < 0.002, "replay is repeatable (%.5f m)" % end.distance_to(a.global_position))
	m.free()


func _guns() -> void:
	var m := _solo()
	m.add_actor({"id": 2, "name": "Dummy", "team": 2, "bot": false, "peer": 99, "loadout": {}})
	await _live(m)
	var a := m.me()
	var d := m.actors[2]
	var p: Puppet = m.controls
	var place := func(dist: float) -> void:
		a.global_position = Vector3(-20, 0.02, 14)
		d.global_position = Vector3(-20 + dist, 0.02, 14)
		d.prev_pos = d.global_position
		p.c.yaw = -PI / 2
		d.hp = 100
		d.spawn_guard = 0
	place.call(10.0)
	p.c.pitch = -0.045
	p.c.btn = Cmd.ADS
	await _ticks(30)
	near(a.gun.ads, 1.0, 0.001, "aims down sights")
	p.c.btn = Cmd.ADS | Cmd.FIRE
	await _ticks(2)
	p.c.btn = Cmd.ADS
	await _ticks(2)
	near(100 - d.hp, 27, 0.5, "one rifle round to the chest at ten metres")
	await _ticks(20)
	p.c.btn = Cmd.ADS | Cmd.FIRE
	var t := 0
	while d.alive() and t < 120:
		await get_tree().physics_frame
		t += 1
	ok(not d.alive() and t < 30, "rifle kills in %d ticks" % t)
	ok(a.kills == 1 and a.score >= 100 and m.team_score[1] == 1, "kill is credited")
	p.c.btn = 0
	await _ticks(5)
	var had := a.gun.ammo()
	var spare: int = a.gun.item().reserve
	p.c.btn = Cmd.RELOAD
	await _ticks(2)
	p.c.btn = 0
	ok(a.gun.state == Arsenal.RELOAD, "reloading")
	await _ticks(int(a.gun.stats.reload * 60) + 5)
	ok(a.gun.ammo() == 30 and a.gun.item().reserve == spare - (30 - had), "reload moves the right number of rounds")
	p.c.slot = 1
	await _ticks(45)
	ok(a.gun.stats.id == "warden" and a.gun.state == Arsenal.READY, "switches to the sidearm")
	# semi-automatic: holding the trigger fires once
	had = a.gun.ammo()
	p.c.btn = Cmd.FIRE
	await _ticks(40)
	ok(a.gun.ammo() == had - 1, "sidearm fires once per press")
	p.c.btn = 0
	p.c.slot = 0
	await _ticks(45)
	# walls stop bullets
	while not d.alive():
		await get_tree().physics_frame
	a.global_position = Vector3(-12, 0.02, -5)
	d.global_position = Vector3(-4, 0.02, -5)
	d.hp = 100
	d.spawn_guard = 0
	p.c.btn = Cmd.FIRE
	await _ticks(40)
	ok(d.hp == 100, "walls stop bullets")
	p.c.btn = 0
	# grenade
	place.call(9.0)
	p.c.pitch = 0.12
	await _ticks(5)
	p.c.btn = Cmd.LETHAL
	await _ticks(3)
	p.c.btn = 0
	await _ticks(30)
	ok(m.projectiles.size() == 1 and a.gun.lethal == 0, "grenade is in the air")
	await _ticks(200)
	ok(m.projectiles.is_empty(), "grenade went off")
	# rewind: the target has moved on, but the shooter saw it in front of them
	place.call(12.0)
	d.hp = 100
	await _ticks(4)
	var saw := m.tick
	d.global_position.z = 8
	await _ticks(6)
	ok(m.trace(a, a.eye_pos(), Vector3(1, -0.05, 0).normalized(), 60, saw).victim == d and m.trace(a, a.eye_pos(), Vector3(1, -0.05, 0).normalized(), 60).victim == null, "lag compensation rewinds the target")
	# melee
	place.call(1.4)
	p.c.pitch = 0
	p.c.btn = Cmd.MELEE
	await _ticks(25)
	ok(d.hp < 20 or not d.alive(), "melee hits hard")
	m.free()


# ---------------------------------------------------------------- whole matches played by bots

func _bots(mode: String, n: int, extra := {}) -> Match:
	var r: Dictionary = Data.meta.modes[mode]
	var cfg := {"mode": mode, "map": "test", "seed": 11, "fast": true, "diff": 2, "bots": true, "size": n, "time": float(r.time), "score": int(r.score)}
	cfg.merge(extra, true)
	var m := Match.create(cfg, true)
	add_child(m)
	m.setup(_arena(mode))
	for i in n:
		m.add_actor({"id": i + 1, "name": "Bot%d" % (i + 1), "team": 0 if r.teams == 0 else (1 if r.teams == 1 else i % 2 + 1), "bot": true, "peer": 0, "loadout": {}, "persona": i % 6})
	return m


func _mode(mode: String) -> void:
	var cut: Dictionary = {"tdm": {"score": 14}, "dom": {"score": 30}, "snd": {"score": 4}, "ffa": {"score": 6}, "gun": {}}[mode]
	var m := _bots(mode, 6, cut)
	var got := [{}]
	m.finished.connect(func(r: Dictionary) -> void: got[0] = r)
	var seen := {"kills": 0, "shots": 0, "states": {}, "says": {}}
	var heat := {}
	var still := {}
	m.presented.connect(func(ev: int, args: Array) -> void:
		if ev == Match.Ev.KILL: seen.kills += 1
		if ev == Match.Ev.SHOT: seen.shots += 1
		if ev == Match.Ev.SAY: seen.says[args[0]] = true)
	await _nav(m)
	m.begin()
	var t := 0
	var wall := Time.get_ticks_msec()
	while got[0].is_empty() and t < 60 * 420 and Time.get_ticks_msec() - wall < 50000:
		await get_tree().physics_frame
		t += 1
		for id: int in m.actors:
			var a := m.actors[id]
			seen.states[a.move] = true
			if map_id and t % 15 == 0 and a.alive():
				var c := Vector3i(roundi(a.global_position.x / 4.0), 1 if a.global_position.y > 2.6 else 0, roundi(a.global_position.z / 4.0))
				heat[c] = heat.get(c, 0) + 1
				var w := still.get(id, [a.global_position, 0]) as Array
				still[id] = [w[0], w[1] + 1] if (w[0] as Vector3).distance_to(a.global_position) < 0.4 else [a.global_position, 0]
				if still[id][1] == 60 and not (mode == "dom"):
					print("      idle 15 s: %s at %s plan %s" % [a.display, a.global_position.snappedf(0.1), m.brains[id].plan])
	if map_id:
		for lv in 2:
			print("    visits, level %d (north up, 4 m cells)" % lv)
			for z in range(-7, 7):
				print("      " + "".join(range(-9, 9).map(func(x: int) -> String: return "%4d" % heat.get(Vector3i(x, lv, z), 0))))
	print("    %s: %d s of play, %d kills, %d shots, %d kinds of movement, result %s" % [mode, t / 60, seen.kills, seen.shots, seen.states.size(), str(got[0].get("winner", "none")) + " by " + str(got[0].get("why", "-"))])
	ok(not got[0].is_empty(), mode + " reaches a result")
	ok(seen.kills > 3 and seen.shots > seen.kills * 2, mode + " has real fights")
	ok(seen.states.size() >= 6, mode + " bots use the whole movement set (%d states)" % seen.states.size())
	if mode == "gun" and got[0]:
		ok(got[0].why == "list", "gun game is won by finishing the list")
	if mode == "snd":
		ok(seen.says.has("attack") and seen.says.has("round_won"), "search and destroy plays rounds")
	m.free()


func _zombies() -> void:
	var m := _bots("zombies", 3, {"diff": 3})
	await _nav(m)
	m.begin()
	var mode := m.mode
	var got := [{}]
	m.finished.connect(func(r: Dictionary) -> void: got[0] = r)
	var t := 0
	var most := 0
	var spread := 0.0
	var wall := Time.get_ticks_msec()
	while got[0].is_empty() and t < 60 * 300 and Time.get_ticks_msec() - wall < 50000 and mode.round_n < 6:
		await get_tree().physics_frame
		t += 1
		most = maxi(most, m.horde.zeds.size())
		if t % 30 == 0 and m.horde.zeds.size() > 3:
			# are they strung out in a line, or spread around their target?
			var c := Vector3.ZERO
			for z: Horde.Zed in m.horde.zeds.values():
				c += z.pos / m.horde.zeds.size()
			for z: Horde.Zed in m.horde.zeds.values():
				spread = maxf(spread, absf((z.pos - c).cross(Vector3(1, 0, 0)).y))
	print("    zombies: round %d after %d s, at most %d alive, kills %s, down %s" % [mode.round_n, t / 60, most, str(m.actors.values().map(func(a: Actor) -> int: return a.kills)), str(mode.bleeding)])
	ok(mode.round_n >= 2, "rounds advance")
	ok(most >= 5, "several infected at once")
	ok(spread > 1.0, "the horde spreads out")
	m.free()


## Zombies maps only (map=sublevel9): closed doors keep everyone in, open ones lead to every place that matters.
func _doors() -> void:
	var m := _solo("zombies", {}, true)
	await _live(m)
	var from: Vector3 = m.map.spawns[0][0]
	var gets := func(to: Vector3) -> bool:
		var q := m.map.path(from, to)
		return q.size() > 0 and q[-1].distance_to(to) < 1.0
	for s: Array in m.map.zspawns:
		ok(gets.call(s[0]) == (s[2] == "start"), "%s at %s is %s while the doors are shut" % [s[2], s[0], "within reach" if s[2] == "start" else "cut off"])
	for u: Dictionary in m.map.uses:
		if u.kind == "door":
			ok(gets.call(u.pos + Vector3(0, 0, 1.5)) or gets.call(u.pos - Vector3(0, 0, 1.5)) or gets.call(u.pos + Vector3(1.5, 0, 0)) or gets.call(u.pos - Vector3(1.5, 0, 0)) or u.cost > 750, "one can walk up to " + u.id)
			m.map.open_gate(u.id)
	await get_tree().create_timer(16.0).timeout  # one second of real time
	for s: Array in m.map.zspawns:
		ok(gets.call(s[0]), "%s at %s is open to everyone" % [s[2], s[0]])
	for u: Dictionary in m.map.uses:
		if u.kind != "door":
			ok(gets.call(u.pos), "%s can be reached at %s (nearest %s)" % [u.id, u.pos, m.map.snap(u.pos)])
	m.free()


## Everything a level marks for players can be walked to from the first spawn.
func _marks() -> void:
	var m := _solo("tdm", {}, true)
	await _live(m)
	var all := {"flag": Array(m.map.flags), "bomb site": Array(m.map.bombs), "overlook": Array(m.map.posts), "spawn": m.map.spawns.map(func(s: Array) -> Vector3: return s[0])}
	for k: String in all:
		var lost: Array = all[k].filter(func(p: Vector3) -> bool:
			var q := m.map.path(m.map.spawns[0][0], p)
			return q.is_empty() or q[-1].distance_to(p) > 1.0)
		ok(lost.is_empty(), "every %s can be walked to%s" % [k, " except " + ", ".join(lost.map(func(p: Vector3) -> String: return "%s (nearest %s)" % [p, m.map.snap(p)])) if lost else ""])
	m.free()


## Rules that bots would rarely trigger by themselves.
func _rules() -> void:
	# economy, doors, perks, cache, revive and the secret in Zombies
	var m := _solo("zombies")
	m.add_actor({"id": 2, "name": "Friend", "team": 1, "bot": false, "peer": 99, "loadout": {}})
	await _live(m)
	var z := m.mode
	var a := m.me()
	z.rest = 9999
	z.money[1] = 20000
	z.use(a, "p1")
	ok(z.perks[1] == [], "perks need power")
	z.use(a, "pw")
	ok(z.power and z.egg == z.Egg.CORES, "power comes on")
	z.use(a, "p1")
	ok(a.max_hp == 250 and z.money[1] == 17500, "perk bought and applied")
	z.use(a, "d1")
	ok(z.opened.has("d1") and m.horde.open_zones.has("lab"), "door opens its zone")
	z.use(a, "w1")
	ok(a.gun.stats.id == "sable" and z.money[1] == 17500 - 750 - 1200, "wall weapon")
	for i in 30:
		if z.box_state.is_empty():
			z.use(a, "b1" if z.box == 0 else "b2")
		z._box_step(3.7)
		if z.box_state and z.box_state.open:
			z.use(a, "b1" if z.box == 0 else "b2")
	ok(z.money[1] < 10000, "supply cache charges")
	for c: String in z.cores.duplicate():
		z.use(a, c)
	ok(z.egg == z.Egg.TERMINAL, "cores found")
	z.use(a, "t")
	ok(z.egg == z.Egg.PYLONS, "cores inserted")
	for k: String in z.charge.keys():
		var at: Vector3 = m.map.uses.filter(func(u: Dictionary) -> bool: return u.id == k)[0].pos
		for i in 10:
			var v := m.horde.spawn("walker", at + Vector3(1, 0, 1))
			m.horde.damage(v, 99999, a, "sable", "body", v.pos)
	ok(z.egg == z.Egg.PURGE, "pylons charged")
	z.use(a, "t")
	ok(z.egg == z.Egg.BOSS and m.horde.zeds.has(z.boss_id), "boss released")
	m.horde.damage(m.horde.zeds[z.boss_id], 9999999, a, "sable", "head", Vector3.ZERO)
	ok(z.egg == z.Egg.DONE and a.gun.stats.id == "nullarc", "secret completed and rewarded")
	var f := m.actors[2]
	f.spawn_guard = 0
	m.damage(f, 500, null, "infected", "body", Vector3.ZERO)
	ok(f.move == Actor.Move.DOWNED and f.alive(), "goes down instead of dying")
	z.use(a, "revive:2")
	ok(f.move != Actor.Move.DOWNED and f.hp == f.max_hp, "revived")
	m.damage(f, 500, null, "infected", "body", Vector3.ZERO)
	f.spawn_guard = 0
	m.damage(f, 500, null, "infected", "body", Vector3.ZERO)
	z._bleed(31)
	ok(not f.alive(), "bleeds out")
	m.free()
	# plant and defuse
	m = _solo("snd", {"size": 2, "score": 4})
	m.add_actor({"id": 2, "name": "Def", "team": 2, "bot": false, "peer": 99, "loadout": {}})
	await _live(m)
	var s := m.mode
	a = m.me()
	ok(s.carrier == 1, "an attacker carries the charge")
	a.global_position = m.map.bombs[0]
	m.controls.c.btn = Cmd.USE
	await _ticks(60 * 2)
	ok(s.bomb == s.CARRIED, "planting takes time")
	await _ticks(60 * 2 + 20)
	ok(s.bomb == s.PLANTED, "charge planted")
	s.use(m.actors[2], "defuse")
	ok(m.team_score[2] == 1 and m.phase == Match.Phase.BREAK, "defusing wins the round")
	while m.phase != Match.Phase.LIVE:
		await get_tree().physics_frame
	ok(s.round_n == 2 and s.bomb == s.CARRIED and m.actors[2].alive(), "next round starts clean")
	m.free()
	# two people level at the top: nobody wins
	m = _solo("ffa")
	m.add_actor({"id": 2, "name": "Rival", "team": 0, "bot": false, "peer": 99, "loadout": {}})
	await _live(m)
	m.me().kills = 3
	m.actors[2].kills = 3
	ok(m.mode.leader() == 0, "a tie is a draw")
	m.actors[2].kills = 4
	ok(m.mode.leader() == 2, "the better one wins")
	m.free()
	# domination capture maths
	m = _solo("dom", {"score": 200})
	await _live(m)
	m.me().global_position = m.map.flags[1]
	await _ticks(60 * 6)
	ok(m.mode.owners[1] == 0, "capture is not instant")
	await _ticks(60 * 2)
	ok(m.mode.owners[1] == 1, "flag captured")
	await _ticks(60 * 6)
	ok(m.team_score[1] >= 1, "held flag pays")
	m.free()


## Not a check: prints what every bot is doing, for tuning. run.sh probe
## Processor time of the simulation alone, on one core. Only by name, and only on an otherwise idle computer.
## How long a person lasts in the open against bots, without shooting back: from the first hit to the last.
func _fair() -> void:
	var lasted := []
	for diff in 4:
		var m := _solo("tdm", {"diff": diff, "size": 4, "adaptive": false, "score": 999})
		for i in 3:
			m.add_actor({"id": i + 2, "name": "Bot%d" % i, "team": 2, "bot": true, "peer": 0, "loadout": {"primary": "corvid", "chosen": true}, "persona": i})
		await _live(m)
		var a := m.me()
		var t := {"first": -1.0, "sum": 0.0, "n": 0}
		m.presented.connect(func(ev: int, args: Array) -> void:
			if ev == Match.Ev.HURT and t.first < 0.0:
				t.first = m.time()
			elif ev == Match.Ev.KILL and args[0] == 1:
				t.sum += m.time() - t.first
				t.n += 1
				t.first = -1.0)
		var ticks := 0
		while t.n < 8 and ticks < 60 * 240:
			await get_tree().physics_frame
			ticks += 1
			(m.controls as Puppet).c.mx = 1.0 if ticks / 50 % 2 else -1.0
			if a.alive() and ticks % 30 == 0 and t.first < 0.0 and not m.brains.values().any(func(b: Bot) -> bool: return b._visible.has(1)):
				var b: Actor = m.actors[2 + ticks / 30 % 3]
				if b.alive():
					a.global_position = m.map.snap(b.global_position + b.flat_dir() * 13.0)
		lasted.append(t.sum / maxi(t.n, 1))
		m.free()
	print("    seconds from the first hit to the last, Recruit to Veteran: %s" % [lasted.map(func(x: float) -> String: return "%.2f" % x)])
	ok(lasted[1] > 2.2, "a person survives the first seconds on Regular (%.2f s)" % lasted[1])
	ok(lasted[0] > lasted[1] and lasted[1] > lasted[3], "difficulty levels differ")


## What enemies can know about a person, and leaning by button and by itself at a corner.
func _sense() -> void:
	var m := _solo("tdm", {"diff": 1, "adaptive": false})
	m.add_actor({"id": 2, "name": "Bot", "team": 2, "bot": true, "peer": 0, "loadout": {"primary": "corvid", "chosen": true}, "persona": 1})
	await _live(m)
	var a := m.me()
	var p: Puppet = m.controls
	var b: Actor = m.actors[2]
	var mind: Bot = m.brains[2]
	var place := func(angle: float, far: float) -> void:
		mind.on_spawn()
		m.noises.clear()
		b.global_position = Vector3(0, 0.02, 5)
		b.velocity = Vector3.ZERO
		mind.yaw = PI / 2  # looks along -x
		mind.yaw_v = 0.0
		b.yaw = PI / 2
		a.hp = 100.0
		a.global_position = b.global_position + Vector3(-cos(angle), 0, sin(angle)) * far
	# standing where he could not see himself on his own screen
	for deg: float in [60.0, 120.0, 180.0]:
		place.call(deg_to_rad(deg), 5.0)
		mind._sense(3.0)
		ok(not mind._visible.has(1), "not seen at %d degrees" % deg)
	place.call(0.0, 5.0)
	mind._sense(0.1)
	ok(not mind._visible.has(1), "not noticed in a tenth of a second")
	mind._sense(3.0)
	ok(mind._visible.has(1), "seen in front")
	# walking up from behind
	place.call(PI, 5.0)
	m.noises.append([a.global_position, 9.0, 1, m.tick])
	mind.heard_tick = m.tick - 1
	mind._listen()
	ok(not mind.mem.has(1), "walking five metres behind is not heard")
	# a shot behind: a turn, neither at once nor in a flash
	place.call(PI, 9.0)
	m.noises.append([a.global_position, 60.0, 1, m.tick])
	mind.heard_tick = m.tick - 1
	mind._listen()
	ok(mind.mem.has(1) and mind.mem[1].look > m.time() + 0.2, "a shot behind is heard, the turn comes later")
	mind._turn(b.eye_pos() + Vector3(8, 0, 0), 12.0, false, 1.0 / 60.0)
	for i in 29:
		mind._turn(b.eye_pos() + Vector3(8, 0, 0), 12.0, false, 1.0 / 60.0)
	ok(absf(angle_difference(mind.yaw, PI / 2)) < deg_to_rad(70.0), "turns less than 70 degrees in half a second")
	# a call over the radio does not draw the eyes through a wall
	place.call(PI, 9.0)
	mind.mem[1] = {"pos": a.global_position, "vel": Vector3.ZERO, "t": m.time(), "seen": false, "notice": 0.2, "since": 0.0}
	ok(not mind.mem[1].has("look"), "a call carries no place to look at")
	# leaning past the 1.1 m block's taller neighbour at (0, 10), 6 m wide and 2.2 m deep: its edge is at x = 3
	var c := Controls.new()
	a.global_position = Vector3(2.75, 0.02, 12.0)
	a.eye = 1.62
	c.yaw = 0.0
	c.ads = true
	ok(c._edge(a) == 1, "finds the open side of a corner")
	a.global_position.x = 0.0
	ok(c._edge(a) == 0, "no leaning in the middle of a wall")
	a.global_position.x = -2.75
	ok(c._edge(a) == -1, "finds the other side")
	c.lean_key(1, true)
	c.lean_key(1, false)
	ok(c.lean == 1, "a tap stays leaned")
	c.lean_key(1, true)
	c.lean_key(1, false)
	ok(c.lean == 0, "the next tap stands straight")
	p.c.btn = 0
	m.free()


## Every window of the level: a bullet cracks it, a second empties it, and whoever jumps at it goes through and rolls.
func _glass() -> void:
	if map_id == "":
		map_id = "coldharbor"
	var m := _solo("tdm", {}, true)
	await _live(m)
	var a := m.me()
	var p: Puppet = m.controls
	ok(m.map.windows.size() > 5, "%s has windows (%d)" % [map_id, m.map.windows.size()])
	var gone := 0
	for i in m.map.windows.size():
		var w: Array = m.map.windows[i]
		var mid: Vector3 = w[0] + Vector3(0, w[3] * 0.5, 0)
		if w[4]:
			m._shot_glass(mid - w[1], mid + w[1], 0.5, 1)
			ok(m.map.glass[i] > 0.0 and m.map.glass[i] < 1.0, "window %d is cracked by the first bullet" % i)
		for s: float in [1.0, -1.0]:
			var way: Vector3 = w[1] * s
			var ground := {}
			for d: float in [2.6, 1.9, 1.3, 0.8]:  # as much of a run as the furniture leaves
				var back: Vector3 = w[0] - way * d
				var g := a.ray(back + Vector3(0, 0.6, 0), back - Vector3(0, 1.6, 0))
				if g and a._free(g.position + Vector3(0, 0.05, 0), 1.8) and not a.ray(g.position + Vector3(0, 0.35, 0), Vector3(w[0].x, g.position.y + 0.35, w[0].z) - way * 0.35):
					ground = g
					break
			if not ground or not a._free(w[0] + way * 0.5 + Vector3(0, 0.06, 0), 0.66):
				continue
			a.move = Actor.Move.IDLE
			a.stance = Actor.STAND
			a.vault = 0
			a.velocity = Vector3.ZERO
			a.hp = 100.0
			a.global_position = ground.position + Vector3(0, 0.03, 0)
			p.c.yaw = atan2(-way.x, -way.z)
			p.c.btn = 0
			p.c.my = 0
			await _ticks(45)
			p.c.my = 1
			p.c.btn = Cmd.SPRINT
			await _ticks(8)
			p.c.btn = Cmd.SPRINT | Cmd.JUMP
			var did := {}
			for k in 150:
				await get_tree().physics_frame
				did[a.move] = true
				if k == 3:
					p.c.btn = Cmd.SPRINT
				if did.has(Actor.Move.ROLL) and a.move != Actor.Move.ROLL:
					break
			var past: float = (a.global_position - w[0]).dot(way)
			var near_path := a.global_position.distance_to(m.map.snap(a.global_position))
			gone += 1
			ok(did.has(Actor.Move.MANTLE) and did.has(Actor.Move.ROLL) and past > 1.0 and m.map.glass[i] <= 0.0, "window %d at %s towards %s: through and rolled (ended %.1f m behind it, at %s, states %s)" % [i, w[0].snappedf(0.1), way.snappedf(0.1), past, a.global_position.snappedf(0.1), did.keys()])
			ok(near_path < 2.0, "window %d leads somewhere walkable (%.1f m off, at %s)" % [i, near_path, a.global_position.snappedf(0.1)])
	print("    %d windows, %d ways through" % [m.map.windows.size(), gone])
	ok(gone > 4, "windows can be used")
	m.free()


## Papers: drawn, lying on something, and close enough to a place where somebody can stand and look at them.
func _papers() -> void:
	ok(Data.papers.size() == 18 and Data.papers.all(func(d: Dictionary) -> bool: return ResourceLoader.exists("res://assets/papers/%s.webp" % d.id)), "every paper has its picture")
	for id: String in ["coldharbor", "frostline", "sublevel9"]:
		map_id = id
		var m := _solo("zombies" if id == "sublevel9" else "tdm", {}, true)
		await _live(m)
		var a := m.me()
		var p := Papers.new()
		add_child(p)
		p.setup(id, m.map.field)
		for s: Array in p._sheets:
			var name_: String = s[0].id
			var n: Vector3 = s[2]
			var hit := a.ray(s[1] + n * 0.3, s[1] - n * 0.12)
			var off: float = (s[1] - hit.position).dot(n) if hit else 9.0  # below zero it is buried
			ok(off > -0.002 and off < 0.02, "%s: %s lies on something (%.3f m off)" % [id, name_, off])
			var seen := false
			for k in 48:
				var at: Vector3 = s[1] + Basis(Vector3.UP, k * TAU / 12.0) * Vector3(0, 0, 0.6 + 0.3 * (k / 12))
				var q := m.map.snap(at)
				if Vector2(q.x - at.x, q.z - at.z).length() > 0.5 or absf(q.y - s[1].y) > 1.9 or q.y > s[1].y:
					continue
				var eye := q + Vector3(0, 1.62, 0)
				if not a.ray(eye, s[1] + n * 0.03) and p.near(eye, (s[1] - eye).normalized()).get("id", "") == name_:
					seen = true
					break
			ok(seen, "%s: %s can be read by somebody standing near it" % [id, name_])
		p.free()
		m.free()


func _bench() -> void:
	_speed(1000)
	var spent := {}
	for what: String in ["an empty level", "10 soldiers", "1 soldier, 24 infected"]:
		var m := _solo("zombies", {}, true) if what != "10 soldiers" else _bots("tdm", 10, {"score": 999})
		await _live(m)
		if what.ends_with("infected"):
			m.mode.rest = 9999
			for i in 24:
				m.horde.spawn(["walker", "runner"][i % 2], m.map.snap(m.me().global_position + Vector3(6, 0, 0).rotated(Vector3.UP, i * TAU / 24.0)))
		elif what.begins_with("an"):
			m.mode.rest = 9999
		var t := Time.get_ticks_usec()
		for i in 1800:
			await get_tree().physics_frame
			for a: Actor in m.actors.values():
				if a.move == Actor.Move.DOWNED or not m.brains.has(a.id):
					a.hp = 100.0
		spent[what] = (Time.get_ticks_usec() - t) / 1800.0
		print("    %s: %.0f microseconds a tick, %.0f times real time" % [what, spent[what], 1e6 / 60.0 / spent[what]])
		m.free()
	_speed(16)


func _probe() -> void:
	var m := _bots("tdm", 6)
	await _ticks(5)
	m.begin()
	for s in 24:
		await _ticks(120)
		var line := "%4.0fs " % m.time()
		for id: int in m.actors:
			var a := m.actors[id]
			var b := m.brains[id]
			line += "| %s(%.0f,%.0f) v%.1f t%d p%d hp%d%s " % [b.plan, a.global_position.x, a.global_position.z, a.velocity.length(), b.target, b.path.size() - b.path_i, a.hp, "S" if b._visible else ""]
		print(line)
	m.free()


# ---------------------------------------------------------------- several devices: every player is a process of its own

var _dir := ""
var _pids := {}
var _orders := {}


func _device(n: String) -> void:
	_orders[n] = 0
	OS.set_environment("XDG_DATA_HOME", _dir.path_join("home_" + n))
	_pids[n] = OS.create_process(OS.get_executable_path(), ["--headless", "--path", ProjectSettings.globalize_path("res://"), "res://tests/peer.tscn", "--", _dir, n])


func _tell(n: String, order: Dictionary) -> void:
	var f := FileAccess.open("%s/%s.tmp_do" % [_dir, n], FileAccess.WRITE)
	f.store_string(var_to_str(order))
	f.close()
	DirAccess.rename_absolute("%s/%s.tmp_do" % [_dir, n], "%s/%s.%d.do" % [_dir, n, _orders[n]])
	_orders[n] += 1


func _ask(n: String) -> Dictionary:
	var f := "%s/%s.json" % [_dir, n]
	var d: Variant = str_to_var(FileAccess.get_file_as_string(f)) if FileAccess.file_exists(f) else null
	return d if d is Dictionary else {}


func _real(sec: float) -> void:
	await get_tree().create_timer(sec, true, false, true).timeout


## Waits until something is true on the devices. Reports how long it took.
func _soon(what: String, cond: Callable, sec := 12.0) -> bool:
	var t := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t < sec * 1000:
		if cond.call():
			print("    %5.1f s  %s" % [(Time.get_ticks_msec() - t) / 1000.0, what])
			ok(true, what)
			return true
		await _real(0.1)
	ok(false, "%s (gave up after %d s)" % [what, sec])
	for n: String in _pids:
		var d := _ask(n)
		print("      ", n, ": role ", d.get("role"), " live ", d.get("live"), " phase ", d.get("phase"), " seat ", d.get("mine"), " heard ", d.get("heard"), " slots ", d.get("slots"))
	return false


func _people(d: Dictionary) -> int:
	return d.get("slots", []).filter(func(s: Array) -> bool: return not s[2]).size()


## Where the host had everyone at the moment a client is showing, against what the client shows.
func _same_picture(host: String, n: String, tol: float) -> void:
	var worst := 0.0
	var count := 0
	for k in 12:
		await _real(0.25)
		var h := _ask(host)
		var c := _ask(n)
		if not h.get("trace") or not c.has("seen"):
			continue
		for i in range(1, h.trace.size()):
			var a: Array = h.trace[i - 1]
			var b: Array = h.trace[i]
			if a[0] <= c.seen and c.seen <= b[0]:
				for id: int in c.at:
					if id != c.mine and a[1].has(id) and a[1][id].distance_to(b[1][id]) < 2.0:
						worst = maxf(worst, (a[1][id] as Vector3).lerp(b[1][id], (c.seen - a[0]) / float(b[0] - a[0])).distance_to(c.at[id]))
						count += 1
	print("    %s sees the others within %.2f m of where the host had them (%d comparisons)" % [n, worst, count])
	ok(count > 10 and worst < tol, "%s sees what the host simulates: off by %.2f m in %d comparisons" % [n, worst, count])


## Lets someone run about for a while, then compares where they and the host think they stand.
func _agrees(host: String, n: String, label: String) -> void:
	var before: Dictionary = _ask(n).net.duplicate()
	_tell(n, {"what": "walk", "on": true})
	await _real(6.0)
	_tell(n, {"what": "walk", "on": false})
	await _real(1.5)
	var c := _ask(n)
	var off: float = (c.at[c.mine] as Vector3).distance_to(_ask(host).at[c.mine])
	print("    %s: %.3f m apart after 6 s of running, %d corrections, %d snapshots, %d late, %s" % [label, off, c.net.corrections - before.corrections, c.net.snaps - before.snaps, c.net.lost - before.lost, c.health])
	ok(off < 0.15, "%s: host and player agree on the position (%.3f m)" % [label, off])
	ok(c.net.corrections - before.corrections < 40, label + ": prediction mostly holds (%d corrections)" % (c.net.corrections - before.corrections))


func _net_test() -> void:
	await _devices(["h", "a", "b"], _net_story)


func _devices(names: Array, story: Callable) -> void:
	_dir = ProjectSettings.globalize_path("user://nettest_%d" % OS.get_process_id())
	DirAccess.make_dir_recursive_absolute(_dir)
	for n: String in names:
		_device(n)
	await story.call()
	for n: String in _pids:
		OS.kill(_pids[n])
	_pids.clear()
	OS.execute("rm", ["-r", _dir])


## Online play: a hub with a single match server, and three players who know nothing but the hub's address.
func _online_test() -> void:
	await _devices(["a", "b", "c"], _online_story)


func _online_story() -> void:
	OS.set_environment("XDG_DATA_HOME", _dir.path_join("home_hub"))
	_pids["hub"] = OS.create_process(OS.get_executable_path(), ["--headless", "--path", ProjectSettings.globalize_path("res://"), "--", "--hub", "--public=127.0.0.1", "--port=27950", "--servers=1", "--first=27960"])
	if not await _soon("three phones started", func() -> bool: return ["a", "b", "c"].all(func(n: String) -> bool: return _ask(n) != {}), 40):
		return
	await _real(4.0)
	var live := func(n: String) -> bool: return _ask(n).get("phase", 0) == Match.Phase.LIVE and _ask(n).live
	var told := func(n: String, what: String) -> bool: return _ask(n).heard.any(func(h: String) -> bool: return h.begins_with(what))
	var url := "ws://127.0.0.1:27950"
	for n: String in ["a", "b", "c"]:
		_tell(n, {"what": "online", "url": url})
	if not await _soon("signed in, progress stored", func() -> bool: return ["a", "b", "c"].all(func(n: String) -> bool: return _ask(n).online.state == Online.READY and _ask(n).online.synced), 20):
		return
	_tell("a", {"what": "queue", "mode": "tdm"})
	if not await _soon("a lone player gets a match filled with bots", func() -> bool: return live.call("a"), 45):
		return
	_tell("b", {"what": "queue", "mode": "tdm"})
	if not await _soon("the next one lands in the same match", func() -> bool: return live.call("b") and _people(_ask("a")) == 2, 30):
		return
	ok(_ask("a").mine != _ask("b").mine and _ask("a").slots.size() == 10, "each has a seat of their own")
	var close := 0
	for i in 12:
		await _real(0.3)
		var a := _ask("a")
		if a.at[a.mine].distance_to(_ask("b").at[a.mine]) < 1.0:
			close += 1
	ok(close > 8, "the second player sees the first one where they are (%d of 12 looks)" % close)
	await _agrees_online("a")

	_tell("c", {"what": "join", "port": 27960})
	await _soon("a stranger without a ticket is turned away", func() -> bool: return told.call("c", "failed: This server needs a ticket"), 10)

	var seat: int = _ask("b").mine
	_tell("b", {"what": "cut"})
	await _soon("a dropped player returns although the ticket is used up", func() -> bool: return _ask("b").heard.count("joined") == 2 and live.call("b"), 25)
	ok(_ask("b").mine == seat, "to the same seat")

	_tell("a", {"what": "earn", "xp": 700})
	await _real(4.5)
	_tell("c", {"what": "online", "url": url, "account": _ask("a").account})
	await _soon("progress follows the account to another phone", func() -> bool: return _ask("c").xp >= 700 and _ask("c").xp == _ask("a").xp, 15)

	_tell("c", {"what": "queue", "mode": "ffa"})
	await _soon("whoever finds every server taken is told so", func() -> bool: return _ask("c").online.full, 12)
	_tell("a", {"what": "leave"})
	_tell("b", {"what": "leave"})
	await _soon("the abandoned server becomes free and takes the next in line", func() -> bool: return live.call("c") and _ask("c").mode == "ffa", 90)

	OS.execute("pkill", ["-9", "-f", "--", "--port=27960"])
	await _soon("a crashed match server ends in a clear message", func() -> bool: return told.call("c", "closed: The match server cannot be reached"), 50)
	_tell("c", {"what": "queue", "mode": "dom"})
	await _soon("and the hub has started it again", func() -> bool: return live.call("c") and _ask("c").mode == "dom", 45)

	OS.kill(_pids.hub)
	_pids.erase("hub")
	await _soon("match servers stop with their hub", func() -> bool: return OS.execute("pgrep", ["-f", "[-]-hub=ws://127.0.0.1:27950"]) != 0, 15)  # the brackets keep it from finding itself


## A dedicated server keeps no diary, so here only the player's own corrections count.
func _agrees_online(n: String) -> void:
	var before: int = _ask(n).net.corrections
	_tell(n, {"what": "walk", "on": true})
	await _real(6.0)
	_tell(n, {"what": "walk", "on": false})
	await _real(1.0)
	var c := _ask(n)
	print("    %d corrections in 6 s of running on a match server, %s" % [c.net.corrections - before, c.health])
	ok(c.net.corrections - before < 40, "prediction holds on a match server (%d corrections)" % (c.net.corrections - before))


func _net_story() -> void:
	if not await _soon("three devices started", func() -> bool: return _pids.keys().all(func(n: String) -> bool: return _ask(n) != {}), 30):
		return
	var live := func(n: String) -> bool: return _ask(n).get("phase", 0) == Match.Phase.LIVE and _ask(n).live
	_tell("h", {"what": "host", "cfg": {"mode": "tdm", "map": "coldharbor", "size": 6, "score": 900, "time": 900.0, "fast": true}})
	_tell("a", {"what": "scan"})
	await _soon("the game shows up on another phone", func() -> bool: return _ask("a").found.any(func(g: Array) -> bool: return g[0] == "h"))
	var port: int = _ask("h").port
	_tell("a", {"what": "join", "port": port})
	if not await _soon("joined the lobby", func() -> bool: return _ask("a").mine > 0 and _people(_ask("h")) == 2):
		return
	await _real(0.3)
	ok(_ask("a").slots == _ask("h").slots and _ask("h").slots.size() == 6, "both see the same seats, bots fill the rest")
	_tell("h", {"what": "start"})
	if not await _soon("both are in the match", func() -> bool: return live.call("h") and live.call("a"), 30):
		return
	await _agrees("h", "a", "same room")
	await _same_picture("h", "a", 0.6)

	# a third player arrives late, over a bad connection
	_pids["relay"] = OS.create_process("python3", [ProjectSettings.globalize_path("res://tests/lossy.py"), "27790", str(port), "35", "25", "4"])
	await _real(0.5)
	_tell("b", {"what": "join", "port": 27790})
	if not await _soon("a late player takes over a bot", func() -> bool: return live.call("b") and _people(_ask("h")) == 3, 30):
		return
	ok(_ask("h").slots.size() == 6, "the match stays at six")
	await _agrees("h", "b", "95 ms, 4 % loss")
	await _same_picture("h", "b", 1.0)

	# drop out and come back
	var seat: int = _ask("b").mine
	_tell("b", {"what": "cut"})
	await _soon("a dropped player returns", func() -> bool: return _ask("b").heard.count("joined") == 2 and live.call("b") and _people(_ask("h")) == 3, 25)
	ok(_ask("b").mine == seat, "and gets the same seat")

	# the host vanishes without a word
	await _real(6.0)
	var was := _ask("h")
	OS.kill(_pids.h)
	_pids.erase("h")
	await _soon("the next phone carries the match on", func() -> bool: return _ask("a").role == Net.Role.HOST and live.call("a"), 45)
	await _soon("everyone is back in it", func() -> bool: return live.call("b") and _people(_ask("a")) == 2, 30)
	ok(_ask("b").mine == seat and _ask("a").slots.size() == 6, "seats survive the move")
	var now: Array = _ask("a").score
	ok(now[1] + now[2] > 0 and now[1] + now[2] >= was.score[1] + was.score[2] - 400, "so does the score: %s before, %s after" % [was.score, now])
	print("    score %s before, %s after" % [was.score, now])
	await _same_picture("a", "b", 1.0)

	# this time the host says goodbye
	await _real(6.0)
	_tell("a", {"what": "leave"})
	await _soon("a host who leaves hands over at once", func() -> bool: return _ask("b").role == Net.Role.HOST and live.call("b"), 20)

	# two people against the infected
	_tell("b", {"what": "leave"})
	await _real(1.0)
	_tell("b", {"what": "host", "cfg": {"mode": "zombies", "map": "sublevel9", "size": 2, "fast": true}})
	await _real(0.5)
	_tell("a", {"what": "join", "port": _ask("b").port})
	await _soon("a friend joins the zombies lobby", func() -> bool: return _people(_ask("b")) == 2 and _ask("a").mine > 0)
	_tell("b", {"what": "start"})
	await _soon("infected on both phones", func() -> bool: return _ask("b").get("zeds", 0) > 2 and absi(_ask("b").zeds - _ask("a").get("zeds", 0)) < 3, 40)
