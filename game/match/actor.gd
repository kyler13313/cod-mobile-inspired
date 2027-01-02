class_name Actor
extends CharacterBody3D
## One soldier: movement state machine, stance, health and arsenal. Pure simulation; everything visible lives in view/.
## step() is deterministic enough to be replayed for client-side prediction.

enum Move { IDLE, WALK, SPRINT, TAC, SLIDE, AIR, MANTLE, MOUNT, DOWNED, DEAD, ROLL }  ## travels in four bits: at most 16
enum { STAND, LOW, FLAT }

const MAY_FIRE := 1
const MAY_ADS := 2
const MAY_RELOAD := 4
const MAY_LEAN := 8
const LEAN := 0.6  ## metres the head moves sideways
const MAY_THROW := 16
const MAY_TURN_LOW := 32  ## may change stance

## The single table that decides which actions can overlap. Anything not listed for a state is impossible in it.
const RULES := {
	Move.IDLE: MAY_FIRE | MAY_ADS | MAY_RELOAD | MAY_LEAN | MAY_THROW | MAY_TURN_LOW,
	Move.WALK: MAY_FIRE | MAY_ADS | MAY_RELOAD | MAY_LEAN | MAY_THROW | MAY_TURN_LOW,
	Move.SPRINT: MAY_RELOAD | MAY_THROW | MAY_TURN_LOW,
	Move.TAC: MAY_TURN_LOW,
	Move.SLIDE: MAY_FIRE | MAY_ADS | MAY_RELOAD,
	Move.AIR: MAY_FIRE | MAY_ADS | MAY_RELOAD | MAY_THROW,
	Move.MANTLE: 0,
	Move.MOUNT: MAY_FIRE | MAY_ADS | MAY_RELOAD | MAY_TURN_LOW,
	Move.DOWNED: MAY_FIRE,
	Move.DEAD: 0,
	Move.ROLL: 0,
}
const HEIGHT := [1.8, 1.25, 0.66]
const EYE := [1.64, 1.06, 0.42]
const SPEED := [4.8, 2.7, 1.15]
const SPRINT_SPEED := 6.7
const TAC_SPEED := 8.0
const JUMP_V := 6.2
const GRAVITY := 20.0
const RADIUS := 0.32
const VAULT_REACH := 2.0  ## the button offers a window from here
const ROLL_TIME := 0.62
const SOLID := 1  ## physics layer of the world

var id := 0
var team := 0
var display := ""
var bot := false
var peer := 0
var loadout := {}
var match_: Node
var gun: Arsenal

var yaw := 0.0
var pitch := 0.0
var move := Move.IDLE
var move_t := 0.0
var stance := STAND
var height := 1.8
var eye := 1.64
var lean := 0.0
var slide_cd := 0.0
var jump_cd := 0.0
var ready_t := 0.0  ## time left before a weapon is usable after sprinting
var tac_left := 1.0
var mantle_from := Vector3.ZERO
var mantle_to := Vector3.ZERO
var vault := 0  ## 1 + index of the window being jumped through, until the roll behind it is over
var jump_want := 0.0  ## time a press stays alive, so one that comes a moment before landing still counts
var prev_btn := 0
var last_seq := 0
var speed_scale := 1.0  ## perks
var flash := 0.0
var muted := false  ## true while replaying prediction: no events, no sound

var hp := 100.0
var max_hp := 100.0
var regen_t := 0.0
var spawn_guard := 0.0
var killer := 0

var score := 0
var kills := 0
var deaths := 0
var assists := 0
var streak := 0
var damaged_by := {}

var prev_pos := Vector3.ZERO  ## position at the previous tick, for render interpolation
var moved := 0.0  ## distance walked since the last footstep
var _capsule := CapsuleShape3D.new()
var _shape := CollisionShape3D.new()


func _init() -> void:
	gun = Arsenal.new(self)
	collision_layer = 2
	collision_mask = SOLID | GameMap.GLASS
	floor_max_angle = deg_to_rad(48)
	floor_snap_length = 0.35
	safe_margin = 0.01
	_capsule.radius = RADIUS
	_capsule.height = 1.8
	_shape.shape = _capsule
	_shape.position.y = 0.9
	add_child(_shape)


func alive() -> bool:
	return move != Move.DEAD


func may(flag: int) -> bool:
	return RULES[move] & flag != 0


