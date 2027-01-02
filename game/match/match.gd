class_name Match
extends Node3D
## One running match. The host simulates everything; clients predict their own soldier and interpolate the rest.
## This node has no visuals or sound of its own: it emits `presented` and view/stage.gd turns that into a picture.

enum Phase { WAIT, COUNTDOWN, LIVE, BREAK, OVER }
enum Ev { SHOT, HURT, MARK, KILL, SPAWN, GUN, SOUND, PROJ, BOOM, FLASH, STATE, SCORES, SAY, POINTS, LOADOUT, ROSTER, MELEE, ZHIT, ZDIE, ZEV, DOWN, REVIVE, FX, GLASS }

signal presented(ev: int, args: Array)
signal finished(result: Dictionary)

const SNAP_EVERY := 3  ## ticks between snapshots (20 per second)
const LAG_TICKS := 60  ## how far back the host can rewind
const REGEN_DELAY := 3.6
const REGEN_RATE := 42.0
const MAX_REWIND := 24  ## ticks: caps how much latency is compensated (400 ms)

var cfg := {}
var host := true
var tick := 0
var phase := Phase.WAIT
var clock := 0.0
var actors: Dictionary[int, Actor] = {}
var local_id := 0
var map: GameMap
var mode: Mode
var horde: Horde
var brains: Dictionary[int, Bot] = {}
var director: Director
var controls: Object  ## supplies sample(actor) -> Cmd for the local player
var spawns: Spawns
var team_score := [0, 0, 0]
var noises: Array = []  ## [position, radius, actor id, tick]
var projectiles := {}
var smokes: Array = []  ## [position, radius, end tick]
var result := {}
var rng := RandomNumberGenerator.new()
var life := 0  ## local spawn counter, so stale snapshots are ignored

var _respawn := {}
var _hist: Array = []  ## ring of {id: [pos, yaw, height, lean]}
var _queues := {}  ## peer id -> {seq: Cmd}
var _credit := {}
var _acks := {}
var _lives := {}
var _views := {}  ## actor id -> tick its player was looking at
var _proj_id := 0
var _scores_dirty := false
var _state_dirty := false
var _state_t := 0.0
# client side
var _seq := 0
var _pending: Array = []  ## [Cmd, state after it]
var _snaps: Array = []
var _server_now := 0.0
var _last_cmds: Array = []
var _blank := Cmd.new()
var correction := Vector3.ZERO  ## visual offset that hides small corrections
var stats_net := {"corrections": 0, "snaps": 0, "lost": 0}


static func create(config: Dictionary, as_host: bool) -> Match:
	var m := Match.new()
	m.name = "Match"
	m.cfg = config
	m.host = as_host
	m.rng.seed = int(config.get("seed", 1))
	return m


func setup(game_map: GameMap) -> void:
	map = game_map
	add_child(map)
	_hist.resize(LAG_TICKS)
	mode = Mode.create(cfg.mode, self)
	spawns = Spawns.new(self)
	if host:
		director = Director.new(self)
	if cfg.mode == "zombies":
		horde = Horde.new()
		horde.name = "Horde"
		horde.match_ = self
		add_child(horde)
	mode.setup()


func rules() -> Dictionary:
	return Data.meta.modes[cfg.mode]


func time() -> float:
	return tick / 60.0


func me() -> Actor:
	return actors.get(local_id)


# ---------------------------------------------------------------- roster

func add_actor(info: Dictionary) -> Actor:
	var a := Actor.new()
	a.match_ = self
	a.id = info.id
	a.name = "A%d" % a.id
	a.move = Actor.Move.DEAD
	add_child(a)
	actors[a.id] = a
	apply_info(a, info)
	return a


func apply_info(a: Actor, info: Dictionary) -> void:
	a.display = info.name
	a.team = info.team
	a.bot = info.bot
	a.peer = info.peer
	a.loadout = Data.clean_loadout(info.get("loadout", {}))
	if host:
		if a.bot and not brains.has(a.id):
			brains[a.id] = (Buddy if horde else Bot).new(self, a, info.get("persona", -1))
		elif not a.bot:
			brains.erase(a.id)
			_queues[a.id] = {}
			_credit[a.id] = 0.0
			_acks[a.id] = 0
	if a.move == Actor.Move.DEAD:
		a.gun.equip(a.loadout)


func drop_actor(id: int) -> void:
	if actors.has(id):
		actors[id].queue_free()
		actors.erase(id)
	brains.erase(id)
	_respawn.erase(id)
	_queues.erase(id)


## The host's seating changed: someone joined, left or came back.
func roster_changed() -> void:
	var list: Array = Net.roster()
	_sync_roster(list)
	cast(Ev.ROSTER, [list])


