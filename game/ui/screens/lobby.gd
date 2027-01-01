class_name LobbyScreen
extends Screen
## Who is in, on which side, and under which rules. The same page serves host and guests.

var _teams := Kit.row(16)
var _left := Kit.column(12)
var _go: Button
var _hint: Label


func build() -> void:
	shade(0.86)
	App.pose("home")
	frame("Lobby")
	var host := Net.is_host()
	bar.add_child(Kit.button("Loadouts", func() -> void:
		var a := ArmoryScreen.new()
		a.home = false
		App.overlay(a), "", "weapon", 22))
	bar.add_child(Kit.button("Settings", func() -> void: App.overlay(OptionsScreen.new()), "", "settings", 22))
	var r := Kit.row(28)
	r.size_flags_vertical = SIZE_EXPAND_FILL
	body.add_child(r)
	_left.custom_minimum_size.x = 430
	r.add_child(_left)
	var c := Kit.column(14)
	c.size_flags_horizontal = SIZE_EXPAND_FILL
	r.add_child(c)
	_teams.size_flags_vertical = SIZE_EXPAND_FILL
	c.add_child(_teams)
	var foot := Kit.row(14)
	c.add_child(foot)
	_hint = Kit.label("", 18, Kit.FOG, Kit.text, true)
	_hint.size_flags_horizontal = SIZE_EXPAND_FILL
	_hint.size_flags_vertical = SIZE_SHRINK_CENTER
	foot.add_child(_hint)
	foot.add_child(Kit.button("Switch side", func() -> void: Net.wish("team"), "", "swap", 24))
	if host:
		_go = Kit.button("Start the match", Net.start, "main", "play", 30)
		_go.custom_minimum_size = Vector2(290, 64)
		foot.add_child(_go)
	Net.lobby_changed.connect(_fill)
	_fill()


func _fill() -> void:
	clear(_left)
	clear(_teams)
	if Net.cfg.is_empty():
		return
	var cfg := Net.cfg
	var md: Dictionary = Data.meta.modes[cfg.mode]
	var host := Net.is_host()
	_left.add_child(PlayScreen.map_card(cfg.map, true, func() -> void: _next_map()))
	_left.add_child(Kit.label(String(md.name).to_upper(), 34, Kit.BONE, Kit.title))
	_left.add_child(Kit.label(md.desc, 18, Kit.FOG, Kit.text, true))
	if host:
		var modes: Array = Data.meta.modes.keys()
		var g := GridContainer.new()
		g.columns = 3
		g.add_theme_constant_override("h_separation", 6)
		g.add_theme_constant_override("v_separation", 6)
		for id: String in modes:
			var b := Kit.button(Data.meta.modes[id].short, func() -> void: Net.change(Net.default_cfg(id).merged({"diff": cfg.diff, "bots": cfg.bots or id != "zombies"}, true)), "", "", 21)
			b.custom_minimum_size = Vector2(138, 44)
			Kit._mark(b, id == cfg.mode)
			g.add_child(b)
		_left.add_child(g)
		var row := Kit.row(8)
		row.add_child(Kit.tabs(["Recruit", "Regular", "Hardened", "Veteran"], int(cfg.diff), func(i: int) -> void: Net.change({"diff": i}), 17))
		_left.add_child(row)
		_left.add_child(Kit.tabs(["Empty seats stay empty", "Bots fill seats"], 1 if cfg.bots else 0, func(i: int) -> void: Net.change({"bots": i == 1}), 17))
	if Net.role == Net.Role.HOST:
		var p := Kit.panel(Color(Kit.INK, 0.75), 14.0, Vector2(20, 12), 4.0)
		var c := Kit.column(0)
		p.add_child(c)
		var code := Net.join_code()
		c.add_child(Kit.kicker("Join code"))
		c.add_child(Kit.label(code if code else "No network", 46 if code else 28, Kit.COPPER, Kit.spaced(Kit.title, 4)))
		var ip := Lan.addresses()
		c.add_child(Kit.label("%s:%d" % [ip[0], Net.port] if ip else "Turn on Wi-Fi or this phone's hotspot", 17, Kit.FOG, Kit.text))
		_left.add_child(p)
	var n := int(md.teams)
	for t in ([1, 2] if n == 2 else [1 if n == 1 else 0]):
		_teams.add_child(_side(t, n))
	_hint.text = ("Friends find this game under Local, or type the code." if Net.people() < 2 else "%d people are in." % Net.people()) if host else "Waiting for the host to start."


func _side(t: int, n: int) -> Control:
	var p := Kit.panel(Color(Kit.METAL, 0.72), 18.0, Vector2(16, 14))
	p.size_flags_horizontal = SIZE_EXPAND_FILL
	var s := ScrollContainer.new()
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	p.add_child(s)
	var c := Kit.column(5)
	c.size_flags_horizontal = SIZE_EXPAND_FILL
	s.add_child(c)
	var mine: int = Net.slot_of(Net.me_id).get("team", 0)
	if n == 2:
		c.add_child(Kit.label("VESPER" if t == 1 else "HALCYON", 26, Kit.ally() if t == mine else Kit.foe(), Kit.title))
	for slot: Dictionary in Net.slots:
		if n == 2 and slot.team != t:
			continue
		var me: bool = slot.id == Net.me_id
		var r := Kit.row(12)
		r.custom_minimum_size.y = 42
		var empty: bool = slot.empty
		var ic := Kit.picture(Kit.icon("plus" if empty else ("bot" if slot.bot else "person")), Vector2(24, 24), Kit.COPPER if me else (Color(Kit.FOG, 0.5) if slot.bot or empty else Kit.BONE))
		r.add_child(ic)
		var l := Kit.label("Open" if empty else slot.name, 21, Color(Kit.FOG, 0.55) if empty or slot.bot else Kit.BONE, Kit.bold if not slot.bot else Kit.body)
		l.size_flags_vertical = SIZE_SHRINK_CENTER
		r.add_child(l)
		if me:
			var y := Kit.label("YOU", 15, Kit.COPPER, Kit.head)
			y.size_flags_vertical = SIZE_SHRINK_CENTER
			r.add_child(y)
		elif slot.peer == 1 and not slot.bot:
			var y := Kit.label("HOST", 15, Kit.FOG, Kit.head)
			y.size_flags_vertical = SIZE_SHRINK_CENTER
			r.add_child(y)
		c.add_child(r)
	return p


func _next_map() -> void:
	if not Net.is_host():
		return
	var fit: Array = Data.meta.maps.keys().filter(func(id: String) -> bool: return Net.cfg.mode in Data.meta.maps[id].modes)
	Net.change({"map": fit[(fit.find(Net.cfg.map) + 1) % fit.size()]})


func back() -> void:
	App.leave()
