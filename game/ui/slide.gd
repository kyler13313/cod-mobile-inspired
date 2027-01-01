class_name Slide
extends Control
## Slider with its value, large enough for a thumb.

signal changed(v: float)

var lo := 0.0
var hi := 1.0
var step := 0.05
var value := 0.5
var unit := "%d%%"
var factor := 100.0
var _drag := false


static func make(lo_: float, hi_: float, at: float, on: Callable, unit_ := "%d%%", factor_ := 100.0, step_ := 0.05) -> Slide:
	var s := Slide.new()
	s.lo = lo_
	s.hi = hi_
	s.value = at
	s.unit = unit_
	s.factor = factor_
	s.step = step_
	s.custom_minimum_size = Vector2(420, 46)
	s.changed.connect(on)
	return s


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		_drag = e.pressed
		if e.pressed:
			_to(e.position.x)
		else:
			Sfx.ui("ui_tap")
		accept_event()
	elif e is InputEventMouseMotion and _drag:
		_to(e.position.x)
		accept_event()


func _to(x: float) -> void:
	var v := clampf(snappedf(lo + (hi - lo) * clampf((x - 12) / (size.x - 110), 0, 1), step), lo, hi)
	if v != value:
		value = v
		changed.emit(v)
		queue_redraw()


func _draw() -> void:
	var w := size.x - 110
	var k := (value - lo) / (hi - lo)
	var y := size.y * 0.5
	draw_rect(Rect2(12, y - 3, w, 6), Color(1, 1, 1, 0.13))
	draw_rect(Rect2(12, y - 3, w * k, 6), Kit.COPPER)
	draw_rect(Rect2(12 + w * k - 7, y - 14, 14, 28), Kit.BONE)
	Kit.write(self, Kit.head, Vector2(size.x - 6, y + 8), unit % (value * factor), 22, Kit.BONE, 2, 0.0)
