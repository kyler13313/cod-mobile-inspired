class_name ArmoryScreen
extends Screen
## Loadouts: pick weapons, mount attachments, choose a finish. The weapon itself stands in the scene behind the page.

const SLOTS := [["primary", "Primary"], ["secondary", "Secondary"], ["lethal", "Lethal"], ["tactical", "Tactical"]]
const PART := {"optic": "Optic", "muzzle": "Muzzle", "under": "Underbarrel", "side": "Rail", "mag": "Magazine", "stock": "Stock"}

var home := true  ## false when opened over a lobby
var _slot := "primary"
var _page := 0  ## 0 weapon, 1 attachments, 2 finish
var _try := {}  ## weapon shown but not (yet) equipped
var _slots := Kit.column(8)
var _list := Kit.column(6)
var _pages := Kit.row(4)
var _kits := Kit.row(4)
var _info := Kit.column(4)
var _drag := false


func build() -> void:
	mouse_filter = MOUSE_FILTER_STOP
	App.pose("weapon")
	var v := shade_sides()
	add_child(v)
	frame("Armory")
	bar.add_child(_kits)
	var r := Kit.row(0)
	r.mouse_filter = MOUSE_FILTER_IGNORE
	body.mouse_filter = MOUSE_FILTER_IGNORE
	r.size_flags_vertical = SIZE_EXPAND_FILL
	body.add_child(r)
	_slots.custom_minimum_size.x = 300
	_slots.mouse_filter = MOUSE_FILTER_IGNORE
	r.add_child(_slots)
	var mid := Kit.column(0)
	mid.mouse_filter = MOUSE_FILTER_IGNORE
	mid.size_flags_horizontal = SIZE_EXPAND_FILL
	mid.alignment = BoxContainer.ALIGNMENT_END
	r.add_child(mid)
	var im := MarginContainer.new()
	im.mouse_filter = MOUSE_FILTER_IGNORE
	im.add_theme_constant_override("margin_left", 36)
	im.add_theme_constant_override("margin_right", 36)
	_info.mouse_filter = MOUSE_FILTER_IGNORE
	im.add_child(_info)
	mid.add_child(im)
	var right := Kit.column(10)
	right.custom_minimum_size.x = 470
	r.add_child(right)
	right.add_child(_pages)
	var s := ScrollContainer.new()
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	s.size_flags_vertical = SIZE_EXPAND_FILL
	right.add_child(s)
	_list.size_flags_horizontal = SIZE_EXPAND_FILL
	s.add_child(_list)
	_fill()


## Dark behind the two columns, open in the middle where the weapon is.
func shade_sides() -> Control:
	var t := TextureRect.new()
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.18, 0.30, 0.62, 0.74, 1.0])
	g.colors = PackedColorArray([Color(Kit.INK, 0.92), Color(Kit.INK, 0.85), Color(Kit.INK, 0.10), Color(Kit.INK, 0.10), Color(Kit.INK, 0.88), Color(Kit.INK, 0.94)])
	var tex := GradientTexture2D.new()
	tex.gradient = g
	tex.width = 256
	tex.height = 2
	t.texture = tex
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.mouse_filter = MOUSE_FILTER_IGNORE
	return Kit.fill(t)


func _kit() -> Dictionary:
	return Profile.v.loadouts[Profile.v.active]


func _gun() -> bool:
	return _slot in ["primary", "secondary"]


func _weapon() -> String:
	return _try.get("id", _kit()[_slot])


func _save() -> void:
	Profile.save(true)
	if Net.role != Net.Role.NONE:
		Net.set_loadout(Profile.loadout())
	_fill()


func _fill() -> void:
	clear(_kits)
	_kits.add_child(Kit.tabs(Profile.v.loadouts.map(func(l: Dictionary) -> String: return l.label), int(Profile.v.active), func(i: int) -> void:
		Profile.v.active = i
		_try = {}
		_save(), 22))
	clear(_slots)
	for s: Array in SLOTS:
		_slots.add_child(_card(s[0], s[1]))
	clear(_pages)
	if _gun():
		var n := Kit.tabs(["Weapon", "Attachments", "Finish"], _page, func(i: int) -> void:
			_page = i
			_fill(), 21, true)
		n.size_flags_horizontal = SIZE_EXPAND_FILL
		_pages.add_child(n)
	clear(_list)
	if not _gun():
		for id: String in Data.meta.equipment:
			if Data.meta.equipment[id].kind == _slot:
				_list.add_child(_gear(id))
	elif _page == 0:
		for id: String in Data.weapons:
			if Data.weapons[id].slot == (0 if _slot == "primary" else 1) and Data.weapons[id]["class"] != "wonder":
				_list.add_child(_arm(id))
	elif _page == 1:
		_parts()
	else:
		for id: String in Data.meta.camos:
			_list.add_child(_finish(id))
	_describe()
	_show()