func spawn(at: Vector3, face: float) -> void:
	global_position = at
	prev_pos = at
	velocity = Vector3.ZERO
	yaw = face
	pitch = 0.0
	move = Move.IDLE
	stance = STAND
	height = 1.8
	eye = EYE[0]
	lean = 0.0
	vault = 0
	jump_want = 0.0
	slide_cd = 0.0
	ready_t = 0.0
	tac_left = 1.0
	flash = 0.0
	hp = max_hp
	regen_t = 0.0
	spawn_guard = 1.8
	damaged_by.clear()
	_resize()
	_shape.disabled = false


func eye_pos() -> Vector3:
	var p := global_position + Vector3(0, eye, 0)
	if lean != 0.0:
		p += Basis(Vector3.UP, yaw).x * lean * LEAN - Vector3(0, absf(lean) * 0.06, 0)
	return p


func aim_dir() -> Vector3:
	return Basis.from_euler(Vector3(pitch, yaw, 0)) * Vector3.FORWARD


func flat_dir() -> Vector3:
	return Vector3(-sin(yaw), 0, -cos(yaw))


func step(c: Cmd, dt: float) -> void:
	prev_pos = global_position
	if move == Move.DEAD:
		prev_btn = c.btn
		return
	yaw = c.yaw
	pitch = c.pitch
	slide_cd = maxf(slide_cd - dt, 0)
	jump_cd = maxf(jump_cd - dt, 0)
	flash = maxf(flash - dt, 0)
	spawn_guard = maxf(spawn_guard - dt, 0)
	if move == Move.MANTLE:
		_mantle_step(dt)
	elif move == Move.ROLL:
		_roll_step(dt)
	elif move == Move.DOWNED:
		stance = FLAT
		_ground_move(Vector2(c.mx, c.my) * 0.7, dt)
	else:
		_locomotion(c, dt)
	_stance_step(dt)
	_lean_step(c, dt)
	gun.step(c, dt)
	if not muted and is_on_floor() and move in [Move.WALK, Move.SPRINT, Move.TAC]:
		moved += Vector2(global_position.x - prev_pos.x, global_position.z - prev_pos.z).length()
		var stride := 1.05 if move == Move.WALK else 1.55
		if stance == STAND and moved > stride * 1.35:
			moved = 0.0
			match_.footstep(self)
	prev_btn = c.btn
	last_seq = c.seq


func pressed(c: Cmd, b: int) -> bool:
	return c.btn & b != 0 and prev_btn & b == 0


