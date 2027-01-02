class_name BodyView
extends Node3D
## A soldier as everybody else sees them. Legs and torso play blended clips; the weapon is aimed directly and both arms reach for it,
## so the muzzle always points where the actor aims and the hands never leave the grips.

const SPEED_WALK := 2.0  ## metres per second at which the clips were authored
const CLIPS := ["idle", "walk_f", "run_f", "sprint", "walk_b", "strafe_l", "strafe_r", "crouch", "crouch_walk", "crawl", "jump", "fall", "slide", "hit", "death_a", "death_b", "death_c", "death_d", "use", "victory", "menu"]

static var _lib := {}

var a: Actor
var model: Node3D
var sk: Skeleton3D
var rig: Rig
var tree: AnimationTree
var weapon: Node3D
var key := ""
var faction := ""
var dead := false
var dead_t := 0.0  ## seconds since death
var wait := 0.0  ## time not yet animated
var head := 0
var chest := 0
var _sock := {}
var _face := 0.0  ## direction of the hips
var _vel := Vector3.ZERO
var _kick := 0.0
var _ready_w := 0.0  ## 1: shouldered, 0: lowered
var _hold := Transform3D()
var _ik := 1.0
var _sh_t := 0.0
var _sh: Array[Vector4] = [Vector4(), Vector4(), Vector4()]
var _meshes: Array[GeometryInstance3D] = []
var _t := 0.0
var _mod: Modifier
var _turn := 0.0


class Modifier:
	extends SkeletonModifier3D
	var body: BodyView

	func _process_modification_with_delta(_dt: float) -> void:
		body.pose()


## Clips shared by everyone with the same skeleton. set_: soldier or zombie.
static func library(set_: String, path: String, skip_arms: bool) -> AnimationLibrary:
	var k := set_ + path
	if _lib.has(k):
		return _lib[k]
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/characters/%s_anims.json" % set_))
	var lib := AnimationLibrary.new()
	var bones: Array = doc.bones
	for n: String in doc.clips:
		var c: Dictionary = doc.clips[n]
		var cnt := int(c.n)
		var raw := Marshalls.base64_to_raw(c.q)
		var mv := Marshalls.base64_to_raw(c.p).to_float32_array()
		var an := Animation.new()
		an.length = (cnt - 1) / float(doc.fps)
		an.loop_mode = Animation.LOOP_LINEAR if c.loop else Animation.LOOP_NONE
		for b in bones.size():
			var bn: String = bones[b]
			if skip_arms and not n.begins_with("death") and not n in ["victory", "menu", "use"] and (bn.begins_with("upperarm") or bn.begins_with("lowerarm") or bn.begins_with("hand")):
				continue
			var t := an.add_track(Animation.TYPE_ROTATION_3D)
			an.track_set_path(t, NodePath(path + ":" + bn))
			var last := Quaternion()
			for i in cnt:
				var o := (i * bones.size() + b) * 8
				var q := Quaternion(raw.decode_s16(o) / 32767.0, raw.decode_s16(o + 2) / 32767.0, raw.decode_s16(o + 4) / 32767.0, raw.decode_s16(o + 6) / 32767.0).normalized()
				# keys that interpolation would reproduce anyway are left out
				if i == 0 or i == cnt - 1 or i % 2 == 0 or q.angle_to(last) > 0.05:
					an.rotation_track_insert_key(t, i / float(doc.fps), q)
				last = q
		var t := an.add_track(Animation.TYPE_POSITION_3D)
		an.track_set_path(t, NodePath(path + ":pelvis"))
		for i in cnt:
			if i == 0 or i == cnt - 1 or i % 2 == 0:
				an.position_track_insert_key(t, i / float(doc.fps), Vector3(mv[i * 3], mv[i * 3 + 1], mv[i * 3 + 2]))
		lib.add_animation(n, an)
	_lib[k] = lib
	return lib


func setup(actor: Actor, kind: String) -> void:
	a = actor
	faction = kind
	model = Models.soldier(kind, Settings.v.quality == 0)
	model.rotation.y = PI
	add_child(model)
	sk = model.find_children("*", "Skeleton3D", true, false)[0]
	rig = Rig.new(sk)
	head = sk.find_bone("head")
	chest = sk.find_bone("spine_03")
	for m: GeometryInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		_meshes.append(m)
		m.layers = 2
		m.extra_cull_margin = 0.6
	var ap := AnimationPlayer.new()
	model.add_child(ap)
	ap.root_node = NodePath("..")
	ap.add_animation_library("", library("soldier", String(model.get_path_to(sk)), true))
	tree = AnimationTree.new()
	tree.anim_player = NodePath("../" + String(ap.name))
	tree.tree_root = _tree()
	tree.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	model.add_child(tree)
	tree.root_node = NodePath("..")
	tree.active = true
	_mod = Modifier.new()
	_mod.body = self
	sk.add_child(_mod)
	rig.fingers(0, "support")
	rig.fingers(1, "grip")
	_face = actor.yaw if actor else 0.0


