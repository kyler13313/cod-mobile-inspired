class_name ZedView
extends Node3D
## One infected on screen. Plays the clip that fits what the simulation says, glows, growls, falls apart. Bodies are pooled.

const PEOPLE := "res://assets/characters/"
const BIG := {"brute": "brute", "zero": "zero", "bloater": "bloater"}
## clip -> metres per second it was made for (before scaling)
const PACE := {"walk": 0.75, "walk2": 0.62, "walk3": 0.95, "run": 3.4, "charge": 5.2, "crawl": 0.9}

static var _pool := {}

var z: Horde.Zed
var stage: Stage
var key := ""
var wait := 0.0
var finished := false
var dying := false
var model: Node3D
var ap: AnimationPlayer
var _meshes: Array[GeometryInstance3D] = []
var _clip := ""
var _t := 0.0
var _sh_t := 0.0
var _growl := 0.0
var _ember := 1.0
var _act := ""
var _act_t := 0.0
var _push := Vector3.ZERO
var _walk := "walk"
var _seed := 0.0


static func create(s: Stage, zed: Horde.Zed) -> ZedView:
	var k: String = BIG.get(zed.kind, "infected%d" % (zed.look % 3))
	var v: ZedView
	if _pool.get(k, []):
		v = _pool[k].pop_back()
	else:
		v = ZedView.new()
		v.key = k
		v._make()
	s.add_child(v)
	v._start(s, zed)
	return v


## Frees the bodies kept for reuse when a match ends.
static func clear_pool() -> void:
	for k: String in _pool:
		for v: ZedView in _pool[k]:
			v.free()
	_pool.clear()


func _make() -> void:
	var file: String = key if key in BIG.values() else "infected"
	model = load(PEOPLE + file + ".glb").instantiate()
	model.rotation.y = PI
	add_child(model)
	var mat := Models.material(PEOPLE + file, "infected", Settings.v.quality == 0)
	mat.set_shader_parameter("glow_tex", load(PEOPLE + file + "_glow.webp"))
	for m: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		if file == "infected" and String(m.name) != key:
			m.free()
			continue
		m.material_override = mat
		m.layers = 2
		m.extra_cull_margin = 0.8
		_meshes.append(m)
	var sk: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0]
	var hands := Rig.new(sk)
	hands.fingers(0, "claw")  # no clip moves the fingers: once is enough
	hands.fingers(1, "claw")
	ap = AnimationPlayer.new()
	model.add_child(ap)
	ap.root_node = NodePath("..")
	ap.add_animation_library("", BodyView.library("zombie" if file == "infected" else file, String(model.get_path_to(sk)), false))
	ap.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	ap.playback_default_blend_time = 0.18


func _start(s: Stage, zed: Horde.Zed) -> void:
	stage = s
	z = zed
	finished = false
	dying = false
	wait = 0.0
	_act = ""
	_clip = ""
	_t = 0.0
	_ember = 1.0
	_push = Vector3.ZERO
	_seed = randf()
	_growl = randf_range(0.5, 4.0)
	_walk = ["walk", "walk2", "walk3"][zed.id % 3]
	scale = Vector3.ONE * float(z.k.scale)
	global_position = z.pos
	rotation.y = z.yaw
	visible = true
	_play("rise", 1.0)
	ap.advance(0.0)


func retire() -> void:
	get_parent().remove_child(self)
	stage = null
	z = null
	(_pool.get_or_add(key, []) as Array).append(self)


func _play(n: String, rate := 1.0, again := false) -> void:
	if n != _clip or again:
		_clip = n
		if again:
			ap.stop(true)
		ap.play(n, 0.05 if again else -1.0)
		if n in PACE:
			ap.seek(_seed * ap.current_animation_length, true)
	ap.speed_scale = rate


func act(what: String) -> void:
	_act = {"charge": "charge", "scream": "yell", "slam": "slam"}.get(what, "")
	_act_t = {"scream": 1.6, "slam": 1.2}.get(what, 0.0)
	match what:
		"scream": Sfx.at("zed_scream", global_position + Vector3.UP, 2.0, 12.0, 80.0)
		"charge": Sfx.at("zed_roar", global_position + Vector3.UP, 2.0, 14.0, 90.0)
		"slam": Sfx.at("slam", global_position, 2.0, 14.0, 90.0)


func hit() -> void:
	_ember = 2.2


