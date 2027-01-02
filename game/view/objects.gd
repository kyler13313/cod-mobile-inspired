class_name Objects
extends Node3D
## Everything in the level that belongs to the rules: flags, charges, doors, dispensers, the supply cache, pickups. Mirrors the mode's state.

const ALLY := Color("6fa8c9")
const FOE := Color("d9483b")
const IDLE := Color("b9b4a6")
const COPPER := Color("e07a3f")
const FILE := "res://assets/objects/objects"
const DROP := {"resupply": Color("7fd08a"), "overkill": Color("e0553f"), "windfall": Color("e8c05a"), "purge": Color("9a7fe0")}

var m: Match
var stage: Stage
var _flags: Array = []  ## [cloth, ring, glow material]
var _charge: Node3D
var _blink: OmniLight3D
var _doors := {}
var _box := {}
var _items := {}  ## use id -> {node, glow}
var _drops := {}
var _glows := {}
var _all: Node3D


func setup(match_: Match, s: Stage) -> void:
	m = match_
	stage = s


func _ready() -> void:
	match m.cfg.mode:
		"dom":
			for p in m.map.flags:
				_flag(p)
		"snd":
			_charge = Models.gear("charge")
			_charge.visible = false
			add_child(_charge)
			_blink = OmniLight3D.new()
			_blink.light_color = FOE
			_blink.omni_range = 4.0
			_blink.visible = false
			add_child(_blink)
			for p in m.map.bombs:
				var r := _ring(p, 2.0)
				r.set_instance_shader_parameter("tint", COPPER)
		"zombies":
			_facility()
	if _all:
		_all.free()
		_all = null


## A copy of one modelled object, lit for its place. glow: colour of its luminous parts.
func make(part: String, at: Vector3, yaw := 0.0, glow := Color.WHITE, power := 3.0, into: Node3D = null) -> Node3D:
	if _all == null:
		_all = load(FILE + ".glb").instantiate()
	var n: MeshInstance3D = (_all.find_child(part, true, false) as MeshInstance3D).duplicate()
	n.transform = Transform3D(Basis(Vector3.UP, yaw), at)
	n.material_override = Models.material("res://assets/objects/door" if part == "shutter" else FILE, "object", Settings.v.quality == 0)
	(into if into else self).add_child(n)
	# lit from where one looks at it: the thing itself often hangs on a wall, where the probe grid is blind
	_light(n, at + Vector3(0, 0.8, 0) + n.basis.z * 0.8, at + Vector3(0, 0.8, 0) + n.basis.z * (-0.8 if part == "shutter" else 0.5))
	var g := _all.find_child(part + "_glow", true, false) as MeshInstance3D
	if g:
		g = g.duplicate()
		g.name = "glow"
		g.transform = Transform3D()
		g.material_override = Models.glow(glow, power)
		g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		n.add_child(g)
	return n


## Baked light around `at`, averaged with a second place if there is one. lamp: a light strip right above the object.
func _light(n: GeometryInstance3D, at: Vector3, second := Vector3.INF, lamp := Color.BLACK) -> void:
	var s := m.map.field.sample(at)
	if second != Vector3.INF:
		var q := m.map.field.sample(second)
		for i in 3:
			s[i] = (s[i] + q[i]) * 0.5
	var from := (Vector3.UP + n.global_basis.z * 0.9).normalized() * 0.7
	for i in 3:
		n.set_instance_shader_parameter(["sh_r", "sh_g", "sh_b"][i], s[i] + Vector4(from.x, from.y, from.z, 0.6) * lamp[i])


func _tone(n: Node3D, c: Color, power := 3.0) -> void:
	var g := n.get_node_or_null("glow") as MeshInstance3D
	if g:
		g.material_override.emission = c
		g.material_override.emission_energy_multiplier = power