func _clip(n: String) -> AnimationNodeAnimation:
	var x := AnimationNodeAnimation.new()
	x.animation = n
	return x


func _tree() -> AnimationNodeBlendTree:
	var t := AnimationNodeBlendTree.new()
	var s := AnimationNodeBlendSpace2D.new()
	s.auto_triangles = true
	s.min_space = Vector2(-4, -4)
	s.max_space = Vector2(4, 9)
	s.sync = true
	for q: Array in [["idle", Vector2.ZERO], ["walk_f", Vector2(0, 2.2)], ["walk_b", Vector2(0, -2.4)], ["strafe_l", Vector2(-2.6, 0)], ["strafe_r", Vector2(2.6, 0)], ["run_f", Vector2(0, 4.8)], ["sprint", Vector2(0, 7.6)], ["walk_f", Vector2(-2.6, 3.0)], ["walk_f", Vector2(2.6, 3.0)], ["walk_b", Vector2(-2.6, -2.6)], ["walk_b", Vector2(2.6, -2.6)]]:
		s.add_blend_point(_clip(q[0]), q[1], -1, "p%d" % s.get_blend_point_count())
	t.add_node("stand", s)
	t.add_node("stand_rate", AnimationNodeTimeScale.new())
	t.connect_node("stand_rate", 0, "stand")
	var low := AnimationNodeBlendSpace1D.new()
	low.min_space = 0
	low.max_space = 3
	low.sync = true
	low.add_blend_point(_clip("crouch"), 0.0, -1, "still")
	low.add_blend_point(_clip("crouch_walk"), 1.6, -1, "walk")
	t.add_node("low", low)
	t.add_node("low_rate", AnimationNodeTimeScale.new())
	t.connect_node("low_rate", 0, "low")
	t.add_node("crawl", _clip("crawl"))
	t.add_node("crawl_rate", AnimationNodeTimeScale.new())
	t.connect_node("crawl_rate", 0, "crawl")
	t.add_node("air", _clip("fall"))
	t.add_node("slide", _clip("slide"))
	t.add_node("roll", _clip("roll"))
	t.add_node("roll_rate", AnimationNodeTimeScale.new())
	t.connect_node("roll_rate", 0, "roll")
	t.add_node("use", _clip("use"))
	for i in 4:
		t.add_node("d%d" % i, _clip("death_" + "abcd"[i]))
	t.add_node("win", _clip("victory"))
	t.add_node("menu", _clip("menu"))
	var st := AnimationNodeTransition.new()
	st.xfade_time = 0.16
	var ins := ["stand_rate", "low_rate", "crawl_rate", "air", "slide", "roll_rate", "use", "d0", "d1", "d2", "d3", "win", "menu"]
	for i in ins.size():
		st.add_input(ins[i])
		st.set_input_reset(i, i >= 3)
	t.add_node("state", st)
	for i in ins.size():
		t.connect_node("state", i, ins[i])
	t.add_node("hit", _clip("hit"))
	var shot := AnimationNodeOneShot.new()
	shot.fadein_time = 0.04
	shot.fadeout_time = 0.18
	shot.mix_mode = AnimationNodeOneShot.MIX_MODE_ADD if false else AnimationNodeOneShot.MIX_MODE_BLEND
	shot.filter_enabled = true
	for b: String in ["spine_01", "spine_02", "spine_03", "neck_01", "head"]:
		shot.set_filter_path(NodePath(String(model.get_path_to(sk)) + ":" + b), true)
	t.add_node("flinch", shot)
	t.connect_node("flinch", 0, "state")
	t.connect_node("flinch", 1, "hit")
	t.connect_node("output", 0, "flinch")
	return t


func _state(n: String) -> void:
	if tree.get("parameters/state/current_state") != n:
		tree.set("parameters/state/transition_request", n)


