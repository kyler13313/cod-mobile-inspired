class_name Horde
extends Node
## The infected. They are light objects steered along the navigation mesh rather than physics bodies, so two dozen stay cheap on a phone.
## Each one picks a target by distance and noise, may take a side route, and claims a slot around the target instead of queueing in a line.

enum S { RISE, CHASE, ATTACK, STAGGER, STUNNED, LEAP, CHARGE, SCREAM, SLAM }

const KINDS_FILE := "res://data/zombies.json"


class Zed:
	var id := 0
	var kind := "walker"
	var k: Dictionary
	var look := 0  ## body variant
	var pos := Vector3.ZERO
	var prev := Vector3.ZERO
	var yaw := 0.0
	var vel := Vector3.ZERO
	var hp := 100.0
	var top := 100.0
	var state := S.RISE
	var t := 0.0
	var speed := 1.0
	var rage := 0.0  ## seconds of howler haste left
	var crawl := false
	var target := 0
	var target_t := 0.0
	var path := PackedVector3Array()
	var path_i := 0
	var repath := 0.0
	var via := Vector3.INF
	var slot := 0.0  ## angle around the target this one tries to occupy
	var struck := false
	var cd := 0.0
	var dead := false

	func height() -> float:
		return (0.55 if crawl else 1.78) * k.scale


var match_: Match
var kinds: Dictionary = Data._read("zombies")
var zeds: Dictionary[int, Zed] = {}
var left := 0  ## still to spawn this round
var alive_cap := 24
var spawn_t := 0.0
var every := 1.6
var hp_base := 120.0
var open_zones := {}
var _next := 1
var _order := 0


func _ready() -> void:
	alive_cap = [14, 20, 26][Settings.v.quality]


func wave(n: int, count: int) -> void:
	left = count
	every = maxf(0.35, 2.0 * pow(0.93, n - 1))
	hp_base = 120.0 + 80.0 * (mini(n, 9) - 1) if n <= 9 else 760.0 * pow(1.09, n - 9)
	spawn_t = 1.0


func remaining() -> int:
	return left + zeds.size()


func tick(dt: float) -> void:
	_order += 1
	if match_.phase != Match.Phase.LIVE:
		return
	spawn_t -= dt
	if left > 0 and spawn_t <= 0 and zeds.size() < alive_cap:
		spawn_t = every * randf_range(0.7, 1.3)
		var z := spawn(_pick_kind())
		if z:
			left -= 1
	for id: int in zeds.keys():
		if zeds.has(id):
			_step(zeds[id], dt)


func _pick_kind() -> String:
	var n: int = match_.mode.round_n
	var pool := {}
	var total := 0.0
	for id: String in kinds:
		var k: Dictionary = kinds[id]
		if k.from > n or (k.has("cap") and zeds.values().filter(func(z: Zed) -> bool: return z.kind == id).size() >= k.cap):
			continue
		var w: float = k.weight * (maxf(1.0 - n * 0.06, 0.15) if id == "walker" else 1.0)
		pool[id] = w
		total += w
	var r := randf() * total
	for id: String in pool:
		r -= pool[id]
		if r <= 0:
			return id
	return "walker"


func spawn(kind: String, at: Variant = null) -> Zed:
	var spot: Array = []
	if at is Vector3:
		spot = [at, 0.0]
	else:
		var opts := []
		for s: Array in match_.map.zspawns:
			if not open_zones.has(s[2]):
				continue
			var near := INF
			for id: int in match_.actors:
				var a := match_.actors[id]
				if a.alive():
					near = minf(near, a.global_position.distance_to(s[0]))
			if near > 4.0 and near < 42.0:
				opts.append([s, near * randf_range(0.6, 1.6)])
		if not opts:
			return null
		opts.sort_custom(func(x: Array, y: Array) -> bool: return x[1] < y[1])
		spot = opts[randi() % mini(opts.size(), 5)][0]
	var z := Zed.new()
	z.id = _next
	_next += 1
	z.kind = kind
	z.k = kinds[kind]
	z.look = randi() % 3
	z.pos = spot[0] + Vector3(randf_range(-0.5, 0.5), 0, randf_range(-0.5, 0.5))
	z.prev = z.pos
	z.yaw = spot[1]
	z.top = hp_base * z.k.hp * (1.0 + 0.5 * (match_.actors.size() - 1) if z.k.has("boss") else 1.0)
	z.hp = z.top
	z.speed = lerpf(z.k.speed[0], z.k.speed[1], randf()) * minf(1.0 + match_.mode.round_n * 0.012, 1.3)
	z.slot = randf() * TAU
	z.state = S.RISE
	z.t = 1.5
	zeds[z.id] = z
	return z


