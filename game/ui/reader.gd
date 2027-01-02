class_name Reader
extends Control
## A paper held close: the sheet itself, and its words again in plain type for small screens and tired eyes.

var _close: Callable
var _born := Time.get_ticks_msec()


static func create(doc: Dictionary, on_close: Callable, new := false) -> Reader:
	var r := Reader.new()
	r._close = on_close
	r.process_mode = PROCESS_MODE_ALWAYS
	r.theme = Kit.theme()
	Kit.fill(r)
	var dim := ColorRect.new()
	dim.color = Color(Kit.INK, 0.86)
	dim.mouse_filter = MOUSE_FILTER_IGNORE
	r.add_child(Kit.fill(dim))
	var row := Kit.row(56)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.mouse_filter = MOUSE_FILTER_IGNORE
	r.add_child(Kit.fill(row))
	row.offset_top = 22
	row.offset_bottom = -22
	var page := TextureRect.new()
	page.texture = Papers.picture(doc.id)
	page.expand_mode = TextureRect.EXPAND_FIT_WIDTH_PROPORTIONAL
	page.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	page.mouse_filter = MOUSE_FILTER_IGNORE
	row.add_child(page)
	var col := Kit.column(10)
	col.custom_minimum_size.x = 560
	col.size_flags_vertical = SIZE_SHRINK_CENTER
	col.mouse_filter = MOUSE_FILTER_IGNORE
	row.add_child(col)
	if new:
		col.add_child(Kit.label("ADDED TO YOUR COLLECTION", 26, Kit.COPPER, Kit.title))
	col.add_child(Kit.kicker("%d of %d collected   %s" % [Profile.v.papers.size(), Data.papers.size(), Data.meta.maps[doc.map].name]))
	col.add_child(Kit.label(doc.title, 34, Kit.BONE, Kit.title, true))
	var words: String = doc.text
	var long := words.length() > 330
	col.add_child(Kit.label(words.replace("\n\n", "\n") if long else words, 19 if long else 21, Color(Kit.BONE, 0.9), Kit.text, true))
	col.add_child(Kit.label(doc.sign, 18, Kit.FOG, Kit.text))
	if doc.has("scrawl"):
		col.add_child(Kit.label("In red: " + str(doc.scrawl), 18, Kit.COPPER, Kit.text, true))
	if new:
		col.add_child(Kit.label("Read it again any time under Papers, in the main menu or the pause menu.", 17, Kit.FOG, Kit.text, true))
	col.add_child(Kit.space(0, 4))
	var b := Kit.button("Keep it" if new else "Done", r.shut, "main", "check", 24)
	b.size_flags_horizontal = SIZE_SHRINK_BEGIN
	col.add_child(b)
	return r


func shut() -> void:
	queue_free()
	if _close.is_valid():
		_close.call()


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and Time.get_ticks_msec() - _born > 400:  # thumbs still busy with the fight must not close it
		shut()


func _unhandled_key_input(e: InputEvent) -> void:
	if e.pressed and e.physical_keycode in [KEY_F, KEY_ESCAPE]:
		get_viewport().set_input_as_handled()
		shut()
