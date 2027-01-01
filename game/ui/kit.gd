class_name Kit
## The interface's vocabulary: palette, type, icons and the handful of controls every screen is built from.

const INK := Color("0b0e11")
const METAL := Color("171c21")
const SLATE := Color("2a3238")
const FOG := Color("8c979e")
const BONE := Color("e4e0d5")
const COPPER := Color("e07a3f")
const GOOD := Color("7fb98a")
## Team colours: default, then two sets that stay apart for red-green and blue-yellow colour blindness.
const ALLY := [Color("6fa8c9"), Color("5b9bff"), Color("49c6b0")]
const FOE := [Color("d9483b"), Color("ffb000"), Color("e8467c")]

static var title: Font = load("res://assets/fonts/BarlowCondensed-Bold.ttf")
static var head: Font = load("res://assets/fonts/BarlowCondensed-SemiBold.ttf")
static var cond: Font = load("res://assets/fonts/BarlowCondensed-Medium.ttf")
static var bold: Font = load("res://assets/fonts/Barlow-SemiBold.ttf")
static var body: Font = load("res://assets/fonts/Barlow-Medium.ttf")
static var text: Font = load("res://assets/fonts/Barlow-Regular.ttf")
static var _icons := {}
static var _theme: Theme
static var _wide := {}


static func ally() -> Color:
	return ALLY[Settings.v.colorblind]


static func foe() -> Color:
	return FOE[Settings.v.colorblind]


static func icon(n: String) -> Texture2D:
	if not _icons.has(n):
		var p := "res://ui/icons/%s.svg" % n
		_icons[n] = load(p) if ResourceLoader.exists(p) else null
	return _icons[n]


## Side view of a weapon as a white silhouette.
static func shape(weapon: String) -> Texture2D:
	var k := "w:" + weapon
	if not _icons.has(k):
		var p := "res://ui/shapes/%s.webp" % weapon
		_icons[k] = load(p) if ResourceLoader.exists(p) else null
	return _icons[k]


## Letter-spaced variant for small capitals.
static func spaced(f: Font, px: int) -> FontVariation:
	var k := [f, px]
	if not _wide.has(k):
		var v := FontVariation.new()
		v.base_font = f
		v.spacing_glyph = px
		_wide[k] = v
	return _wide[k]


## Parts of the screen that rounded corners and camera holes leave free, in canvas units: left, top, right, bottom.
static func insets(c: Control) -> Vector4:
	var win := Vector2(DisplayServer.window_get_size())
	var out := Vector4(18, 10, 18, 10)
	if win.x <= 0 or OS.get_name() not in ["Android", "iOS"]:
		return out
	var safe := DisplayServer.get_display_safe_area()
	var k := c.get_viewport_rect().size.x / win.x
	return Vector4(maxf(safe.position.x * k, 18), maxf(safe.position.y * k, 10), maxf((win.x - safe.end.x) * k, 18), maxf((win.y - safe.end.y) * k, 10))


# ---------------------------------------------------------------- drawing

## align: 0 left, 1 centre, 2 right of x.
static func write(ci: CanvasItem, f: Font, at: Vector2, s: String, size: int, c: Color, align := 0, shadow := 0.55) -> float:
	var w := f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	var p := at - Vector2(w * align * 0.5, 0)
	if shadow > 0.0:
		ci.draw_string(f, p + Vector2(1, 1.5), s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color(0, 0, 0, shadow * c.a))
	ci.draw_string(f, p, s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, c)
	return w


static func glyph(ci: CanvasItem, n: String, at: Vector2, size: float, c: Color) -> void:
	var t := icon(n)
	if t:
		ci.draw_texture_rect(t, Rect2(at - Vector2(size, size) * 0.5, Vector2(size, size)), false, c)


static func diamond(ci: CanvasItem, at: Vector2, r: float, fill: Color, line: Color, w := 2.0) -> void:
	var p := PackedVector2Array([at + Vector2(0, -r), at + Vector2(r, 0), at + Vector2(0, r), at + Vector2(-r, 0)])
	if fill.a > 0.0:
		ci.draw_colored_polygon(p, fill)
	p.append(p[0])
	ci.draw_polyline(p, line, w, true)


# ---------------------------------------------------------------- controls

