class_name Data
## Static game tables. Weapons, attachments and modes are data, so adding content does not mean touching code.

static var weapons: Dictionary = _read("weapons")
static var attachments: Dictionary = _read("attachments")
static var meta: Dictionary = _read_meta()
static var papers: Array = JSON.parse_string(FileAccess.get_file_as_string("res://data/papers.json"))  ## things to find and read; not part of the rules
static var weapon_ids: Array = weapons.keys() + ["knife"]
static var _stats := {}
## Fingerprint of the tables, so that two phones only play together with the same numbers.
static var digest: String = (str(weapons) + str(attachments) + str(meta)).md5_text()


static func _read(file: String) -> Dictionary:
	var d: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://data/%s.json" % file))
	assert(d is Dictionary, "broken table " + file)
	return d


## Maps that are not part of this build are not offered, and neither are modes left without one.
static func _read_meta() -> Dictionary:
	var d := _read("meta")
	for id: String in d.maps.keys():
		if not ResourceLoader.exists("res://maps/%s/%s.scn" % [id, id]):
			d.maps.erase(id)
	if not OS.has_feature("editor"):  # the automated tests play every mode on a map of their own
		for id: String in d.modes.keys():
			if not d.maps.values().any(func(m: Dictionary) -> bool: return id in m.modes):
				d.modes.erase(id)
	return d


static func fits(att: String, weapon: String) -> bool:
	var a: Dictionary = attachments.get(att, {})
	var w: Dictionary = weapons.get(weapon, {})
	if a.is_empty() or w.is_empty() or not a.slot in meta.class_slots[w["class"]]:
		return false
	return not a.has("only") or w["class"] in a.only


## Weapon stats with attachments applied. att: {slot: attachment id}
static func stats(id: String, att: Dictionary = {}) -> Dictionary:
	var key := id + str(att)
	if _stats.has(key):
		return _stats[key]
	var w: Dictionary = weapons.get(id, {"name": "Field Knife", "class": "melee", "slot": 0, "fire": "melee", "rpm": 90, "dmg": [0, 0], "range": [1, 2], "head": 1, "limb": 1, "mag": 1, "reserve": 0, "style": "knife", "reload": 1, "reload_empty": 1, "ads": 0.2, "zoom": 1, "hip": 0, "aim": 0, "bloom": 0, "recoil": [0, 0], "kick": 0, "move": 1.08, "sound": "knife", "unlock": 99, "price": 0}).duplicate(true)
	w.id = id
	w.att = {}
	for slot: String in att:
		var a: String = att[slot]
		if not fits(a, id) or attachments[a].slot != slot:
			continue
		w.att[slot] = a
		var mods: Dictionary = attachments[a].mods
		for m: String in mods:
			var k: float = mods[m]
			match m:
				"recoil", "range":
					w[m] = [w[m][0] * k, w[m][1] * k]
				"mag":
					w.mag = roundf(w.mag * k)
				"reload":
					w.reload *= k
					w.reload_empty *= k
				_:
					w[m] *= k
	w.silent = w.att.get("muzzle", "") == "suppressor"
	w.interval = 60.0 / w.rpm
	w.index = weapon_ids.find(id)
	_stats[key] = w
	return w


## Removes anything from a loadout that does not exist, does not fit or is not a string. Used on data from disk and from the network.
static func clean_loadout(d: Variant) -> Dictionary:
	var src: Dictionary = d if d is Dictionary else {}
	var out := {}
	for k: Array in [["primary", 0, "corvid"], ["secondary", 1, "warden"]]:
		var id: Variant = src.get(k[0])
		if not (id is String and weapons.has(id) and weapons[id].slot == k[1] and weapons[id]["class"] != "wonder"):
			id = k[2]
		var att := {}
		var raw: Variant = src.get(k[0] + "_att")
		if raw is Dictionary:
			for s: Variant in raw:
				if s is String and raw[s] is String and attachments.has(raw[s]) and attachments[raw[s]].slot == s and fits(raw[s], id):
					att[s] = raw[s]
		elif weapons[id].has("default"):
			att = weapons[id].default.duplicate()
		var camo: Variant = src.get(k[0] + "_camo")
		out[k[0]] = id
		out[k[0] + "_att"] = att
		out[k[0] + "_camo"] = camo if camo is String and meta.camos.has(camo) else "none"
	for k: Array in [["lethal", "frag"], ["tactical", "flash"]]:
		var e: Variant = src.get(k[0])
		out[k[0]] = e if e is String and meta.equipment.has(e) and meta.equipment[e].kind == k[0] else k[1]
	return out


static func clean_name(s: Variant) -> String:
	var t := (s as String if s is String else "").strip_edges().strip_escapes()
	return t.left(16) if t else "Operator"
