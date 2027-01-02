extends SceneTree
## Turns a level exported by art/mapkit.py into a playable scene with compressed meshes, LODs, collision, occluders and a navigation mesh.
##   godot --headless --path game --script res://tools/build_map.gd -- coldharbor [art/out folder]

var bin: PackedByteArray


func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	var id := a[0]
	var src := a[1] if a.size() > 1 else ProjectSettings.globalize_path("res://").path_join("../art/out/" + id)
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(src.path_join("map.json")))
	bin = FileAccess.get_file_as_bytes(src.path_join("mesh.bin"))
	var map := GameMap.new()
	map.name = id.to_pascal_case()
	map.title = doc.title
	map.floor_y = doc.floor
	var b: Array = doc.bounds
	map.bounds = AABB(Vector3(b[0], -2, -b[3]), Vector3(b[1] - b[0], 16, b[3] - b[2]))
	var chunks := _node(Node3D.new(), "Chunks", map, map)
	var tris := 0
	for r: Dictionary in doc.meshes:
		var mi := MeshInstance3D.new()
		mi.mesh = _mesh(r, r.lit == "vx")
		mi.set_meta("lit", r.lit)
		mi.set_meta("zone", String(r.name).get_slice("_", 0))
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if mi.get_meta("zone") != "far" else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_node(mi, r.name, chunks, map)
		tris += int(r.tris)
	for k: String in ["decals", "glass", "mesh"]:
		if doc.get(k):
			var mi := MeshInstance3D.new()
			mi.mesh = _mesh(doc[k], false)
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			_node(mi, k.capitalize(), map, map)
	# collision, one body per surface
	var source := NavigationMeshSourceGeometryData3D.new()
	var solids := _node(Node3D.new(), "Solids", map, map)
	for surf: String in doc.collision:
		var v := _vec3(doc.collision[surf])
		var faces := _clockwise(v)
		var body := StaticBody3D.new()
		body.collision_layer = 1
		body.collision_mask = 0
		body.set_meta("surface", surf)
		_node(body, surf.capitalize(), solids, map)
		var shape := ConcavePolygonShape3D.new()
		shape.backface_collision = true
		shape.set_faces(faces)
		var cs := CollisionShape3D.new()
		cs.shape = shape
		_node(cs, "Shape", body, map)
		source.add_faces(faces, Transform3D())
	if doc.occluders:
		var v := _vec3(doc.occluders)
		var idx := PackedInt32Array(range(v.size()))
		var oc := ArrayOccluder3D.new()
		oc.set_arrays(v, idx)
		var oi := OccluderInstance3D.new()
		oi.occluder = oc
		_node(oi, "Occluders", map, map)
	# walkable surface; doors are baked shut, GameMap adds the floor below them when they open
	for u: Dictionary in doc.marks.get("uses", []):
		if u.kind == "door":
			var slab := BoxMesh.new()
			slab.size = Vector3(2.5, 2.7, 0.24)
			source.add_mesh(slab, Transform3D(Basis(Vector3.UP, deg_to_rad(float(u.yaw))), _g(u.at) + Vector3(0, 1.35, 0)))
	var nm := NavigationMesh.new()
	nm.cell_size = 0.1
	nm.cell_height = 0.1
	nm.agent_radius = 0.4  # a soldier is 0.32 wide; with 0.1 cells a door of 1.1 m still connects two rooms
	nm.agent_height = 1.5
	nm.agent_max_climb = 0.3
	nm.agent_max_slope = 48.0
	nm.region_min_size = 6.0
	nm.edge_max_error = 1.1
	nm.edge_max_length = 9.0
	nm.filter_low_hanging_obstacles = true
	nm.filter_ledge_spans = false
	nm.filter_walkable_low_height_spans = true
	nm.filter_baking_aabb = AABB(Vector3(b[0], float(doc.floor) - 0.6, -b[3]), Vector3(b[1] - b[0], float(doc.get("nav_height", 7.0)), b[3] - b[2]))
	NavigationServer3D.bake_from_source_geometry_data(nm, source)
	_keep_reachable(nm, doc)
	var region := NavigationRegion3D.new()
	region.navigation_mesh = nm
	_node(region, "Navigation", map, map)
	# markers
	var m: Dictionary = doc.marks
	for s: Array in m.get("spawns", []):
		map.spawns.append([_g(s), deg_to_rad(float(s[3])), int(s[4])])
	map.flags = PackedVector3Array(Array(m.get("flags", [])).map(_g))
	map.bombs = PackedVector3Array(Array(m.get("bombs", [])).map(_g))
	map.posts = PackedVector3Array(Array(m.get("posts", [])).map(_g))
	for c: Array in doc.cover:
		map.covers.append(_g(c))
		map.cover_dirs.append(Vector3(c[3], 0, -c[4]))
	for u: Dictionary in m.get("uses", []):
		var d := u.duplicate()
		for k: String in ["pos", "at", "release"]:
			if d.has(k):
				d[k] = _g(d[k])
		if d.has("yaw"):
			d.yaw = deg_to_rad(float(d.yaw))
		if d.has("size"):
			d.size = Vector3(d.size[0], d.size[2], d.size[1])
		map.uses.append(d)
	for z: Array in m.get("zones", []):  # [id, x0, x1, y0, y1, z0, z1]
		if not map.zones.has(z[0]):
			map.zones[z[0]] = []
		map.zones[z[0]].append(AABB(Vector3(z[1], z[5], -z[4]), Vector3(z[2] - z[1], z[6] - z[5], z[4] - z[3])))
	for s: Array in m.get("zspawns", []):  # [x, y, z, yaw, zone, kind]
		map.zspawns.append([_g(s), deg_to_rad(float(s[3])), s[4], s[5]])
	map.ambience = doc.env.get("ambience", "port")
	map.look = {"env": doc.env, "moon": doc.moon, "lamps": doc.lamps, "reflect": doc.reflect, "range": doc.range, "gain": doc.gain, "wet": doc.wet, "snow": doc.snow}
	var roof := Image.create_from_data(int(doc.roof.size[0]), int(doc.roof.size[1]), false, Image.FORMAT_RF, _bytes(doc.roof.data))
	roof.convert(Image.FORMAT_RH)
	map.look.roof = ImageTexture.create_from_image(roof)
	map.look.roof_area = Vector4(b[0], -b[3], b[1] - b[0], b[3] - b[2])
	var f := LightField.new()
	var p: Dictionary = doc.probes
	f.origin = Vector3(p.origin[0], p.origin[1], p.origin[2])
	f.step = Vector3(p.step[0], p.step[1], p.step[2])
	f.size = Vector3i(p.size[0], p.size[1], p.size[2])
	f.grid = _bytes(p.grid).to_int32_array()
	f.sh = _bytes(p.sh).to_float32_array()
	f.gain = doc.gain
	map.field = f
	var out := "res://maps/%s/%s.scn" % [id, id]
	if ResourceLoader.exists("res://maps/%s/radar.webp" % id):
		map.radar = load("res://maps/%s/radar.webp" % id)
	var ps := PackedScene.new()
	var err := ps.pack(map)
	if err == OK:
		err = ResourceSaver.save(ps, out, ResourceSaver.FLAG_COMPRESS)
	print("%s: %d chunks, %d triangles, %d navigation polygons, %d covers, %d spawns -> %s (%s, %.1f MB)" % [id, doc.meshes.size(), tris, nm.get_polygon_count(), map.covers.size(), map.spawns.size(), out, error_string(err), FileAccess.get_file_as_bytes(out).size() / 1e6])
	var ok := err == OK and nm.get_polygon_count() > 0
	map.free()
	quit(0 if ok else 1)


