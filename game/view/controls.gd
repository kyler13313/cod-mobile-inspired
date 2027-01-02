class_name Controls
extends RefCounted
## Collects what the player wants from touch, mouse and keyboard, and turns it into one command per simulation tick.

var yaw := 0.0
var pitch := 0.0
var move := Vector2.ZERO  ## x right, y forward
var hold := 0  ## buttons that are down right now
var ads := false
var low := 0  ## 0 standing, 1 crouched, 2 prone
var run := false
var tac := false
var slot := 0
var scoped := false
var zoom := 1.0
var frozen := false  ## menus are open
var using := false
var touch := false  ## the last look input came from a finger
var aimed := false  ## the crosshair rests on an enemy the player can see

var _tap := 0
var _punch := Vector2.ZERO  ## recoil that will settle by itself
var _wait := Vector2.ZERO  ## recoil not yet applied
var _calm := 0.0
var _stick_t := 0.0
var _was_slide := false
var _sent := 0
var _last_bearing := {}
var _pulse := 0
var lean := 0  ## -1 left, 1 right, chosen with a button
var _lean_on := false
var _lean_t := 0
var _peek := 0  ## side found by _edge


func reset(face: float) -> void:
	yaw = face
	pitch = 0.0
	ads = false
	low = 0
	run = false
	tac = false
	slot = 0
	hold = 0
	_tap = 0
	_punch = Vector2.ZERO
	_wait = Vector2.ZERO
	lean = 0
	_peek = 0


func tap(b: int) -> void:
	_tap |= b


func press(b: int, down: bool) -> void:
	if down:
		hold |= b
		_tap |= b
	else:
		hold &= ~b


## Lean button: a tap stays leaned until the next tap, holding it leans only as long.
func lean_key(side: int, down: bool) -> void:
	if down:
		_lean_on = lean != side
		_lean_t = Time.get_ticks_msec()
		lean = side
	elif lean == side and (not _lean_on or Time.get_ticks_msec() - _lean_t > 300):
		lean = 0


## Aiming right beside an edge: the side on which there is a view past it, or 0.
func _edge(a: Actor) -> int:
	var eye := a.global_position + Vector3(0, a.eye, 0)
	var b := Basis(Vector3.UP, yaw)
	if not a.ray(eye, eye - b.z * 1.3):
		return 0
	for s: int in ([_peek, -_peek] if _peek else [1, -1]):
		var side: Vector3 = eye + b.x * s * Actor.LEAN
		if not a.ray(eye, side + b.x * s * 0.2) and not a.ray(side, side - b.z * 4.0):
			return s
	return 0


func toggle_low(to: int) -> void:
	low = 0 if low == to else to


## Turns the view. rel: pixels at the reference size, already divided by the screen scale.
func look(rel: Vector2, finger: bool) -> void:
	if frozen:
		return
	touch = finger
	var s: Dictionary = Settings.v
	var k := 0.0032 if finger else 0.0020
	if finger and s.accel:
		k *= clampf(0.72 + rel.length() * 0.030, 0.72, 1.9)
	if scoped:
		k *= float(s.sens_scope)
	elif ads:
		k *= float(s.sens_ads)
	k *= lerpf(1.0, zoom, 0.55)
	var d := Vector2(rel.x * float(s.sens_x), rel.y * float(s.sens_y) * (-1.0 if s.invert_y else 1.0)) * k * _drag
	yaw = wrapf(yaw - d.x, -PI, PI)
	pitch = clampf(pitch - d.y, -1.5, 1.5)
	# pulling down against the climb uses up the part that would have settled
	if d.y > 0.0:
		_punch.x = maxf(_punch.x - d.y, 0.0)


func recoil(r: Vector2) -> void:
	_wait += r
	_calm = 0.0


var _drag := 1.0  ## aim assist friction


