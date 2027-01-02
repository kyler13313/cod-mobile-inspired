class_name CutBox
extends StyleBox
## Panel of the game's interface: flat fill, hairline, one clipped corner and an optional signal-coloured edge.

var fill := Color(0.09, 0.11, 0.13, 0.9)
var line := Color(1, 1, 1, 0.10)
var cut := 14.0  ## size of the clipped corner (top right)
var low_cut := 0.0  ## same for the bottom left
var bar := 0.0  ## width of the signal edge on the left
var bar_color := Color("e07a3f")
var under := 0.0  ## height of a signal line along the bottom


static func make(fill_: Color, cut_ := 14.0, line_ := Color(1, 1, 1, 0.10), bar_ := 0.0, pad := Vector2(18, 12)) -> CutBox:
	var b := CutBox.new()
	b.fill = fill_
	b.cut = cut_
	b.line = line_
	b.bar = bar_
	b.content_margin_left = pad.x
	b.content_margin_right = pad.x
	b.content_margin_top = pad.y
	b.content_margin_bottom = pad.y
	return b


func _draw(item: RID, r: Rect2) -> void:
	if r.size.x < 1.0 or r.size.y < 1.0:  # a box that is still being laid out has no shape to fill
		return
	var c := minf(cut, minf(r.size.x, r.size.y) * 0.5)
	var d := minf(low_cut, minf(r.size.x, r.size.y) * 0.5)
	var a := r.position
	var e := r.end
	var p := PackedVector2Array([a, Vector2(e.x - c, a.y)])
	if c > 0.0:
		p.append(Vector2(e.x, a.y + c))
	p.append(e)
	p.append(Vector2(a.x + d, e.y))
	if d > 0.0:
		p.append(Vector2(a.x, e.y - d))
	if fill.a > 0.0:
		RenderingServer.canvas_item_add_polygon(item, p, PackedColorArray([fill]))
	if line.a > 0.0:
		p.append(p[0])
		RenderingServer.canvas_item_add_polyline(item, p, PackedColorArray([line]), 1.0, true)
	if bar > 0.0:
		RenderingServer.canvas_item_add_rect(item, Rect2(a, Vector2(bar, r.size.y - d)), bar_color)
	if under > 0.0:
		RenderingServer.canvas_item_add_rect(item, Rect2(a.x + d, e.y - under, r.size.x - d, under), bar_color)
