class_name PlayerView
extends Node3D
## The local player's eyes: camera, zoom, sway, shake, death and spectator cameras. Owns the viewmodel.

var m: Match
var c: Controls
var cam := Camera3D.new()
var vm := Viewmodel.new()
var field: LightField
var target := 0  ## whom a dead player is watching
var _eye := 1.64
var _lean := 0.0
var _y := 0.0
var _walk := 0.0
var _over := 0.0  ## leaning while going through a window
var _dip := 0.0
var _dipv := 0.0
var _trauma := 0.0
var _pop := 0.0  ## each shot pushes the picture out for a moment
var _jerk := 0.0  ## and tips it, degrees
var _flinch := Vector2.ZERO
var _zoom := 1.0
var _shot := -1
var _dead_t := 0.0
var _dead_at := Vector3.ZERO
var _roll := 0.0
var _sh: Array[Vector4] = [Vector4(), Vector4(), Vector4()]
var _rush := 1.0
var killer := 0


func setup(match_: Match, controls: Controls, f: LightField) -> void:
	m = match_
	c = controls
	field = f
	cam.near = 0.04
	cam.far = 420.0
	add_child(cam)
	cam.add_child(vm)
	cam.make_current()
	if Settings.v.quality == Settings.HIGH:
		cam.attributes = CameraAttributesPractical.new()
		cam.attributes.dof_blur_near_transition = 0.12


## Vertical angle for a horizontal one at 16:9, so wider phones see more instead of less.
## The setting changed while the match stands still.
func refit() -> void:
	cam.fov = vertical(float(Settings.v.fov) * _rush) * _zoom


static func vertical(h: float) -> float:
	return rad_to_deg(2.0 * atan(tan(deg_to_rad(h) * 0.5) * 9.0 / 16.0))


func shake(amount: float) -> void:
	_trauma = minf(_trauma + amount * float(Settings.v.shake), 1.0)


func flinch(from: Vector3) -> void:
	var d := (cam.global_transform.affine_inverse().basis * (from - cam.global_position)).normalized()
	_flinch += Vector2(0.012 + 0.010 * absf(d.z), -d.x * 0.018) * float(Settings.v.shake)


func land(speed: float) -> void:
	_dipv -= clampf(speed * 0.055, 0.12, 0.8)
	vm.land(speed)


func reborn(a: Actor) -> void:
	_y = a.global_position.y
	_eye = a.eye
	_dead_t = 0.0
	target = 0
	_shot = a.gun.shot
	_dip = 0.0
	_dipv = 0.0


func update(dt: float) -> void:
	dt = minf(dt, 0.05)  # below 20 frames a second the springs of camera and weapon would swing higher with every step
	var a := m.me()
	if a == null:
		return
	_trauma = maxf(_trauma - dt * 1.5, 0.0)
	var t := Time.get_ticks_msec() * 0.001
	var sh := _trauma * _trauma
	var jit := Vector3(sin(t * 47.0) + sin(t * 31.0), sin(t * 41.0 + 1.0) + sin(t * 29.0), sin(t * 37.0 + 2.0)) * sh * 0.016
	if a.alive():
		_living(a, dt, jit)
	else:
		_dying(a, dt, jit)
	vm.visible = a.alive() and not c.scoped
	if field:
		var s := field.sample(cam.global_position - Vector3(0, 0.25, 0))
		for i in 3:
			_sh[i] = _sh[i].lerp(s[i], 1.0 - exp(-9.0 * dt))
		vm.light(_sh)