## Per rendered frame: recoil, what is in the crosshair, aim assist.
func frame(dt: float, a: Actor, m: Match, cam: Camera3D) -> void:
	_calm += dt
	var w := _wait * (1.0 - exp(-38.0 * dt))
	_wait -= w
	pitch = clampf(pitch + w.x, -1.5, 1.5)
	yaw = wrapf(yaw + w.y, -PI, PI)
	_punch += w * 0.78
	if _calm > 0.07:
		var s := _punch * (1.0 - exp(-11.0 * dt))
		_punch -= s
		pitch -= s.x
		yaw = wrapf(yaw - s.y, -PI, PI)
	_drag = 1.0
	aimed = false
	if frozen or not a.may(Actor.MAY_FIRE):
		_last_bearing.clear()
		return
	var eye := cam.global_position
	var fwd := Basis.from_euler(Vector3(pitch, yaw, 0)) * Vector3.FORWARD
	var best: Node = null
	var score := 0.085
	var at := Vector3.ZERO
	for id: int in m.actors:
		var o := m.actors[id]
		if o == a or not o.alive() or not m.hostile(a, o):
			continue
		var p := o.global_position + Vector3(0, o.height * 0.68, 0)
		var d := eye.distance_to(p)
		var ang := fwd.angle_to(p - eye) * clampf(d / 11.0, 0.5, 2.2)
		if d < 75.0 and ang < score:
			score = ang
			best = o
			at = p
	if m.horde:
		for z: Object in m.horde.zeds.values():
			var p: Vector3 = z.pos + Vector3(0, 1.15, 0)
			var d := eye.distance_to(p)
			var ang := fwd.angle_to(p - eye) * clampf(d / 11.0, 0.5, 2.2)
			if d < 30.0 and ang < score:
				score = ang
				at = p
				best = a
	if best == null or a.ray(eye, at) or m.smoked(eye, at):
		_last_bearing.clear()
		return
	aimed = (eye + fwd * eye.distance_to(at)).distance_to(at) < 0.42
	if not (touch and Settings.v.aim_assist) or scoped or eye.distance_to(at) > 48.0:
		_last_bearing.clear()
		return
	# friction near a visible target, and a gentle pull that follows its movement while the thumbs are busy
	_drag = lerpf(0.52, 1.0, clampf(score / 0.085, 0.0, 1.0))
	var to := at - eye
	var b := Vector2(atan2(-to.x, -to.z), atan2(to.y, Vector2(to.x, to.z).length()))
	if _last_bearing.get("who") == best and best != a and (move.length() > 0.2 or hold & Cmd.FIRE):
		var was: Vector2 = _last_bearing.at
		var k := 0.42 if a.gun.ads > 0.5 else 0.28
		yaw = wrapf(yaw + clampf(angle_difference(was.x, b.x), -0.03, 0.03) * k, -PI, PI)
		pitch = clampf(pitch + clampf(b.y - was.y, -0.03, 0.03) * k, -1.5, 1.5)
	_last_bearing = {"who": best, "at": b}


## One simulation tick.
func sample(a: Actor) -> Cmd:
	var c := Cmd.new()
	c.yaw = yaw
	c.pitch = pitch
	c.slot = slot
	if frozen:
		_tap = 0
		return c
	c.mx = move.x
	c.my = move.y
	var b := hold | _tap
	_tap = 0
	_pulse += 1
	if Settings.v.auto_fire and aimed and (a.gun.stats.fire == "auto" or _pulse % 10 < 4):
		b |= Cmd.FIRE
	# standing up by running, jumping
	if b & Cmd.JUMP and low:
		low = 0
	var forward := move.y > 0.75 and absf(move.x) < 0.72
	if Settings.v.auto_sprint and touch_move:
		_stick_t = _stick_t + 1.0 / 60.0 if move.length() > 0.97 and forward else 0.0
		if _stick_t > 0.12:
			run = true
	if not forward:
		run = false
		tac = false
	var sliding := a.move == Actor.Move.SLIDE
	if _was_slide and not sliding and low == 1 and move.y > 0.5:
		low = 0
	_was_slide = sliding
	if run and low and not sliding and a.move not in [Actor.Move.SPRINT, Actor.Move.TAC]:
		low = 0
	# leaning: by button, or by itself when aiming at the edge of cover
	if run or b & Cmd.JUMP or not a.may(Actor.MAY_LEAN):
		lean = 0
	if _pulse % 6 == 0 or not ads:
		_peek = _edge(a) if ads and Settings.v.auto_lean and move.length() < 0.6 else 0
	var to := lean if lean else _peek
	if to:
		b |= Cmd.LEAN_R if to > 0 else Cmd.LEAN_L
	if b & (Cmd.FIRE | Cmd.RELOAD * 0) or ads:
		run = run and not (b & Cmd.FIRE) and not ads
		tac = tac and run
	if run:
		b |= Cmd.SPRINT
		if tac:
			b |= Cmd.TAC
	if low == 1:
		b |= Cmd.CROUCH
	elif low == 2:
		b |= Cmd.PRONE
	if ads:
		b |= Cmd.ADS | Cmd.MOUNT
	if using:
		b |= Cmd.USE
	c.btn = b
	return c


var touch_move := false


## Crouch button: a slide when running, otherwise a toggle.
func crouch() -> void:
	low = 0 if low == 1 and not run else 1
	ads = ads and low != 0


func prone() -> void:
	low = 0 if low == 2 else 2


func sprint() -> void:
	if run:
		tac = true
	elif move.y > 0.3:
		run = true
		low = 0