func _step(z: Zed, dt: float) -> void:
	z.prev = z.pos
	z.t -= dt
	z.cd = maxf(z.cd - dt, 0)
	z.rage = maxf(z.rage - dt, 0)
	z.target_t -= dt
	if z.target_t <= 0 or not match_.actors.has(z.target):
		_choose(z)
	var tgt: Actor = match_.actors.get(z.target)
	var to := tgt.global_position - z.pos if tgt else Vector3.FORWARD
	var d := to.length()
	match z.state:
		S.RISE, S.STAGGER, S.STUNNED:
			if z.t <= 0:
				z.state = S.CHASE
			return
		S.ATTACK, S.SLAM:
			_face(z, to, dt, 5.0)
			if not z.struck and z.t <= (0.48 if z.state == S.ATTACK else 0.75):
				z.struck = true
				_strike(z)
			if z.t <= 0:
				z.state = S.CHASE
			return
		S.SCREAM:
			if not z.struck and z.t <= 0.9:
				z.struck = true
				for o: Zed in zeds.values():
					if o != z and o.pos.distance_to(z.pos) < 14.0:
						o.rage = 7.0
						o.target = z.target
			if z.t <= 0:
				z.state = S.CHASE
			return
		S.LEAP, S.CHARGE:
			z.pos += z.vel * dt
			z.pos = match_.map.snap(z.pos)
			if not z.struck and tgt and d < z.k.reach + 0.15:
				z.struck = true
				_hurt(z, tgt, z.k.dmg * (1.4 if z.state == S.CHARGE else 1.0))
				z.t = minf(z.t, 0.25)
			if z.t <= 0:
				z.state = S.STAGGER if z.state == S.CHARGE else S.CHASE
				z.t = 0.7
			return
	if tgt == null:
		return
	if d < z.k.reach and z.cd <= 0:
		z.state = S.SLAM if z.k.has("boss") and randf() < 0.45 else S.ATTACK
		z.t = 0.95 if z.state == S.ATTACK else 1.5
		z.cd = z.t + (0.15 if z.rage > 0 else 0.45)
		z.struck = false
		return
	if z.cd <= 0 and not z.crawl:
		if z.k.has("leap") and d > 3.0 and d < 6.5 and randf() < 0.02 and not tgt.ray(z.pos + Vector3.UP, tgt.global_position + Vector3.UP):
			z.state = S.LEAP
			z.t = 0.55
			z.vel = to.normalized() * d / 0.5
			z.struck = false
			z.cd = 2.5
			return
		if z.k.has("boss") and d > 5.0 and d < 16.0 and randf() < 0.008 and not tgt.ray(z.pos + Vector3.UP, tgt.global_position + Vector3.UP):
			z.state = S.CHARGE
			z.t = 1.5
			z.vel = to.normalized() * 8.5
			z.struck = false
			z.cd = 5.0
			match_.cast(Match.Ev.ZEV, [z.id, "charge"], false)
			return
		if z.k.has("scream") and d < 18.0 and randf() < 0.004:
			z.state = S.SCREAM
			z.t = 1.8
			z.struck = false
			z.cd = 11.0
			match_.cast(Match.Ev.ZEV, [z.id, "scream"], false)
			return
	_walk(z, tgt, d, dt)


func _choose(z: Zed) -> void:
	z.target_t = randf_range(1.0, 2.2)
	var best := 0
	var top := INF
	for id: int in match_.actors:
		var a := match_.actors[id]
		if not a.alive() or a.move == Actor.Move.DOWNED:
			continue
		var v := a.global_position.distance_to(z.pos) * (0.75 if id == z.target else 1.0)
		if a.gun.cool > 0:
			v *= 0.85  # gunfire draws them
		if v < top:
			top = v
			best = id
	if best != z.target:
		z.path.clear()
		z.repath = 0
	z.target = best
	# a third of them comes in from the side when there is distance to play with
	if z.via == Vector3.INF and top > 15.0 and z.id % 3 == 0 and best:
		var a := match_.actors[best]
		var side := (a.global_position - z.pos).cross(Vector3.UP).normalized() * (1.0 if z.id % 2 else -1.0)
		z.via = match_.map.snap(a.global_position + side * 9.0)