func _node(n: Node, name: String, parent: Node, owner_: Node) -> Node:
	n.name = name
	parent.add_child(n)
	n.owner = owner_
	return n


## Level coordinates (x east, y north, z up) to Godot.
func _g(p: Array) -> Vector3:
	return Vector3(p[0], p[2], -p[1])


func _bytes(ref: Array) -> PackedByteArray:
	return bin.slice(int(ref[0]), int(ref[0]) + int(ref[1]))


func _vec3(ref: Array) -> PackedVector3Array:
	return _bytes(ref).to_vector3_array()


func _clockwise(v: PackedVector3Array) -> PackedVector3Array:
	var out := v.duplicate()
	for i in range(0, v.size(), 3):
		out[i + 1] = v[i + 2]
		out[i + 2] = v[i + 1]
	return out


func _mesh(r: Dictionary, lods: bool) -> ArrayMesh:
	var n := int(r.n)
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = _vec3(r.pos)
	arr[Mesh.ARRAY_NORMAL] = _vec3(r.nrm)
	arr[Mesh.ARRAY_TANGENT] = _bytes(r.tan).to_float32_array()
	arr[Mesh.ARRAY_TEX_UV] = _bytes(r.uv).to_vector2_array()
	arr[Mesh.ARRAY_COLOR] = _bytes(r.col).to_color_array()
	# The Compatibility renderer hands a shader only the first number of the byte formats and the first two of RGBA_HALF (4.7.2, gles3/storage/mesh_storage.cpp),
	# so bytes travel as one whole number below 2^24, which a float holds exactly. world.gdshaderinc, glass and mesh take them apart.
	var b := _bytes(r.c0)
	var c0 := PackedFloat32Array()
	c0.resize(n)
	for i in n:
		c0[i] = b[i * 4] | b[i * 4 + 3] << 5 | b[i * 4 + 1] << 8 | b[i * 4 + 2] << 16  # layer, light page, glow, bare
	arr[Mesh.ARRAY_CUSTOM0] = c0
	arr[Mesh.ARRAY_INDEX] = _bytes(r.idx).to_int32_array()
	var flags: int = Mesh.ARRAY_CUSTOM_R_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
	if r.lit == "lm":
		arr[Mesh.ARRAY_TEX_UV2] = _bytes(r.uv2).to_vector2_array()
	else:
		var li := _bytes(r.light).to_float32_array()
		var ra := _bytes(r.ratio).to_float32_array()
		var c2 := PackedFloat32Array()
		c2.resize(n)
		var half := PackedByteArray([0, 0])
		for i in n:
			var w := 0
			for k in 3:
				half.encode_half(0, li[i * 3 + k])  # the zeros this leaves behind keep the file small
				li[i * 3 + k] = half.decode_half(0)
				w |= (roundi(clampf(ra[i * 3 + k] * 0.5, -1.0, 1.0) * 127.0) + 127) << 8 * k
			c2[i] = w
		arr[Mesh.ARRAY_CUSTOM1] = li
		arr[Mesh.ARRAY_CUSTOM2] = c2
		flags |= (Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT) | (Mesh.ARRAY_CUSTOM_R_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM2_SHIFT)
	flags |= Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES
	var im := ImporterMesh.new()
	im.add_surface(Mesh.PRIMITIVE_TRIANGLES, arr, [], {}, null, r.name, flags)
	if lods:
		im.generate_lods(25.0, 60.0, [])
	return im.get_mesh()


