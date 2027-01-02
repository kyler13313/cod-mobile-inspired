class_name Touch
extends Control
## On-screen controls. Every finger is tracked on its own, so moving, looking, aiming and firing work at the same time.
## Positions are stored as offsets from a bottom corner in 720-line units and therefore survive any screen shape.

signal board_held(down: bool)
signal pause_pressed
signal paper_wanted(doc: Dictionary)

## id: [icon, side (-1 left, 1 right), x, y from that bottom corner, radius]
const BASE := {
	"stick": ["", -1, 196, 196, 92], "fire": ["fire", 1, 190, 214, 60], "fire_l": ["fire", -1, 104, 404, 40], "ads": ["ads", 1, 66, 332, 41],
	"jump": ["jump", 1, 70, 210, 52], "crouch": ["crouch", 1, 92, 98, 38], "prone": ["prone", 1, 184, 82, 32], "reload": ["reload", 1, 288, 128, 35],
	"melee": ["melee", 1, 312, 226, 31], "lethal": ["frag", 1, 276, 316, 34], "tactical": ["flash", 1, 178, 346, 32],
	"lean_l": ["lean_l", -1, 212, 380, 38], "lean_r": ["lean_r", -1, 304, 380, 38], "inspect": ["inspect", 1, 372, 92, 24], "use": ["hand", 1, 410, 300, 46],
}
const PRESETS := [
	["Standard", {}],
	["Claw", {"fire": ["fire", 1, 150, 196, 54], "fire_l": ["fire", -1, 120, 560, 50], "ads": ["ads", 1, 120, 560, 46], "jump": ["jump", 1, 58, 298, 46], "reload": ["reload", 1, 236, 560, 34], "lethal": ["frag", 1, 262, 250, 34], "tactical": ["flash", 1, 262, 168, 32], "melee": ["melee", 1, 52, 394, 30], "prone": ["prone", 1, 178, 72, 30], "lean_l": ["lean_l", -1, 232, 560, 38], "lean_r": ["lean_r", -1, 322, 560, 38]}],
	["Compact", {"stick": ["", -1, 158, 158, 78], "fire": ["fire", 1, 154, 176, 52], "ads": ["ads", 1, 52, 276, 36], "jump": ["jump", 1, 54, 180, 42], "crouch": ["crouch", 1, 66, 82, 33], "prone": ["prone", 1, 146, 62, 27], "reload": ["reload", 1, 228, 100, 30], "melee": ["melee", 1, 250, 178, 27], "lethal": ["frag", 1, 222, 254, 30], "tactical": ["flash", 1, 138, 284, 28], "fire_l": ["fire", -1, 88, 330, 35], "lean_l": ["lean_l", -1, 172, 310, 33], "lean_r": ["lean_r", -1, 250, 310, 33], "use": ["hand", 1, 330, 250, 42], "inspect": ["inspect", 1, 302, 66, 21]}],
]

var m: Match
var c: Controls
var status: Status
var stage: Stage
var editing := false
var picked := ""
var margin := Vector4(18, 10, 18, 10)
var layout := {}  ## id -> [icon, side, x, y, radius]
var shown := true
var _fingers := {}  ## touch index -> {role, at, from, t}
var _stick := Vector2.ZERO
var _origin := Vector2.ZERO
var _use := {}
var _held := 0.0  ## how long the offered action has been held
var _hit_slop := 1.18
var _window := false  ## a jump would go through a window now
var _pop := 1.0  ## seconds since the jump button went down


static func build(preset: int, custom: Dictionary, scale_ := 1.0, mirrored := false) -> Dictionary:
	var l := BASE.duplicate(true)
	l.merge((PRESETS[clampi(preset, 0, PRESETS.size() - 1)][1] as Dictionary).duplicate(true), true)
	for id: String in custom:
		if l.has(id) and custom[id] is Array and custom[id].size() >= 4:
			for i in 4:
				l[id][i + 1] = custom[id][i]
	for id: String in l:
		l[id][4] = l[id][4] * scale_
		if mirrored:
			l[id][1] = -l[id][1]
	return l


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	rebuild()
	Settings.changed.connect(func(_k: String) -> void: rebuild())


func rebuild() -> void:
	layout = build(Settings.v.hud_preset, Settings.v.layout, Settings.v.button_scale, Settings.v.left_handed)
	queue_redraw()


func spot(id: String) -> Vector2:
	var b: Array = layout[id]
	return Vector2(margin.x - 18 + b[2] if b[1] < 0 else size.x - (margin.z - 18) - b[2], size.y - b[3])