func _walk(z: Zed, tgt: Actor, d: float, dt: float) -> void:
	z.repath -= dt
	if z.repath <= 0 or z.path_i >= z.path.size():
		z.repath = clampf(d * 0.06, 0.25, 1.4) + randf() * 0.2
		var goal := tgt.global_position + tgt.velocity * clampf(d / maxf(z.speed, 1.0), 0.0, 0.6)
		if z.via != Vector3.INF:
			if z.pos.distance_to(z.via) < 2.5 or d < 8.0:
				z.via = Vector3.INF
			else:
				goal = z.via
		elif d < 6.0:
			goal += Vector3(cos(z.slot), 0, sin(z.slot)) * 0.85
		z.path = match_.map.path(z.pos, goal)
		if z.via != Vector3.INF and (z.path.is_empty() or z.path[-1].distance_to(z.via) > 1.5):  # the detour ends at a closed door
			z.via = Vector3.INF
			z.repath = 0.0
		z.path_i = 1
	while z.path_i < z.path.size() and Vector2(z.path[z.path_i].x - z.pos.x, z.path[z.path_i].z - z.pos.z).length_squared() < 0.12:
		z.path_i += 1
	var dir := Vector3.ZERO
	if z.path_i < z.path.size():
		dir = z.path[z.path_i] - z.pos
	elif d > z.k.reach * 0.8:
		dir = tgt.global_position - z.pos
	dir.y = 0
	dir = dir.normalized()
	# keep apart from the others
	var push := Vector3.ZERO
	for o: Zed in zeds.values():
		if o != z:
			var s := z.pos - o.pos
			if absf(s.x) < 0.95 and absf(s.z) < 0.95:
				s.y = 0
				var l := s.length()
				if l < 0.95 and l > 0.001:
					push += s / l * (0.95 - l)
	var sp := z.speed * (0.45 if z.crawl else 1.0) * (1.55 if z.rage > 0 else 1.0)
	z.vel = z.vel.move_toward(dir * sp + push * 3.2, 14.0 * dt)
	z.pos += z.vel * dt
	if (_order + z.id) % 3 == 0:
		var s := match_.map.snap(z.pos)
		z.pos = Vector3(s.x, s.y, s.z)
	_face(z, z.vel if z.vel.length_squared() > 0.05 else tgt.global_position - z.pos, dt, 7.0)


func _face(z: Zed, dir: Vector3, dt: float, rate: float) -> void:
	if dir.x != 0 or dir.z != 0:
		z.yaw = rotate_toward(z.yaw, atan2(-dir.x, -dir.z), rate * dt)


func _strike(z: Zed) -> void:
	for id: int in match_.actors:
		var a := match_.actors[id]
		if not a.alive() or a.move == Actor.Move.DOWNED:
			continue
		var to := a.global_position - z.pos
		var reach: float = z.k.reach + (0.45 if z.state == S.ATTACK else 2.2)
		if to.length() < reach and absf(to.y) < 1.6 and (z.state == S.SLAM or Vector3(-sin(z.yaw), 0, -cos(z.yaw)).dot(to.normalized()) > 0.3):
			_hurt(z, a, z.k.dmg)
			if z.state == S.ATTACK:
				break
	if z.state == S.SLAM:
		match_.cast(Match.Ev.ZEV, [z.id, "slam"], false)


func _hurt(z: Zed, a: Actor, dmg: float) -> void:
	match_.damage(a, dmg, null, "infected", "body", z.pos + Vector3.UP)


# ---------------------------------------------------------------- damage in