func die(dir: Vector3, head: bool, blast := false) -> void:
	if dying:
		return
	dying = true
	_t = 0.0
	_push = dir * (5.5 if blast else 0.9) + (Vector3.UP * 3.0 if blast else Vector3.ZERO)
	var back := dir.dot(Vector3(-sin(rotation.y), 0, -cos(rotation.y)))
	if z.crawl:
		_play("crawl", 0.0)
	else:
		_play("death_b" if back > 0.3 else ("death_c" if head else "death_a"), 1.25)
	Sfx.at("zed_die", global_position + Vector3.UP, -2.0, 5.0, 40.0)
	if head:
		stage.fx.blood(global_position + Vector3(0, 1.55 * scale.y, 0), Vector3.UP, dir, 1.5)
		stage.fx.blood(global_position + Vector3(0, 1.6 * scale.y, 0), -dir, dir, 1.3)
	elif blast:
		for i in 3:
			stage.fx.blood(global_position + Vector3(0, 0.6 + 0.4 * i, 0), -dir, (dir + Fx._rand() * 0.6).normalized(), 1.6)


func update(dt: float, f: float, field: LightField) -> void:
	_t += dt
	var host := stage.m.host
	if dying:
		_push.y -= 14.0 * dt
		_push.x *= exp(-3.0 * dt)
		_push.z *= exp(-3.0 * dt)
		var p := global_position + _push * dt
		if p.y < z.pos.y:
			p.y = z.pos.y
			_push.y = 0.0
		_ember = maxf(_ember - dt * 1.6, 0.0)
		if _t > 5.0:
			p.y = z.pos.y - (_t - 5.0) * 0.35
			if _t > 6.6:
				finished = true
		global_position = p
	else:
		global_position = z.prev.lerp(z.pos, f) if host else z.pos
		rotation.y = lerp_angle(rotation.y, z.yaw, 1.0 - exp(-12.0 * dt))
		_ember = move_toward(_ember, 1.0 + 0.9 * minf(z.rage, 1.0), dt * 3.0)
		_choose()
		_voice(dt)
	_sh_t -= dt
	if _sh_t <= 0.0:
		_sh_t = 0.12 if seen_close() else 0.3
		var sh := field.sample(global_position + Vector3(0, 1.0, 0))
		for m in _meshes:
			m.set_instance_shader_parameter("sh_r", sh[0])
			m.set_instance_shader_parameter("sh_g", sh[1])
			m.set_instance_shader_parameter("sh_b", sh[2])
			m.set_instance_shader_parameter("ember", _ember)
	elif _ember > 1.05 or dying:
		for m in _meshes:
			m.set_instance_shader_parameter("ember", _ember)
	ap.advance(dt)


func seen_close() -> bool:
	return global_position.distance_squared_to(Sfx.ear) < 200.0


func _choose() -> void:
	var v := Vector2(z.vel.x, z.vel.z).length() / scale.x
	match z.state:
		Horde.S.RISE:
			_play("rise", 1.15)
		Horde.S.ATTACK:
			if _clip not in ["attack", "attack2"]:
				_play("attack2" if z.k.has("boss") or z.id % 4 == 0 else "attack", 1.5, true)
		Horde.S.STAGGER:
			_play("stagger", 1.2)
		Horde.S.STUNNED:
			_play("idle2", 0.5)
		Horde.S.LEAP:
			_play("charge", 1.4)
		Horde.S.CHARGE:
			_play("charge", clampf(v / PACE.charge, 0.8, 1.8))
		Horde.S.SCREAM:
			_play("yell", 1.0)
		Horde.S.SLAM:
			_play("slam", 1.2)
		_:
			if z.crawl:
				_play("crawl", clampf(v / PACE.crawl, 0.3, 2.2))
			elif v < 0.25:
				_play("idle", 1.0)
			elif v < 2.1:
				_play(_walk, clampf(v / PACE[_walk], 0.7, 2.3))
			else:
				_play("run", clampf(v / PACE.run, 0.7, 1.9))


func _voice(dt: float) -> void:
	_growl -= dt
	if _growl > 0.0:
		return
	_growl = randf_range(2.5, 7.0)
	var deep := 0.62 if z.k.has("boss") else (0.8 if z.kind == "bloater" else 1.0)
	Sfx.at("zed_run" if z.speed > 3.0 else "zed_idle", global_position + Vector3(0, 1.5, 0), -5.0, 4.0, 34.0, deep * randf_range(0.9, 1.1))