func _show() -> void:
	if _gun():
		var k := _kit()
		var mine: bool = _weapon() == k[_slot]
		App.pose("weapon", {"id": _weapon(), "att": k[_slot + "_att"] if mine else Data.weapons[_weapon()].get("default", {}), "camo": k[_slot + "_camo"] if mine else "none"})
	else:
		App.pose("weapon", {"gear": _kit()[_slot]})


func _card(slot: String, title: String) -> Control:
	var id: String = _kit()[slot]
	var gun := slot in ["primary", "secondary"]
	var b := Kit.button("", func() -> void:
		_slot = slot
		_try = {}
		_page = 0
		_fill())
	b.custom_minimum_size = Vector2(300, 128 if gun else 74)
	var on := slot == _slot
	b.add_theme_stylebox_override("normal", CutBox.make(Color(Kit.SLATE, 0.92) if on else Color(Kit.METAL, 0.70), 14.0, Color(1, 1, 1, 0.07), 4.0 if on else 0.0))
	var k := Kit.kicker(title)
	k.position = Vector2(18, 8)
	b.add_child(k)
	var n := Kit.label(Data.weapons[id].name if gun else Data.meta.equipment[id].name, 23, Kit.BONE, Kit.head)
	n.position = Vector2(18, 92 if gun else 34)
	b.add_child(n)
	var p := Kit.picture(Kit.shape(id) if gun else Kit.icon(id), Vector2(230, 56) if gun else Vector2(40, 40), Kit.BONE if on else Kit.FOG)
	p.position = Vector2(34, 32) if gun else Vector2(244, 17)
	p.size = p.custom_minimum_size
	b.add_child(p)
	return b


func _tile(name_: String, sub: String, pic: Texture2D, on: bool, need: String, pick: Callable, pic_size := Vector2(110, 40)) -> Button:
	var b := Kit.button("", pick)
	b.custom_minimum_size.y = 68
	b.add_theme_stylebox_override("normal", CutBox.make(Color(Kit.SLATE, 0.95) if on else Color(Kit.METAL, 0.66), 0.0, Color(1, 1, 1, 0.06), 4.0 if on else 0.0))
	var r := Kit.row(14)
	r.mouse_filter = MOUSE_FILTER_IGNORE
	b.add_child(Kit.fill(r))
	r.offset_left = 18
	r.offset_right = -18
	var c := Kit.column(-2)
	c.mouse_filter = MOUSE_FILTER_IGNORE
	c.size_flags_horizontal = SIZE_EXPAND_FILL
	c.size_flags_vertical = SIZE_SHRINK_CENTER
	c.add_child(Kit.label(name_, 22, Kit.BONE if not need else Kit.FOG, Kit.head))
	if sub:
		var l := Kit.label(sub, 15, Kit.FOG, Kit.text)
		l.clip_text = true
		c.add_child(l)
	r.add_child(c)
	if need:
		r.add_child(Kit.label(need, 16, Kit.FOG, Kit.head))
		r.get_child(-1).size_flags_vertical = SIZE_SHRINK_CENTER
		r.add_child(Kit.picture(Kit.icon("lock"), Vector2(20, 20), Kit.FOG))
	if pic:
		r.add_child(Kit.picture(pic, pic_size, Color(Kit.BONE, 0.45) if need else Kit.BONE))
	return b


func _arm(id: String) -> Control:
	var w: Dictionary = Data.weapons[id]
	var open := Profile.has_weapon(id)
	return _tile(w.name, "%s, level %d" % [Data.meta.classes[w["class"]], Profile.weapon_level(id)] if open else Data.meta.classes[w["class"]], Kit.shape(id), id == _kit()[_slot], "" if open else "LEVEL %d" % w.unlock, func() -> void:
		if open:
			_try = {}
			if _kit()[_slot] != id:
				_kit()[_slot] = id
				_kit()[_slot + "_att"] = w.get("default", {}).duplicate()
				_kit()[_slot + "_camo"] = "none"
			_save()
		else:
			_try = {"id": id}
			_fill())


