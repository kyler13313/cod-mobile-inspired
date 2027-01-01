class_name LoadingScreen
extends Screen
## Shown while a level loads: where it is, what the rules are, one thing worth knowing.

const TIPS := [
	"Suppressed weapons keep you off enemy radar.",
	"Mount a weapon on a ledge while crouched and it barely climbs.",
	"Leaning shows less of you than stepping out.",
	"Bots hear footsteps. Crouch-walking is silent.",
	"Tap crouch while sprinting to slide into cover.",
	"Push the stick past its rim for a tactical sprint.",
	"Smoke blocks aim assist and bots alike.",
	"Reloading during a sprint does not slow you down.",
	"A half-empty magazine reloads faster than a dry one.",
	"Two held positions win Domination. Three are hard to keep.",
	"A planted charge can be heard from a room away.",
	"Infected climb, flank and wait. Watch the vents.",
]

var cfg := {}
var progress := 0.0
var waiting := false
var _art: TextureRect
var _bar: Meter
var _wait: Label
var _t := 0.0


func build() -> void:
	mouse_filter = MOUSE_FILTER_STOP
	var bg := ColorRect.new()
	bg.color = Kit.INK
	add_child(Kit.fill(bg))
	var map: Dictionary = Data.meta.maps[cfg.map]
	var md: Dictionary = Data.meta.modes[cfg.mode]
	_art = TextureRect.new()
	var p := "res://ui/art/%s.webp" % cfg.map
	if ResourceLoader.exists(p):
		_art.texture = load(p)
	_art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	add_child(Kit.fill(_art))
	shade(0.88, -1)
	var e := Kit.insets(self)
	var c := Kit.column(2)
	c.set_anchors_and_offsets_preset(PRESET_BOTTOM_LEFT)
	c.grow_vertical = GROW_DIRECTION_BEGIN
	c.position = Vector2(e.x + 62, -62)
	c.custom_minimum_size.x = 760
	add_child(c)
	c.add_child(Kit.label(String(map.name).to_upper(), 96, Kit.BONE, Kit.title))
	c.add_child(Kit.label(map.place, 22, Kit.FOG, Kit.body))
	c.add_child(Kit.space(0, 20))
	c.add_child(Kit.label(String(md.name).to_upper(), 32, Kit.COPPER, Kit.head))
	c.add_child(Kit.label(md.desc, 20, Kit.BONE, Kit.text))
	c.add_child(Kit.space(0, 24))
	c.add_child(Kit.label(TIPS.pick_random(), 18, Kit.FOG, Kit.text))
	c.add_child(Kit.space(0, 8))
	_bar = Meter.make(760, 0.0)
	c.add_child(_bar)
	_wait = Kit.label("", 17, Kit.FOG, Kit.text)
	c.add_child(_wait)
	var w := Wordmark.make(34, false)
	w.set_anchors_and_offsets_preset(PRESET_TOP_LEFT)
	w.position = Vector2(e.x + 62, e.y + 22)
	add_child(w)


func _process(dt: float) -> void:
	_t += dt
	_bar.at = lerpf(_bar.at, progress, 1.0 - exp(-7.0 * dt))
	_wait.text = "Waiting for the other players" if waiting and Net.role == Net.Role.HOST else ("Waiting for the host" if waiting and Net.role == Net.Role.CLIENT else "")
	# a slow drift keeps the picture alive
	_art.pivot_offset = size * 0.5
	_art.scale = Vector2.ONE * (1.03 + 0.03 * (1.0 - exp(-_t * 0.10)))
