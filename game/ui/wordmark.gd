class_name Wordmark
extends TextureRect
## The name in steel, cut by one hot slash. Drawn by art/brand.py with a margin for its glow.


## height: of one line of letters
static func make(height: float, stacked := true) -> Wordmark:
	var w := Wordmark.new()
	w.texture = load("res://ui/brand/%s.webp" % ("stacked" if stacked else "line"))
	w.expand_mode = EXPAND_IGNORE_SIZE
	w.stretch_mode = STRETCH_KEEP_ASPECT
	w.mouse_filter = MOUSE_FILTER_IGNORE
	w.size_flags_horizontal = SIZE_SHRINK_BEGIN
	w.custom_minimum_size = w.texture.get_size() * height / (180.0 if stacked else 150.0)
	return w