## Brings a player who finished loading mid-match up to date. They take over the soldier a bot was playing.
func welcome(peer: int) -> void:
	var tell := func(ev: int, args: Array) -> void: Net.send_event(peer, var_to_bytes([ev, args]), true)
	tell.call(Ev.ROSTER, [Net.roster()])
	var mine := actor_of_peer(peer)
	if mine and mine.alive():
		mode.dress(mine)
		_lives[mine.id] = _lives.get(mine.id, 0) + 1
	for id: int in actors:
		var a := actors[id]
		if a.alive():
			tell.call(Ev.SPAWN, [id, a.global_position, a.yaw, a.loadout, a.max_hp, _lives.get(id, 0)])
			tell.call(Ev.LOADOUT, [id, a.gun.items, a.gun.cur])
			if a.move == Actor.Move.DOWNED:
				tell.call(Ev.DOWN, [id])
	for i in map.glass.size():
		if map.glass[i] < 1.0 and map.windows[i][4]:
			var q := _pane(i)
			q[2] = Vector3.ZERO  # old damage: no show
			tell.call(Ev.GLASS, q)
	tell.call(Ev.SCORES, [_score_table(), team_score])
	tell.call(Ev.STATE, [mode.state()])


func begin() -> void:
	phase = Phase.COUNTDOWN
	clock = 5.0 if cfg.get("fast", false) == false else 0.2
	for id: int in actors:
		respawn(actors[id])
	mode.on_round()
	dirty()


# ---------------------------------------------------------------- main loop

func _physics_process(dt: float) -> void:
	if phase == Phase.WAIT and host:
		return
	if host:
		_host_tick(dt)
	else:
		_client_tick(dt)


func _host_tick(dt: float) -> void:
	tick += 1
	clock -= dt
	match phase:
		Phase.COUNTDOWN:
			if clock <= 0:
				phase = Phase.LIVE
				clock = mode.time_limit()
				say("go")
		Phase.LIVE:
			if mode.time_limit() > 0 and clock <= 0:
				clock = 0
				mode.on_time()
		Phase.BREAK:
			if clock <= 0:
				mode.next_round()
		Phase.OVER:
			if clock <= 0 and result:
				var r := result
				result = {}
				finished.emit(r)
				return
	while noises and noises[0][3] < tick - 90:
		noises.pop_front()
	while smokes and smokes[0][2] < tick:
		smokes.pop_front()
	director.tick(dt)
	for id: int in actors:
		var a := actors[id]
		if a.bot:
			a.step(_gate(brains[id].think(dt)), dt)
		elif id == local_id and controls:
			_views[id] = tick
			a.step(_gate(controls.sample(a)), dt)
		else:
			_drain(a, dt)
		_upkeep(a, dt)
	var h := {}
	for id: int in actors:
		var a := actors[id]
		if a.alive():
			h[id] = [a.global_position, a.yaw, a.height, a.lean]
	_hist[tick % LAG_TICKS] = h
	_projectiles_step(dt)
	if horde:
		horde.tick(dt)
	if phase == Phase.LIVE:
		mode.tick(dt)
		for id: int in _respawn.keys():
			if time() >= _respawn[id]:
				_respawn.erase(id)
				if actors.has(id) and mode.can_respawn(actors[id]):
					respawn(actors[id])
	_state_t -= dt
	if _scores_dirty and tick % 12 == 0:
		_scores_dirty = false
		cast(Ev.SCORES, [_score_table(), team_score])
	if _state_dirty and _state_t <= 0:
		_state_dirty = false
		_state_t = 0.15
		cast(Ev.STATE, [mode.state()])
	if tick % SNAP_EVERY == 0 and Net.has_clients():
		_send_snapshots()


## Movement is frozen before the match goes live; looking around is not.
func _gate(c: Cmd) -> Cmd:
	if phase == Phase.LIVE or (phase == Phase.BREAK and mode.free_break()):
		return c
	var q := Cmd.new()
	q.seq = c.seq
	q.yaw = c.yaw
	q.pitch = c.pitch
	q.slot = c.slot
	q.rt = c.rt
	return q


## Runs the commands a remote player has sent, one per tick on average. Credit stops anyone from simulating faster than real time.
func _drain(a: Actor, dt: float) -> void:
	var q: Dictionary = _queues.get(a.id, {})
	_credit[a.id] = minf(_credit.get(a.id, 0.0) + 1.0, 10.0)
	var done := 0
	while q and _credit[a.id] >= 1.0 and done < 4:
		var next: int = _acks[a.id] + 1
		if not q.has(next):
			var low: int = q.keys().min()
			if low < next:
				q.erase(low)
				continue
			if q.size() < 6 and low - next < 12:
				break  # wait a moment for the missing command; clients resend the last few
			next = low
		var c: Cmd = q[next]
		q.erase(next)
		_acks[a.id] = next
		_views[a.id] = clampi(c.rt, tick - MAX_REWIND, tick)
		a.step(_gate(c), dt)
		_credit[a.id] -= 1.0
		done += 1


func _upkeep(a: Actor, dt: float) -> void:
	if not a.alive() or a.move == Actor.Move.DOWNED:
		return
	a.regen_t -= dt
	if a.regen_t <= 0 and a.hp < a.max_hp:
		a.hp = minf(a.hp + REGEN_RATE * dt, a.max_hp)
		if a.hp >= a.max_hp:
			a.damaged_by.clear()
	if a.global_position.y < map.floor_y - 6:
		damage(a, 999, null, "fall", "body", a.global_position)