func _arm() -> void:
	var it: Dictionary = a.gun.item()
	var k := "%s|%s|%s" % [it.get("id", ""), it.get("att", {}), it.get("camo", "")]
	if k == key:
		return
	key = k
	if weapon:
		weapon.queue_free()
		weapon = null
	_sock = {}
	if it.is_empty():
		return
	if it.id == "knife":
		weapon = Models.gear("knife")
	else:
		weapon = Models.weapon(it.id, it.att, it.camo, 1)
		for s: Node3D in weapon.find_children("s_*", "Node3D", true, false):
			_sock[String(s.name)] = Viewmodel._local(s, weapon).origin
	add_child(weapon)
	for m: GeometryInstance3D in weapon.find_children("*", "MeshInstance3D", true, false) + ([weapon] if weapon is MeshInstance3D else []):
		m.layers = 2
		m.visibility_range_end = 60.0
	rig.fingers(0, "cup" if a.gun.stats.get("class", "") == "pistol" else "support")
	_light_now()


func hurt() -> void:
	tree.set("parameters/flinch/request", AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)


func fired() -> void:
	_kick = 1.0
	_ready_w = 1.0
	_t = 0.0


func muzzle() -> Vector3:
	return weapon.global_transform * (_sock.get("s_muzzle", Vector3(0, 0.05, -0.4)) as Vector3) if weapon else global_position + Vector3(0, 1.4, 0)


func die(dir: Vector3, head_shot: bool) -> void:
	if dead:
		return
	dead = true
	var back := dir.dot(Vector3(-sin(a.yaw), 0, -cos(a.yaw)))
	_state("d%d" % (3 if head_shot else (0 if back < -0.35 else (1 if back > 0.35 else 2))))
	if weapon:
		var w := weapon
		weapon = null
		key = ""
		_drop(w)


## The weapon leaves the hands and settles on the ground.
func _drop(w: Node3D) -> void:
	var from := w.global_transform
	var to := from.origin
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(to + Vector3(0, 0.3, 0), to - Vector3(0, 4, 0), 1))
	to = (hit.position if hit else to - Vector3(0, 1.3, 0)) + Vector3(0, 0.03, 0)
	remove_child(w)
	get_parent().add_child(w)
	w.global_transform = from
	var lie := Basis(Vector3.UP, a.yaw + randf_range(-1.2, 1.2)) * Basis(Vector3.FORWARD, PI * 0.5)
	var tw := w.create_tween().set_parallel()
	var t := sqrt(maxf(from.origin.y - to.y, 0.1) * 0.1) + 0.12
	tw.tween_property(w, "global_position", to, t).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
	tw.tween_property(w, "quaternion", lie.get_rotation_quaternion(), t)
	tw.chain().tween_interval(5.0)
	tw.chain().tween_callback(w.queue_free)


func revive() -> void:
	dead = false
	dead_t = 0.0
	_ik = 1.0
	_face = a.yaw
	_vel = Vector3.ZERO
	_state("stand_rate")


## pos: interpolated position. near: false for distant or hidden soldiers, which are then updated less often.
func update(dt: float, pos: Vector3, field: LightField, cam: Vector3) -> void:
	global_position = pos
	model.position = Basis(Vector3.UP, a.yaw).x * a.lean * 0.2  # weight on the outer foot
	_t += dt
	var far := pos.distance_to(cam)
	if a.alive() and dead:
		revive()
	if a.alive():
		_arm()
	var v := a.velocity
	_vel = _vel.lerp(Vector3(v.x, 0, v.z), 1.0 - exp(-12.0 * dt))
	_kick = move_toward(_kick, 0.0, dt * 9.0)
	var run := a.move in [Actor.Move.SPRINT, Actor.Move.TAC]
	_ready_w = move_toward(_ready_w, 0.0 if run and _t > 0.3 else (1.0 if a.gun.ads > 0.1 or _t < 2.5 else 0.55), dt * 6.0)
	if not dead:
		# hips follow the aim with a little slack, and turn into the run
		var speed := _vel.length()
		var d := angle_difference(_face, a.yaw)
		if speed > 0.6 or absf(d) > 0.9 or _turn > 0.0:
			_turn = 0.25 if absf(d) > 0.9 else maxf(_turn - dt, 0.0)
			_face = lerp_angle(_face, a.yaw, 1.0 - exp(-10.0 * dt))
		_face = a.yaw - clampf(angle_difference(_face, a.yaw), -1.0, 1.0)
		model.rotation.y = PI + _face
		var loc := Basis(Vector3.UP, _face).inverse() * _vel
		var g := Vector2(loc.x, -loc.z)
		var n := "stand_rate"
		if a.move == Actor.Move.AIR:
			n = "air"
		elif a.move == Actor.Move.SLIDE:
			n = "slide"
		elif a.move == Actor.Move.ROLL:
			n = "roll_rate"
		elif a.move == Actor.Move.DOWNED or a.height < 0.9:
			n = "crawl_rate"
		elif a.height < 1.5:
			n = "low_rate"
		_state(n)
		tree.set("parameters/stand/blend_position", Vector2(clampf(g.x, -3.0, 3.0), g.y))
		tree.set("parameters/stand_rate/scale", clampf(speed / maxf(1.0, _clip_speed(g)), 0.75, 1.5) if speed > 0.4 else 1.0)
		tree.set("parameters/low/blend_position", minf(speed, 1.6))
		tree.set("parameters/roll_rate/scale", 0.91 / Actor.ROLL_TIME)
		tree.set("parameters/low_rate/scale", clampf(speed / 1.5, 0.8, 1.9) if speed > 0.3 else 1.0)
		tree.set("parameters/crawl_rate/scale", clampf(speed / 0.9, 0.0, 1.6) * (-1.0 if g.y < -0.1 else 1.0))
	else:
		dead_t += dt
		_ik = move_toward(_ik, 0.0, dt * 8.0)
	_sh_t -= dt
	if field and _sh_t <= 0.0:
		_sh_t = 0.08 if far < 20.0 else 0.25
		_sh = field.sample(pos + Vector3(0, 1.1, 0))
		_light_now()
	tree.advance(dt)