func _ring(p: Vector3, r: float) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var q := PlaneMesh.new()
	q.size = Vector2(r * 2, r * 2)
	mi.mesh = q
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/zone.gdshader")
	mat.render_priority = -1
	mi.material_override = mat
	mi.position = p + Vector3(0, 0.03, 0)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	return mi


func _flag(p: Vector3) -> void:
	var pole := make("flagpole", p, randf() * TAU, IDLE, 2.5)
	var cloth := (_all.find_child("flag_cloth", true, false) as MeshInstance3D).duplicate()
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/cloth.gdshader")
	mat.set_shader_parameter("emblem", load("res://assets/objects/emblems.webp"))
	cloth.material_override = mat
	cloth.transform = Transform3D()
	pole.add_child(cloth)
	_light(cloth, p + Vector3(0, 3.0, 0))
	_flags.append([cloth, _ring(p, m.mode.RADIUS), pole])


func colour_of(team: int) -> Color:
	var a := m.me()
	return IDLE if team == 0 else (ALLY if a == null or team == a.team else FOE)


func _process(dt: float) -> void:
	match m.cfg.mode:
		"dom":
			_dom(dt)
		"snd":
			_snd(dt)
		"zombies":
			_zombies(dt)


func _dom(dt: float) -> void:
	var s: Object = m.mode
	for i in _flags.size():
		var f: Array = _flags[i]
		var own: int = s.owners[i]
		var c := colour_of(own)
		var full: float = s.prog[i]
		# the flag travels down while it is being taken and up again in new colours
		var h: float = 1.0 - full if s.taking[i] and s.taking[i] != own else 1.0
		f[0].position.y = lerpf(f[0].position.y, (h - 1.0) * 1.7, 1.0 - exp(-4.0 * dt))
		f[0].set_instance_shader_parameter("tint", c.darkened(0.25))
		f[0].set_instance_shader_parameter("side", float(own))
		f[1].set_instance_shader_parameter("tint", c)
		f[1].set_instance_shader_parameter("taker", colour_of(s.taking[i]))
		f[1].set_instance_shader_parameter("fill", full if s.taking[i] else 0.0)
		f[1].set_instance_shader_parameter("alert", 1.0 if s.contested[i] else 0.0)
		_tone(f[2], c, 2.5)


func _snd(dt: float) -> void:
	var s: Object = m.mode
	_charge.visible = s.bomb in [s.DROPPED, s.PLANTED]
	if not _charge.visible:
		_blink.visible = false
		return
	if _charge.position.distance_to(s.bomb_pos) > 0.1:
		_charge.position = s.bomb_pos
		for g: GeometryInstance3D in _charge.find_children("*", "GeometryInstance3D", true, false) + ([_charge] if _charge is GeometryInstance3D else []):
			_light(g, s.bomb_pos + Vector3(0, 0.5, 0))
	_blink.visible = s.bomb == s.PLANTED
	_blink.position = s.bomb_pos + Vector3(0, 0.45, 0)
	_blink.light_energy = maxf(_blink.light_energy - dt * 9.0, 0.0)


## The planted charge beeps: its light flashes with it.
func blink() -> void:
	if _blink:
		_blink.light_energy = 2.5


# ---------------------------------------------------------------- Zombies