# ---------------------------------------------------------------- events

## Sends an event to everyone and presents it here as well.
func cast(ev: int, args: Array, reliable := true) -> void:
	if host and Net.has_clients():
		Net.send_event(0, var_to_bytes([ev, args]), reliable)
	presented.emit(ev, args)


## Sends an event to the machine that controls one actor.
func cast_to(a: Actor, ev: int, args: Array, reliable := true) -> void:
	if a.bot:
		return
	if a.id == local_id:
		presented.emit(ev, args)
	elif a.peer > 1:
		Net.send_event(a.peer, var_to_bytes([ev, args]), reliable)


func dirty() -> void:
	_state_dirty = true
	_scores_dirty = true


func say(what: String, team := -1) -> void:
	cast(Ev.SAY, [what, team])


func points(a: Actor, amount: int, why: String) -> void:
	a.score += amount
	_scores_dirty = true
	cast_to(a, Ev.POINTS, [amount, why])


func _score_table() -> Array:
	var out := []
	for id: int in actors:
		var a := actors[id]
		out.append([id, a.team, a.score, a.kills, a.deaths, a.assists, a.display, a.bot, Net.ping_of(a.peer) if host else 0])
	return out


func receive_event(data: PackedByteArray) -> void:
	var v: Variant = bytes_to_var(data)
	if not (v is Array and v.size() == 2 and v[0] is int and v[1] is Array):
		return
	var args: Array = v[1]
	match v[0]:
		Ev.SHOT:
			if args[0] == local_id:
				return  # already shown by prediction
		Ev.KILL:
			var a: Actor = actors.get(args[0])
			if a:
				a.move = Actor.Move.DEAD
				a.velocity = Vector3.ZERO
		Ev.SPAWN:
			var a: Actor = actors.get(args[0])
			if a:
				a.loadout = args[3]
				a.gun.equip(args[3])
				a.max_hp = args[4]
				a.spawn(args[1], args[2])
				if a.id == local_id:
					life = args[5]
					_pending.clear()
					correction = Vector3.ZERO
		Ev.DOWN, Ev.REVIVE:
			var a: Actor = actors.get(args[0])
			if a:
				a.move = Actor.Move.DOWNED if v[0] == Ev.DOWN else Actor.Move.IDLE
		Ev.LOADOUT:
			var a: Actor = actors.get(args[0])
			if a:
				a.gun.items = args[1]
				a.gun.cur = args[2]
				var it: Dictionary = a.gun.items[a.gun.cur]
				a.gun.stats = Data.stats(it.id, it.att)
		Ev.STATE:
			mode.load_state(args[0])
		Ev.SCORES:
			for r: Array in args[0]:
				var a: Actor = actors.get(r[0])
				if a:
					a.team = r[1]
					a.score = r[2]
					a.kills = r[3]
					a.deaths = r[4]
					a.assists = r[5]
			team_score = args[1]
		Ev.ROSTER:
			_sync_roster(args[0])
		Ev.GLASS:
			if map.glass[args[0]] <= 0.0:
				return  # jumped through here already
			map.crack(args[0], args[3])
	if horde:
		horde.receive_event(v[0], args)
	presented.emit(v[0], args)


func _sync_roster(list: Array) -> void:
	var seen := {}
	for info: Dictionary in list:
		seen[info.id] = true
		if actors.has(info.id):
			apply_info(actors[info.id], info)
		else:
			add_actor(info)
	for id: int in actors.keys():
		if not seen.has(id):
			drop_actor(id)


# ---------------------------------------------------------------- windows

## A bullet, a blast, a boot or a body meets window i. power 1 empties the frame at once.
func strike(i: int, at: Vector3, dir: Vector3, power: float, by := 0) -> void:
	if host and map.glass[i] > 0.0:
		map.crack(i, map.glass[i] - power)
		noises.append([at, 30.0, by, tick])
		cast(Ev.GLASS, [i, at, dir, map.glass[i]])


func _shot_glass(from: Vector3, to: Vector3, power: float, by: int) -> void:
	for q: Array in map.struck(from, to):
		strike(q[0], q[1], (to - from).normalized(), power, by)


## Somebody jumps through window i. Their own machine does not wait for the host.
func burst(a: Actor, i: int) -> void:
	if map.glass[i] <= 0.0:
		return
	var at := a.global_position + Vector3(0, 0.5, 0) + a.flat_dir() * 0.4
	if host:
		strike(i, at, a.flat_dir(), 1.0, a.id)
	else:
		map.crack(i, 0.0)
		presented.emit(Ev.GLASS, [i, at, a.flat_dir(), 0.0])


func _pane(i: int) -> Array:
	return [i, map.windows[i][0] + Vector3(0, map.windows[i][3] * 0.5, 0), map.windows[i][1], map.glass[i]]


# ---------------------------------------------------------------- called by actors and weapons

func footstep(a: Actor) -> void:
	var quiet := a.stance != Actor.STAND
	if host and not quiet:
		noises.append([a.global_position, 9.0 if a.move == Actor.Move.WALK else 19.0, a.id, tick])
	presented.emit(Ev.SOUND, ["step", a.global_position, a.id])