func _usable(id: String) -> bool:
	if editing:
		return true
	var a := m.me()
	if a == null:
		return false
	match id:
		"use": return not _use.is_empty()
		"lethal": return a.gun.lethal > 0
		"tactical": return a.gun.tactical > 0
		"fire_l": return not Settings.v.auto_fire
	return true


func _process(dt: float) -> void:
	if m == null:
		return
	var a := m.me()
	var was: String = _use.get("key", "")
	_use = m.mode.best_use(a) if a and a.alive() and a.move != Actor.Move.DOWNED and m.phase == Match.Phase.LIVE else {}
	if stage and a and a.alive():  # a door nearby gives way only to somebody who looks straight at the paper
		var d := stage.papers.near(stage.view.cam.global_position, -stage.view.cam.global_basis.z, not _use.is_empty())
		if d:
			_use = {"key": "paper", "text": "READ" if Profile.v.papers.has(d.id) else "COLLECT", "hold": 0.0, "paper": d}
	_pop += dt
	_window = a != null and a.alive() and a.is_on_floor() and not a.window_way(Actor.VAULT_REACH).is_empty()
	_held = _held + dt if c.using and was and was == _use.get("key", "") else 0.0
	if _use.is_empty():
		c.using = false
	queue_redraw()


# ---------------------------------------------------------------- fingers

func _input(e: InputEvent) -> void:
	if editing or not shown or m == null:
		return
	if e is InputEventScreenTouch:
		var at := _local(e.position)
		if e.pressed:
			if _down(e.index, at):
				get_viewport().set_input_as_handled()
		elif _fingers.has(e.index):
			_up(e.index)
			get_viewport().set_input_as_handled()
	elif e is InputEventScreenDrag and _fingers.has(e.index):
		_drag(e.index, _local(e.position))
		get_viewport().set_input_as_handled()


func _local(p: Vector2) -> Vector2:
	return get_global_transform_with_canvas().affine_inverse() * p


func _down(i: int, at: Vector2) -> bool:
	if c.frozen:
		return false
	var a := m.me()
	var dead := a == null or not a.alive()
	var role := ""
	if not dead:
		var best := INF
		for id: String in layout:
			if id == "stick" or not _usable(id):
				continue
			var d: float = at.distance_to(spot(id)) / (layout[id][4] * _hit_slop)
			if d < 1.0 and d < best:
				best = d
				role = id
		if role == "" and status.cards.grow(6).has_point(at / status.scale.x):
			c.slot = 1 - a.gun.cur
			_fingers[i] = {"role": "card", "at": at, "from": at}
			return true
	if role == "":
		var left: bool = at.x < size.x * 0.42 if layout.stick[1] < 0 else at.x > size.x * 0.58
		if left and not dead:
			if _fingers.values().any(func(f: Dictionary) -> bool: return f.role == "stick"):
				return true
			role = "stick"
			# the stick comes to the thumb, unless it lands close to its usual place anyway
			_origin = spot("stick") if at.distance_to(spot("stick")) < layout.stick[4] * 0.55 else at
		else:
			role = "look"
	_fingers[i] = {"role": role, "at": at, "from": at, "t": Time.get_ticks_msec()}
	_press(role, true)
	if role == "stick":
		_drag(i, at)
	return true


func _up(i: int) -> void:
	var f: Dictionary = _fingers[i]
	_fingers.erase(i)
	_press(f.role, false)
	if f.role == "stick":
		_stick = Vector2.ZERO
		c.move = Vector2.ZERO
		c.touch_move = false


func _drag(i: int, at: Vector2) -> void:
	var f: Dictionary = _fingers[i]
	var d: Vector2 = at - f.at
	f.at = at
	match f.role:
		"stick":
			var r: float = layout.stick[4]
			var v := (at - _origin) / r
			if v.length() > 1.35:  # a thumb that wanders takes the stick with it
				_origin = at - v.normalized() * r * 1.35
			_stick = v.limit_length(1.0)
			var n := _stick.length()
			c.move = Vector2(_stick.x, -_stick.y) * (0.0 if n < 0.14 else (1.0 if n > 0.62 else 0.55))
			if c.move != Vector2.ZERO:
				c.move = c.move.normalized() * (1.0 if n > 0.62 else 0.55)
			c.touch_move = true
			# pushing well past the rim upwards is the sprint gesture
			if v.y < -1.18 and absf(v.x) < 0.75:
				if not f.get("ran", false):
					f.ran = true
					c.run = true
					if f.get("fast", false):
						c.tac = true
			elif v.y > -0.6:
				f.ran = false
			if v.y < -1.9:
				c.tac = c.run
		"look":
			c.look(d, true)
		"fire", "fire_l", "ads", "lethal":
			if Settings.v.fire_look:
				c.look(d, true)