func trace(from: Vector3, dir: Vector3, best: float, out: Dictionary) -> void:
	var to := from + dir * best
	for z: Zed in zeds.values():
		var h := z.height()
		var mid := z.pos + Vector3(0, h * 0.5, 0)
		if Geometry3D.get_closest_point_to_segment(mid, from, to).distance_squared_to(mid) > 1.6 * z.k.scale:
			continue
		var f := Vector3(-sin(z.yaw), 0, -cos(z.yaw))
		var vols := [["head", z.pos + f * 0.35 + Vector3(0, 0.32, 0), z.pos + f * 0.4 + Vector3(0, 0.34, 0), 0.17], ["body", z.pos - f * 0.5 + Vector3(0, 0.2, 0), z.pos + f * 0.2 + Vector3(0, 0.26, 0), 0.24]] if z.crawl else [
			["head", z.pos + f * 0.08 + Vector3(0, h * 0.90, 0), z.pos + f * 0.08 + Vector3(0, h * 0.94, 0), 0.145 * z.k.scale], ["body", z.pos + Vector3(0, h * 0.5, 0), z.pos + Vector3(0, h * 0.76, 0), 0.27 * z.k.scale], ["limb", z.pos + Vector3(0, 0.1, 0), z.pos + Vector3(0, h * 0.44, 0), 0.2 * z.k.scale]]
		for v: Array in vols:
			var p := Geometry3D.get_closest_points_between_segments(from, to, v[1], v[2])
			if p[0].distance_squared_to(p[1]) <= v[3] * v[3]:
				var d: float = from.distance_to(p[0]) - v[3] * 0.5
				if d < best:
					best = d
					to = from + dir * best
					out.victim = z
					out.part = v[0]
					out.pos = p[0]
					out.normal = -dir
					out.kind = "flesh"


func damage(z: Zed, amount: float, by: Actor, weapon: String, part: String, pos: Vector3) -> void:
	if z.dead:
		return
	var mode := match_.mode
	if mode.get("overkill") > 0 and not z.k.has("boss"):
		amount = z.hp
	z.hp -= amount
	if by:
		mode.call("earn", by, 10)
		match_.cast_to(by, Match.Ev.MARK, [z.hp <= 0, part == "head", amount], false)
	if z.hp <= 0:
		_die(z, by, weapon, part, pos)
		return
	match_.cast(Match.Ev.ZHIT, [z.id, pos], false)
	if part == "limb" and not z.crawl and not z.k.has("boss") and amount > z.top * 0.28 and randf() < 0.5:
		z.crawl = true
	if z.state in [S.CHASE, S.ATTACK] and amount > z.top * (0.35 if not z.k.has("boss") else 0.08) and randf() < 0.6:
		z.state = S.STAGGER
		z.t = 0.55


func _die(z: Zed, by: Actor, weapon: String, part: String, pos: Vector3) -> void:
	z.dead = true
	zeds.erase(z.id)
	match_.cast(Match.Ev.ZDIE, [z.id, (z.pos - (by.global_position if by else pos)).normalized(), part == "head", weapon in ["frag", "anvil"], by.id if by else 0])
	if by:
		by.kills += 1
		match_._scores_dirty = true
		match_.mode.call("earn", by, 130 if weapon == "knife" else (100 if part == "head" else 60))
	if z.k.has("blast"):
		match_.cast(Match.Ev.FX, ["gas", z.pos, [], 0])
		for id: int in match_.actors:
			var a := match_.actors[id]
			if a.alive() and a.global_position.distance_to(z.pos) < 3.2:
				match_.damage(a, 40, null, "infected", "body", z.pos)
	match_.mode.call("on_zed", z, by)


func explode(pos: Vector3, radius: float, dmg: float, by: Actor, weapon: String) -> void:
	for z: Zed in zeds.values():
		var d := z.pos.distance_to(pos)
		if d < radius:
			var hit := dmg * (1.0 - 0.7 * d / radius)
			if hit < z.hp and not z.k.has("boss") and randf() < 0.6:
				z.crawl = true
			damage(z, hit, by, weapon, "body", z.pos + Vector3.UP)


func stun(pos: Vector3, r: float) -> void:
	for z: Zed in zeds.values():
		if z.pos.distance_to(pos) < r and not z.k.has("boss"):
			z.state = S.STUNNED
			z.t = 3.0


func purge() -> void:
	for z: Zed in zeds.values():
		if not z.k.has("boss"):
			_die(z, null, "purge", "body", z.pos)


