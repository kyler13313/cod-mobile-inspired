class_name TestYard
extends GameMap
## A plain arena made of boxes, used only by the automated tests. It is never shipped as a level.


var region := NavigationRegion3D.new()


static func make(zombies := false) -> TestYard:
	var y := TestYard.new()
	y.title = "Test yard"
	y.floor_y = 0.0
	y.bounds = AABB(Vector3(-24, -1, -16), Vector3(48, 8, 32))
	y._box(Vector3(0, -0.5, 0), Vector3(50, 1, 34))
	for s: float in [-1.0, 1.0]:
		y._box(Vector3(25 * s, 2, 0), Vector3(1, 4, 34))
		y._box(Vector3(0, 2, 17 * s), Vector3(50, 4, 1))
	for b: Array in [[-8, -5, 5, 2.6], [8, 5, 5, 2.6], [0, 0, 2.4, 1.1], [-12, 6, 2, 1.1], [12, -6, 2, 1.1], [0, 10, 6, 2.6], [0, -10, 6, 2.6]]:
		y._box(Vector3(b[0], b[3] / 2, b[1]), Vector3(b[2], b[3], 2.2))
	for i in 7:
		y.spawns.append([Vector3(-22, 0, -12 + i * 4), -PI / 2, 1])
		y.spawns.append([Vector3(22, 0, -12 + i * 4), PI / 2, 2])
	y.covers = [Vector3(-8, 0, -3.3), Vector3(8, 0, 3.3), Vector3(-1.8, 0, 0), Vector3(1.8, 0, 0), Vector3(-12, 0, 7.7), Vector3(12, 0, -7.7)]
	y.cover_dirs = [Vector3(0, 0, -1), Vector3(0, 0, 1), Vector3(1, 0, 0), Vector3(-1, 0, 0), Vector3(0, 0, -1), Vector3(0, 0, 1)]
	y.flags = [Vector3(-16, 0, 0), Vector3(0, 0, 4), Vector3(16, 0, 0)]
	y.bombs = [Vector3(16, 0, 9), Vector3(16, 0, -9)]
	y.posts = [Vector3(-8, 0, 1), Vector3(8, 0, -1), Vector3(0, 0, 13), Vector3(0, 0, -13)]
	if zombies:
		for i in 6:
			y.zspawns.append([Vector3(-20 + i * 8, 0, 14 if i % 2 else -14), 0.0, "start", "floor"])
		y.uses = [{"id": "d1", "kind": "door", "pos": Vector3(-4, 0, 0), "cost": 750, "text": "Open", "zones": ["lab"]}, {"id": "w1", "kind": "wall", "pos": Vector3(-20, 0, 0), "weapon": "sable"}, {"id": "pw", "kind": "power", "pos": Vector3(20, 0, 0)}, {"id": "p1", "kind": "perk", "pos": Vector3(20, 0, 5), "perk": "stoic"}, {"id": "b1", "kind": "box", "pos": Vector3(0, 0, 6)}, {"id": "b2", "kind": "box", "pos": Vector3(0, 0, -6)}, {"id": "t", "kind": "terminal", "pos": Vector3(20, 0, -5)}]
		for i in 4:
			y.uses.append({"id": "c%d" % i, "kind": "core", "pos": Vector3(-15 + i * 9, 0, 12)})
		for i in 3:
			y.uses.append({"id": "y%d" % i, "kind": "pylon", "pos": Vector3(-10 + i * 10, 0, -12)})
	var nm := NavigationMesh.new()
	nm.cell_size = 0.15
	nm.cell_height = 0.1
	nm.agent_radius = 0.45
	nm.agent_height = 1.8
	nm.agent_max_climb = 0.3
	nm.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
	y.region.navigation_mesh = nm
	y.add_child(y.region)
	y.ready.connect(func() -> void: y.region.bake_navigation_mesh(false))
	return y


func _box(pos: Vector3, size: Vector3) -> void:
	var b := StaticBody3D.new()
	var c := CollisionShape3D.new()
	var s := BoxShape3D.new()
	s.size = size
	c.shape = s
	b.add_child(c)
	b.position = pos
	region.add_child(b)