func landed(a: Actor) -> void:
	presented.emit(Ev.SOUND, ["land", a.global_position, a.id])
	if host:
		noises.append([a.global_position, 14.0, a.id, tick])


func sound_at(what: String, pos: Vector3, a: Actor) -> void:
	_share(a, Ev.SOUND, [what, pos, a.id])


## The actor's own machine predicted this already; everybody else needs to be told.
func _share(a: Actor, ev: int, args: Array) -> void:
	if host:
		for p: int in Net.client_peers():
			if p != a.peer:
				Net.send_event(p, var_to_bytes([ev, args]), false)
	if host or a.id == local_id:
		presented.emit(ev, args)


func gun_event(a: Actor, what: String) -> void:
	_share(a, Ev.GUN, [a.id, what])


func crowd_push(a: Actor) -> Vector3:
	var push := Vector3.ZERO
	if horde:
		push = horde.push_on(a.global_position)
	for id: int in actors:
		var o := actors[id]
		if o != a and o.alive():
			var d := a.global_position - o.global_position
			d.y = 0
			var l := d.length_squared()
			if l < 0.36 and l > 0.0001:
				push += d.normalized() * (0.6 - sqrt(l)) * 90.0
	return push


func fire(a: Actor, n: int) -> void:
	var w := a.gun.stats
	var dirs := a.gun.directions(n)
	var from := a.eye_pos()
	if w.has("projectile"):
		if host:
			_launch(a, "rocket", from + dirs[0] * 0.9, dirs[0] * w.projectile.speed, w.projectile.gravity, 6.0)
		presented.emit(Ev.SHOT, [a.id, w.index, [], false])
		if host:
			_shot_event(a, w, [])
			noises.append([from, 60.0, a.id, tick])
		return
	if w.id == "nullarc":
		_arc(a, w, from, dirs[0])
		return
	var ends := []
	var hurt := {}
	for d in dirs:
		var h := trace(a, from, d, 160.0, _views.get(a.id, tick) if host else -1)
		ends.append([h.pos, h.normal, h.kind])
		_shot_glass(from, h.pos, 1.0 if w.dmg[0] >= 45 else (0.25 if w.has("pellets") else 0.5), a.id)
		if host and h.victim:
			var far: float = from.distance_to(h.pos)
			var dmg: float = lerpf(w.dmg[0], w.dmg[1], smoothstep(w.range[0], w.range[1], far)) * a.gun.power
			dmg *= w.head if h.part == "head" else (w.limb if h.part == "limb" else 1.0)
			var e: Array = hurt.get_or_add(h.victim, [0.0, "body", h.pos])
			e[0] += dmg
			if h.part == "head":
				e[1] = "head"
	presented.emit(Ev.SHOT, [a.id, w.index, ends, w.silent])
	if not host:
		return
	_shot_event(a, w, ends)
	noises.append([from, 20.0 if w.silent else 75.0, a.id, tick])
	if director:
		director.on_shot(a, hurt.size() > 0)
	for v: Object in hurt:
		if v is Actor:
			damage(v, hurt[v][0], a, w.id, hurt[v][1], from)
		else:
			horde.damage(v, hurt[v][0], a, w.id, hurt[v][1], hurt[v][2])


func _shot_event(a: Actor, w: Dictionary, ends: Array) -> void:
	for p: int in Net.client_peers():
		if p != a.peer:
			Net.send_event(p, var_to_bytes([Ev.SHOT, [a.id, w.index, ends, w.silent]]), false)


## Nearest thing a bullet meets. view_tick rewinds other soldiers to what the shooter saw; -1 uses current positions.
func trace(a: Actor, from: Vector3, dir: Vector3, reach: float, view_tick := -1) -> Dictionary:
	var to := from + dir * reach
	var q := PhysicsRayQueryParameters3D.create(from, to, Actor.SOLID)
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	var out := {"pos": to, "normal": Vector3.ZERO, "kind": "", "victim": null, "part": ""}
	if hit:
		out.pos = hit.position
		out.normal = hit.normal
		out.kind = map.surface_of(hit)
		to = hit.position
	var best := from.distance_to(to)
	var past: Dictionary = {}
	if view_tick >= 0 and view_tick < tick and tick - view_tick < LAG_TICKS and _hist[view_tick % LAG_TICKS] is Dictionary:
		past = _hist[view_tick % LAG_TICKS]
	for id: int in actors:
		var o := actors[id]
		if o == a or not o.alive() or not hostile(a, o):
			continue
		var s: Array = past.get(id, [o.global_position, o.yaw, o.height, o.lean])
		if Geometry3D.get_closest_point_to_segment(s[0] + Vector3(0, 0.9, 0), from, to).distance_squared_to(s[0] + Vector3(0, 0.9, 0)) > 2.4:
			continue
		for v: Array in Actor.hit_volumes(s[0], s[1], s[2], s[3]):
			var p := Geometry3D.get_closest_points_between_segments(from, to, v[1], v[2])
			if p[0].distance_squared_to(p[1]) <= v[3] * v[3]:
				var d: float = from.distance_to(p[0]) - v[3] * 0.5
				if d < best:
					best = d
					out.victim = o
					out.part = v[0]
					out.pos = p[0]
					out.normal = -dir
					out.kind = "flesh"
	if horde:
		horde.trace(from, dir, best, out)
	return out