static func theme() -> Theme:
	if _theme:
		return _theme
	var t := Theme.new()
	t.default_font = body
	t.default_font_size = 20
	t.set_color("font_color", "Label", BONE)
	for s: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		t.set_stylebox(s, "Button", CutBox.make({"normal": Color(SLATE, 0.72), "hover": Color(SLATE.lightened(0.10), 0.85), "pressed": COPPER, "disabled": Color(METAL, 0.6), "focus": Color(0, 0, 0, 0)}[s], 10.0, Color(COPPER, 0.9) if s == "focus" else Color(1, 1, 1, 0.08), 0.0, Vector2(22, 10)))
	t.set_font("font", "Button", head)
	t.set_font_size("font_size", "Button", 24)
	t.set_color("font_color", "Button", BONE)
	t.set_color("font_hover_color", "Button", Color.WHITE)
	t.set_color("font_pressed_color", "Button", INK)
	t.set_color("font_focus_color", "Button", Color.WHITE)
	t.set_color("font_disabled_color", "Button", Color(FOG, 0.5))
	t.set_color("icon_pressed_color", "Button", INK)
	t.set_constant("h_separation", "Button", 12)
	t.set_constant("icon_max_width", "Button", 30)
	t.set_stylebox("normal", "LineEdit", CutBox.make(Color(INK, 0.85), 0.0, Color(1, 1, 1, 0.14), 0.0, Vector2(16, 10)))
	t.set_stylebox("focus", "LineEdit", CutBox.make(Color(0, 0, 0, 0), 0.0, COPPER, 0.0, Vector2(16, 10)))
	t.set_font("font", "LineEdit", bold)
	t.set_font_size("font_size", "LineEdit", 24)
	t.set_color("font_color", "LineEdit", BONE)
	t.set_color("font_placeholder_color", "LineEdit", Color(FOG, 0.6))
	t.set_color("caret_color", "LineEdit", COPPER)
	t.set_stylebox("panel", "PanelContainer", CutBox.make(Color(METAL, 0.92), 18.0))
	t.set_stylebox("panel", "ScrollContainer", StyleBoxEmpty.new())
	for a: String in ["VScrollBar", "HScrollBar"]:
		var g := StyleBoxFlat.new()
		g.bg_color = Color(FOG, 0.45)
		g.set_corner_radius_all(2)
		var bg := StyleBoxFlat.new()
		bg.bg_color = Color(1, 1, 1, 0.05)
		bg.content_margin_left = 2
		bg.content_margin_right = 2
		bg.content_margin_top = 2
		bg.content_margin_bottom = 2
		t.set_stylebox("scroll", a, bg)
		for s: String in ["grabber", "grabber_highlight", "grabber_pressed"]:
			t.set_stylebox(s, a, g)
	_theme = t
	return t


static func label(s: String, size := 20, c := BONE, f: Font = null, wrap := false) -> Label:
	var l := Label.new()
	l.text = s
	l.add_theme_font_override("font", f if f else body)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", c)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if wrap:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	return l


## Small letter-spaced heading above a group.
static func kicker(s: String, c := FOG) -> Label:
	return label(s.to_upper(), 17, c, spaced(head, 2))


## kind: "" normal, "main" the one action that matters here, "ghost" quiet.
static func button(s: String, on: Callable, kind := "", ic := "", size := 24) -> Button:
	var b := Button.new()
	b.text = s
	b.focus_mode = Control.FOCUS_ALL if OS.get_name() != "Android" else Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size", size)
	b.custom_minimum_size.y = 52
	if ic:
		b.icon = icon(ic)
		b.expand_icon = false
	if kind == "main":
		b.add_theme_stylebox_override("normal", CutBox.make(COPPER, 12.0, Color(1, 1, 1, 0.18), 0.0, Vector2(26, 12)))
		b.add_theme_stylebox_override("hover", CutBox.make(COPPER.lightened(0.10), 12.0, Color(1, 1, 1, 0.3), 0.0, Vector2(26, 12)))
		b.add_theme_stylebox_override("pressed", CutBox.make(BONE, 12.0, Color(0, 0, 0, 0), 0.0, Vector2(26, 12)))
		for k: String in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "icon_normal_color", "icon_hover_color", "icon_pressed_color", "icon_focus_color"]:
			b.add_theme_color_override(k, INK)
	elif kind == "ghost":
		b.add_theme_stylebox_override("normal", CutBox.make(Color(0, 0, 0, 0), 10.0, Color(0, 0, 0, 0), 0.0, Vector2(14, 10)))
		b.add_theme_stylebox_override("hover", CutBox.make(Color(1, 1, 1, 0.06), 10.0, Color(0, 0, 0, 0), 0.0, Vector2(14, 10)))
	b.pressed.connect(func() -> void:
		Sfx.ui("ui_ok" if kind == "main" else "ui_tap")
		on.call())
	return b


static func panel(fill := Color(METAL, 0.92), cut := 18.0, pad := Vector2(22, 18), bar := 0.0) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", CutBox.make(fill, cut, Color(1, 1, 1, 0.08), bar, pad))
	return p


static func column(gap := 10) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", gap)
	return v


static func row(gap := 10) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", gap)
	return h


static func space(x := 0.0, y := 0.0, grow := false) -> Control:
	var c := Control.new()
	c.custom_minimum_size = Vector2(x, y)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if grow:
		c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		c.size_flags_vertical = Control.SIZE_EXPAND_FILL
	return c


static func picture(t: Texture2D, size := Vector2(40, 40), c := Color.WHITE) -> TextureRect:
	var r := TextureRect.new()
	r.texture = t
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	r.custom_minimum_size = size
	r.modulate = c
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r


static func fill(c: Control) -> Control:
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	return c


## Row of choices; exactly one is active. on(index)
static func tabs(names: Array, at: int, on: Callable, size := 22, grow := false) -> HBoxContainer:
	var h := row(4)
	for i in names.size():
		var b := button(names[i], func() -> void:
			for k in h.get_child_count():
				_mark(h.get_child(k), k == i)
			on.call(i), "", "", size)
		b.custom_minimum_size.y = 46
		if grow:
			b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_mark(b, i == at)
		h.add_child(b)
	return h


static func _mark(b: Button, on: bool) -> void:
	var s := CutBox.make(Color(SLATE.lightened(0.06), 0.95) if on else Color(METAL, 0.75), 0.0, Color(1, 1, 1, 0.06), 0.0, Vector2(20, 8))
	s.under = 3.0 if on else 0.0
	b.add_theme_stylebox_override("normal", s)
	b.add_theme_stylebox_override("hover", s)
	b.add_theme_color_override("font_color", BONE if on else FOG)
