class_name JoinScreen
extends Screen
## Local play: open a game on this phone, or pick one that was found on the same Wi-Fi or hotspot.

var _found := Kit.column(8)
var _code := LineEdit.new()
var _state: Label
var _tries := false


func build() -> void:
	shade(0.84)
	App.pose("home")
	frame("Local", "Same Wi-Fi, or one phone's hotspot")
	var host := Kit.button("Host a game", func() -> void:
		var s := PlayScreen.new()
		s.hosting = true
		App.show_screen(s), "main", "wifi", 26)
	bar.add_child(host)
	var r := Kit.row(30)
	r.size_flags_vertical = SIZE_EXPAND_FILL
	body.add_child(r)
	var a := Kit.column(10)
	a.size_flags_horizontal = SIZE_EXPAND_FILL
	r.add_child(a)
	a.add_child(Kit.kicker("Games nearby"))
	var s := ScrollContainer.new()
	s.size_flags_vertical = SIZE_EXPAND_FILL
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	a.add_child(s)
	_found.size_flags_horizontal = SIZE_EXPAND_FILL
	s.add_child(_found)
	var b := Kit.panel()
	b.custom_minimum_size.x = 420
	b.size_flags_vertical = SIZE_SHRINK_BEGIN
	r.add_child(b)
	var c := Kit.column(12)
	b.add_child(c)
	c.add_child(Kit.kicker("Join with a code"))
	_code.placeholder_text = "Code from the host's screen"
	_code.max_length = 21
	_code.text_submitted.connect(func(_t: String) -> void: _enter())
	c.add_child(_code)
	c.add_child(Kit.button("Join", _enter, "", "next"))
	_state = Kit.label("The code works even when the list stays empty, as long as both phones share a network. An address such as 192.168.43.1 works too.", 17, Kit.FOG, Kit.text, true)
	c.add_child(_state)
	Net.lan.open()
	Net.lan.found_changed.connect(_list)
	_list()


func _exit_tree() -> void:
	if Net.role == Net.Role.NONE:
		Net.lan.close()


func _list() -> void:
	clear(_found)
	if Net.lan.found.is_empty():
		var l := Kit.label("Searching. A game appears here a second or two after its host opens it.", 19, Kit.FOG, Kit.text, true)
		_found.add_child(l)
		return
	for k: String in Net.lan.found:
		var g: Dictionary = Net.lan.found[k]
		var fits: bool = g.proto == Net.PROTOCOL
		var b := Kit.button("", func() -> void: _join(g.ip, int(g.port)))
		b.disabled = not fits or _tries
		b.custom_minimum_size.y = 76
		var r := Kit.row(18)
		r.mouse_filter = MOUSE_FILTER_IGNORE
		var c := Kit.column(0)
		c.size_flags_vertical = SIZE_SHRINK_CENTER
		c.add_child(Kit.label("%s's game" % g.name, 24, Kit.BONE, Kit.head))
		c.add_child(Kit.label("%s on %s%s" % [Data.meta.modes.get(g.mode, {}).get("name", "?"), Data.meta.maps.get(g.map, {}).get("name", "?"), ", in progress" if g.live else ""] if fits else "Runs a different version", 17, Kit.FOG, Kit.text))
		r.add_child(c)
		r.add_child(Kit.space(0, 0, true))
		var n := Kit.label("%d / %d" % [g.players, g.size], 26, Kit.COPPER, Kit.title)
		n.size_flags_vertical = SIZE_SHRINK_CENTER
		r.add_child(n)
		b.add_child(Kit.fill(r))
		r.offset_left = 20
		r.offset_right = -24
		_found.add_child(b)


func _enter() -> void:
	var t := _code.text.strip_edges()
	if t.count(".") == 3 and t.get_slice(":", 0).is_valid_ip_address():
		_join(t.get_slice(":", 0), int(t.get_slice(":", 1)) if ":" in t else Net.PORT)
		return
	var d := Lan.decode(t)
	if d.is_empty():
		_state.text = "That is not a valid code. It has five or eight characters; check it against the host's screen."
		_state.add_theme_color_override("font_color", Kit.FOE[0].lightened(0.2))
		return
	_join(d[0], Net.PORT + int(d[1]))


func _join(ip: String, port: int) -> void:
	if _tries:
		return
	_tries = true
	_state.text = "Connecting"
	_state.add_theme_color_override("font_color", Kit.COPPER)
	var ok := await Net.join(ip, port)
	_tries = false
	if ok:
		if not Net.live:
			App.lobby()
		return
	if is_inside_tree():
		_state.text = Net._refusal
		_state.add_theme_color_override("font_color", Kit.FOE[0].lightened(0.2))
		Net.lan.open()


func back() -> void:
	App.show_screen(HomeScreen.new())
