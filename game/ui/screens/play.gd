class_name PlayScreen
extends Screen
## Choose what to play and under which rules. Used for playing alone with bots and for opening a game to others.

var hosting := false
var cfg := {}
var _list := Kit.column(6)
var _detail := Kit.column(12)


func build() -> void:
	shade(0.84)
	App.pose("home")
	frame("Host a game" if hosting else "Play", "Friends nearby can join once it is open" if hosting else "Bots fill every empty seat")
	if cfg.is_empty():
		cfg = Net.default_cfg("tdm")
	var r := Kit.row(28)
	r.size_flags_vertical = SIZE_EXPAND_FILL
	body.add_child(r)
	_list.custom_minimum_size.x = 420
	r.add_child(_list)
	var s := ScrollContainer.new()
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	s.size_flags_horizontal = SIZE_EXPAND_FILL
	r.add_child(s)
	_detail.size_flags_horizontal = SIZE_EXPAND_FILL
	s.add_child(_detail)
	_fill()


func _fill() -> void:
	clear(_list)
	for id: String in Data.meta.modes:
		var md: Dictionary = Data.meta.modes[id]
		var on: bool = id == cfg.mode
		var b := Kit.button("", func() -> void:
			cfg = Net.default_cfg(id).merged({"diff": cfg.diff, "adaptive": cfg.adaptive}, true)
			_fill())
		b.custom_minimum_size = Vector2(420, 74)
		b.add_theme_stylebox_override("normal", CutBox.make(Color(Kit.SLATE, 0.95) if on else Color(Kit.METAL, 0.62), 12.0, Color(1, 1, 1, 0.07), 4.0 if on else 0.0))
		var c := Kit.column(-2)
		c.mouse_filter = MOUSE_FILTER_IGNORE
		c.add_child(Kit.label(String(md.name).to_upper(), 27, Kit.BONE if on else Color(Kit.BONE, 0.8), Kit.head))
		c.add_child(Kit.label(md.desc, 15, Kit.FOG, Kit.text))
		b.add_child(Kit.fill(c))
		c.offset_left = 20
		c.offset_top = 9
		b.clip_contents = true
		_list.add_child(b)
	_rules()


func _rules() -> void:
	clear(_detail)
	var md: Dictionary = Data.meta.modes[cfg.mode]
	var row := Kit.row(14)
	_detail.add_child(row)
	for id: String in Data.meta.maps:
		if cfg.mode in Data.meta.maps[id].modes:
			row.add_child(map_card(id, id == cfg.map, func() -> void:
				cfg.map = id
				_rules()))
	_detail.add_child(Kit.label(Data.meta.maps[cfg.map].desc, 18, Kit.FOG, Kit.text, true))
	_detail.add_child(_choice("Bots", ["Recruit", "Regular", "Hardened", "Veteran"], int(cfg.diff), func(i: int) -> void: cfg.diff = i))
	_detail.add_child(_choice("Adapt to me", ["Off", "On"], 1 if cfg.adaptive else 0, func(i: int) -> void: cfg.adaptive = i == 1))
	if cfg.mode == "zombies":
		_detail.add_child(_choice("Squad", ["1", "2", "3", "4"], int(cfg.size) - 1 if cfg.bots else 0, func(i: int) -> void:
			cfg.size = i + 1
			cfg.bots = i > 0))
	else:
		var sizes := [2, 4, 6, 8, 10, 12]
		_detail.add_child(_choice("Soldiers", sizes.map(func(n: int) -> String: return ("%d v %d" % [n / 2, n / 2]) if int(md.teams) == 2 else str(n)), maxi(sizes.find(int(cfg.size)), 0), func(i: int) -> void: cfg.size = sizes[i]))
		if int(md.score) > 0:
			var base := int(md.score)
			var opts: Array = {"tdm": [25, 50, 75, 100], "dom": [100, 150, 200], "snd": [3, 4, 6], "ffa": [15, 25, 40]}.get(cfg.mode, [base])
			_detail.add_child(_choice("Rounds to win" if cfg.mode == "snd" else "Score to win", opts.map(func(n: int) -> String: return str(n)), maxi(opts.find(int(cfg.score)), 0), func(i: int) -> void: cfg.score = opts[i]))
		if cfg.mode != "snd":
			var times := [300, 600, 900]
			_detail.add_child(_choice("Time limit", ["5 min", "10 min", "15 min"], maxi(times.find(int(cfg.time)), 0), func(i: int) -> void: cfg.time = float(times[i])))
	_detail.add_child(Kit.space(0, 4))
	var go := Kit.button("Open the game" if hosting else "Deploy", _go, "main", "wifi" if hosting else "play", 32)
	go.custom_minimum_size = Vector2(300, 66)
	go.size_flags_horizontal = SIZE_SHRINK_BEGIN
	_detail.add_child(go)


static func map_card(id: String, on: bool, pick: Callable) -> Button:
	var b := Kit.button("", pick)
	b.custom_minimum_size = Vector2(290, 158)
	b.clip_contents = true
	var p := "res://ui/art/%s.webp" % id
	if ResourceLoader.exists(p):
		var t := TextureRect.new()
		t.texture = load(p)
		t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		t.mouse_filter = MOUSE_FILTER_IGNORE
		t.modulate = Color.WHITE if on else Color(0.55, 0.58, 0.62)
		b.add_child(Kit.fill(t))
	var l := Kit.label(String(Data.meta.maps[id].name).to_upper(), 27, Kit.BONE, Kit.title)
	l.position = Vector2(14, 92)
	b.add_child(l)
	var s := Kit.label(Data.meta.maps[id].place, 15, Kit.BONE if on else Kit.FOG, Kit.text)
	s.position = Vector2(14, 126)
	b.add_child(s)
	if on:
		var f := Panel.new()
		f.mouse_filter = MOUSE_FILTER_IGNORE
		var st := CutBox.make(Color(0, 0, 0, 0), 0.0, Kit.COPPER)
		st.under = 4.0
		f.add_theme_stylebox_override("panel", st)
		b.add_child(Kit.fill(f))
	return b


func _choice(name_: String, opts: Array, at: int, on: Callable) -> Control:
	var r := Kit.row(10)
	var l := Kit.label(name_, 20, Kit.BONE, Kit.body)
	l.custom_minimum_size.x = 150
	l.size_flags_vertical = SIZE_SHRINK_CENTER
	r.add_child(l)
	r.add_child(Kit.tabs(opts, at, on, 20))
	return r


func _go() -> void:
	if hosting:
		var err := Net.open_host(cfg)
		if err:
			App.notice("Could not open the game", err)
			return
		App.lobby()
	else:
		Net.open_solo(cfg)
		Net.start()


func back() -> void:
	App.show_screen(JoinScreen.new() if hosting else HomeScreen.new())