func _facility() -> void:
	for u: Dictionary in m.map.uses:
		var yaw: float = u.get("yaw", 0.0)
		match u.kind:
			"door":
				var n := make("shutter", u.get("at", u.pos), yaw, COPPER, 3.0)
				_doors[u.id] = [n, n.position, 0.0]
			"wall":
				var n := make("rack", u.get("at", u.pos + Vector3(0, 1.35, 0)), yaw, COPPER, 2.5)
				var w := Models.weapon(u.weapon, Data.weapons[u.weapon].get("default", {}), "none", 1)
				w.transform = Transform3D(Basis(Vector3.UP, PI * 0.5), Vector3(0.02, 0.0, 0.09))
				n.add_child(w)
				var strip := Color(1.0, 0.72, 0.45) * 0.55
				_light(n, n.position + n.basis.z * 0.8, Vector3.INF, strip * 0.5)
				for g: GeometryInstance3D in w.find_children("*", "GeometryInstance3D", true, false):
					_light(g, n.position + n.basis.z * 0.8, Vector3.INF, strip)
			"power":
				var n := make("switch", u.get("at", u.pos), yaw, FOE, 3.0)
				var arm := make("switch_arm", Vector3.ZERO, 0.0, Color.WHITE, 0.0, n)
				_light(arm, n.position + Vector3(0, 1.2, 0))
				_items[u.id] = {"node": n, "arm": arm}
			"perk":
				var p: Dictionary = Data.meta.perks[u.perk]
				var n := make("dispenser", u.get("at", u.pos), yaw, Color(p.color), 0.15)
				var l := Label3D.new()
				l.text = p.name.to_upper()
				l.font = Kit.head
				l.font_size = 76
				l.pixel_size = 0.0021
				l.outline_size = 0
				l.modulate = Color(0.02, 0.02, 0.02)
				l.position = Vector3(0, 1.76, 0.275)
				l.double_sided = false
				n.add_child(l)
				_items[u.id] = {"node": n, "perk": u.perk}
			"box":
				var n := make("cache", u.get("at", u.pos), yaw, COPPER, 0.0)
				var lid := make("cache_lid", Vector3.ZERO, 0.0, Color.WHITE, 0.0, n)
				_light(lid, n.position + Vector3(0, 1.0, 0))
				_items[u.id] = {"node": n, "lid": lid, "open": 0.0}
			"core":
				_items[u.id] = {"node": make("core", u.get("at", u.pos), yaw, Color(0.3, 0.8, 1.0), 4.0)}
			"terminal":
				_items[u.id] = {"node": make("terminal", u.get("at", u.pos), yaw, Color(0.25, 0.6, 0.8), 0.8)}
			"pylon":
				_items[u.id] = {"node": make("pylon", u.get("at", u.pos), yaw, Color(0.3, 0.8, 1.0), 0.1)}


func _zombies(dt: float) -> void:
	var s: Object = m.mode
	var t := Time.get_ticks_msec() * 0.001
	for id: String in _doors:
		var d: Array = _doors[id]
		if s.opened.has(id) and d[2] < 1.0:
			d[2] = minf(d[2] + dt * 0.8, 1.0)
			d[0].position.y = d[1].y + smoothstep(0.0, 1.0, d[2]) * 2.5
			_tone(d[0], Color(0.4, 0.9, 0.5), 3.0)
	var boxes: Array = s._boxes()
	for u: Dictionary in m.map.uses:
		if not _items.has(u.id):
			continue
		var it: Dictionary = _items[u.id]
		var n: Node3D = it.node
		match u.kind:
			"power":
				it.arm.rotation.x = lerp_angle(it.arm.rotation.x, 0.0, 0.1)
				it.arm.position.y = move_toward(it.arm.position.y, -0.24 if s.power else 0.0, dt * 0.9)
				_tone(n, Color(0.4, 0.95, 0.5) if s.power else FOE, 3.0 if s.power else 2.0 + sin(t * 4.0))
			"perk":
				_tone(n, Color(Data.meta.perks[it.perk].color), (1.5 + 0.12 * sin(t * 2.0 + n.position.x)) if s.power else 0.12)
			"box":
				var here: bool = boxes.find(u) == s.box
				var open: bool = here and not s.box_state.is_empty()
				it.open = move_toward(it.open, 1.0 if open else 0.0, dt * 3.0)
				var hinge := Vector3(0, 0.56, -0.36)
				it.lid.transform = Transform3D(Basis(), hinge) * Transform3D(Basis(Vector3.RIGHT, -1.75 * smoothstep(0.0, 1.0, it.open)), Vector3.ZERO) * Transform3D(Basis(), -hinge)
				_tone(n, COPPER, (2.6 + sin(t * 2.2)) if here else 0.0)
				_offer(it, n, s.box_state if here else {}, t)
			"core":
				n.visible = s.egg == s.Egg.CORES and u.id in s.cores
			"terminal":
				var live: bool = s.egg in [s.Egg.TERMINAL, s.Egg.PURGE]
				_tone(n, Color(1.0, 0.45, 0.2) if live else Color(0.25, 0.6, 0.8), (2.0 + sin(t * 6.0)) if live else (0.8 if s.power else 0.05))
			"pylon":
				var k: float = s.charge.get(u.id, 0) / 10.0
				_tone(n, Color(0.3, 0.8, 1.0), 0.05 + k * 5.0 + (sin(t * 8.0) * 0.5 * k))
	_pickups(s, t)


