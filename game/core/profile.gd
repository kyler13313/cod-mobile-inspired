extends Node
## Persistent progression: experience, weapon levels, loadouts. No currencies, no timers, no chores.
## Experience is kept per device (a grow-only counter), so merging an offline phone with a server copy never loses or double-counts progress.

signal changed

const FILE := "user://profile.json"
const MAX_LEVEL := 30

var v := {}


func _ready() -> void:
	load_from(Store.read(FILE))


func blank() -> Dictionary:
	return {"version": 1, "device": Crypto.new().generate_random_bytes(8).hex_encode(), "account": Crypto.new().generate_random_bytes(16).hex_encode(), "xp": {}, "weapons": {}, "stats": {}, "loadouts": [
		{"label": "Rifleman", "primary": "corvid", "primary_att": {"optic": "reflex"}}, {"label": "Breacher", "primary": "sable", "secondary": "warden", "tactical": "flash"}, {"label": "Overwatch", "primary": "meridian", "secondary": "magnate", "tactical": "smoke"}, {"label": "Support", "primary": "bulwark"}], "active": 0, "stamp": 0, "best_round": 0, "eggs": {}, "papers": {}}


func load_from(d: Variant) -> void:
	v = blank()
	if d is Dictionary:
		for k: String in d:
			if v.has(k) and (typeof(d[k]) == typeof(v[k]) or d[k] is float):
				v[k] = d[k]
	for i in v.loadouts.size():
		var label: Variant = v.loadouts[i].get("label") if v.loadouts[i] is Dictionary else null
		v.loadouts[i] = Data.clean_loadout(v.loadouts[i])
		v.loadouts[i].label = Data.clean_name(label)
	v.active = clampi(int(v.active), 0, v.loadouts.size() - 1)


## edited: the player changed loadouts. Only that makes this copy the newer one when two devices disagree.
func save(edited := false) -> void:
	if edited:
		v.stamp = int(Time.get_unix_time_from_system())
	Store.write(FILE, v)
	changed.emit()


func loadout() -> Dictionary:
	return v.loadouts[v.active]


static func _sum(counter: Dictionary) -> int:
	var t := 0
	for k: String in counter:
		t += int(counter[k])
	return t


func xp() -> int:
	return _sum(v.xp)


static func xp_for(level: int) -> int:
	return 400 * (level - 1) + 90 * (level - 1) * (level - 1)


static func level_of(total: int) -> int:
	var l := 1
	while l < MAX_LEVEL and total >= xp_for(l + 1):
		l += 1
	return l


func level() -> int:
	return level_of(xp())


func weapon_level(id: String) -> int:
	return clampi(1 + _sum(v.weapons.get(id, {})) / 450, 1, 20)


func add(amount: int, per_weapon: Dictionary = {}) -> void:
	v.xp[v.device] = int(v.xp.get(v.device, 0)) + maxi(amount, 0)
	for id: String in per_weapon:
		var c: Dictionary = v.weapons.get_or_add(id, {})
		c[v.device] = int(c.get(v.device, 0)) + maxi(int(per_weapon[id]), 0)
	save()


func has_weapon(id: String) -> bool:
	return Data.weapons.has(id) and level() >= int(Data.weapons[id].unlock)


func has_attachment(weapon: String, att: String) -> bool:
	return weapon_level(weapon) >= int(Data.attachments[att].level)


func has_camo(weapon: String, camo: String) -> bool:
	return weapon_level(weapon) >= int(Data.meta.camos[camo].level) and v.papers.size() >= int(Data.meta.camos[camo].get("papers", 0))


## True the first time a paper is read.
func found_paper(id: String) -> bool:
	if v.papers.has(id):
		return false
	v.papers[id] = true
	add(100)
	return true


## Conflict-free merge with a copy from another device or the server. Counters take the larger value per device; the newer side wins for loadouts.
func merge(other: Dictionary) -> void:
	absorb(other)
	save()


## Same, without writing to this device's save. The server uses it on stored accounts, so nothing in `other` is trusted.
func absorb(other: Dictionary) -> void:
	_merge_counter(v.xp, other.get("xp"))
	if other.get("weapons") is Dictionary:
		for id: Variant in other.weapons:
			if id is String and Data.weapons.has(id):
				_merge_counter(v.weapons.get_or_add(id, {}), other.weapons[id])
	if other.get("best_round") is float or other.get("best_round") is int:
		v.best_round = clampi(maxi(int(v.best_round), int(other.best_round)), 0, 999)
	if other.get("eggs") is Dictionary:
		for id: Variant in other.eggs:
			if id is String and Data.meta.maps.has(id):
				v.eggs[id] = true
	if other.get("papers") is Dictionary:
		for d: Dictionary in Data.papers:
			if other.papers.has(d.id):
				v.papers[d.id] = true
	if int(other.get("stamp", 0)) > int(v.stamp) and other.get("loadouts") is Array and other.loadouts.size() in range(1, 11):
		var keep := [v.device, v.account]
		var joined := v.duplicate(true)
		joined.merge({"loadouts": other.loadouts.duplicate(true), "active": other.get("active", 0), "stamp": other.stamp}, true)
		load_from(joined)
		v.device = keep[0]
		v.account = keep[1]


static func _merge_counter(a: Dictionary, b: Variant) -> void:
	if b is Dictionary:
		for d: Variant in b:
			if d is String and d.length() == 16 and (b[d] is float or b[d] is int) and (a.has(d) or a.size() < 24):
				a[d] = clampi(maxi(int(a.get(d, 0)), int(b[d])), 0, 100000000)
