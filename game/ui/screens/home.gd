class_name HomeScreen
extends Screen
## Main menu.


func build() -> void:
	shade(0.90, -1)
	App.pose("home")
	var e := Kit.insets(self)
	var left := Kit.column(4)
	left.set_anchors_and_offsets_preset(PRESET_LEFT_WIDE)
	left.position = Vector2(e.x + 62, 0)
	left.offset_top = 6
	left.offset_bottom = -26
	left.custom_minimum_size.x = 430
	add_child(left)
	left.add_child(Wordmark.make(70))
	left.add_child(Kit.space(0, 2))
	for i: Array in [
		["Play", "Six ways to fight, alone or together", func() -> void: App.show_screen(PlayScreen.new())],
		["Local", "Host on this phone, or join one nearby", func() -> void: App.show_screen(JoinScreen.new())],
		["Online", "Find a match through a server", func() -> void: App.show_screen(OnlineScreen.new())],
		["Armory", "Weapons, attachments, finishes", func() -> void: App.show_screen(ArmoryScreen.new())],
		["Papers", "%d of %d collected" % [Profile.v.papers.size(), Data.papers.size()], func() -> void: App.show_screen(ArchiveScreen.new())],
		["Settings", "", func() -> void: App.overlay(OptionsScreen.new())]]:
		left.add_child(_item(i[0], i[1], i[2], i[0] == "Play"))
	left.add_child(Kit.space(0, 0, true))
	left.add_child(Kit.label("Version %s" % ProjectSettings.get_setting("application/config/version"), 15, Color(Kit.FOG, 0.6), Kit.cond))
	_card(e)


func _item(name_: String, hint: String, on: Callable, first: bool) -> Control:
	var b := Kit.button("", on, "ghost")
	b.custom_minimum_size = Vector2(430, 70 if first else 62)
	var s := CutBox.make(Color(Kit.COPPER, 0.13) if first else Color(0, 0, 0, 0), 0.0, Color(0, 0, 0, 0), 4.0 if first else 0.0, Vector2(20, 4))
	b.add_theme_stylebox_override("normal", s)
	var press := CutBox.make(Color(Kit.COPPER, 0.35), 0.0, Color(0, 0, 0, 0), 4.0, Vector2(20, 4))
	b.add_theme_stylebox_override("pressed", press)
	var h := CutBox.make(Color(1, 1, 1, 0.06), 0.0, Color(0, 0, 0, 0), 4.0, Vector2(20, 4))
	b.add_theme_stylebox_override("hover", h)
	var r := Kit.row(18)
	r.mouse_filter = MOUSE_FILTER_IGNORE
	r.position = Vector2(20, 0)
	var t := Kit.label(name_.to_upper(), 46 if first else 38, Kit.BONE, Kit.title)
	r.add_child(t)
	var l := Kit.label(hint, 17, Kit.FOG, Kit.text)
	l.size_flags_vertical = SIZE_SHRINK_CENTER
	r.add_child(l)
	r.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	r.offset_left = 20
	b.add_child(r)
	return b


## Who is playing: name, level and how far to the next one.
func _card(e: Vector4) -> void:
	var p := Kit.panel(Color(Kit.INK, 0.66), 16.0, Vector2(18, 12))
	p.set_anchors_and_offsets_preset(PRESET_TOP_RIGHT)
	p.grow_horizontal = GROW_DIRECTION_BEGIN
	p.position = Vector2(-e.z - 24, e.y + 14)
	p.offset_right = -e.z - 24
	add_child(p)
	var r := Kit.row(14)
	p.add_child(r)
	var lv := Profile.level()
	var n := Kit.label(str(lv), 46, Kit.COPPER, Kit.title)
	r.add_child(n)
	var c := Kit.column(5)
	c.size_flags_vertical = SIZE_SHRINK_CENTER
	r.add_child(c)
	c.add_child(Kit.label(Settings.v.name, 22, Kit.BONE, Kit.head))
	c.add_child(Meter.make(190, _share(lv)))


func _share(lv: int) -> float:
	var a := Profile.xp_for(lv)
	var b := Profile.xp_for(lv + 1)
	return 1.0 if lv >= Profile.MAX_LEVEL else float(Profile.xp() - a) / float(b - a)


func back() -> void:
	App.notice("Leave Iron Vesper?", "Your progress is saved.", "Quit", func() -> void: get_tree().quit())