func _parts() -> void:
	var id := _weapon()
	var k := _kit()
	var att: Dictionary = k[_slot + "_att"]
	var slots: Array = Data.meta.class_slots[Data.weapons[id]["class"]]
	if slots.is_empty():
		_list.add_child(Kit.label("This weapon takes no attachments.", 19, Kit.FOG, Kit.text))
		return
	for s: String in slots:
		_list.add_child(Kit.kicker(PART[s]))
		for a: String in Data.attachments:
			if Data.attachments[a].slot != s or not Data.fits(a, id):
				continue
			var d: Dictionary = Data.attachments[a]
			var open: bool = Profile.has_attachment(id, a) or Data.weapons[id].get("default", {}).get(s, "") == a
			var t := _tile(d.name, d.desc, null, att.get(s, "") == a, "" if open else "WEAPON LEVEL %d" % d.level, func() -> void:
				if not open:
					Sfx.ui("ui_no")
					return
				if att.get(s, "") == a:
					att.erase(s)
				else:
					att[s] = a
				_save())
			_list.add_child(t)


func _finish(id: String) -> Control:
	var c: Dictionary = Data.meta.camos[id]
	var gun := _weapon()
	var open := Profile.has_camo(gun, id)
	var b := _tile(c.name, "", null, _kit()[_slot + "_camo"] == id, "" if open else ("FIND ALL PAPERS" if c.has("papers") else "WEAPON LEVEL %d" % c.level), func() -> void:
		if open:
			_kit()[_slot + "_camo"] = id
			_save()
		else:
			Sfx.ui("ui_no")
			App.pose("weapon", {"id": gun, "att": _kit()[_slot + "_att"], "camo": id}))
	if c.has("colors"):
		var sw := Kit.row(3)
		for h: String in c.colors:
			var q := ColorRect.new()
			q.color = Color(h)
			q.custom_minimum_size = Vector2(26, 26)
			q.mouse_filter = MOUSE_FILTER_IGNORE
			sw.add_child(q)
		sw.size_flags_vertical = SIZE_SHRINK_CENTER
		b.get_child(0).add_child(sw)
	return b


func _gear(id: String) -> Control:
	var e: Dictionary = Data.meta.equipment[id]
	return _tile(e.name, "%d carried" % e.count, Kit.icon(id), _kit()[_slot] == id, "", func() -> void:
		_kit()[_slot] = id
		_save(), Vector2(40, 40))


## Name, text and the numbers that matter, drawn as bars. The lighter part shows what the attachments changed.
func _describe() -> void:
	clear(_info)
	if not _gun():
		return
	var id := _weapon()
	var w: Dictionary = Data.weapons[id]
	var mine: bool = id == _kit()[_slot]
	_info.add_child(Kit.label(w.name.to_upper(), 40, Kit.BONE, Kit.title))
	_info.add_child(Kit.label(w.desc, 18, Kit.FOG, Kit.text, true))
	_info.add_child(Kit.space(0, 6))
	var a := Data.stats(id)
	var b := Data.stats(id, _kit()[_slot + "_att"]) if mine else a
	var g := GridContainer.new()
	g.mouse_filter = MOUSE_FILTER_IGNORE
	g.columns = 4
	g.add_theme_constant_override("h_separation", 14)
	g.add_theme_constant_override("v_separation", 5)
	for s: Array in [["Damage", power], ["Range", reach], ["Fire rate", rate], ["Control", control], ["Handling", handling], ["Mobility", mobility]]:
		var l := Kit.label(s[0], 17, Kit.FOG, Kit.body)
		l.custom_minimum_size.x = 80
		g.add_child(l)
		var m := Meter.make(200, s[1].call(a), Kit.BONE, 6.0)
		m.to = clampf(s[1].call(b), 0.0, 1.0)
		m.size_flags_vertical = SIZE_SHRINK_CENTER
		m.size_flags_horizontal = SIZE_EXPAND_FILL
		g.add_child(m)
	_info.add_child(g)
	_info.add_child(Kit.label("%d rounds, %d in reserve" % [b.mag, b.reserve], 17, Kit.FOG, Kit.body))


static func power(s: Dictionary) -> float: return clampf(float(s.dmg[0]) * float(s.get("pellets", 1)) / 115.0, 0.05, 1.0)
static func reach(s: Dictionary) -> float: return clampf(float(s.range[1]) / 75.0, 0.05, 1.0)
static func rate(s: Dictionary) -> float: return clampf(float(s.rpm) / 950.0, 0.04, 1.0)
static func control(s: Dictionary) -> float: return clampf(1.05 - float(s.recoil[0]) * 0.42, 0.06, 1.0)
static func handling(s: Dictionary) -> float: return clampf(1.18 - float(s.ads) * 2.2, 0.08, 1.0)
static func mobility(s: Dictionary) -> float: return clampf((float(s.move) - 0.78) / 0.30, 0.06, 1.0)


## Dragging over the open middle turns the weapon.
func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		_drag = e.pressed
	elif e is InputEventMouseMotion and _drag and App.backdrop:
		App.backdrop.turn(e.relative)


func back() -> void:
	if home:
		App.show_screen(HomeScreen.new())
	else:
		App.pose("home")
		queue_free()
