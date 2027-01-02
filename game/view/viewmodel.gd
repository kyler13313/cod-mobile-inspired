class_name Viewmodel
extends Node3D
## First-person hands and weapon. Everything is procedural: springs carry the weight, a solver puts both hands where the action needs them.
## Lives under the camera; reads an Actor and never writes to it.

const LAYER := 4
## Resting place of the weapon's grip, by class: [hip position, hip turn in degrees (pitch, yaw, roll), eye relief when aiming]
const HOLD := {
	"ar": [Vector3(0.122, -0.166, -0.300), Vector3(1.5, 3.0, -2.0), 0.155],
	"smg": [Vector3(0.112, -0.158, -0.310), Vector3(1.5, 3.5, -2.0), 0.165],
	"shotgun": [Vector3(0.120, -0.168, -0.310), Vector3(1.0, 3.0, -2.0), 0.160],
	"sniper": [Vector3(0.128, -0.176, -0.310), Vector3(1.0, 3.0, -3.0), 0.140],
	"marksman": [Vector3(0.124, -0.172, -0.305), Vector3(1.0, 3.0, -2.5), 0.150],
	"lmg": [Vector3(0.130, -0.186, -0.310), Vector3(1.5, 3.5, -3.0), 0.170],
	"pistol": [Vector3(0.085, -0.135, -0.400), Vector3(1.0, 2.5, -1.0), 0.370],
	"launcher": [Vector3(0.120, -0.060, -0.260), Vector3(1.0, 2.0, -2.0), 0.150],
	"wonder": [Vector3(0.120, -0.165, -0.310), Vector3(1.0, 3.0, -2.0), 0.180],
}
const SHOULDER := Vector3(0.0, -0.175, 0.075)  ## point between the shoulders, from the eye

var a: Actor
var model: Node3D
var rig: Rig
var arms: Node3D
var weapon: Node3D
var sockets := {}
var key := ""
var knife: Node3D
var nade: Node3D
var view_fov := 58.0
var recoil_gain := 1.0

var _hold := Transform3D()  ## weapon relative to the eye
var _sight := Vector3.ZERO
var _pos := Vector3.ZERO  ## springs
var _vel := Vector3.ZERO
var _rot := Vector3.ZERO
var _rvel := Vector3.ZERO
var _sway := Vector2.ZERO
var _last := Vector2.ZERO
var _walk := 0.0
var _bob := 0.0
var _run := 0.0
var _tac := 0.0
var _slide := 0.0
var _air := 0.0
var _down := 0.0
var _bolt := 0.0
var _shot_t := 9.0
var _mats := {}
var _rest := {}  ## node -> transform as exported
var _left := Transform3D()
var _right := Transform3D()
var _first := true


func setup(actor: Actor, faction: String) -> void:
	a = actor
	for c in get_children():
		c.queue_free()
	arms = Node3D.new()
	add_child(arms)
	model = Models.soldier(faction + "_arms", Settings.v.quality == 0)
	_shade(model, "arms_view")
	arms.add_child(model)
	rig = Rig.new(model.find_children("*", "Skeleton3D", true, false)[0])
	rig.slack = 0.3  # the shoulders are never seen
	var neck := rig.sk.get_bone_global_rest(rig.sk.find_bone("upperarm_l")).origin.lerp(rig.sk.get_bone_global_rest(rig.sk.find_bone("upperarm_r")).origin, 0.5)
	var into := _local(rig.sk, model)
	model.transform = Transform3D(Basis(Vector3.UP, PI), Vector3.ZERO) * Transform3D(Basis(), -(into * neck))
	arms.position = SHOULDER
	knife = Models.gear("knife", true)
	knife.visible = false
	add_child(knife)
	key = ""
	_first = true


## Transform of a node relative to one of its ancestors.
static func _local(n: Node3D, top: Node) -> Transform3D:
	var t := Transform3D()
	var c: Node = n
	while c != top and c is Node3D:
		t = (c as Node3D).transform * t
		c = c.get_parent()
	return t