func hostile(a: Actor, b: Actor) -> bool:
	return a != b and (a.team == 0 or a.team != b.team)


func _arc(a: Actor, w: Dictionary, from: Vector3, dir: Vector3) -> void:
	var h := trace(a, from, dir, 40.0)
	var pts := [h.pos]
	if host and horde:
		pts = horde.arc(a, h.pos, int(w.chain), w.dmg[0])
	presented.emit(Ev.FX, ["arc", from, pts, a.id])
	presented.emit(Ev.SHOT, [a.id, w.index, [], false])
	if host:
		Net.send_event(0, var_to_bytes([Ev.FX, ["arc", from, pts, a.id]]), true)
		_shot_event(a, w, [])


func melee(a: Actor) -> void:
	if not host:
		return
	var reach := 2.1
	var from := a.eye_pos()
	var dir := a.aim_dir()
	_shot_glass(from, from + dir * 1.8, 1.0, a.id)
	var best: Object = null
	var score_ := 0.55
	for id: int in actors:
		var o := actors[id]
		if o.alive() and hostile(a, o):
			var d := o.global_position + Vector3(0, o.height * 0.6, 0) - from
			if d.length() < reach and d.normalized().dot(dir) > score_ and not a.ray(from, from + d):
				score_ = d.normalized().dot(dir)
				best = o
	if horde:
		best = horde.melee_target(from, dir, reach) if best == null else best
	if best is Actor:
		damage(best, 150.0 if a.gun.stats.style == "knife" else 90.0, a, "knife", "body", from)
	elif best:
		horde.damage(best, 160.0, a, "knife", "body", best.pos + Vector3(0, 1.1, 0))
	cast(Ev.MELEE, [a.id, best != null], false)


func throw_item(a: Actor, kind: String) -> void:
	if not host:
		return
	var d := (a.aim_dir() + Vector3(0, 0.16, 0)).normalized()
	var from := a.eye_pos() + a.aim_dir() * 0.35
	if kind == "knife":
		_launch(a, "knife", from, a.aim_dir() * 30.0 + Vector3(0, 1.2, 0), 9.0, 4.0)
	else:
		_launch(a, kind, from, d * 17.5 + a.velocity * 0.35, 14.0, Data.meta.equipment[kind].fuse)


# ---------------------------------------------------------------- damage

func damage(v: Actor, amount: float, by: Actor, weapon: String, part: String, from: Vector3) -> void:
	if not host or not v.alive() or v.spawn_guard > 0 or phase != Phase.LIVE:
		return
	if by and by != v and not hostile(by, v):
		return
	amount = mode.scale_damage(v, by, amount) * director.mercy(v, by, weapon)
	if v.bot and by and not by.bot:
		director.on_hit_bot(by, amount, part)
	v.hp -= amount
	v.regen_t = REGEN_DELAY
	cast_to(v, Ev.HURT, [from, amount, v.hp])
	if brains.has(v.id) and by:
		brains[v.id].on_hurt(by, from, amount)
	if by and by != v:
		v.damaged_by[by.id] = v.damaged_by.get(by.id, 0.0) + amount
		cast_to(by, Ev.MARK, [v.hp <= 0, part == "head", amount, v.id], false)
	if v.hp <= 0:
		if mode.on_lethal(v, by, weapon):
			return
		kill(v, by, weapon, part == "head", from)


func kill(v: Actor, by: Actor, weapon: String, head: bool, from: Vector3) -> void:
	v.move = Actor.Move.DEAD
	v.hp = 0
	v.deaths += 1
	v.streak = 0
	v.velocity = Vector3.ZERO
	v.killer = by.id if by else 0
	if by and by != v:
		by.kills += 1
		by.streak += 1
		points(by, 100, "headshot" if head else "kill")
		if by.streak in [3, 5, 8]:
			points(by, 50, "streak%d" % by.streak)
	for id: int in v.damaged_by:
		if actors.has(id) and (by == null or id != by.id) and v.damaged_by[id] > 25:
			actors[id].assists += 1
			points(actors[id], 40, "assist")
	cast(Ev.KILL, [v.id, by.id if by else 0, weapon, head, (v.global_position - from).normalized()])
	director.on_kill(v, by, weapon)
	mode.on_kill(v, by, weapon, head)
	var d := mode.respawn_delay(v)
	if d >= 0:
		_respawn[v.id] = time() + d
	_scores_dirty = true


func respawn(a: Actor) -> void:
	var at := spawns.pick(a)
	a.loadout = mode.loadout_for(a)
	a.gun.equip(a.loadout)
	mode.dress(a)
	a.spawn(at.origin, at.basis.get_euler().y)
	_lives[a.id] = _lives.get(a.id, 0) + 1
	if a.id == local_id:
		life = _lives[a.id]
	if brains.has(a.id):
		brains[a.id].on_spawn()
	cast(Ev.SPAWN, [a.id, a.global_position, a.yaw, a.loadout, a.max_hp, _lives[a.id]])
	if a.gun.items[a.gun.cur].id != a.loadout.primary:
		sync_loadout(a)