func _locomotion(c: Cmd, dt: float) -> void:
	var wish := Vector2(c.mx, c.my).limit_length()
	var floor_ := is_on_floor()
	var want_low := FLAT if c.has(Cmd.PRONE) else (LOW if c.has(Cmd.CROUCH) else STAND)
	move_t += dt
	if floor_ and move == Move.AIR:
		move = Move.WALK
		velocity *= Vector3(0.86, 1, 0.86)
		if not muted:
			match_.landed(self)
		if vault:  # out of a window: the speed goes into a roll
			_enter(Move.ROLL)
			if not muted:
				match_.sound_at("roll", global_position, self)
			_roll_step(dt)
			return
	# slide: a fresh crouch press out of a sprint
	if floor_ and pressed(c, Cmd.CROUCH) and move in [Move.SPRINT, Move.TAC] and slide_cd <= 0:
		_enter(Move.SLIDE)
		stance = LOW
		slide_cd = 1.1
		var d := Vector3(velocity.x, 0, velocity.z).normalized()
		velocity = d * maxf(Vector2(velocity.x, velocity.z).length() * 1.22, 8.8)
		if not muted:
			match_.sound_at("slide", global_position, self)
	if move == Move.SLIDE:
		var s := Vector2(velocity.x, velocity.z).length()
		if not floor_:
			_enter(Move.AIR)
		elif move_t > 0.72 or s < 3.0 or (pressed(c, Cmd.JUMP) and move_t > 0.18):
			_enter(Move.WALK)
		else:
			var drag := 5.5 if move_t < 0.35 else 15.0
			var v := Vector3(velocity.x, 0, velocity.z).limit_length(maxf(s - drag * dt, 0))
			var steer := (Basis(Vector3.UP, yaw) * Vector3(wish.x, 0, -wish.y)) * 3.0 * dt
			velocity = Vector3(v.x + steer.x, velocity.y, v.z + steer.z)
			velocity.y -= GRAVITY * dt
			move_and_slide()
			return
	# stance: only where the state table allows, and only upwards when there is headroom
	if may(MAY_TURN_LOW) and want_low != stance and (want_low > stance or _headroom(want_low)):
		if want_low == FLAT and not muted:
			match_.sound_at("prone", global_position, self)
		stance = want_low
	jump_want = 0.16 if pressed(c, Cmd.JUMP) else maxf(jump_want - dt, 0)
	if jump_want > 0 and floor_ and jump_cd <= 0:
		jump_want = 0.0
		if c.my > 0.2 and _try_window(VAULT_REACH):
			return
		if stance != STAND and _headroom(STAND):
			stance = STAND
		elif stance == STAND:
			if c.my > 0.2 and _try_mantle():
				return
			velocity.y = JUMP_V
			jump_cd = 0.42
			_enter(Move.AIR)
			if not muted:
				match_.sound_at("jump", global_position, self)
	elif move == Move.AIR and c.my > 0.2 and not vault and (_try_window(1.5) or (c.has(Cmd.JUMP) and velocity.y < 4.0 and _try_mantle())):
		return
	# grounded state selection
	if not floor_:
		if move != Move.AIR and move_t > 0.0 and velocity.y < -1.5:
			_enter(Move.AIR)
	elif move != Move.AIR:
		var run := c.has(Cmd.SPRINT) and c.my > 0.55 and stance == STAND and not c.has(Cmd.ADS) and not c.has(Cmd.FIRE) and gun.allows_sprint()
		if run and c.has(Cmd.TAC) and tac_left > 0.15 and move != Move.TAC and gun.state != Arsenal.RELOAD:
			_enter(Move.TAC)
		elif run and move != Move.TAC:
			if move != Move.SPRINT:
				_enter(Move.SPRINT)
		elif not run or (move == Move.TAC and (tac_left <= 0 or not c.has(Cmd.TAC))):
			if c.has(Cmd.MOUNT) and c.has(Cmd.ADS) and wish.length() < 0.2 and (move == Move.MOUNT or _can_mount()):
				if move != Move.MOUNT:
					_enter(Move.MOUNT)
			elif wish.length() > 0.05:
				if move != Move.WALK:
					_enter(Move.WALK)
			elif move != Move.IDLE:
				_enter(Move.IDLE)
	tac_left = clampf(tac_left + (-dt / 2.6 if move == Move.TAC else dt / 5.0), 0, 1)
	if move == Move.TAC:
		ready_t = 0.24
	elif move == Move.SPRINT:
		ready_t = 0.14
	else:
		ready_t = maxf(ready_t - dt, 0)
	_ground_move(wish, dt)


func _ground_move(wish: Vector2, dt: float) -> void:
	var top: float = SPEED[stance]
	match move:
		Move.SPRINT: top = SPRINT_SPEED * (speed_scale if speed_scale > 1 else 1.0)
		Move.TAC: top = TAC_SPEED * (speed_scale if speed_scale > 1 else 1.0)
		Move.MOUNT: top = 0.0
	top *= gun.stats.move * lerpf(1.0, 0.62 if stance == STAND else 0.8, gun.ads)
	if wish.y < 0:
		wish.y *= 0.84
	wish.x *= 0.93
	var dir := Basis(Vector3.UP, yaw) * Vector3(wish.x, 0, -wish.y)
	var goal := dir * top
	var flat := Vector3(velocity.x, 0, velocity.z)
	var on := is_on_floor()
	var rate := (62.0 if goal.length_squared() > flat.length_squared() * 0.5 else 48.0) if on else 13.0
	if on or (goal.length_squared() > 0.01 and not vault):
		flat = flat.move_toward(goal, rate * dt)
	flat += match_.crowd_push(self) * dt
	velocity = Vector3(flat.x, velocity.y - GRAVITY * dt, flat.z)
	move_and_slide()


func _enter(m: Move) -> void:
	move = m
	move_t = 0.0


func _stance_step(dt: float) -> void:
	var h: float = HEIGHT[stance]
	if height != h:
		var rate := 14.0 if vault else (7.0 if stance != FLAT and height > 0.9 else 2.6)
		height = move_toward(height, h, rate * dt)
		_resize()
	eye = remap(height, HEIGHT[1], HEIGHT[0], EYE[1], EYE[0]) if height > HEIGHT[1] else remap(height, HEIGHT[2], HEIGHT[1], EYE[2], EYE[1])


func _resize() -> void:
	_capsule.height = maxf(height, RADIUS * 2 + 0.01)
	_shape.position.y = _capsule.height * 0.5