func _shade(n: Node, shader: String) -> void:
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false) + ([n] if n is MeshInstance3D else []):
		var m := mi.material_override as ShaderMaterial
		if m:
			if shader and m.shader != load("res://shaders/%s.gdshader" % shader):
				m = m.duplicate()
				m.shader = load("res://shaders/%s.gdshader" % shader)
				mi.material_override = m
			m.set_shader_parameter("view_fov", view_fov)
			_mats[m] = true
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.layers = LAYER
		mi.extra_cull_margin = 4.0
		mi.ignore_occlusion_culling = true


func _dress_weapon() -> void:
	var it: Dictionary = a.gun.item()
	var k := "%s|%s|%s" % [it.get("id", ""), it.get("att", {}), it.get("camo", "")]
	if k == key:
		return
	key = k
	if weapon:
		weapon.queue_free()
		weapon = null
	sockets = {}
	_rest = {}
	if it.is_empty() or it.id == "knife":
		return
	weapon = Models.weapon(it.id, it.att, it.camo, 0)
	add_child(weapon)
	_shade(weapon, "")
	for s: Node3D in weapon.find_children("*", "Node3D", true, false):
		var n := String(s.name)
		if n.begins_with("s_"):
			sockets[n] = _local(s, weapon).origin
		elif n in ["mag", "bolt", "body", "lens"]:
			_rest[n] = s
			s.set_meta("rest", s.transform)
	_sight = sockets.get("s_sight", Vector3(0, 0.1, 0.05))
	if it.att.has("optic") and sockets.has("s_optic"):
		_sight = Vector3(0, sockets.s_optic.y + float(Data.attachments[it.att.optic].sight) * 0.001, sockets.s_optic.z + 0.02)
	_bolt = 0.0


func socket(n: String) -> Vector3:
	return sockets.get(n, Vector3.ZERO)


## World position of the muzzle as it appears on screen, for flashes and tracers.
func muzzle(cam: Camera3D) -> Vector3:
	if weapon == null:
		return cam.global_position - cam.global_basis.z * 0.5
	var p := (transform * weapon.transform) * socket("s_muzzle")
	# the weapon is drawn with its own field of view; find the world point that lands on the same pixel
	var k := tan(deg_to_rad(cam.fov) * 0.5) / tan(deg_to_rad(view_fov) * 0.5)
	return cam.global_transform * Vector3(p.x * k, p.y * k, p.z)


func eject_point(cam: Camera3D) -> Vector3:
	if weapon == null:
		return cam.global_position
	var p := (transform * weapon.transform) * socket("s_eject")
	var k := tan(deg_to_rad(cam.fov) * 0.5) / tan(deg_to_rad(view_fov) * 0.5)
	return cam.global_transform * Vector3(p.x * k, p.y * k, p.z)


func kick() -> void:
	var s := a.gun.stats
	var k: float = s.get("kick", 1.0) * recoil_gain
	var ads: float = a.gun.ads
	_vel += Vector3(randf_range(-0.05, 0.05), 0.10 * (1.0 - ads), 1.05 - 0.35 * ads) * k
	_rvel += Vector3(lerpf(2.3, 0.75, ads), randf_range(-0.5, 0.5) * lerpf(1.0, 0.4, ads), randf_range(-1.4, 1.4) * lerpf(1.0, 0.6, ads)) * k
	_shot_t = 0.0
	_bolt = 1.0


func land(speed: float) -> void:
	_vel += Vector3(0, -clampf(speed * 0.06, 0.1, 0.7), 0)
	_rvel += Vector3(-clampf(speed * 0.18, 0.2, 1.6), 0, 0)


static func _bump(t: float, at: float, w: float) -> float:
	return exp(-pow((t - at) / w, 2.0))


static func _ease(a_: float, b: float, t: float) -> float:
	return smoothstep(a_, b, t)