func sync_loadout(a: Actor) -> void:
	cast(Ev.LOADOUT, [a.id, a.gun.items, a.gun.cur])


func explode(pos: Vector3, radius: float, dmg: float, by: Actor, weapon: String) -> void:
	noises.append([pos, 90.0, by.id if by else 0, tick])
	for i in map.glass.size():
		var w := _pane(i)
		if pos.distance_to(w[1]) < radius * 1.5:
			strike(i, w[1], (w[1] - pos).normalized(), 1.0, by.id if by else 0)
	for id: int in actors.keys():
		var v := actors[id]
		if not v.alive() or (by and v != by and not hostile(by, v)):
			continue
		var c := v.global_position + Vector3(0, v.height * 0.55, 0)
		var d := c.distance_to(pos)
		if d < radius and (d < 1.0 or not v.ray(pos + Vector3(0, 0.15, 0), c)):
			damage(v, dmg * (1.0 - 0.75 * d / radius) * (0.5 if v == by else 1.0), by, weapon, "body", pos)
	if horde:
		horde.explode(pos, radius, dmg * 4.0, by, weapon)


# ---------------------------------------------------------------- projectiles

func _launch(a: Actor, kind: String, pos: Vector3, vel: Vector3, grav: float, fuse: float) -> void:
	_proj_id += 1
	projectiles[_proj_id] = {"kind": kind, "pos": pos, "vel": vel, "g": grav, "t": fuse, "by": a.id, "rest": false}
	cast(Ev.PROJ, [_proj_id, kind, pos, vel, grav, a.id])


## Shared by host and clients so a grenade follows the same arc on every screen. Returns true on contact.
func fly(p: Dictionary, dt: float) -> bool:
	if p.rest:
		return false
	p.vel.y -= p.g * dt
	var to: Vector3 = p.pos + p.vel * dt
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(p.pos, to, Actor.SOLID))
	if not hit:
		p.pos = to
		return false
	p.pos = hit.position + hit.normal * 0.04
	if p.kind in ["rocket", "knife"]:
		return true
	p.vel = p.vel.bounce(hit.normal) * (0.42 if hit.normal.y > 0.6 else 0.5)
	if hit.normal.y > 0.6 and p.vel.length() < 1.1:
		p.rest = true
	return true


func _projectiles_step(dt: float) -> void:
	for id: int in projectiles.keys():
		var p: Dictionary = projectiles[id]
		var was: Vector3 = p.pos
		var touched := fly(p, dt)
		_shot_glass(was, p.pos, 1.0, p.by)
		p.t -= dt
		var by: Actor = actors.get(p.by)
		if p.kind in ["rocket", "knife"] and by:
			var d: Vector3 = p.pos - was
			if d.length() > 0.001:
				var h := trace(by, was, d.normalized(), d.length() + 0.1)
				if h.victim:
					p.pos = h.pos
					if p.kind == "knife":
						if h.victim is Actor:
							damage(h.victim, 150, by, "knife", h.part, was)
						else:
							horde.damage(h.victim, 600, by, "knife", h.part, h.pos)
					_end_projectile(id, p, by)
					continue
		if (touched and p.kind in ["rocket", "knife"]) or p.t <= 0:
			_end_projectile(id, p, by)


func _end_projectile(id: int, p: Dictionary, by: Actor) -> void:
	projectiles.erase(id)
	cast(Ev.BOOM, [id, p.kind, p.pos])
	match p.kind:
		"frag":
			explode(p.pos, 6.5, 150, by, "frag")
		"rocket":
			explode(p.pos, 5.5, 165, by, "anvil")
		"smoke":
			smokes.append([p.pos, 4.5, tick + 11 * 60])
		"flash":
			for o: int in actors:
				var v := actors[o]
				if not v.alive() or (by and v != by and not hostile(by, v)):
					continue
				var d: float = v.eye_pos().distance_to(p.pos)
				if d < 13.0 and not v.ray(p.pos + Vector3(0, 0.2, 0), v.eye_pos()):
					var facing := maxf(0.25, v.aim_dir().dot((p.pos - v.eye_pos()).normalized()))
					v.flash = clampf((1.0 - d / 14.0) * 3.6 * facing, 0.2, 3.2)
					cast_to(v, Ev.FLASH, [v.flash])
			if horde:
				horde.stun(p.pos, 7.0)


## True when smoke hides b from a.
func smoked(a: Vector3, b: Vector3) -> bool:
	for s: Array in smokes:
		if Geometry3D.get_closest_point_to_segment(s[0] + Vector3(0, 1.2, 0), a, b).distance_squared_to(s[0] + Vector3(0, 1.2, 0)) < s[1] * s[1] * 0.7:
			return true
	return false


# ---------------------------------------------------------------- results