func arc(by: Actor, at: Vector3, n: int, dmg: float) -> Array:
	var pts := [at]
	var seen := {}
	var from := at
	var reach := 2.6
	for i in n:
		var best: Zed = null
		for z: Zed in zeds.values():
			if not seen.has(z.id) and z.pos.distance_to(from) < reach and (best == null or z.pos.distance_to(from) < best.pos.distance_to(from)):
				best = z
		if best == null:
			break
		seen[best.id] = true
		from = best.pos + Vector3(0, 1.1, 0)
		pts.append(from)
		reach = 6.5
		damage(best, dmg, by, "nullarc", "body", from)
	return pts


func melee_target(from: Vector3, dir: Vector3, reach: float) -> Zed:
	var best: Zed = null
	var top := 0.5
	for z: Zed in zeds.values():
		var d := z.pos + Vector3(0, z.height() * 0.6, 0) - from
		if d.length() < reach + 0.2 and d.normalized().dot(dir) > top:
			top = d.normalized().dot(dir)
			best = z
	return best


func push_on(p: Vector3) -> Vector3:
	var push := Vector3.ZERO
	for z: Zed in zeds.values():
		var d := p - z.pos
		d.y = 0
		var l := d.length_squared()
		var r: float = 0.62 * z.k.scale
		if l < r * r and l > 0.0001:
			push += d.normalized() * (r - sqrt(l)) * 110.0
	return push


func nearest(p: Vector3) -> Zed:
	var best: Zed = null
	for z: Zed in zeds.values():
		if best == null or z.pos.distance_squared_to(p) < best.pos.distance_squared_to(p):
			best = z
	return best


# ---------------------------------------------------------------- replication

func pack() -> PackedByteArray:
	var b := PackedByteArray()
	b.resize(1 + zeds.size() * 12)
	b.encode_u8(0, zeds.size())
	var ids := kinds.keys()
	var o := 1
	for z: Zed in zeds.values():
		b.encode_u16(o, z.id)
		b.encode_u8(o + 2, ids.find(z.kind) | z.look << 4 | int(z.crawl) << 6 | int(z.rage > 0) << 7)
		b.encode_u8(o + 3, z.state)
		b.encode_s16(o + 4, roundi(z.pos.x * 100))
		b.encode_s16(o + 6, roundi(z.pos.y * 100))
		b.encode_s16(o + 8, roundi(z.pos.z * 100))
		b.encode_u8(o + 10, roundi(fposmod(z.yaw, TAU) / TAU * 255))
		b.encode_u8(o + 11, clampi(ceili(z.hp / z.top * 255), 0, 255))
		o += 12
	return b


func unpack(b: PackedByteArray, o: int, snap: Dictionary) -> int:
	var n := b.decode_u8(o)
	o += 1
	snap.z = {}
	for i in n:
		if o + 12 > b.size():
			break
		snap.z[b.decode_u16(o)] = [Vector3(b.decode_s16(o + 4), b.decode_s16(o + 6), b.decode_s16(o + 8)) * 0.01, b.decode_u8(o + 10) / 255.0 * TAU, b.decode_u8(o + 2), b.decode_u8(o + 3), b.decode_u8(o + 11) / 255.0]
		o += 12
	return o


func interpolate(s0: Dictionary, s1: Dictionary, f: float) -> void:
	var ids := kinds.keys()
	for id: int in s1.z:
		var q: Array = s1.z[id]
		var z: Zed = zeds.get(id)
		if z == null:
			z = Zed.new()
			z.id = id
			z.kind = ids[mini(q[2] & 15, ids.size() - 1)]
			z.k = kinds[z.kind]
			z.look = q[2] >> 4 & 3
			zeds[id] = z
		var p: Array = s0.z.get(id, q)
		z.pos = p[0].lerp(q[0], f)
		z.prev = z.pos
		z.vel = (q[0] - p[0]) * 60.0 / maxf(s1.tick - s0.tick, 1)
		z.yaw = lerp_angle(p[1], q[1], minf(f, 1))
		z.crawl = q[2] & 64 != 0
		z.rage = 1.0 if q[2] & 128 else 0.0
		z.state = q[3]
		z.top = 1.0
		z.hp = q[4]
	for id: int in zeds.keys():
		if not s1.z.has(id) and not s0.z.has(id):
			zeds.erase(id)


func receive_event(ev: int, args: Array) -> void:
	if ev == Match.Ev.ZDIE:
		zeds.erase(args[0])