## Weapons flicker past inside the open cache until one stays.
func _offer(it: Dictionary, n: Node3D, st: Dictionary, t: float) -> void:
	var want := ""
	if st:
		var pool: Array = Data.meta.box
		want = st.weapon if st.open else pool[int(t * 7.0) % pool.size()]
	if it.get("shown", "") != want:
		it.shown = want
		if it.has("gun"):
			it.gun.queue_free()
			it.erase("gun")
		if want:
			var w := Models.weapon(want, Data.weapons[want].get("default", {}), "none", 1)
			n.add_child(w)
			for g: GeometryInstance3D in w.find_children("*", "GeometryInstance3D", true, false):
				g.set_instance_shader_parameter("sh_r", Vector4(0, 0.5, 0, 0.7))
				g.set_instance_shader_parameter("sh_g", Vector4(0, 0.35, 0, 0.5))
				g.set_instance_shader_parameter("sh_b", Vector4(0, 0.2, 0, 0.35))
			it.gun = w
	if it.has("gun"):
		it.gun.transform = Transform3D(Basis(Vector3.UP, PI * 0.5), Vector3(0.1, 0.55 + 0.55 * it.open + sin(t * 2.0) * 0.02, 0.0))


func _pickups(s: Object, t: float) -> void:
	for id: Variant in s.drops:
		if not _drops.has(id):
			var d: Dictionary = s.drops[id]
			var n := make("drop_" + d.kind, d.pos + Vector3(0, 1.0, 0), 0.0, DROP[d.kind], 4.0)
			_drops[id] = n
			Sfx.at("drop", d.pos, 0.0, 6.0, 40.0)
	for id: Variant in _drops.keys():
		var n: Node3D = _drops[id]
		if not s.drops.has(id):
			n.queue_free()
			_drops.erase(id)
			continue
		n.rotation.y = t * 1.6
		n.position.y = s.drops[id].pos.y + 1.0 + sin(t * 2.0) * 0.06
		n.visible = s.drops[id].t > 6.0 or fmod(t, 0.4) < 0.25


func effect(kind: String, at: Vector3, _list: Array) -> void:
	match kind:
		"door":
			for i in 8:
				stage.fx.spawn(Fx.SMOKE, at + Vector3(randf_range(-1, 1), randf_range(0, 0.4), randf_range(-1, 1)), Vector3(randf_range(-1, 1), 0.5, randf_range(-1, 1)), [0.4, 2.0], 1.4, Color(stage.fx._lit(at), 0.5), 0.0, 1.0)
		"power", "box", "core":
			stage.fx.flash_light(at + Vector3(0, 1.2, 0), COPPER if kind == "box" else Color(0.4, 0.8, 1.0), 4.0, 8.0, 4.0)
			for i in 14:
				stage.fx.spawn(Fx.SPARK, at + Vector3(0, 1.0, 0), Fx._rand() * randf_range(1.0, 5.0), [0.02, 0.01], randf_range(0.3, 0.8), Color(0.6, 0.85, 1.0, 2.5) if kind != "box" else Color(1.0, 0.6, 0.3, 2.5), 6.0, 1.0, 0.014)