func finish(winner: int, why: String) -> void:
	if phase == Phase.OVER:
		return
	phase = Phase.OVER
	clock = 7.0 if cfg.get("fast", false) == false else 0.3
	result = {"winner": winner, "why": why, "mode": cfg.mode, "map": cfg.map, "table": _score_table(), "teams": team_score.duplicate(), "extra": mode.summary()}
	cast(Ev.SCORES, [result.table, team_score])
	cast(Ev.STATE, [mode.state().merged({"result": result})])


## Everything needed to resume this match on another device (host migration) or after a reconnect.
func checkpoint() -> Dictionary:
	return {"cfg": cfg, "glass": map.glass, "tick": tick, "phase": phase, "clock": clock, "teams": team_score, "table": _score_table(), "mode": mode.save()}


func restore(c: Dictionary) -> void:
	tick = c.tick
	team_score = c.teams
	for r: Array in c.table:
		var a: Actor = actors.get(r[0])
		if a:
			a.team = r[1]
			a.score = r[2]
			a.kills = r[3]
			a.deaths = r[4]
			a.assists = r[5]
	mode.restore(c.mode)
	for i in map.glass.size():
		if c.glass[i] < map.glass[i]:
			strike(i, _pane(i)[1], map.windows[i][1], 1.0 - c.glass[i])
	begin()
	phase = Phase.COUNTDOWN
	clock = 6.0
	set_meta("resume_clock", c.clock)


# ---------------------------------------------------------------- snapshots

func _send_snapshots() -> void:
	var b := PackedByteArray()
	b.resize(8 + actors.size() * 15)
	b.encode_u32(0, tick)
	b.encode_u8(4, phase)
	b.encode_u16(5, clampi(roundi(clock * 10), 0, 65535))
	b.encode_u8(7, actors.size())
	var o := 8
	for id: int in actors:
		var a := actors[id]
		var f: int = a.move | a.stance << 4 | int(a.gun.ads > 0.5) << 6 | int(a.gun.state == Arsenal.RELOAD) << 7 | int(a.lean < -0.3) << 8 | int(a.lean > 0.3) << 9 | int(a.is_on_floor()) << 10 | int(a.gun.state == Arsenal.MELEE) << 11 | int(a.gun.state == Arsenal.THROW) << 12 | int(a.gun.cur) << 13
		b.encode_u8(o, id)
		b.encode_u16(o + 1, f)
		b.encode_s16(o + 3, roundi(a.global_position.x * 100))
		b.encode_s16(o + 5, roundi(a.global_position.y * 100))
		b.encode_s16(o + 7, roundi(a.global_position.z * 100))
		b.encode_u16(o + 9, roundi(fposmod(a.yaw, TAU) / TAU * 65536) & 0xffff)
		b.encode_s8(o + 11, roundi(a.pitch * 80))
		b.encode_u8(o + 12, clampi(a.gun.stats.index, 0, 255))
		b.encode_u8(o + 13, clampi(ceili(a.hp / a.max_hp * 200), 0, 200))
		b.encode_u8(o + 14, roundi(a.height * 100))
		o += 15
	b.append_array(horde.pack() if horde else PackedByteArray([0]))
	for p: int in Net.client_peers():
		var a := actor_of_peer(p)
		var extra := var_to_bytes([_acks.get(a.id, 0), _lives.get(a.id, 0), a.save_state()] if a and a.alive() else [0, 0, []])
		Net.send_snapshot(p, b + extra)


func actor_of_peer(p: int) -> Actor:
	for id: int in actors:
		if actors[id].peer == p and not actors[id].bot:
			return actors[id]
	return null


func receive_cmds(peer: int, data: PackedByteArray) -> void:
	var a := actor_of_peer(peer)
	if a == null or data.size() % Cmd.SIZE != 0 or data.size() > Cmd.SIZE * 6:
		return
	var q: Dictionary = _queues.get_or_add(a.id, {})
	for o in range(0, data.size(), Cmd.SIZE):
		var c := Cmd.take(data, o)
		if c.seq > _acks.get(a.id, 0) and c.seq < _acks.get(a.id, 0) + 600 and not q.has(c.seq) and q.size() < 40:
			q[c.seq] = c


func receive_snapshot(data: PackedByteArray) -> void:
	if data.size() < 9:
		return
	var s := {"tick": data.decode_u32(0), "actors": {}}
	if _snaps and s.tick <= _snaps.back().tick:
		stats_net.lost += 1
		return
	stats_net.snaps += 1
	phase = data.decode_u8(4) as Phase
	clock = data.decode_u16(5) / 10.0
	var o := 8
	for i in data.decode_u8(7):
		if o + 15 > data.size():
			return
		s.actors[data.decode_u8(o)] = [Vector3(data.decode_s16(o + 3), data.decode_s16(o + 5), data.decode_s16(o + 7)) * 0.01, data.decode_u16(o + 9) / 65536.0 * TAU, data.decode_s8(o + 11) / 80.0, data.decode_u16(o + 1), data.decode_u8(o + 12), data.decode_u8(o + 13) / 200.0, data.decode_u8(o + 14) * 0.01]
		o += 15
	if horde:
		o = horde.unpack(data, o, s)
	else:
		o += 1
	_snaps.append(s)
	if _snaps.size() > 12:
		_snaps.pop_front()
	var drift: float = s.tick - _server_now
	_server_now = s.tick if absf(drift) > 30 else _server_now + drift * 0.1
	var mine: Variant = bytes_to_var(data.slice(o))
	if mine is Array and mine.size() == 3 and mine[2]:
		_reconcile(mine)


