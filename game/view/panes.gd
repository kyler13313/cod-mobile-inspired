class_name Panes
extends Node3D
## Windows that break: first a web of cracks around the hit, then shards that tumble out of the frame and stay on the floor.

const RINGS := [0.03, 0.09, 0.2, 0.38, 0.66, 1.1, 1.8, 3.0, 5.0]
const SPOKES := 13
const G := 9.8

var map: GameMap
var fx: Fx
var _mat := ShaderMaterial.new()
var _first := {}  ## window -> where the cracks start, in the plane of the pane
var _mesh := {}  ## window -> MeshInstance3D of its shards
var _age := {}  ## window -> seconds since it gave way


func setup(map_: GameMap, fx_: Fx) -> void:
	map = map_
	fx = fx_
	_mat.shader = load("res://shaders/shards.gdshader")
	_mat.render_priority = 1
	for i in map.windows.size():
		if not map.windows[i][4]:  # open since long before the match: only leftovers
			_show(i, Vector2(0, map.windows[i][3] * 0.6), 1.0 if i % 2 else -1.0, true)
			_since(i, 99.0)


## Window i was hit at a point, in a direction. left: what it still can take. Without a direction it broke before this player arrived.
func hit(i: int, at: Vector3, dir: Vector3, left: float) -> void:
	var w: Array = map.windows[i]
	var p: Vector3 = at - w[0]
	if not _first.has(i):
		_first[i] = Vector2(clampf(p.dot(Vector3.UP.cross(w[1])), -w[2] * 0.42, w[2] * 0.42), clampf(p.y, 0.15, w[3] - 0.15))
	var pane := map.get_node_or_null("Panes/G%d" % i)
	if pane:
		pane.visible = false
	var way: float = 1.0 if dir.dot(w[1]) >= 0.0 else -1.0
	_show(i, _first[i], way, left <= 0.0)
	if left > 0.0:
		return
	var old := dir == Vector3.ZERO
	_since(i, 99.0 if old else 0.0)
	for b: Node3D in map.get_node("Panes").get_children():
		if b.name.begins_with("B%d_" % i):
			_topple(b, w[1] * way, _depth(i, way), old)
	if old:
		return
	var mid: Vector3 = w[0] + Vector3(0, w[3] * 0.5, 0)
	var c := fx._lit(mid)
	for k in [4, 9, 16][fx.quality]:
		var q: Vector3 = mid + Vector3.UP.cross(w[1]) * randf_range(-0.45, 0.45) * w[2] + Vector3(0, randf_range(-0.4, 0.4) * w[3], 0)
		fx.spawn(Fx.SPARK, q, w[1] * way * randf_range(0.5, 3.2) + Vector3(randf_range(-0.7, 0.7), randf_range(0.0, 2.2), randf_range(-0.7, 0.7)), [0.022, 0.012], randf_range(0.4, 0.9), Color(c.r, c.g, c.b) * 4.0, 9.8, 0.4, 0.01)
	fx.chips(mid, w[1] * way, "glass", [8, 18, 34][fx.quality], 2.6, 0.020)
	for k in 1 + fx.quality:
		fx.spawn(Fx.SMOKE, mid + Vector3.UP.cross(w[1]) * randf_range(-0.3, 0.3) * w[2], w[1] * way * 0.8, [0.3, 1.3], randf_range(0.5, 0.9), Color(c, 0.14), 0.3, 1.6, 0.0, randf_range(-0.5, 0.5))


func _process(dt: float) -> void:
	for i: int in _age.keys():
		_age[i] += dt
		_since(i, _age[i])
		if _age[i] > 5.0:
			_age.erase(i)


func _since(i: int, t: float) -> void:
	if t == 0.0:
		_age[i] = 0.0
	(_mesh[i] as MeshInstance3D).set_instance_shader_parameter("since", t)


## How far the floor lies below the sill on one side.
## shortcut: one depth per side, so shards ignore crates below a window; cast a ray per shard if a level puts furniture there.
func _depth(i: int, side: float) -> float:
	var w: Array = map.windows[i]
	var from: Vector3 = w[0] + w[1] * side * 0.8 + Vector3(0, 0.4, 0)
	var q := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, from - Vector3(0, 9, 0), Actor.SOLID))
	return w[0].y - q.position.y if q else 1.0


func _show(i: int, from: Vector2, way: float, broken: bool) -> void:
	var w: Array = map.windows[i]
	var n: MeshInstance3D = _mesh.get(i)
	if n == null:
		n = MeshInstance3D.new()
		n.transform = Transform3D(Basis.looking_at(-w[1]), w[0])
		n.material_override = _mat
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		n.custom_aabb = AABB(Vector3(-w[2] * 0.5 - 2.0, -6.0, -4.5), Vector3(w[2] + 4.0, w[3] + 7.0, 9.0))
		n.visibility_range_end = 45.0
		add_child(n)
		_mesh[i] = n
		var c := fx._lit(w[0] + Vector3(0, w[3] * 0.5, 0))
		n.set_instance_shader_parameter("light", Vector3(c.r, c.g, c.b))
	n.mesh = _shards(i, from, way, broken)
	n.set_instance_shader_parameter("since", -1.0)