static func _clip_speed(g: Vector2) -> float:
	var s := g.length()
	if g.y > absf(g.x):
		return 1.7 if s < 3.0 else (4.4 if s < 6.2 else 6.6)
	return 2.0


func _light_now() -> void:
	for m in _meshes:
		_sh_to(m)
	if weapon:
		for m: GeometryInstance3D in weapon.find_children("*", "MeshInstance3D", true, false) + ([weapon] if weapon is MeshInstance3D else []):
			_sh_to(m)


func _sh_to(m: GeometryInstance3D) -> void:
	m.set_instance_shader_parameter("sh_r", _sh[0])
	m.set_instance_shader_parameter("sh_g", _sh[1])
	m.set_instance_shader_parameter("sh_b", _sh[2])


## Runs after the clips: bends the spine towards the aim, holds the weapon up, brings the hands to it.
func pose() -> void:
	if a == null or _ik <= 0.01 or weapon == null:
		return
	var into := (model.transform * Viewmodel._local(sk, model)).affine_inverse()  # body space -> skeleton space
	var twist := clampf(angle_difference(_face, a.yaw), -1.1, 1.1)
	var flat := a.height < 0.95
	var pitch := a.pitch * (0.35 if flat else 0.75)
	var up := (into.basis * Vector3.UP).normalized()
	var aim := Basis.from_euler(Vector3(a.pitch, a.yaw, 0))
	var right := (into.basis * (Basis(Vector3.UP, a.yaw) * Vector3.RIGHT)).normalized()
	var ahead := (into.basis * (Basis(Vector3.UP, a.yaw) * Vector3.FORWARD)).normalized()
	for b: String in ["spine_01", "spine_02", "spine_03"]:
		var i := sk.find_bone(b)
		var g := sk.get_bone_global_pose(i)
		var turn := Basis(ahead, a.lean * 0.22) * Basis(up, twist / 3.0) * Basis(right, pitch / 3.0)
		var p := sk.get_bone_global_pose(sk.get_bone_parent(i))
		sk.set_bone_pose_rotation(i, (p.basis.orthonormalized().transposed() * (turn * g.basis.orthonormalized())).get_rotation_quaternion())
	# head keeps looking along the aim
	var h := sk.get_bone_global_pose(head)
	var hp := sk.get_bone_global_pose(sk.get_bone_parent(head))
	sk.set_bone_pose_rotation(head, (hp.basis.orthonormalized().transposed() * (Basis(right, a.pitch * 0.2) * h.basis.orthonormalized())).get_rotation_quaternion())
	h = into.affine_inverse() * sk.get_bone_global_pose(head)  # in body space, feet at the origin
	var pistol: bool = a.gun.stats.get("class", "") == "pistol"
	var knife: bool = a.gun.stats.get("style", "") == "knife"
	var w := smoothstep(0.0, 1.0, _ready_w)
	var at := Vector3(0.075, -0.055, -0.245)  # grip, seen from the head
	if pistol:
		at = Vector3(0.03, -0.03, -0.44)
	var low_at := Vector3(0.10, -0.30, -0.24)
	var rot := Vector3(-0.35, 0.55, 0.12)
	if a.move in [Actor.Move.SPRINT, Actor.Move.TAC]:
		var s := sin(Time.get_ticks_msec() * 0.011)
		low_at = Vector3(0.06 + s * 0.03, -0.34, -0.22)
		rot = Vector3(-0.25, 0.95, 0.20)
	elif _ready_w > 0.5:
		low_at = Vector3(0.09, -0.20, -0.25)
		rot = Vector3(-0.10, 0.10, 0.05)
	var g_ := a.gun
	var t := g_.phase()
	if g_.state == Arsenal.RELOAD:
		var k := smoothstep(0.0, 0.15, t) * (1.0 - smoothstep(0.85, 1.0, t))
		at = at.lerp(Vector3(0.09, -0.19, -0.26), k)
		rot = Vector3(0.20, 0.25, -0.5)
		low_at = at
		w = 1.0 - k
	elif g_.state == Arsenal.MELEE:
		var k := Viewmodel._bump(t, 0.25, 0.18)
		at += Vector3(-0.18, -0.02, -0.28) * k
		rot = Vector3(0.1, 1.0, 0.8)
		low_at = at
		w = 1.0 - k
	elif g_.state == Arsenal.THROW:
		at += Vector3(0.05, -0.16, 0.05)
	elif g_.state in [Arsenal.RAISE, Arsenal.LOWER]:
		w *= 0.3
	at.z += 0.035 * _kick
	var b_ := aim * Basis.from_euler(Vector3(0.03 * _kick, 0, 0))
	var pos := h.origin + aim * (low_at.lerp(at, w))
	var q := (b_ * Basis.from_euler(rot * (1.0 - w))).get_rotation_quaternion()
	_hold = Transform3D(Basis(q), pos)
	if flat and not a.move == Actor.Move.DOWNED:
		_hold.origin.y = maxf(_hold.origin.y, 0.16)
	weapon.transform = _hold
	# hands
	var gr: Vector3 = _sock.get("s_grip_r", Vector3.ZERO)
	var gl: Vector3 = _sock.get("s_grip_l", Vector3(0, 0, -0.1))
	var rt := _hold * rig.hand_on(1, gr + Vector3(0.016, -0.036, 0.004), Vector3(-0.22, -0.05, -1.0), Vector3(0.05, 1.0, 0.18), 0.082, 0.026)
	var lt := _hold * (rig.hand_on(0, gl + Vector3(-0.022, -0.012, -0.012), Vector3(0.42, 0.02, -0.9), Vector3(-0.15, 1.0, -0.1), 0.086, 0.026) if pistol else rig.hand_on(0, gl + Vector3(-0.006, -0.03, 0), Vector3(0.52, 0.22, -0.84), Vector3(-0.72, 0.52, -0.42), 0.082, 0.024))
	if g_.state == Arsenal.RELOAD:
		var mag: Vector3 = _sock.get("s_mag", Vector3(0, -0.05, 0))
		var grab := _hold * rig.hand_on(0, mag + Vector3(0, -0.03, 0), Vector3(0.42, 0.55, -0.72), Vector3(-0.35, 0.75, 0.55), 0.09, 0.022)
		var belt := Transform3D(grab.basis, h.origin + aim * Vector3(-0.16, -0.62, -0.10))
		var k := smoothstep(0.05, 0.2, t) * (1.0 - smoothstep(0.75, 0.92, t))
		var out := smoothstep(0.25, 0.4, t) * (1.0 - smoothstep(0.5, 0.66, t))
		lt = Viewmodel._mix(lt, Viewmodel._mix(grab, belt, out), k)
	elif g_.state == Arsenal.THROW or knife:
		var k := 1.0 if knife else smoothstep(0.0, 0.2, t) * (1.0 - smoothstep(0.7, 1.0, t))
		var arc := smoothstep(0.35, 0.55, t) if not knife else 0.0
		var p := h.origin + aim * Vector3(-0.28, 0.10, 0.10).lerp(Vector3(-0.10, 0.05, -0.50), arc) if not knife else h.origin + aim * Vector3(-0.16, -0.26, -0.28)
		lt = Viewmodel._mix(lt, Transform3D(aim * rig.hand_basis(0, Vector3(0.1, 0.6, -0.6), Vector3(0.9, 0.2, 0.0)), p), k)
	rig.reach(0, Viewmodel._into(into, lt), into.basis * (Basis(Vector3.UP, a.yaw) * Vector3(-0.55, -1.0, 0.05)))
	rig.reach(1, Viewmodel._into(into, rt), into.basis * (Basis(Vector3.UP, a.yaw) * Vector3(0.75, -0.9, 0.15)))