func _lean_step(c: Cmd, dt: float) -> void:
	var t := 0.0
	if may(MAY_LEAN) and stance != FLAT:
		t = (1.0 if c.has(Cmd.LEAN_R) else 0.0) - (1.0 if c.has(Cmd.LEAN_L) else 0.0)
		if t != 0:
			var p := global_position + Vector3(0, eye, 0)
			var hit := ray(p, p + Basis(Vector3.UP, yaw).x * t * (LEAN + 0.2))
			if hit:
				t *= clampf((p.distance_to(hit.position) - 0.2) / LEAN, 0, 1)
	lean = move_toward(lean, t, 6.5 * dt)


func ray(a: Vector3, b: Vector3) -> Dictionary:
	return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a, b, SOLID))


func _free(at: Vector3, h: float) -> bool:
	var q := PhysicsShapeQueryParameters3D.new()
	var s := CapsuleShape3D.new()
	s.radius = RADIUS - 0.03
	s.height = maxf(h - 0.08, s.radius * 2 + 0.01)
	q.shape = s
	q.transform = Transform3D(Basis(), at + Vector3(0, h * 0.5 + 0.03, 0))
	q.collision_mask = SOLID
	return get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty()


func _headroom(s: int) -> bool:
	return HEIGHT[s] <= height + 0.02 or _free(global_position + Vector3(0, 0.02, 0), HEIGHT[s])


func _try_mantle() -> bool:
	var f := flat_dir()
	var base := global_position
	var wall := ray(base + Vector3(0, 0.45, 0), base + Vector3(0, 0.45, 0) + f * 0.85)
	if not wall:
		wall = ray(base + Vector3(0, 0.95, 0), base + Vector3(0, 0.95, 0) + f * 0.85)
	if not wall or absf(wall.normal.y) > 0.35:
		return false
	var over: Vector3 = Vector3(wall.position.x, base.y + 1.75, wall.position.z) + f * 0.34
	if ray(base + Vector3(0, 1.75, 0), over):
		return false
	var top := ray(over, over - Vector3(0, 1.5, 0))
	if not top or top.normal.y < 0.75:
		return false
	var rise: float = top.position.y - base.y
	if rise < 0.42 or rise > 1.45 or not _free(top.position + Vector3(0, 0.03, 0), HEIGHT[LOW]):
		return false
	mantle_from = base
	mantle_to = top.position + Vector3(0, 0.03, 0)
	_enter(Move.MANTLE)
	velocity = Vector3.ZERO
	if not muted:
		match_.sound_at("mantle", base, self)
	return true


## The window a jump would go through: [index, place just behind it, stance that fits], or nothing.
func window_way(reach: float) -> Array:
	var q: Array = match_.map.window_ahead(global_position, flat_dir(), reach)
	if not q:
		return []
	var sill: Vector3 = q[1]
	var through: Vector3 = q[2]
	var low := LOW if match_.map.windows[q[0]][3] > 1.32 else FLAT
	var chest := Vector3(0, 0.55, 0)
	var to := sill + through * 0.5 + Vector3(0, 0.06, 0)
	if ray(Vector3(global_position.x, sill.y, global_position.z) + chest, sill + through * 0.8 + chest) or not _free(to, HEIGHT[low]):
		return []
	return [q[0], to, low]


## Jumping at a window goes through it, glass or no glass: over the sill and out on the other side.
func _try_window(reach: float) -> bool:
	var q := window_way(reach)
	if not q:
		return false
	vault = 1 + int(q[0])
	stance = q[2]
	mantle_from = global_position
	mantle_to = q[1]
	_enter(Move.MANTLE)
	velocity = Vector3.ZERO
	if not muted:
		match_.sound_at("mantle", global_position, self)
	return true


func _vault_step(dt: float) -> void:
	var way := Vector3(mantle_to.x - mantle_from.x, 0, mantle_to.z - mantle_from.z)
	var far := way.length()
	move_t += dt
	var k := clampf(move_t / clampf(far / 5.6, 0.2, 0.42), 0, 1)
	global_position = Vector3(lerpf(mantle_from.x, mantle_to.x, k), lerpf(mantle_from.y, mantle_to.y, smoothstep(0.05, 0.7, k)), lerpf(mantle_from.z, mantle_to.z, k))
	ready_t = 0.1
	if far * (1.0 - k) < 1.0:  # boots first
		match_.burst(self, vault - 1)
	if k >= 1:
		velocity = way / maxf(far, 0.01) * 5.4 + Vector3(0, 0.4, 0)
		move_and_slide()  # also forgets the floor it stood on before
		_enter(Move.AIR)