func _shards(i: int, from: Vector2, way: float, broken: bool) -> ArrayMesh:
	var w: Array = map.windows[i]
	var half: float = w[2] * 0.5 - 0.055
	var top: float = w[3] - 0.055
	var frame := PackedVector2Array([Vector2(-half, 0.055), Vector2(half, 0.055), Vector2(half, top), Vector2(-half, top)])
	var deep := {1.0: _depth(i, 1.0), -1.0: _depth(i, -1.0)} if broken else {}
	var r := RandomNumberGenerator.new()
	r.seed = i * 7919 + 13
	var turn := r.randf() * TAU
	var spoke := []
	for s in SPOKES:
		spoke.append(turn + (s + r.randf_range(-0.34, 0.34)) * TAU / SPOKES)
	var web := []
	for k in RINGS.size():
		var row := PackedVector2Array()
		for s in SPOKES:
			row.append(from + Vector2.from_angle(spoke[s] + r.randf_range(-0.07, 0.07)) * RINGS[k] * r.randf_range(0.78, 1.22))
		web.append(row)
	var out := []
	for k in 5:
		out.append([PackedVector3Array(), PackedVector2Array(), PackedVector2Array(), PackedFloat32Array(), PackedFloat32Array()][k])
	for k in RINGS.size() - 1:
		for s in SPOKES:
			var t := (s + 1) % SPOKES
			var cell := PackedVector2Array([web[k][s], web[k][t], web[k + 1][t], web[k + 1][s]])
			for p: PackedVector2Array in Geometry2D.intersect_polygons(cell, frame):
				if p.size() == 4 and k > 2 and r.randf() < 0.5:
					_shard(out, r, PackedVector2Array([p[0], p[1], p[2]]), from, way, frame, deep)
					_shard(out, r, PackedVector2Array([p[0], p[2], p[3]]), from, way, frame, deep)
				else:
					_shard(out, r, p, from, way, frame, deep)
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = out[0]
	arr[Mesh.ARRAY_TEX_UV] = out[1]
	arr[Mesh.ARRAY_TEX_UV2] = out[2]
	arr[Mesh.ARRAY_CUSTOM0] = out[3]
	arr[Mesh.ARRAY_CUSTOM1] = out[4]
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, [], {}, Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT | Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT)
	return m


## One piece of glass as a fan around its middle, so that every pixel knows how far the rim is.
func _shard(out: Array, r: RandomNumberGenerator, p: PackedVector2Array, from: Vector2, way: float, frame: PackedVector2Array, deep: Dictionary) -> void:
	var mid := Vector2.ZERO
	var held := false
	for q in p:
		mid += q / p.size()
		held = held or q.x < frame[0].x + 0.004 or q.x > frame[2].x - 0.004 or q.y < frame[0].y + 0.004 or q.y > frame[2].y - 0.004
	var size_ := mid.distance_to(p[0])
	var far := mid.distance_to(from)
	var near := exp(-far * 1.1)
	var a := [mid.x, mid.y, -1.0, 0.0]
	var v := Vector3.ZERO
	var late := 0.0
	var spin := 0.0
	if deep and not (held and size_ < 0.17 and r.randf() < 0.6):
		var side := way if r.randf() < 0.84 else -way
		var up := r.randf_range(-0.3, 1.7) * near
		var fall: float = mid.y + deep[side] - r.randf_range(0.006, 0.03)
		var t := (up + sqrt(up * up + 2.0 * G * maxf(fall, 0.05))) / G
		v = Vector3((mid.x - from.x) * r.randf_range(0.1, 0.7) + r.randf_range(-0.15, 0.15), 0.0, (0.28 + pow(r.randf(), 1.6) * (0.6 + 2.4 * near)) * side) / t
		v.y = up
		a[2] = t
		a[3] = r.randf_range(-PI, PI)
		late = far * 0.05 + r.randf() * 0.06 + (r.randf() * 0.55 if r.randf() < 0.16 else 0.0)
		spin = (PI * r.randi_range(0, 2) + PI * 0.5) * (1.0 if r.randf() < 0.5 else -1.0)
	var odd := r.randf()
	for k in p.size():
		var b := p[k]
		var c := p[(k + 1) % p.size()]
		var rim := mid.distance_to(Geometry2D.get_closest_point_to_segment_uncapped(mid, b, c))
		for q: Array in [[mid, rim], [b, 0.0], [c, 0.0]]:
			out[0].append(Vector3(q[0].x, q[0].y, 0))
			out[1].append(Vector2(q[1], odd))
			out[2].append(Vector2(late, spin))
			out[3].append_array(PackedFloat32Array(a))
			out[4].append_array(PackedFloat32Array([v.x, v.y, v.z]))


## The uprights of the frame go with the glass.
func _topple(b: Node3D, way: Vector3, deep: float, at_once: bool) -> void:
	var t := sqrt(2.0 * maxf(deep, 0.1) / G)
	var end := b.position + way * (0.35 + 0.1 * randf()) - Vector3(0, deep - 0.03, 0)
	var lie := Basis(Vector3.UP.cross(way), PI * 0.5) * b.basis
	if at_once:
		b.transform = Transform3D(lie, end)
		return
	var tw := b.create_tween().set_parallel()
	tw.tween_property(b, "position:x", end.x, t)
	tw.tween_property(b, "position:z", end.z, t)
	tw.tween_property(b, "position:y", end.y, t).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_property(b, "quaternion", lie.get_rotation_quaternion(), t).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
