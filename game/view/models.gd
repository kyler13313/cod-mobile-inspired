class_name Models
## Builds weapons and soldiers from the art files: meshes, baked texture sets, attachments, camouflage.

const WEAPONS := "res://assets/weapons/"
const PEOPLE := "res://assets/characters/"

static var _mats := {}


## Texture set as a material. kind: shader file name. Low quality uses the small set.
static func material(path: String, shader: String, lo := false) -> ShaderMaterial:
	var key := "%s|%s|%s" % [path, shader, lo]
	if not _mats.has(key):
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/%s.gdshader" % shader)
		var base := path + ("_lo" if lo else "")
		for k: String in ["albedo", "orm", "normal"]:
			m.set_shader_parameter(k + "_tex", load("%s_%s.webp" % [base, k]))
		_mats[key] = m
	return _mats[key]


static func _camo(base: ShaderMaterial, camo: String) -> ShaderMaterial:
	var c: Dictionary = Data.meta.camos[camo]
	if not c.has("colors"):
		return base
	var m: ShaderMaterial = base.duplicate()
	m.set_shader_parameter("camo_tex", load("res://assets/textures/camo%d.webp" % int(c.kind)))
	for i in 3:
		m.set_shader_parameter(["camo_a", "camo_b", "camo_c"][i], Color(c.colors[i]))
	m.set_shader_parameter("camo_scale", c.scale)
	m.set_shader_parameter("camo_metal", c.get("metal", 0.0))
	return m


## mats: node name -> material, "*" for everything else.
static func _dress(n: Node, mats: Dictionary) -> void:
	if n is MeshInstance3D:
		n.material_override = mats.get(String(n.name), mats["*"])
	for c in n.get_children():
		_dress(c, mats)


## A weapon with its attachments mounted. lod 0: first person, 1: in someone else's hands.
static func weapon(id: String, att := {}, camo := "none", lod := 1) -> Node3D:
	var root: Node3D = load(WEAPONS + id + ".glb").instantiate()
	root.name = "weapon"
	var sh := "weapon_view" if lod == 0 else "weapon"
	_dress(root, {"*": _camo(material(WEAPONS + id, sh, lod > 0), camo), "glow": glow(Color(0.35, 0.75, 1.0), 5.0)})
	var parts: Dictionary = {}
	var kit := func(part: String) -> Node3D:
		if not parts.has("attach"):
			parts.attach = (load(WEAPONS + "attach.glb") as PackedScene).instantiate()
		var n: Node3D = parts.attach.find_child(part, true, false)
		n.owner = null
		n.get_parent().remove_child(n)
		return n
	var mount := func(part: String, socket: String) -> Node3D:
		var s: Node3D = root.find_child(socket, true, false)
		if s == null:
			return null
		var n: Node3D = kit.call(part)
		n.transform = Transform3D()
		s.add_child(n)
		_dress(n, {"*": lens(part) if part.ends_with("_lens") else material(WEAPONS + "attach", sh, lod > 0)})
		return n
	if att.has("optic"):
		var irons := root.find_child("irons", true, false)
		if irons:
			irons.visible = false
		mount.call(att.optic, "s_optic")
		if lod == 0:
			var l: Node3D = mount.call(att.optic + "_lens", "s_optic")
			l.name = "lens"
	if att.has("muzzle"):
		mount.call(att.muzzle, "s_muzzle")
	if att.has("under"):
		mount.call(att.under, "s_under")
	if att.has("side"):
		mount.call(att.side, "s_side")
	if att.get("mag", "") == "extmag":
		var mag: Node3D = root.find_child("mag", true, false)
		if mag:
			mag.scale.y *= 1.28
	if parts.has("attach"):
		parts.attach.free()
	return root


static func glow(c: Color, power: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color.BLACK
	m.emission_enabled = true
	m.emission = c
	m.emission_energy_multiplier = power
	return m


static func lens(part: String) -> ShaderMaterial:
	var key := "lens|" + part
	if not _mats.has(key):
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/lens.gdshader")
		var id := part.trim_suffix("_lens")
		m.set_shader_parameter("kind", int(Data.attachments.get(id, {}).get("reticle", 3)))
		_mats[key] = m
	return _mats[key]


static func gear(part: String, view := false) -> Node3D:
	var all: Node3D = load(WEAPONS + "gear.glb").instantiate()
	var n: Node3D = all.find_child(part, true, false)
	n.owner = null
	n.get_parent().remove_child(n)
	all.free()
	n.transform = Transform3D()
	_dress(n, {"*": material(WEAPONS + "gear", "weapon_view" if view else "weapon", not view)})
	return n


static func soldier(kind: String, lo := false) -> Node3D:
	var root: Node3D = load(PEOPLE + kind + ".glb").instantiate()
	_dress(root, {"*": material(PEOPLE + kind, "object", lo)})
	return root