func update(dt: float, aim: Vector2, grounded_speed: float) -> void:
	if a == null or rig == null:
		return
	dt = minf(dt, 0.05)
	_dress_weapon()
	var g := a.gun
	var s := g.stats
	var ads := smoothstep(0.0, 1.0, g.ads)
	_shot_t += dt
	# ------------------------------------------------ inertia
	var look := Vector2(angle_difference(_last.x, aim.x), aim.y - _last.y) / maxf(dt, 0.001)
	_last = aim
	if _first:
		look = Vector2.ZERO
	_sway = _sway.lerp(look.limit_length(7.0), 1.0 - exp(-14.0 * dt))
	var moving := clampf(grounded_speed / 4.8, 0.0, 1.7)
	_bob = lerpf(_bob, moving if a.move in [Actor.Move.WALK, Actor.Move.SPRINT, Actor.Move.TAC] else 0.0, 1.0 - exp(-9.0 * dt))
	_walk += dt * (5.6 + 1.9 * moving) * (1.0 if moving > 0.05 else 0.3)
	var to := func(v: float, goal: bool, rate: float) -> float: return move_toward(v, 1.0 if goal else 0.0, dt * rate)
	_run = to.call(_run, a.move == Actor.Move.SPRINT and not g.busy(), 6.0)
	_tac = to.call(_tac, a.move == Actor.Move.TAC, 6.0)
	_slide = to.call(_slide, a.move == Actor.Move.SLIDE, 7.0)
	_air = to.call(_air, a.move == Actor.Move.AIR, 5.0)
	_down = to.call(_down, a.move in [Actor.Move.MANTLE, Actor.Move.ROLL], 9.0)
	_bolt = move_toward(_bolt, 0.0, dt / clampf(s.interval * 0.62, 0.05, 0.11))
	_pos += _vel * dt
	_rot += _rvel * dt
	_vel += (-_pos * 260.0 - _vel * 23.0) * dt
	_rvel += (-_rot * 210.0 - _rvel * 19.0) * dt
	_pos = _pos.limit_length(0.12)
	_rot = _rot.limit_length(0.5)
	# ------------------------------------------------ resting, aiming, running
	var cls: String = s.get("class", "ar")
	var h: Array = HOLD.get(cls, HOLD.ar)
	var p: Vector3 = h[0]
	var r: Vector3 = h[1]
	var calm := 1.0 - 0.88 * ads
	var breathe := Vector2(sin(Time.get_ticks_msec() * 0.0011), sin(Time.get_ticks_msec() * 0.0017))
	p += Vector3(breathe.x * 0.0012, breathe.y * 0.0022, 0) * calm
	p += Vector3(sin(_walk) * 0.0105, -absf(cos(_walk)) * 0.011 + 0.005, 0) * _bob * calm
	r += Vector3(cos(_walk * 2.0) * 0.5, sin(_walk) * 1.1, sin(_walk) * 1.4) * _bob * calm
	if a.stance == Actor.LOW:
		p += Vector3(-0.012, 0.010, 0.010) * calm
		r += Vector3(0, 0, 4.0) * calm
	elif a.stance == Actor.FLAT:
		p += Vector3(-0.02, 0.018, 0.015) * calm
	if a.lean != 0.0:
		r.z -= a.lean * 5.0 * calm
	var goal := Vector3(-_sight.x, -_sight.y, -float(h[2]) - _sight.z)
	p = p.lerp(goal, ads)
	p += Vector3(0, -0.018, 0.012) * sin(ads * PI) * 0.8  # the sight rises in an arc
	r = r.lerp(Vector3.ZERO, ads)
	r.z += sin(ads * PI) * -5.0
	# weapon lags behind the view
	p += Vector3(_sway.x * 0.0052, -_sway.y * 0.0042, 0) * lerpf(1.0, 0.12, ads)
	r += Vector3(-_sway.y * 1.1, _sway.x * 1.3, -_sway.x * 1.8) * lerpf(1.0, 0.10, ads)
	var run := smoothstep(0.0, 1.0, _run) * (1.0 - _tac)
	var long := 1.0 if cls != "pistol" else 0.0
	p = p.lerp(Vector3(0.055 + 0.02 * long, -0.150, -0.285) + Vector3(sin(_walk) * 0.020, -absf(cos(_walk)) * 0.018, sin(_walk) * 0.010), run)
	r = r.lerp(Vector3(-16.0 + cos(_walk * 2.0) * 1.6, 34.0 * long + 12.0 + sin(_walk) * 3.0, 9.0 + sin(_walk) * 3.0), run)
	var tac := smoothstep(0.0, 1.0, _tac)
	p = p.lerp(Vector3(0.150, -0.125, -0.300) + Vector3(sin(_walk) * 0.020, -absf(cos(_walk)) * 0.024, 0), tac)
	r = r.lerp(Vector3(52.0 + cos(_walk * 2.0) * 3.0, 8.0, 12.0 + sin(_walk) * 4.0), tac)
	var sl := smoothstep(0.0, 1.0, _slide) * (1.0 - ads)
	p += Vector3(-0.030, 0.010, 0.020) * sl
	r += Vector3(3.0, 0, -16.0) * sl
	p.y += 0.012 * smoothstep(0.0, 1.0, _air) * (1.0 - ads)
	r.x += 2.5 * smoothstep(0.0, 1.0, _air) * (1.0 - ads)
	p += Vector3(0.03, -0.20, 0.03) * smoothstep(0.0, 1.0, _down)
	r.x -= 22.0 * smoothstep(0.0, 1.0, _down)
	# ------------------------------------------------ actions
	var t := g.phase()
	var left := _support(cls)
	var lpose := ["support", "", 1.0]
	var right := rig.hand_on(1, Vector3(0.016, -0.036, 0.004) + socket("s_grip_r"), Vector3(-0.22, -0.05, -1.0), Vector3(0.05, 1.0, 0.18), 0.082, 0.026)
	var rpose := ["grip", "", 1.0]
	if cls == "pistol":
		lpose = ["cup", "", 1.0]
	elif g.item().get("att", {}).has("under"):
		lpose = ["vgrip", "", 1.0]
	_restore()
	match g.state:
		Arsenal.RAISE:
			var k := 1.0 - _ease(0.0, 1.0, t)
			p += Vector3(0.02, -0.22, 0.03) * k * k
			r += Vector3(-38.0, 10.0, 12.0) * k * k
		Arsenal.LOWER:
			var k := _ease(0.0, 1.0, t)
			p += Vector3(0.02, -0.24, 0.02) * k
			r += Vector3(-34.0, 8.0, 10.0) * k
		Arsenal.RELOAD:
			var q := _reload(t, s, g.item().get("ammo", 0) <= 0, left, right)
			p += q[0]
			r += q[1]
			left = q[2]
			lpose = q[3]
			right = q[4]
			rpose = q[5]
		Arsenal.INSPECT:
			var k := _ease(0.0, 0.12, t) * (1.0 - _ease(0.88, 1.0, t))
			var turn := _ease(0.40, 0.56, t)
			p += Vector3(-0.055, 0.035, 0.030) * k
			r += Vector3(lerpf(12.0, 8.0, turn), lerpf(38.0, -52.0, turn), lerpf(28.0, -38.0, turn)) * k
			if turn > 0.02 and turn < 0.98 or t > 0.5:
				pass
		Arsenal.MELEE:
			var k := _bump(t, 0.24, 0.16)
			var back := _bump(t, 0.06, 0.07)
			p += Vector3(-0.15 * k + 0.05 * back, 0.05 * k, -0.15 * k + 0.05 * back)
			r += Vector3(8.0 * k, 62.0 * k - 12.0 * back, 48.0 * k)
		Arsenal.THROW:
			var k := _ease(0.0, 0.18, t) * (1.0 - _ease(0.78, 1.0, t))
			p += Vector3(0.045, -0.070, 0.035) * k
			r += Vector3(-8.0, -14.0, -18.0) * k
	# pump and bolt actions are worked by hand between shots
	var since := _shot_t
	if g.state == Arsenal.READY and s.fire == "pump" and since < s.interval:
		var k := _bump(since / s.interval, 0.52, 0.16)
		left.origin += Vector3(0, 0, 0.085) * k
		_slide_part("bolt", Vector3(0, 0, 0.085) * k)
		r += Vector3(3.0, 0, -7.0) * k
		p += Vector3(0, -0.006, 0.010) * k
	elif g.state == Arsenal.READY and s.fire == "bolt" and since < s.interval:
		var u: float = since / s.interval
		var k := _ease(0.16, 0.30, u) * (1.0 - _ease(0.78, 0.94, u))
		var pull := _ease(0.34, 0.46, u) * (1.0 - _ease(0.58, 0.70, u))
		var at := rig.hand_on(1, socket("s_bolt") + Vector3(0.012, 0.0, 0.012 + 0.075 * pull), Vector3(-0.5, 0.35, -0.8), Vector3(0.1, 1.0, 0.2), 0.115, 0.018)
		right = _mix(right, at, k)
		rpose = ["pinch", "grip", k]
		_slide_part("bolt", Vector3(0, 0, 0.075) * pull)
		p += Vector3(0.0, -0.012, 0.02) * k
		r += Vector3(2.0, 0, 9.0) * k
	elif s.fire in ["auto", "semi"] and cls != "launcher" and s.style != "revolver":
		_slide_part("bolt", Vector3(0, 0, 0.030 if cls == "pistol" else 0.022) * _bolt)
	# ------------------------------------------------ place the weapon
	var hold := Transform3D(Basis.from_euler(Vector3(deg_to_rad(r.x), deg_to_rad(r.y), deg_to_rad(r.z))), p)
	# recoil turns around the shoulder rather than the grip
	var k_ := Transform3D(Basis.from_euler(_rot), _pos)
	var stock := Vector3(0, 0.05, 0.22) if cls != "pistol" else Vector3(0, -0.02, 0.06)
	hold = hold * Transform3D(Basis(), stock) * k_ * Transform3D(Basis(), -stock)
	_hold = hold
	if weapon:
		weapon.transform = hold
	# ------------------------------------------------ hands
	var world_left := hold * left
	var world_right := hold * right
	knife.visible = false
	if weapon == null:
		# bare knife: right hand leads, left hand guards
		var k := _bump(t, 0.28, 0.17) if g.state == Arsenal.MELEE else 0.0
		var at := Vector3(0.13 - 0.22 * k, -0.15 + 0.09 * k, -0.33 - 0.14 * k) + _pos
		world_right = rig.hand_on(1, at, Vector3(-0.35 - 0.5 * k, 0.28, -0.85), Vector3(-0.55, 0.75, 0.1), 0.08, 0.02)
		rpose = ["vgrip", "", 1.0]
		world_left = rig.hand_on(0, Vector3(-0.13, -0.19, -0.27), Vector3(0.25, 0.45, -0.85), Vector3(0.6, 0.7, 0.2), 0.08, 0.02)
		lpose = ["ball", "", 1.0]
		knife.visible = true
		knife.transform = Transform3D(Basis.from_euler(Vector3(0.45, 0.35 + 1.0 * k, -0.5)), at)
	elif tac > 0.0:
		world_left = _mix(world_left, rig.hand_on(0, Vector3(-0.19, -0.20 + sin(_walk) * 0.05, -0.20 - sin(_walk) * 0.10), Vector3(0.3, 0.35, -0.9), Vector3(0.5, 0.8, 0.1), 0.08, 0.02), tac)
		lpose = ["ball", "support", tac]
	if g.state == Arsenal.THROW:
		world_left = _throw_hand(t, world_left)
		lpose = ["ball", "", 1.0] if t < 0.52 else ["open", "", 1.0]
		_show_nade(t < 0.5, world_left)
	else:
		_show_nade(false, world_left)
	if a.move == Actor.Move.MANTLE:
		var k := smoothstep(0.0, 1.0, _down)
		world_left = _mix(world_left, rig.hand_on(0, Vector3(-0.14, -0.13 - 0.05 * sin(a.move_t * 9.0), -0.36), Vector3(0.1, -0.15, -1.0), Vector3(1.0, 0.1, 0.0), 0.08, 0.02), k)
		lpose = ["open", "support", k]
	var inv := (arms.transform * model.transform * _local(rig.sk, model)).affine_inverse()
	var ease_ := 1.0 if _first else 1.0 - exp(-34.0 * dt)
	_left = _mix(_left, hold.affine_inverse() * world_left, ease_)
	_right = _mix(_right, hold.affine_inverse() * world_right, ease_)
	rig.reach(0, _into(inv, hold * _left), inv.basis * Vector3(-0.75, -0.85, 0.15))
	rig.reach(1, _into(inv, hold * _right), inv.basis * Vector3(0.70, -0.90, 0.20))
	rig.fingers(0, lpose[0], lpose[1], lpose[2])
	rig.fingers(1, rpose[0], rpose[1], rpose[2])
	_first = false


