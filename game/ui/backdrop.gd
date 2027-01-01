class_name Backdrop
extends Node3D
## The place behind the menus: the quay of Coldharbor in the rain, with an operator on watch. In the armory the camera moves to the weapon.

const MAP := "res://maps/coldharbor/coldharbor.scn"
## Camera and subject, in level coordinates (x east, y north, z up)
const VIEW := {"home": [Vector3(-3.1, -23.5, 1.45), Vector3(3.5, -14.0, 1.75), 46.0], "weapon": [Vector3(0, 0, 0), Vector3(0, 0, 0), 30.0]}
const POST := Vector3(-0.35, -20.6, 0.0)  ## where the operator stands
const STAND := Vector3(0.4, -21.5, 30.0)  ## the armory's weapon hangs out of sight of the quay

var cam := Camera3D.new()
var look: MapLook
var field: LightField
var _mode := "home"
var _want := {}
var _gun: Node3D
var _key := ""
var _turn := Vector2(-0.35, 0.10)
var _t := 0.0
var _body: BodyView
var _actor: Actor
var _ready_ := false
var _idle := 0.0
var _wall: MeshInstance3D


func _ready() -> void:
	cam.near = 0.05
	cam.far = 420.0
	add_child(cam)
	ResourceLoader.load_threaded_request(MAP)


## Plain dark backing with a soft pool of light: in the armory nothing competes with the weapon.
func _studio() -> MeshInstance3D:
	var q := MeshInstance3D.new()
	q.mesh = QuadMesh.new()
	q.mesh.size = Vector2(12, 6)
	var g := Gradient.new()
	g.colors = PackedColorArray([Color(0.085, 0.105, 0.120), Color(0.030, 0.038, 0.046), Color(0.008, 0.011, 0.014)])
	g.offsets = PackedFloat32Array([0.0, 0.45, 1.0])
	var t := GradientTexture2D.new()
	t.gradient = g
	t.width = 512
	t.height = 512
	t.use_hdr = true
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.48)
	t.fill_to = Vector2(0.5, 0.02)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.disable_fog = true
	m.albedo_texture = t
	q.material_override = m
	q.visible = false
	return q


func _level(p: Vector3) -> Vector3:
	return Vector3(p.x, p.z, -p.y)


func _build(s: PackedScene) -> void:
	_ready_ = true
	App.maps["coldharbor"] = s
	var m: GameMap = s.instantiate()
	m.process_mode = PROCESS_MODE_DISABLED
	add_child(m)
	field = m.field
	look = MapLook.dress(m, Settings.v.quality)
	add_child(look)
	_actor = Actor.new()
	_actor.match_ = null
	_actor.id = 1
	_actor.loadout = Profile.loadout()
	_actor.muted = true
	add_child(_actor)
	_actor.set_physics_process(false)
	_actor.visible = false
	_actor.global_position = _level(POST)
	_dress()
	_wall = _studio()
	add_child(_wall)
	_wall.position = _level(STAND) + Vector3(0, 0.12, -2.5)
	cam.make_current()
	Profile.changed.connect(_dress)


func _dress() -> void:
	var l := Profile.loadout()
	_actor.gun.give(0, l.primary, l.primary_att)
	_actor.gun.items[0].camo = l.primary_camo
	_actor.gun.state = Arsenal.READY
	if _body == null:
		_body = BodyView.new()
		add_child(_body)
		_body.setup(_actor, "vesper")
		_actor.yaw = PI + 0.55
		_body._face = _actor.yaw


func pose(what: String, detail: Variant = null) -> void:
	_mode = what
	if detail is Dictionary:
		_want = detail
	_idle = 0.0


func turn(d: Vector2) -> void:
	_turn += Vector2(d.x * 0.008, d.y * 0.004)
	_turn.y = clampf(_turn.y, -0.7, 0.7)
	_idle = 4.0


func _show() -> void:
	var k := str(_want)
	if k == _key or _want.is_empty():
		return
	_key = k
	if _gun:
		_gun.queue_free()
	if _want.has("gear"):
		_gun = Models.gear(_want.gear)
	else:
		_gun = Models.weapon(_want.id, _want.get("att", {}), _want.get("camo", "none"), 0)
	add_child(_gun)
	# workbench light: warm key from the upper left, cold fill, as the baked probes would describe it
	for g: GeometryInstance3D in _gun.find_children("*", "GeometryInstance3D", true, false) + ([_gun] if _gun is GeometryInstance3D else []):
		g.set_instance_shader_parameter("sh_r", Vector4(-0.26, 0.42, 0.34, 0.62))
		g.set_instance_shader_parameter("sh_g", Vector4(-0.22, 0.40, 0.31, 0.60))
		g.set_instance_shader_parameter("sh_b", Vector4(-0.15, 0.38, 0.28, 0.62))


func _process(dt: float) -> void:
	if not _ready_:
		if ResourceLoader.load_threaded_get_status(MAP) == ResourceLoader.THREAD_LOAD_LOADED:
			_build(ResourceLoader.load_threaded_get(MAP))
		return
	_t += dt
	_idle -= dt
	_wall.visible = _mode == "weapon"
	if _mode == "weapon":
		_show()
		cam.fov = 30.0
		var at := _level(STAND)
		cam.look_at_from_position(at + Vector3(0, 0, 2.2), at, Vector3.UP)
		if _gun:
			if _idle <= 0.0:
				_turn.x += dt * 0.16
			var long: float = 0.26 if _want.has("gear") or Data.weapons.get(_want.get("id", ""), {}).get("class", "") == "pistol" else 0.0
			_gun.global_transform = Transform3D(Basis.from_euler(Vector3(_turn.y, _turn.x + PI * 0.5, 0)), at + Vector3(0, 0.10, long * 3.4))
		if _body:
			_body.visible = false
		return
	if _gun:
		_gun.queue_free()
		_gun = null
		_key = ""
	_body.visible = true
	var v: Array = VIEW.home
	var drift := Vector3(sin(_t * 0.11) * 0.25, 0, sin(_t * 0.17) * 0.05)
	cam.fov = v[2]
	cam.look_at_from_position(_level(v[0]) + drift, _level(v[1]), Vector3.UP)
	_actor.pitch = -0.06 + 0.03 * sin(_t * 0.4)
	_body.update(dt, _level(POST), field, cam.global_position)
