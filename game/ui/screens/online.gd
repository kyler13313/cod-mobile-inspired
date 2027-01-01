class_name OnlineScreen
extends Screen
## Matchmaking through a server.

var _box := Kit.column(14)
var _mode := "tdm"
var _wait: Label


func build() -> void:
	shade(0.84)
	App.pose("home")
	frame("Online", "Play with people anywhere, through a server")
	body.add_child(_box)
	Net.online.changed.connect(_fill)
	if Net.online.state == Online.OFF and Settings.v.hub:
		Net.online.open(Settings.v.hub)
	_fill()


func _fill() -> void:
	if not is_inside_tree() or Net.online.state == Online.FOUND:
		return
	clear(_box)
	_wait = null
	var on := Net.online
	match on.state:
		Online.OFF:
			var p := Kit.panel()
			p.size_flags_horizontal = SIZE_SHRINK_BEGIN
			p.custom_minimum_size.x = 620
			_box.add_child(p)
			var c := Kit.column(12)
			p.add_child(c)
			c.add_child(Kit.kicker("Server address"))
			var l := LineEdit.new()
			l.text = Settings.v.hub
			l.placeholder_text = "play.example.net"
			c.add_child(l)
			var go := func(_t := "") -> void:
				Settings.put("hub", l.text.strip_edges())
				if Settings.v.hub:
					on.open(Settings.v.hub)
			l.text_submitted.connect(go)
			c.add_child(Kit.button("Connect", go, "main", "globe", 26))
			if on.error:
				c.add_child(Kit.label(on.error, 18, Kit.FOE[0].lightened(0.2), Kit.body, true))
			c.add_child(Kit.label("There is no public server yet. Anyone can run one: the project's ONLINE guide has the one command it takes. Without a server, Local play works between phones on the same network.", 17, Kit.FOG, Kit.text, true))
		Online.CONNECTING:
			_box.add_child(Kit.label("Connecting to %s" % Settings.v.hub, 24, Kit.BONE, Kit.head))
		_:
			var busy := on.state == Online.QUEUED
			_box.add_child(Kit.label("%d %s online" % [on.online, "player" if on.online == 1 else "players"] + (".  Progress is in step with your account." if on.synced else ""), 20, Kit.GOOD, Kit.body))
			var r := Kit.row(8)
			for id: String in Data.meta.modes:
				var b := Kit.button(Data.meta.modes[id].name, func() -> void:
					_mode = id
					_fill(), "", "", 22)
				b.disabled = busy and id != _mode
				Kit._mark(b, id == _mode)
				r.add_child(b)
			_box.add_child(r)
			_box.add_child(Kit.label(Data.meta.modes[_mode].desc, 20, Kit.FOG, Kit.text))
			_box.add_child(Kit.space(0, 6))
			var row := Kit.row(18)
			_box.add_child(row)
			if busy:
				row.add_child(Kit.button("Cancel", on.cancel, "", "close", 26))
				_wait = Kit.label("", 22, Kit.COPPER, Kit.head)
				_wait.size_flags_vertical = SIZE_SHRINK_CENTER
				row.add_child(_wait)
			else:
				var b := Kit.button("Find a match", func() -> void: on.queue(_mode), "main", "play", 30)
				b.custom_minimum_size = Vector2(290, 64)
				row.add_child(b)
				row.add_child(Kit.button("Disconnect", func() -> void:
					on.close()
					on.error = ""
					on.changed.emit(), "ghost", "power", 22))
			if on.error:
				_box.add_child(Kit.label(on.error, 18, Kit.FOE[0].lightened(0.2), Kit.body, true))


func _process(_dt: float) -> void:
	if _wait:
		var s := (Time.get_ticks_msec() - Net.online.since) / 1000
		_wait.text = ("All match servers are busy. You are in line  %d:%02d" % [s / 60, s % 60]) if Net.online.full else "Searching  %d:%02d   %d in the queue" % [s / 60, s % 60, maxi(Net.online.waiting, 1)]


func back() -> void:
	Net.online.cancel()
	App.show_screen(HomeScreen.new())