func _living(a: Actor, dt: float, jit: Vector3) -> void:
	var f := Engine.get_physics_interpolation_fraction()
	var p := a.prev_pos.lerp(a.global_position, f) + m.correction
	if a.is_on_floor() and absf(p.y - _y) < 0.7 and a.move != Actor.Move.MANTLE:
		_y = lerpf(_y, p.y, 1.0 - exp(-20.0 * dt))
	else:
		_y = p.y
	_eye = lerpf(_eye, a.eye, 1.0 - exp((-60.0 if a.vault else -26.0) * dt))
	_lean = lerpf(_lean, a.lean, 1.0 - exp(-20.0 * dt))
	# recoil moves the real aim and partly comes back by itself
	if a.gun.shot != _shot:
		if a.gun.shot > _shot and _shot >= 0:
			c.recoil(a.gun.recoil())
			vm.kick()
			var k_: float = a.gun.stats.get("kick", 1.0)
			shake(0.07 * k_)
			k_ = minf(k_, 2.0) * float(Settings.v.shake)
			_pop = minf(_pop + 0.014 * k_, 0.05)
			_jerk += randf_range(0.3, 0.6) * (1.0 if a.gun.shot % 2 else -1.0) * k_
		_shot = a.gun.shot
	c.frame(dt, a, m, cam)
	_dipv += (-_dip * 190.0 - _dipv * 17.0) * dt
	_dip += _dipv * dt
	_flinch *= exp(-11.0 * dt)
	_pop *= exp(-16.0 * dt)
	_jerk *= exp(-15.0 * dt)
	var speed := Vector2(a.velocity.x, a.velocity.z).length()
	var on := a.move in [Actor.Move.WALK, Actor.Move.SPRINT, Actor.Move.TAC]
	_walk += dt * (5.6 + speed * 0.95) if on else 0.0
	var bob: float = (clampf(speed / 6.5, 0.0, 1.2) if on else 0.0) * (1.0 - 0.75 * a.gun.ads) * float(Settings.v.shake)
	_roll = lerpf(_roll, _lean * 7.0 + (2.8 if a.move == Actor.Move.SLIDE else 0.0), 1.0 - exp(-12.0 * dt))
	# out of a window: over the shoulder and back on the feet. With camera shake turned off only the eye goes down and up.
	var k := clampf((a.move_t + f / 60.0) / Actor.ROLL_TIME, 0.0, 1.0) if a.move == Actor.Move.ROLL else 0.0
	var turn := smoothstep(0.0, 1.0, k) if Settings.v.shake > 0.05 else 0.0
	_over = lerpf(_over, 1.0 if a.vault and a.move != Actor.Move.ROLL else 0.0, 1.0 - exp(-14.0 * dt))
	var basis_ := Basis.from_euler(Vector3(c.pitch * (1.0 - sin(PI * k)) + _flinch.x + jit.x - 0.12 * _over, c.yaw + _flinch.y + jit.y, 0)) * Basis(Vector3.RIGHT, -TAU * turn) * Basis(Vector3.FORWARD, 0.16 * _over * float(Settings.v.shake))
	cam.global_position = Vector3(p.x, _y + _eye + _dip - 0.42 * sin(PI * k), p.z) + Basis(Vector3.UP, c.yaw).x * _lean * Actor.LEAN - Vector3(0, absf(_lean) * 0.06, 0) + basis_ * Vector3(sin(_walk * 0.5) * 0.014, -absf(sin(_walk * 0.5)) * 0.020, 0) * bob
	cam.global_basis = basis_ * Basis(Vector3.FORWARD, deg_to_rad(_roll + _jerk) + jit.z * 0.7 + sin(_walk * 0.5) * 0.0035 * bob)
	var ads := smoothstep(0.0, 1.0, a.gun.ads)
	_zoom = lerpf(1.0, a.gun.stats.zoom, ads)
	_rush = lerpf(_rush, 1.07 if a.move == Actor.Move.TAC else (1.035 if a.move == Actor.Move.SPRINT else (1.06 if a.move == Actor.Move.SLIDE else 1.0)), 1.0 - exp(-7.0 * dt))
	cam.fov = vertical(float(Settings.v.fov) * _rush) * _zoom * (1.0 + _pop)
	c.scoped = a.gun.stats.get("scope", 0.0) > 0.0 and a.gun.ads > 0.86 and a.gun.item().get("att", {}).get("optic", "") == "scope"
	c.zoom = _zoom
	if cam.attributes:
		# focus stays on the target; only what is close to the eye goes soft while aiming
		var on_: bool = Settings.v.dof and ads > 0.4 and not c.scoped
		cam.attributes.dof_blur_near_enabled = on_
		cam.attributes.dof_blur_near_distance = 0.34
		cam.attributes.dof_blur_amount = 0.07 * ads
	vm.update(dt, Vector2(c.yaw, c.pitch), speed)
	_dead_at = cam.global_position
	_dead_t = 0.0


func _dying(a: Actor, dt: float, jit: Vector3) -> void:
	_dead_t += dt
	c.scoped = false
	c.zoom = 1.0
	cam.fov = lerpf(cam.fov, vertical(70.0), 1.0 - exp(-8.0 * dt))
	var watch: Actor = null
	if _dead_t > 3.2 and not m.mode.can_respawn(a):
		watch = _watched(a)
	if watch:
		var p := watch.prev_pos.lerp(watch.global_position, Engine.get_physics_interpolation_fraction()) + Vector3(0, watch.eye, 0)
		var b := Basis.from_euler(Vector3(clampf(watch.pitch * 0.6, -0.6, 0.5) - 0.10, watch.yaw, 0))
		var from := p + Vector3(0, 0.12, 0)
		var want := from + b * Vector3(0.45, 0.25, 2.3)
		var hit := watch.ray(from, want)
		if hit:
			want = hit.position + (from - want).normalized() * 0.2
		cam.global_position = cam.global_position.lerp(want, 1.0 - exp(-14.0 * dt)) if cam.global_position.distance_to(want) < 6.0 else want
		cam.global_basis = Basis(cam.global_basis.get_rotation_quaternion().slerp(b.get_rotation_quaternion(), 1.0 - exp(-10.0 * dt)))
		return
	# fall back from the body, then turn to whoever did it
	var body := a.global_position + Vector3(0, 0.5, 0)
	var back := Basis(Vector3.UP, c.yaw) * Vector3(0, 0, 1)
	var want := body + back * 2.3 + Vector3(0, 1.5, 0)
	var hit := a.ray(body + Vector3(0, 0.6, 0), want)
	if hit:
		want = hit.position - back * 0.25
	cam.global_position = cam.global_position.lerp(want, 1.0 - exp(-4.0 * dt))
	var look := body
	var k: Actor = m.actors.get(killer)
	if k and k != a and _dead_t > 0.9:
		look = k.global_position + Vector3(0, 1.3, 0)
	if cam.global_position.distance_to(look) > 0.3:
		var q := Basis.looking_at(look - cam.global_position).get_rotation_quaternion()
		cam.global_basis = Basis(cam.global_basis.get_rotation_quaternion().slerp(q, 1.0 - exp(-5.0 * dt))) * Basis.from_euler(jit * 0.3)


func _watched(a: Actor) -> Actor:
	var w: Actor = m.actors.get(target)
	if w and w.alive() and w != a:
		return w
	for id: int in m.actors:
		var o := m.actors[id]
		if o != a and o.alive() and (a.team == 0 or o.team == a.team):
			target = id
			return o
	return null


func next_target(step: int) -> void:
	var a := m.me()
	var ids: Array = m.actors.keys().filter(func(id: int) -> bool: return m.actors[id] != a and m.actors[id].alive() and (a.team == 0 or m.actors[id].team == a.team))
	if ids:
		target = ids[posmod(ids.find(target) + step, ids.size())]
