class_name ResultsScreen
extends Screen
## After a match: who won, the full table, and what it earned.

var data := {}
var _bar: Meter
var _lv: Label
var _t := 0.0
var _shown := 0


func build() -> void:
	mouse_filter = MOUSE_FILTER_STOP
	shade(0.90)
	var v: Array = data.verdict
	var res: Dictionary = data.result
	var e := Kit.insets(self)
	var box := MarginContainer.new()
	for m: Array in [["left", e.x + 44], ["right", e.z + 44], ["top", e.y + 22], ["bottom", e.w + 18]]:
		box.add_theme_constant_override("margin_" + m[0], int(m[1]))
	add_child(Kit.fill(box))
	var col := Kit.column(16)
	box.add_child(col)
	var top := Kit.row(22)
	col.add_child(top)
	top.add_child(Kit.label(v[0], 76, [Kit.BONE, Kit.ally(), Kit.foe(), Kit.COPPER][v[2]], Kit.title))
	var sub := Kit.column(-2)
	sub.size_flags_vertical = SIZE_SHRINK_CENTER
	sub.add_child(Kit.label(v[1], 22, Kit.BONE, Kit.body))
	sub.add_child(Kit.label("%s, %s" % [Data.meta.modes[res.mode].name, Data.meta.maps[res.map].name], 18, Kit.FOG, Kit.text))
	top.add_child(sub)
	top.add_child(Kit.space(0, 0, true))
	var solo := Net.role == Net.Role.SOLO
	var out := Kit.button("Main menu" if solo else "Leave", App.leave, "", "back", 24)
	out.size_flags_vertical = SIZE_SHRINK_CENTER
	top.add_child(out)
	var go := Kit.button("Play again" if solo else "Back to the lobby", func() -> void:
		if solo:
			Net.start()
		else:
			App.lobby(), "main", "refresh" if solo else "people", 28)
	go.size_flags_vertical = SIZE_SHRINK_CENTER
	top.add_child(go)
	var r := Kit.row(28)
	r.size_flags_vertical = SIZE_EXPAND_FILL
	col.add_child(r)
	var s := ScrollContainer.new()
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	s.size_flags_horizontal = SIZE_EXPAND_FILL
	s.size_flags_stretch_ratio = 2.0
	r.add_child(s)
	var b := Board.new()
	b.size_flags_horizontal = SIZE_EXPAND_FILL
	s.add_child(b)
	b.fill(res.table, res.mode, res.teams, data.me)
	r.add_child(_earned())


func _earned() -> Control:
	var p := Kit.panel(Color(Kit.METAL, 0.85), 18.0, Vector2(24, 18))
	p.custom_minimum_size.x = 430
	p.size_flags_vertical = SIZE_SHRINK_BEGIN
	var c := Kit.column(8)
	p.add_child(c)
	for l: Array in data.lines:
		var r := Kit.row(8)
		var n := Kit.label(l[0], 19, Kit.FOG, Kit.text)
		n.size_flags_horizontal = SIZE_EXPAND_FILL
		r.add_child(n)
		r.add_child(Kit.label("+%d" % l[1], 21, Kit.BONE, Kit.head))
		c.add_child(r)
	c.add_child(Kit.space(0, 4))
	var h := Kit.row(12)
	_shown = Profile.level_of(data.was)
	_lv = Kit.label(str(_shown), 52, Kit.COPPER, Kit.title)
	h.add_child(_lv)
	var hc := Kit.column(6)
	hc.size_flags_horizontal = SIZE_EXPAND_FILL
	hc.size_flags_vertical = SIZE_SHRINK_CENTER
	hc.add_child(Kit.label("+%d experience" % data.total, 21, Kit.BONE, Kit.head))
	_bar = Meter.make(260, 0.0)
	_bar.size_flags_horizontal = SIZE_EXPAND_FILL
	hc.add_child(_bar)
	h.add_child(hc)
	c.add_child(h)
	# what is new
	var now := Profile.level()
	for id: String in Data.weapons:
		var u := int(Data.weapons[id].unlock)
		if u > _shown and u <= now:
			c.add_child(_news(Kit.shape(id), "%s unlocked" % Data.weapons[id].name))
	for id: String in data.guns:
		var was: int = data.guns[id]
		var lv := Profile.weapon_level(id)
		if lv > was:
			var got: Array = []
			for a: String in Data.attachments:
				var al := int(Data.attachments[a].level)
				if al > was and al <= lv and Data.fits(a, id):
					got.append(Data.attachments[a].name)
			for k: String in Data.meta.camos:
				var kl := int(Data.meta.camos[k].level)
				if kl > was and kl <= lv:
					got.append(Data.meta.camos[k].name + " finish")
			c.add_child(_news(Kit.shape(id), "%s level %d%s" % [Data.weapons[id].name, lv, ": " + ", ".join(got) if got else ""]))
	return p


func _news(t: Texture2D, s: String) -> Control:
	var r := Kit.row(12)
	r.add_child(Kit.picture(t, Vector2(74, 26), Kit.GOOD))
	var l := Kit.label(s, 18, Kit.BONE, Kit.body, true)
	l.size_flags_horizontal = SIZE_EXPAND_FILL
	r.add_child(l)
	return r


func _process(dt: float) -> void:
	_t += dt
	var k := smoothstep(0.0, 1.0, clampf((_t - 0.5) / 1.8, 0.0, 1.0))
	var xp := int(lerpf(data.was, data.was + data.total, k))
	var lv := Profile.level_of(xp)
	if lv != _shown:
		_shown = lv
		_lv.text = str(lv)
		Sfx.ui("award")
	var a := Profile.xp_for(lv)
	_bar.at = 1.0 if lv >= Profile.MAX_LEVEL else float(xp - a) / (Profile.xp_for(lv + 1) - a)


func back() -> void:
	App.leave()