func _roll_step(dt: float) -> void:
	var d := Vector3(velocity.x, 0, velocity.z)
	var s := d.length()
	move_t += dt
	stance = LOW
	ready_t = 0.12
	if move_t >= ROLL_TIME:
		vault = 0
		_enter(Move.WALK)
		return
	if s < 0.5:  # something stands in the way: roll along it
		d = flat_dir()
		s = 1.0
	d *= lerpf(6.8, 5.0, move_t / ROLL_TIME) / s
	velocity = Vector3(d.x, velocity.y - GRAVITY * dt, d.z)
	move_and_slide()


func _mantle_step(dt: float) -> void:
	if vault:
		_vault_step(dt)
		return
	var total := 0.24 + 0.16 * (mantle_to.y - mantle_from.y)
	move_t += dt
	var k := clampf(move_t / total, 0, 1)
	var up := smoothstep(0.0, 0.62, k)
	var fwd := smoothstep(0.38, 1.0, k)
	global_position = Vector3(lerpf(mantle_from.x, mantle_to.x, fwd), lerpf(mantle_from.y, mantle_to.y, up), lerpf(mantle_from.z, mantle_to.z, fwd))
	ready_t = 0.1
	if k >= 1:
		if not _free(global_position, HEIGHT[STAND]):
			stance = LOW
		velocity = flat_dir() * 2.5
		_enter(Move.WALK)


## A ledge at chest height with open space above it, or a corner beside the barrel.
func _can_mount() -> bool:
	if stance == FLAT:
		return true
	var f := flat_dir()
	var e := global_position + Vector3(0, eye, 0)
	if ray(e, e + f * 1.1):
		return false
	if ray(e - Vector3(0, 0.42, 0), e - Vector3(0, 0.42, 0) + f * 0.95):
		return true
	var r := Basis(Vector3.UP, yaw).x
	for s: float in [-1.0, 1.0]:
		if ray(e + r * s * 0.5, e + r * s * 0.5 + f * 0.9):
			return true
	return false


# ---------------------------------------------------------------- prediction state

func save_state() -> Array:
	return [global_position, velocity, move, move_t, stance, height, lean, slide_cd, jump_cd, ready_t, tac_left, mantle_from, mantle_to, prev_btn, hp, max_hp, speed_scale, flash, gun.save_state(), vault, jump_want]


func load_state(s: Array) -> void:
	global_position = s[0]
	velocity = s[1]
	move = s[2]
	move_t = s[3]
	stance = s[4]
	height = s[5]
	lean = s[6]
	slide_cd = s[7]
	jump_cd = s[8]
	ready_t = s[9]
	tac_left = s[10]
	mantle_from = s[11]
	mantle_to = s[12]
	prev_btn = s[13]
	hp = s[14]
	max_hp = s[15]
	speed_scale = s[16]
	flash = s[17]
	gun.load_state(s[18])
	vault = s[19]
	jump_want = s[20]
	_resize()


## Hit volumes for a pose: [[part, a, b, radius], ...]. Analytic, so the host can rewind them without moving physics bodies.
static func hit_volumes(pos: Vector3, face: float, h: float, lean_: float) -> Array:
	var side := Basis(Vector3.UP, face).x * lean_ * LEAN * 0.86
	if h < 0.95:
		var f := Vector3(-sin(face), 0, -cos(face))
		return [["head", pos + f * 0.34 + Vector3(0, 0.30, 0), pos + f * 0.36 + Vector3(0, 0.31, 0), 0.15], ["body", pos - f * 0.45 + Vector3(0, 0.2, 0), pos + f * 0.15 + Vector3(0, 0.24, 0), 0.25], ["limb", pos - f * 1.15 + Vector3(0, 0.14, 0), pos - f * 0.5 + Vector3(0, 0.16, 0), 0.19]]
	return [["head", pos + side + Vector3(0, h - 0.17, 0), pos + side + Vector3(0, h - 0.12, 0), 0.135], ["body", pos + side * 0.5 + Vector3(0, h * 0.52, 0), pos + side + Vector3(0, h - 0.42, 0), 0.25], ["limb", pos + Vector3(0, 0.12, 0), pos + side * 0.3 + Vector3(0, h * 0.46, 0), 0.19]]