static func _into(inv: Transform3D, t: Transform3D) -> Transform3D:
	return Transform3D((inv.basis * t.basis).orthonormalized(), inv * t.origin)


static func _mix(x: Transform3D, y: Transform3D, k: float) -> Transform3D:
	if k >= 1.0:
		return y
	return Transform3D(Basis(x.basis.get_rotation_quaternion().slerp(y.basis.get_rotation_quaternion(), k)), x.origin.lerp(y.origin, k))


func _support(cls: String) -> Transform3D:
	var g := socket("s_grip_l")
	if cls == "pistol":
		return rig.hand_on(0, g + Vector3(-0.022, -0.012, -0.012), Vector3(0.42, 0.02, -0.9), Vector3(-0.15, 1.0, -0.1), 0.086, 0.026)
	var under: String = a.gun.item().get("att", {}).get("under", "")
	if under == "vgrip":
		return rig.hand_on(0, socket("s_under") + Vector3(-0.014, -0.055, 0.0), Vector3(0.35, 0.0, -0.95), Vector3(0.0, 1.0, 0.1), 0.082, 0.026)
	if under == "agrip":
		g = socket("s_under") + Vector3(0, -0.012, 0.0)
	return rig.hand_on(0, g + Vector3(-0.006, -0.030, 0.0), Vector3(0.52, 0.22, -0.84), Vector3(-0.72, 0.52, -0.42), 0.082, 0.024)


