class_name PauseMenu
extends Control
## Menu over a running match. Solo matches stop; shared ones carry on behind it.


static func create(hud: Hud) -> PauseMenu:
	var p := PauseMenu.new()
	p.process_mode = Node.PROCESS_MODE_ALWAYS
	Kit.fill(p)
	var dim := ColorRect.new()
	dim.color = Color(Kit.INK, 0.72)
	p.add_child(Kit.fill(dim))
	var col := Kit.column(8)
	col.custom_minimum_size.x = 380
	col.set_anchors_and_offsets_preset(Control.PRESET_CENTER_LEFT)
	col.position.x = 96
	col.grow_vertical = Control.GROW_DIRECTION_BOTH
	col.add_child(Kit.kicker("%s   %s" % [hud.m.rules().name, Data.meta.maps[hud.m.cfg.map].name]))
	col.add_child(Kit.label("PAUSED" if Net.role == Net.Role.SOLO else "MATCH MENU", 56, Kit.BONE, Kit.title))
	col.add_child(Kit.space(0, 8))
	col.add_child(Kit.button("Resume", hud.toggle_pause, "main", "play", 28))
	var kits := Kit.column(6)
	kits.visible = false
	if hud.m.cfg.mode not in ["gun", "zombies"]:
		col.add_child(Kit.button("Change loadout", func() -> void: kits.visible = not kits.visible, "", "weapon"))
		col.add_child(kits)
		for i in Profile.v.loadouts.size():
			var l: Dictionary = Profile.v.loadouts[i]
			kits.add_child(Kit.button("%s    %s" % [l.label, Data.weapons[l.primary].name], func() -> void:
				Profile.v.active = i
				Profile.save(true)
				Net.set_loadout(Profile.loadout())
				hud.toggle_pause(), "ghost", "", 21))
	var fov := Kit.row(14)
	var name_ := Kit.label("Field of view", 21, Kit.BONE, Kit.head)
	name_.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	fov.add_child(name_)
	fov.add_child(Slide.make(60.0, 110.0, float(Settings.v.fov), func(v: float) -> void:
		Settings.put("fov", v)
		hud.stage.view.refit(), "%d°", 1.0, 1.0))  # the picture behind the menu follows at once
	col.add_child(fov)
	col.add_child(Kit.button("Papers   %d of %d" % [Profile.v.papers.size(), Data.papers.size()], func() -> void: App.overlay(ArchiveScreen.new()), "", "board"))
	col.add_child(Kit.button("Settings", func() -> void: hud.settings_pressed.emit(), "", "settings"))
	col.add_child(Kit.button("Leave match", func() -> void:
		hud.toggle_pause()
		hud.leave_pressed.emit(), "", "back"))
	if Net.role == Net.Role.HOST:
		col.add_child(Kit.label("You are hosting. If you leave, the match moves to another phone.", 17, Kit.FOG, Kit.text, true))
	p.add_child(col)
	return p
