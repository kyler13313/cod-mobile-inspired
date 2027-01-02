class_name ArchiveScreen
extends Screen
## The papers this player has found, to read again. The others only say where to look.


func build() -> void:
	shade(0.90)
	var left: int = Data.papers.size() - Profile.v.papers.size()
	frame("Papers", "%d of %d collected. %s" % [Profile.v.papers.size(), Data.papers.size(), "That is all of them." if left == 0 else "%d left to find: walk up to a sheet in a level and tap COLLECT." % left])
	var s := ScrollContainer.new()
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	s.size_flags_vertical = SIZE_EXPAND_FILL
	body.add_child(s)
	var g := GridContainer.new()
	g.columns = 6
	g.size_flags_horizontal = SIZE_EXPAND_FILL
	g.add_theme_constant_override("h_separation", 18)
	g.add_theme_constant_override("v_separation", 18)
	s.add_child(g)
	for d: Dictionary in Data.papers:
		var known: bool = Profile.v.papers.has(d.id)
		var c := Kit.column(6)
		c.size_flags_horizontal = SIZE_EXPAND_FILL
		g.add_child(c)
		var b := Button.new()
		b.flat = true
		b.custom_minimum_size = Vector2(0, 264)
		b.disabled = not known
		c.add_child(b)
		if known:
			var t := Kit.picture(Papers.picture(d.id))
			t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
			b.add_child(Kit.fill(t))
			b.pressed.connect(func() -> void:
				Sfx.ui("ui_tap")
				add_child(Reader.create(d, Callable())))
		else:
			var q := Kit.label("?", 64, Color(Kit.FOG, 0.5), Kit.title)
			q.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			q.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			b.add_child(Kit.fill(q))
		var l := Kit.label(str(d.title).capitalize() if known else str(Data.meta.maps[d.map].name), 17, Kit.BONE if known else Kit.FOG, Kit.text, true)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		c.add_child(l)


func back() -> void:
	var open := get_children().filter(func(n: Node) -> bool: return n is Reader)
	if open:
		open[0].shut()
		return
	if App.screen != self:  # opened from the pause menu, over a match
		queue_free()
		return
	App.show_screen(HomeScreen.new())
