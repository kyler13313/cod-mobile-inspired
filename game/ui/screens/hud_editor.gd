class_name HudEditor
extends Screen
## Drag the controls where the thumbs want them.

var touch := Touch.new()
var _grab := Vector2.ZERO
var _size: Slide
var _size_box: Control


func build() -> void:
	mouse_filter = MOUSE_FILTER_STOP
	var bg := ColorRect.new()
	bg.color = Color(Kit.INK.lightened(0.05), 1.0)
	bg.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(Kit.fill(bg))
	touch.editing = true
	touch.margin = Kit.insets(self)
	add_child(Kit.fill(touch))
	var col := Kit.column(10)
	col.set_anchors_and_offsets_preset(PRESET_CENTER_TOP)
	col.grow_horizontal = GROW_DIRECTION_BOTH
	col.position.y = 18
	add_child(col)
	var r := Kit.row(8)
	col.add_child(r)
	r.add_child(Kit.tabs(Touch.PRESETS.map(func(p: Array) -> String: return p[0]), int(Settings.v.hud_preset), func(i: int) -> void:
		Settings.v.layout = {}
		Settings.put("hud_preset", i)
		_pick("")))
	r.add_child(Kit.button("Reset", func() -> void:
		Settings.put("layout", {})
		_pick(""), "", "refresh", 22))
	r.add_child(Kit.button("Done", back, "main", "check", 22))
	_size_box = Kit.row(8)
	_size_box.alignment = BoxContainer.ALIGNMENT_CENTER
	col.add_child(_size_box)
	_size = Slide.make(0.6, 1.8, 1.0, _resize)
	_size_box.add_child(Kit.label("Size", 20, Kit.FOG))
	_size_box.add_child(_size)
	var l := Kit.label("Drag a control to move it. Tap one to change its size.", 18, Kit.FOG, Kit.text)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	col.add_child(l)
	_pick("")


func _pick(id: String) -> void:
	touch.picked = id
	_size_box.modulate.a = 1.0 if id else 0.25
	if id:
		var base: Array = Touch.build(Settings.v.hud_preset, {}, 1.0)[id]
		_size.value = clampf(_raw(id)[3] / base[4], 0.6, 1.8)
		_size.queue_redraw()
	touch.queue_redraw()


## Stored form of one control: [side, x, y, radius], before scaling and mirroring.
func _raw(id: String) -> Array:
	var b: Array = Touch.build(Settings.v.hud_preset, Settings.v.layout, 1.0)[id]
	return [b[1], b[2], b[3], b[4]]


func _keep(id: String, raw: Array) -> void:
	Settings.v.layout[id] = raw
	touch.rebuild()


func _resize(k: float) -> void:
	if touch.picked:
		var raw := _raw(touch.picked)
		raw[3] = Touch.build(Settings.v.hud_preset, {}, 1.0)[touch.picked][4] * k
		_keep(touch.picked, raw)


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		if e.pressed:
			var best := ""
			var near := INF
			for id: String in touch.layout:
				var d: float = e.position.distance_to(touch.spot(id)) / touch.layout[id][4]
				if d < 1.25 and d < near:
					near = d
					best = id
			_pick(best)
			if best:
				_grab = touch.spot(best) - e.position
		else:
			Settings.save()
	elif e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_LEFT and touch.picked:
		var raw := _raw(touch.picked)
		var p: Vector2 = (e.position + _grab).clamp(Vector2(30, 90), size - Vector2(30, 30))
		var right := p.x > size.x * 0.5
		var x := (size.x - (touch.margin.z - 18) - p.x) if right else p.x - (touch.margin.x - 18)
		var side := 1 if right else -1
		raw[0] = -side if Settings.v.left_handed else side
		raw[1] = x
		raw[2] = size.y - p.y
		_keep(touch.picked, raw)


func back() -> void:
	Settings.save()
	queue_free()
