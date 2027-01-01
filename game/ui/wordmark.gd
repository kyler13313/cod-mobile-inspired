class_name Wordmark
extends Control
## The game's mark: an evening star over the horizon, and the name cut by the same line.

var px := 92.0
var stacked := true


static func make(size_: float, stacked_ := true) -> Wordmark:
	var w := Wordmark.new()
	w.px = size_
	w.stacked = stacked_
	w.mouse_filter = MOUSE_FILTER_IGNORE
	w.custom_minimum_size = Vector2(size_ * 4.6, size_ * 1.72) if stacked_ else Vector2(size_ * 5.0, size_)
	return w


func _draw() -> void:
	var f := Kit.spaced(Kit.title, int(px * 0.045))
	if stacked:
		var w := Kit.write(self, f, Vector2(0, px * 0.74), "IRON", int(px), Kit.BONE, 0, 0.0)
		star(self, Vector2(w + px * 0.52, px * 0.42), px * 0.44, Kit.COPPER)
		Kit.write(self, f, Vector2(0, px * 1.58), "VESPER", int(px), Kit.BONE, 0, 0.0)
		draw_rect(Rect2(0, px * 0.845, px * 3.05, maxf(px * 0.022, 1.5)), Kit.COPPER)
	else:
		var w := Kit.write(self, f, Vector2(0, px * 0.76), "IRON", int(px), Kit.BONE, 0, 0.0)
		star(self, Vector2(w + px * 0.30, px * 0.42), px * 0.34, Kit.COPPER)
		Kit.write(self, f, Vector2(w + px * 0.62, px * 0.76), "VESPER", int(px), Kit.BONE, 0, 0.0)


static func star(ci: CanvasItem, at: Vector2, r: float, c: Color) -> void:
	var p := PackedVector2Array()
	for q: Vector2 in [Vector2(0, -1.25), Vector2(0.15, -0.22), Vector2(0.74, 0), Vector2(0.15, 0.22), Vector2(0, 0.85), Vector2(-0.15, 0.22), Vector2(-0.74, 0), Vector2(-0.15, -0.22)]:
		p.append(at + q * r)
	ci.draw_colored_polygon(p, c)