func _restore() -> void:
	for n: String in _rest:
		_rest[n].transform = _rest[n].get_meta("rest")
		_rest[n].visible = true


func _slide_part(n: String, by: Vector3) -> void:
	if _rest.has(n):
		_rest[n].transform = Transform3D(Basis(), by) * (_rest[n].get_meta("rest") as Transform3D)


## One reload, as a function of time. Returns [position, rotation, left hand, its pose, right hand, its pose], all relative to the weapon.
func _reload(t: float, s: Dictionary, empty: bool, left: Transform3D, right: Transform3D) -> Array:
	var style: String = s.style
	var mag := socket("s_mag")
	var tilt := Vector3(9.0, 7.0, -24.0)
	var out := Vector3(0.0, -0.20, 0.03)  # direction in which the magazine leaves
	var turn := Vector3(-34.0, 0.0, 0.0)
	var grab := rig.hand_on(0, mag + Vector3(-0.004, -0.030, 0.006), Vector3(0.42, 0.55, -0.72), Vector3(-0.35, 0.75, 0.55), 0.090, 0.022)
	var pouch := Transform3D(rig.hand_basis(0, Vector3(0.5, -0.1, -0.85), Vector3(0.1, 0.9, 0.3)), Vector3(-0.15, -0.36, 0.12))
	var hand_pose := "mag"
	var times := [0.06, 0.20, 0.30, 0.46, 0.58, 0.64, 0.72, 0.80, 0.88, 1.0] if empty else [0.07, 0.24, 0.35, 0.54, 0.70, 0.76, 2.0, 2.0, 2.0, 1.0]
	match style:
		"shell":
			# one shell per cycle: up from the belt, into the port
			var port := rig.hand_on(0, mag + Vector3(0.0, -0.022, 0.03), Vector3(0.25, 0.72, -0.62), Vector3(-0.3, 0.6, 0.7), 0.115, 0.012)
			var k := _ease(0.0, 0.45, t) * (1.0 - _ease(0.72, 1.0, t))
			var push := _bump(t, 0.60, 0.09)
			port.origin += Vector3(0, 0.0, -0.022) * push
			var low := Transform3D(port.basis, port.origin + Vector3(-0.09, -0.15, 0.10))
			return [Vector3(-0.02, 0.035, 0.03) + Vector3(0, 0.006, 0) * push, Vector3(14.0, 10.0, -30.0), _mix(low, port, k), ["pinch", "", 1.0], right, ["grip", "", 1.0]]
		"bullpup":
			out = Vector3(0, -0.20, 0.06)
			tilt = Vector3(16.0, 14.0, -20.0)
			pouch.origin = Vector3(-0.13, -0.32, 0.20)
		"helix":
			out = Vector3(0, -0.10, 0.20)
			turn = Vector3(-10.0, 0, 0)
			tilt = Vector3(18.0, 10.0, -14.0)
		"belt":
			out = Vector3(-0.17, -0.10, 0.0)
			turn = Vector3(0, 0, 24.0)
			tilt = Vector3(10.0, 4.0, -20.0)
		"revolver":
			out = Vector3(-0.045, -0.006, 0.0)
			turn = Vector3(0, 0, 60.0)
			tilt = Vector3(24.0, 8.0, -14.0)
			hand_pose = "pinch"
		"launcher":
			out = Vector3(-0.02, 0.0, -0.34)
			turn = Vector3.ZERO
			tilt = Vector3(18.0, 20.0, -10.0)
			grab = rig.hand_on(0, socket("s_muzzle") + Vector3(-0.03, -0.03, -0.10), Vector3(0.8, 0.3, -0.5), Vector3(-0.3, 0.9, 0.1), 0.09, 0.05)
			pouch.origin = Vector3(-0.24, -0.30, -0.10)
			hand_pose = "ball"
		"cell":
			out = Vector3(-0.15, -0.05, 0.0)
			turn = Vector3(0, 0, 30.0)
		"pistol":
			tilt = Vector3(14.0, 10.0, -18.0)
			out = Vector3(0, -0.20, 0.02)
			pouch.origin = Vector3(-0.10, -0.30, 0.14)
	var k := _ease(0.0, times[0] + 0.06, t) * (1.0 - _ease(0.86, 1.0, t))
	var p := Vector3(-0.020, 0.030, 0.020) * k
	var r := tilt * k
	var hand := left
	var pose := [hand_pose, "support", 1.0]
	# magazine: 0 seated, 1 out in the hand, hidden while the hand is at the pouch
	var gone := 0.0
	var vis := true
	if t < times[1]:
		hand = _mix(left, grab, _ease(times[0], times[1], t))
		pose[2] = _ease(times[0], times[1], t)
	elif t < times[3]:
		gone = _ease(times[1], times[2], t)
		var drop := Transform3D(Basis.from_euler(Vector3(deg_to_rad(turn.x), deg_to_rad(turn.y), deg_to_rad(turn.z)) * gone), out * gone)
		hand = _mix(drop * grab, pouch, _ease(times[2] - 0.02, times[3], t))
		vis = t < (times[2] + times[3]) * 0.5
		if style == "revolver":
			vis = true
			hand = grab
	elif t < times[5]:
		var k2 := _ease(times[3], times[4], t)
		gone = 1.0 - _ease(times[4] - 0.05, times[5], t)
		var drop := Transform3D(Basis.from_euler(Vector3(deg_to_rad(turn.x), deg_to_rad(turn.y), deg_to_rad(turn.z)) * gone), out * gone)
		hand = _mix(pouch, drop * grab, k2)
		if style == "revolver":
			hand = _mix(pouch, grab, k2)
	else:
		var tail := _ease(times[5], times[5] + 0.14, t)
		hand = _mix(grab, left, tail)
		pose = ["support", hand_pose, tail]
	p += Vector3(0, 0.010, 0) * _bump(t, times[5], 0.025) + Vector3(0, -0.008, 0) * _bump(t, times[1] + 0.03, 0.03)
	r += Vector3(2.5, 0, 2.0) * _bump(t, times[5], 0.03)
	if _rest.has("mag"):
		var m: Node3D = _rest.mag
		m.visible = vis
		var held := Transform3D()
		if gone > 0.0:
			if style == "revolver":
				held = Transform3D(Basis(), out * gone)
			else:
				# the magazine rides in the hand once it is out
				held = hand * grab.affine_inverse() if t < times[3] or t >= times[3] else Transform3D()
		m.transform = held * (m.get_meta("rest") as Transform3D)
	if empty and times[6] < 1.5:
		# charge the action
		var b := socket("s_bolt")
		var reach := _ease(times[5] + 0.01, times[6], t) * (1.0 - _ease(times[8], 1.0, t))
		var pull := _ease(times[6], times[7], t) * (1.0 - _ease(times[7] + 0.005, times[7] + 0.03, t))
		if s.get("class", "") == "pistol":
			var at := rig.hand_on(0, b + Vector3(0.0, 0.030, 0.020 + 0.03 * pull), Vector3(0.75, 0.1, -0.5), Vector3(-0.5, -0.1, -0.8), 0.085, 0.020)
			hand = _mix(hand, at, reach)
			_slide_part("bolt", Vector3(0, 0, 0.030) * maxf(pull, 1.0 - _ease(times[7], times[7] + 0.02, t)))
		elif style not in ["revolver", "launcher"]:
			var side := signf(b.x) if absf(b.x) > 0.005 else -1.0
			if side < 0:
				var at := rig.hand_on(0, b + Vector3(-0.012, 0.0, 0.055 * pull), Vector3(0.72, 0.28, -0.55), Vector3(-0.2, 0.9, 0.3), 0.10, 0.02)
				hand = _mix(hand, at, reach)
			else:
				var at := rig.hand_on(1, b + Vector3(0.012, 0.0, 0.055 * pull), Vector3(-0.5, 0.35, -0.8), Vector3(0.1, 1.0, 0.2), 0.110, 0.02)
				right = _mix(right, at, reach)
				_slide_part("bolt", Vector3(0, 0, 0.055) * pull)
				return [p, r, hand, pose, right, ["pinch", "grip", reach]]
			_slide_part("bolt", Vector3(0, 0, 0.055) * pull)
		pose = ["pinch", pose[0], reach]
		r += Vector3(0, 0, -6.0) * reach + Vector3(-2.0, 0, 0) * pull
	return [p, r, hand, pose, right, ["grip", "", 1.0]]


