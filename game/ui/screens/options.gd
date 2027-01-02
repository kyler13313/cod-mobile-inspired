class_name OptionsScreen
extends Screen
## Settings. Opens over the menu or over a running match.

const QUALITY := ["Low", "Medium", "High"]

var _page := 0
var _rows := Kit.column(4)


func build() -> void:
	mouse_filter = MOUSE_FILTER_STOP
	var bg := ColorRect.new()
	bg.color = Color(Kit.INK, 0.95)
	add_child(Kit.fill(bg))
	frame("Settings")
	bar.add_child(Kit.tabs(["Controls", "Graphics", "Audio", "Interface", "About"], 0, func(i: int) -> void:
		_page = i
		_fill(), 24))
	var s := ScrollContainer.new()
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	s.size_flags_vertical = SIZE_EXPAND_FILL
	body.add_child(s)
	_rows.size_flags_horizontal = SIZE_EXPAND_FILL
	s.add_child(_rows)
	_fill()


func _fill() -> void:
	clear(_rows)
	match _page:
		0:
			_button("Button layout", "Move and resize every control, or pick a preset", "Edit", func() -> void:
				var e := HudEditor.new()
				App.overlay(e))
			_slide("Look sensitivity, horizontal", "sens_x", 0.2, 3.0)
			_slide("Look sensitivity, vertical", "sens_y", 0.2, 3.0)
			_slide("While aiming", "sens_ads", 0.2, 2.0)
			_slide("Through a scope", "sens_scope", 0.1, 1.5)
			_switch("Look acceleration", "Fast swipes turn further", "accel")
			_switch("Invert vertical look", "", "invert_y")
			_switch("Aim assist", "Slows the view near a visible target. Touch only", "aim_assist")
			_switch("Look with the fire button", "Drag from the fire button to keep turning", "fire_look")
			_switch("Automatic sprint", "Holding the stick forward starts a sprint", "auto_sprint")
			_switch("Automatic leaning", "Aiming beside a corner leans past it. The lean buttons work either way", "auto_lean")
			_switch("Automatic fire", "Fires while the sights are on a visible target", "auto_fire")
			_switch("Aim button toggles", "Off: hold to aim", "ads_toggle")
			_switch("Crouch button toggles", "Off: hold to crouch", "crouch_toggle")
			_switch("Left-handed", "Mirrors every control", "left_handed")
			_switch("Vibration", "", "haptics")
		1:
			_row("Field of view", "Higher shows more around you, lower brings targets closer. Also in the pause menu", Slide.make(60.0, 110.0, float(Settings.v.fov), func(v: float) -> void: Settings.put("fov", v), "%d°", 1.0, 1.0))
			_pick("Quality", "Detected for this phone: %s" % QUALITY[Settings.detect()], QUALITY, "quality")
			_pick("Frame rate", "Higher is smoother and warmer", ["30", "60", "90", "120"], "fps", [30, 60, 90, 120])
			_slide("Resolution", "render_scale", 0.5, 1.0)
			_slide("Brightness", "brightness", 0.7, 1.5)
			_switch("Bloom", "Glow around lamps, muzzle flashes and displays", "bloom")
			_slide("Bloom strength", "bloom_strength", 0.2, 1.6)
			_switch("Depth of field", "Blurs the background while aiming. High only", "dof")
			_slide("Camera shake", "shake", 0.0, 1.5)
			if App.match_:
				_note("Quality changes apply to lighting and effects from the next match on.")
		2:
			for a: Array in [["Everything", "master"], ["Music", "music"], ["Effects", "sfx"], ["Announcer", "voice"], ["Interface", "ui"]]:
				_slide(a[0], a[1], 0.0, 1.0)
			_switch("Subtitles", "Shows what the announcer says", "subtitles")
		3:
			_name()
			_slide("Interface size", "hud_scale", 0.8, 1.3)
			_slide("Button size", "button_scale", 0.7, 1.4)
			_slide("Button visibility", "hud_opacity", 0.2, 1.0)
			_pick("Team colours", "", ["Standard", "Red-green safe", "Blue-yellow safe"], "colorblind")
			_switch("Network and frame display", "Ping, loss and frames per second", "show_net")
		4:
			_rows.add_child(Kit.label("IRON VESPER  %s" % ProjectSettings.get_setting("application/config/version"), 34, Kit.BONE, Kit.title))
			_note("An original game: levels, factions, names, pictures and sounds were made for it. Every weapon is an invented prop.")
			_note("Body shapes from MakeHuman and MPFB, first movements from Mesh2Motion, both free for everyone under CC0. Typeface Barlow. Announcer spoken by the Kokoro speech model. Built with Godot Engine.")
			_button("Licences", "Godot Engine with the libraries inside it, and Barlow", "Read", _licences, "")


func _licences() -> void:
	clear(_rows)
	_note(Engine.get_license_text())
	for c: Dictionary in Engine.get_copyright_info():
		for p: Dictionary in c.parts:
			_note("%s, %s\n© %s" % [c.name, p.license, "\n© ".join(p.copyright)])
	var all := Engine.get_license_info()
	for k: String in all:
		_note("%s\n\n%s" % [k, all[k]])
	_note(FileAccess.get_file_as_string("res://assets/fonts/OFL.txt"))


func _row(name_: String, hint: String, c: Control) -> void:
	var p := Kit.panel(Color(Kit.METAL, 0.55), 0.0, Vector2(20, 9))
	var r := Kit.row(20)
	p.add_child(r)
	var t := Kit.column(-2)
	t.size_flags_horizontal = SIZE_EXPAND_FILL
	t.size_flags_vertical = SIZE_SHRINK_CENTER
	t.add_child(Kit.label(name_, 22, Kit.BONE, Kit.body))
	if hint:
		t.add_child(Kit.label(hint, 16, Kit.FOG, Kit.text))
	r.add_child(t)
	c.size_flags_vertical = SIZE_SHRINK_CENTER
	r.add_child(c)
	_rows.add_child(p)


func _slide(name_: String, key: String, lo: float, hi: float, unit := "%d%%", factor := 100.0, step := 0.05) -> void:
	_row(name_, "", Slide.make(lo, hi, float(Settings.v[key]), func(v: float) -> void: Settings.put(key, v), unit, factor, step))


func _switch(name_: String, hint: String, key: String) -> void:
	_row(name_, hint, Kit.tabs(["Off", "On"], 1 if Settings.v[key] else 0, func(i: int) -> void: Settings.put(key, i == 1), 20))


func _pick(name_: String, hint: String, opts: Array, key: String, values := []) -> void:
	_row(name_, hint, Kit.tabs(opts, maxi(values.find(int(Settings.v[key])), 0) if values else int(Settings.v[key]), func(i: int) -> void: Settings.put(key, values[i] if values else i), 20))


func _button(name_: String, hint: String, text: String, on: Callable, ic := "edit") -> void:
	_row(name_, hint, Kit.button(text, on, "", ic, 21))


func _note(t: String) -> void:
	_rows.add_child(Kit.label(t, 17, Kit.FOG, Kit.text, true))


func _name() -> void:
	var l := LineEdit.new()
	l.text = Settings.v.name
	l.max_length = 16
	l.custom_minimum_size.x = 300
	var keep := func(_t := "") -> void:
		Settings.put("name", Data.clean_name(l.text))
		l.text = Settings.v.name
	l.text_submitted.connect(keep)
	l.focus_exited.connect(keep)
	_row("Callsign", "What other players see", l)


func back() -> void:
	queue_free()