## Roof tops and container lids nobody can walk to would only mislead the bots: keep what is connected to the spawn points.
func _keep_reachable(nm: NavigationMesh, doc: Dictionary) -> void:
	var v := nm.get_vertices()
	var n := nm.get_polygon_count()
	var by_edge := {}
	for i in n:
		var p := nm.get_polygon(i)
		for k in p.size():
			var a := mini(p[k], p[(k + 1) % p.size()])
			var b := maxi(p[k], p[(k + 1) % p.size()])
			var key := a * 1000003 + b
			if not by_edge.has(key):
				by_edge[key] = []
			by_edge[key].append(i)
	var next := []
	for i in n:
		next.append([])
	for e: Array in by_edge.values():
		for i: int in e:
			for j: int in e:
				if i != j:
					next[i].append(j)
	var keep := {}
	var open: Array[int] = []
	for s: Array in doc.marks.get("spawns", []) + doc.marks.get("zspawns", []):
		var at := _g(s)
		var best := -1
		var bd := 4.0
		for i in n:
			var c := Vector3.ZERO
			var p := nm.get_polygon(i)
			for k in p:
				c += v[k]
			c /= p.size()
			for k in p:
				var d := minf(v[k].distance_squared_to(at), c.distance_squared_to(at))
				if d < bd:
					bd = d
					best = i
		if best >= 0 and not keep.has(best):
			keep[best] = true
			open.append(best)
	while not open.is_empty():
		for j: int in next[open.pop_back()]:
			if not keep.has(j):
				keep[j] = true
				open.append(j)
	var polys := []
	for i in n:
		if keep.has(i):
			polys.append(nm.get_polygon(i))
	nm.clear_polygons()
	for p: PackedInt32Array in polys:
		nm.add_polygon(p)
	print("navigation: kept %d of %d polygons" % [polys.size(), n])