func _throw_hand(t: float, rest: Transform3D) -> Transform3D:
	var low := rig.hand_on(0, Vector3(-0.17, -0.30, -0.16), Vector3(0.2, 0.3, -0.9), Vector3(0.6, 0.7, 0.1), 0.08, 0.03)
	var back := rig.hand_on(0, Vector3(-0.15, -0.03, -0.22), Vector3(0.05, 0.95, 0.25), Vector3(0.9, 0.1, -0.2), 0.08, 0.03)
	var far := rig.hand_on(0, Vector3(-0.03, -0.01, -0.52), Vector3(0.15, -0.25, -1.0), Vector3(0.9, 0.3, 0.0), 0.08, 0.03)
	if t < 0.16:
		return _mix(rest, low, _ease(0.0, 0.16, t))
	if t < 0.40:
		return _mix(low, back, _ease(0.16, 0.38, t))
	if t < 0.56:
		return _mix(back, far, _ease(0.40, 0.54, t))
	return _mix(far, rest, _ease(0.60, 1.0, t))


func _show_nade(on: bool, hand: Transform3D) -> void:
	if not on:
		if nade:
			nade.visible = false
		return
	var kind: String = a.gun.throwing
	if nade == null or nade.get_meta("kind") != kind:
		if nade:
			nade.queue_free()
		nade = Models.gear(kind, true)
		nade.set_meta("kind", kind)
		add_child(nade)
		_shade(nade, "")
	nade.visible = true
	var f := (hand.basis * rig._hand[0].transposed())
	nade.transform = Transform3D(Basis(f.x, f.y, f.z).orthonormalized(), hand.origin + f.y * 0.088 + f.z * 0.045)


## Baked light where the player stands.
func light(sh: Array[Vector4]) -> void:
	for mi: GeometryInstance3D in find_children("*", "MeshInstance3D", true, false):
		mi.set_instance_shader_parameter("sh_r", sh[0])
		mi.set_instance_shader_parameter("sh_g", sh[1])
		mi.set_instance_shader_parameter("sh_b", sh[2])


func set_fov(f: float) -> void:
	if is_equal_approx(f, view_fov):
		return
	view_fov = f
	for m: ShaderMaterial in _mats:
		m.set_shader_parameter("view_fov", f)


func set_wet(w: float) -> void:
	for m: ShaderMaterial in _mats:
		m.set_shader_parameter("wetness", w)
