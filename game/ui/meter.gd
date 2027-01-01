class_name Meter
extends Control
## Thin progress line. A second value shows what was just gained or would change.

var at := 0.0:
	set(v):
		at = v
		queue_redraw()
var to := -1.0:
	set(v):
		to = v
		queue_redraw()
var color := Kit.COPPER


static func make(width: float, value: float, c := Kit.COPPER, height := 5.0) -> Meter:
	var m := Meter.new()
	m.custom_minimum_size = Vector2(width, height)
	m.at = clampf(value, 0.0, 1.0)
	m.color = c
	m.mouse_filter = MOUSE_FILTER_IGNORE
	return m


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(1, 1, 1, 0.10))
	draw_rect(Rect2(0, 0, size.x * at, size.y), color)
	if to >= 0.0 and not is_equal_approx(to, at):
		var a := minf(at, to)
		var b := maxf(at, to)
		draw_rect(Rect2(size.x * a, 0, size.x * (b - a), size.y), Kit.GOOD if to > at else Kit.FOE[0])