func _press(id: String, on: bool) -> void:
	match id:
		"fire", "fire_l": c.press(Cmd.FIRE, on or _fingers.values().any(func(f: Dictionary) -> bool: return f.role in ["fire", "fire_l"]))
		"ads":
			if Settings.v.ads_toggle:
				if on:
					c.ads = not c.ads
			else:
				c.ads = on
		"jump":
			c.press(Cmd.JUMP, on)  # held on to, it also pulls up on ledges met in the air
			if on:
				_pop = 0.0
				if Settings.v.haptics:
					Input.vibrate_handheld(14, 0.4)
		"crouch":
			if Settings.v.crouch_toggle:
				if on:
					c.crouch()
			elif on:
				c.low = 1
			else:
				c.low = 0
		"prone":
			if on:
				c.prone()
		"reload":
			if on:
				c.tap(Cmd.RELOAD)
		"melee":
			if on:
				c.tap(Cmd.MELEE)
		"lethal":
			if on:
				c.tap(Cmd.LETHAL)
		"tactical":
			if on:
				c.tap(Cmd.TACTICAL)
		"inspect":
			if on:
				c.tap(Cmd.INSPECT)
		"lean_l": c.lean_key(-1, on)
		"lean_r": c.lean_key(1, on)
		"use":
			if _use.has("paper"):
				if on:
					paper_wanted.emit(_use.paper)
			else:
				c.using = on


func release_all() -> void:
	for i: int in _fingers.keys():
		_up(i)
	c.hold = 0
	c.using = false


# ---------------------------------------------------------------- mouse and keyboard, for desktop play and testing

func _unhandled_input(e: InputEvent) -> void:
	if editing or m == null:
		return
	if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		c.look(e.relative, false)
	elif e is InputEventMouseButton and e.device != InputEvent.DEVICE_ID_EMULATION:
		if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
			if e.pressed and not c.frozen and not DisplayServer.is_touchscreen_available():
				Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
				shown = false
			return
		match e.button_index:
			MOUSE_BUTTON_LEFT: c.press(Cmd.FIRE, e.pressed)
			MOUSE_BUTTON_RIGHT: c.ads = e.pressed
			MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN:
				if e.pressed and m.me():
					c.slot = 1 - m.me().gun.cur
	elif e is InputEventKey and not e.echo:
		_key(e.physical_keycode, e.pressed)


func _key(k: int, on: bool) -> void:
	if c.frozen and on:
		return
	match k:
		KEY_W, KEY_A, KEY_S, KEY_D:
			var v := Vector2(float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A)), float(Input.is_physical_key_pressed(KEY_W)) - float(Input.is_physical_key_pressed(KEY_S)))
			c.move = v.limit_length(1.0)
		KEY_Q: c.lean_key(-1, on)
		KEY_E: c.lean_key(1, on)
		KEY_F: _press("use", on)
		KEY_SPACE: c.press(Cmd.JUMP, on)
		KEY_TAB: board_held.emit(on)
		_:
			if not on:
				return
			match k:
				KEY_SHIFT: c.sprint()
				KEY_C, KEY_CTRL: c.crouch()
				KEY_Z: c.prone()
				KEY_R: c.tap(Cmd.RELOAD)
				KEY_V: c.tap(Cmd.MELEE)
				KEY_G: c.tap(Cmd.LETHAL)
				KEY_T: c.tap(Cmd.TACTICAL)
				KEY_I: c.tap(Cmd.INSPECT)
				KEY_1: c.slot = 0
				KEY_2: c.slot = 1
				KEY_ESCAPE: pause_pressed.emit()


# ---------------------------------------------------------------- drawing

