class_name Screen
extends Control
## Base of every full-screen page: theme, margins, title row with a way back.

var body := Kit.column(14)  ## everything under the title row
var bar := Kit.row(14)


func _ready() -> void:
	theme = Kit.theme()
	mouse_filter = MOUSE_FILTER_PASS
	build()


func build() -> void:
	pass


func back() -> void:
	pass


## Darkens the picture behind the page. side: 0 all over, -1 from the left, 1 from the right.
func shade(amount := 0.86, side := 0) -> void:
	var t := TextureRect.new()
	var g := Gradient.new()
	g.colors = PackedColorArray([Color(Kit.INK, amount), Color(Kit.INK, amount if side == 0 else 0.0)])
	if side != 0:
		g.add_point(0.45, Color(Kit.INK, amount * 0.82))
	var tex := GradientTexture2D.new()
	tex.gradient = g
	tex.width = 1024
	tex.height = 2
	tex.fill_from = Vector2(1, 0) if side > 0 else Vector2(0, 0)
	tex.fill_to = Vector2(0, 0) if side > 0 else Vector2(1, 0)
	t.texture = tex
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(Kit.fill(t))


func frame(title: String, sub := "") -> void:
	var box := MarginContainer.new()
	var e := Kit.insets(self)
	box.add_theme_constant_override("margin_left", int(e.x) + 30)
	box.add_theme_constant_override("margin_right", int(e.z) + 30)
	box.add_theme_constant_override("margin_top", int(e.y) + 14)
	box.add_theme_constant_override("margin_bottom", int(e.w) + 14)
	add_child(Kit.fill(box))
	var col := Kit.column(14)
	box.add_child(col)
	bar.custom_minimum_size.y = 58
	var b := Kit.button("", _back, "ghost", "back")
	b.custom_minimum_size = Vector2(58, 58)
	bar.add_child(b)
	bar.add_child(Kit.label(title.to_upper(), 46, Kit.BONE, Kit.title))
	if sub:
		var l := Kit.label(sub, 19, Kit.FOG, Kit.text)
		l.size_flags_vertical = SIZE_SHRINK_CENTER
		bar.add_child(l)
	bar.add_child(Kit.space(0, 0, true))
	col.add_child(bar)
	body.size_flags_vertical = SIZE_EXPAND_FILL
	col.add_child(body)


func _back() -> void:
	back()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST:
		_back()


func _unhandled_key_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and e.physical_keycode == KEY_ESCAPE:
		get_viewport().set_input_as_handled()
		_back()


static func clear(n: Node) -> void:
	for c in n.get_children():
		n.remove_child(c)
		c.queue_free()
