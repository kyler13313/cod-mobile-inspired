class_name Papers
extends Node3D
## Sheets lying and hanging around a level, for whoever looks. What they say stands in data/papers.json; art/papers.py draws them from the same words.

const SIZE := Vector2(0.26, 0.366)

var _sheets := []  ## [document, middle, way it faces]


func setup(map_id: String, field: LightField) -> void:
	for d: Dictionary in Data.papers:
		if d.map != map_id:
			continue
		var at := Vector3(d.at[0], d.at[2], -d.at[1])
		var n := Vector3(d.n[0], d.n[2], -d.n[1])
		var up := Vector3.FORWARD if absf(n.y) > 0.9 else Vector3.UP
		var x := up.cross(n).normalized()
		var k := MeshInstance3D.new()
		k.mesh = _sheet(1.3 if d.style == "poster" else 1.0, hash(d.id), absf(n.y) < 0.9)
		k.transform = Transform3D(Basis(n, deg_to_rad(float(d.turn))) * Basis(x, n.cross(x), n), at)
		var mat := ShaderMaterial.new()
		mat.shader = load("res://shaders/paper.gdshader")
		mat.set_shader_parameter("page", picture(d.id))
		k.material_override = mat
		k.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		k.visibility_range_end = 22.0
		k.name = d.id
		add_child(k)
		var s := field.sample(at + n * 0.3)
		for i in 3:
			k.set_instance_shader_parameter(["sh_r", "sh_g", "sh_b"][i], s[i])
		_sheets.append([d, at, n])


static func picture(id: String) -> Texture2D:
	return load("res://assets/papers/%s.webp" % id)


## The paper somebody is looking at from close by, or nothing. sharp: straight at it.
func near(eye: Vector3, dir: Vector3, sharp := false) -> Dictionary:
	for s: Array in _sheets:
		var d: Vector3 = s[1] - eye
		if d.length() < 2.0 and d.dot(s[2]) < 0.0 and d.normalized().dot(dir) > (0.97 if sharp else 0.80):
			return s[0]
	return {}


## A page that does not lie perfectly flat, and a rim for its shadow.
func _sheet(scale_: float, seed_: int, hangs: bool) -> ArrayMesh:
	var r := RandomNumberGenerator.new()
	r.seed = seed_
	var half := SIZE * scale_ * 0.5
	var corner := Vector2(1.0 if r.randf() < 0.5 else 0.0, 1.0 if hangs or r.randf() < 0.5 else 0.0)  # what hangs curls at the bottom
	var lift := r.randf_range(0.012, 0.03)
	var wave := r.randf() * TAU
	var high := func(u: Vector2) -> float:
		var c := clampf(1.0 - (absf(u.x - corner.x) * 1.5 + absf(u.y - corner.y) * 1.9), 0.0, 1.0)
		return 0.0035 + lift * c * c + 0.0012 * sin(u.y * 9.0 + wave)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var quad := func(a: Vector2, b: Vector2, flat: bool) -> void:
		for u: Vector2 in [a, Vector2(b.x, a.y), b, a, b, Vector2(a.x, b.y)]:
			var h: float = 0.002 if flat else high.call(u)
			var dx: float = 0.0 if flat else high.call(u + Vector2(0.02, 0)) - h
			var dy: float = 0.0 if flat else high.call(u + Vector2(0, 0.02)) - h
			st.set_normal(Vector3(-dx / (0.04 * half.x), dy / (0.04 * half.y), 1.0).normalized())
			st.set_uv(u)
			st.add_vertex(Vector3((u.x * 2.0 - 1.0) * half.x, (1.0 - u.y * 2.0) * half.y, h))
	var e := 0.12
	for q: Array in [[Vector2(-e, -e), Vector2(1 + e, 0)], [Vector2(-e, 1), Vector2(1 + e, 1 + e)], [Vector2(-e, 0), Vector2(0, 1)], [Vector2(1, 0), Vector2(1 + e, 1)]]:
		quad.call(q[0], q[1], true)
	for j in 9:
		for i in 6:
			quad.call(Vector2(i / 6.0, j / 9.0), Vector2((i + 1) / 6.0, (j + 1) / 9.0), false)
	return st.commit()