func _draw() -> void:
	var a := m.me() if m else null
	if not shown and not editing:
		_prompt(size.x * 0.5, size.y * 0.5 + 130)
		return
	if not editing and (a == null or not a.alive() or m.phase == Match.Phase.OVER):
		return
	var fade: float = Settings.v.hud_opacity
	for id: String in layout:
		if not _usable(id):
			continue
		var b: Array = layout[id]
		var p := spot(id)
		var r: float = b[4]
		if id == "stick":
			_stick_art(p, r, fade)
			continue
		var held := _fingers.values().any(func(f: Dictionary) -> bool: return f.role == id)
		var on := held
		if a and not editing:
			on = on or (id == "ads" and c.ads) or (id == "crouch" and c.low == 1) or (id == "prone" and c.low == 2)
		var hot := id in ["fire", "fire_l"]
		draw_circle(p, r, Color(Kit.COPPER if on else Kit.INK, (0.55 if on else 0.34) * fade))
		draw_arc(p, r, 0, TAU, 44, Color(Kit.COPPER if hot or on or id == picked else Kit.BONE, (0.95 if on or id == picked else 0.55) * fade), 2.4, true)
		if id == "jump" and not editing:
			if _pop < 0.28:  # the press answers at once, whatever the soldier is doing
				draw_arc(p, r * (1.0 + _pop * 1.6), 0, TAU, 44, Color(Kit.COPPER, (1.0 - _pop / 0.28) * fade), 4.0, true)
			if _window:
				var beat := 0.5 + 0.5 * sin(Time.get_ticks_msec() * 0.009)
				draw_circle(p, r, Color(Kit.COPPER, (0.22 + 0.16 * beat) * fade))
				draw_arc(p, r + 5.0 + 3.0 * beat, 0, TAU, 44, Color(Kit.COPPER, (0.6 + 0.4 * beat) * fade), 3.0, true)
				Kit.write(self, Kit.spaced(Kit.head, 2), p + Vector2(0, r + 23), "VAULT", 16, Kit.BONE, 1)
		if hot:
			draw_arc(p, r * 0.80, 0.35, PI - 0.35, 24, Color(Kit.COPPER, 0.5 * fade), 1.6, true)
		var ic: String = b[0]
		if a and not editing:
			match id:
				"lethal": ic = a.loadout.get("lethal", "frag")
				"tactical": ic = a.loadout.get("tactical", "flash")
				"jump": ic = "vault" if _window else "jump"
				"crouch":
					if c.run:
						ic = "slide"
					elif c.low == 1:
						ic = "stand"
				"prone":
					if c.low == 2:
						ic = "stand"
		Kit.glyph(self, ic, p, r * (1.02 if hot else 1.12), Color(Kit.INK if on and not hot else Kit.BONE, minf(fade * 1.25, 1.0)))
		if a and not editing and id in ["lethal", "tactical"]:
			var n := a.gun.lethal if id == "lethal" else a.gun.tactical
			draw_circle(p + Vector2(r * 0.7, r * 0.7), 11, Color(Kit.INK, 0.85))
			Kit.write(self, Kit.title, p + Vector2(r * 0.7, r * 0.7 + 6.5), str(n), 18, Kit.BONE, 1, 0.0)
	if not editing:
		var u := spot("use")
		_prompt(u.x, u.y - layout.use[4] - 14)


func _stick_art(p: Vector2, r: float, fade: float) -> void:
	var live := _fingers.values().any(func(f: Dictionary) -> bool: return f.role == "stick")
	if live:
		p = _origin
	draw_circle(p, r, Color(Kit.INK, 0.22 * fade))
	draw_arc(p, r, 0, TAU, 56, Color(Kit.BONE, (0.55 if live else 0.34) * fade), 2.0, true)
	for i in 4:
		var t := i * PI * 0.5
		draw_arc(p, r, t - 0.10, t + 0.10, 6, Color(Kit.BONE, 0.8 * fade), 4.0, true)
	draw_circle(p + _stick * r * 0.78, r * 0.38, Color(Kit.COPPER if c and c.run else Kit.BONE, (0.75 if live else 0.38) * fade))
	if live and c.move.y > 0.5:
		var q := p + Vector2(0, -r * 1.62)
		Kit.glyph(self, "sprint", q, 40, Color(Kit.COPPER if c.run else Kit.BONE, 0.9 * fade))
		if c.run and not c.tac:
			Kit.glyph(self, "longstride", q + Vector2(0, -44), 22, Color(Kit.BONE, 0.5 * fade))


## What the nearby object offers, with the time it still needs.
func _prompt(x: float, y: float) -> void:
	if _use.is_empty() or m == null:
		return
	var s: PackedStringArray = _use.text.split("\n")  # a second line explains the offer
	var w := Kit.head.get_string_size(s[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 21).x + 32
	if s.size() > 1:
		w = maxf(w, Kit.body.get_string_size(s[1], HORIZONTAL_ALIGNMENT_LEFT, -1, 17).x + 32)
		y -= 22
	x = clampf(x, w * 0.5 + 12, size.x - w * 0.5 - 12)
	draw_rect(Rect2(x - w * 0.5, y - 24, w, 12 + 22 * s.size()), Color(Kit.INK, 0.78))
	draw_rect(Rect2(x - w * 0.5, y - 15 + 22 * s.size(), w * clampf(_held / maxf(float(_use.hold), 0.01), 0.0, 1.0), 3), Kit.COPPER)
	Kit.write(self, Kit.head, Vector2(x, y), s[0], 21, Kit.BONE, 1)
	if s.size() > 1:
		Kit.write(self, Kit.body, Vector2(x, y + 21), s[1], 17, Color(Kit.BONE, 0.8), 1)