# ---------------------------------------------------------------- client

func _client_tick(dt: float) -> void:
	_server_now += 1
	tick = int(_server_now)
	var a := me()
	if a == null or controls == null:
		return
	_seq += 1
	var c: Cmd = controls.sample(a)
	c.seq = _seq
	c.rt = int(render_tick())
	c = c.quantized()
	_last_cmds.append(c)
	if _last_cmds.size() > 4:
		_last_cmds.pop_front()
	var b := PackedByteArray()
	b.resize(Cmd.SIZE * _last_cmds.size())
	for i in _last_cmds.size():
		_last_cmds[i].put(b, i * Cmd.SIZE)
	Net.send_cmds(b)
	if a.alive():
		a.step(_gate(c), dt)
		_pending.append([c, a.save_state()])
		if _pending.size() > 120:
			_pending.pop_front()
	correction *= exp(-12.0 * dt)


func render_tick() -> float:
	return _server_now - SNAP_EVERY * 2.0


## Compare what the host says happened after command N with what was predicted; rewind and replay when they differ.
func _reconcile(mine: Array) -> void:
	var a := me()
	if a == null or mine[1] != life or not a.alive():
		return
	while _pending and _pending[0][0].seq < mine[0]:
		_pending.pop_front()
	if not _pending or _pending[0][0].seq != mine[0]:
		return
	var guess: Array = _pending[0][1]
	var real: Array = mine[2]
	a.hp = real[14]
	var g: Array = guess[18]
	var r: Array = real[18]
	var same: bool = guess[0].distance_squared_to(real[0]) < 0.0009 and guess[2] == real[2] and guess[4] == real[4] and guess[19] == real[19] and g[0] == r[0] and g[1] == r[1] and g[14] == r[14] and g[9] == r[9] and g[10] == r[10] and is_equal_approx(guess[16], real[16]) and g[12] == r[12]
	if same:
		return
	stats_net.corrections += 1
	var before := a.global_position
	a.load_state(real)
	a.muted = true
	_pending[0][1] = real
	for i in range(1, _pending.size()):
		a.step(_gate(_pending[i][0]), 1.0 / 60.0)
		_pending[i][1] = a.save_state()
	a.muted = false
	var off := before - a.global_position
	correction = (correction + off) if off.length() < 2.0 else Vector3.ZERO


func _process(_dt: float) -> void:
	if host or _snaps.size() < 2:
		return
	var t := render_tick() + Engine.get_physics_interpolation_fraction()
	var s0: Dictionary = _snaps[0]
	var s1: Dictionary = _snaps[-1]
	for i in range(_snaps.size() - 1, 0, -1):
		if _snaps[i - 1].tick <= t:
			s0 = _snaps[i - 1]
			s1 = _snaps[i]
			break
	var f := clampf((t - s0.tick) / maxf(s1.tick - s0.tick, 1.0), 0.0, 1.25)
	for id: int in s1.actors:
		var a: Actor = actors.get(id)
		if a == null or id == local_id:
			continue
		var q: Array = s1.actors[id]
		var p: Array = s0.actors.get(id, q)
		var far: bool = p[0].distance_squared_to(q[0]) > 9.0
		var pos: Vector3 = q[0] if far else p[0].lerp(q[0], f)
		a.velocity = Vector3.ZERO if far else (q[0] - p[0]) * 60.0 / maxf(s1.tick - s0.tick, 1.0)
		a.global_position = pos
		a.prev_pos = pos
		a.yaw = lerp_angle(p[1], q[1], minf(f, 1))
		a.pitch = lerpf(p[2], q[2], minf(f, 1))
		var fl: int = q[3]
		if a.move != Actor.Move.DEAD:
			a.move = (fl & 15) as Actor.Move
		a.stance = fl >> 4 & 3
		a.gun.ads = move_toward(a.gun.ads, 1.0 if fl & 64 else 0.0, 0.08)
		a.gun.state = Arsenal.RELOAD if fl & 128 else (Arsenal.MELEE if fl & 2048 else (Arsenal.THROW if fl & 4096 else Arsenal.READY))
		a.lean = move_toward(a.lean, float(fl >> 9 & 1) - float(fl >> 8 & 1), 0.1)
		var slot := fl >> 13 & 1
		if a.gun.cur != slot and a.gun.items[slot]:
			a.gun.cur = slot
			a.gun.stats = Data.stats(a.gun.items[slot].id, a.gun.items[slot].att)
		a.hp = q[5] * a.max_hp
		a.height = q[6]
		a.eye = lerpf(0.42, 1.64, clampf((a.height - 0.66) / 1.14, 0, 1))
	if horde:
		horde.interpolate(s0, s1, f)
