class_name Hud
extends Control
## Everything on the glass during a match. Small drawing controls do the work; this wires them to the match.

signal leave_pressed
signal settings_pressed

var m: Match
var c: Controls
var stage: Stage
var radar := Radar.new()
var reticle := Reticle.new()
var tags := Tags.new()
var status := Status.new()
var feed := Feed.new()
var touch := Touch.new()
var board := Board.new()
var _wall := Control.new()  ## death card, countdown, subtitles
var _board_box: PanelContainer
var _pause: Control
var _paper: Reader
var _corner := Control.new()
var _died := 0.0  ## seconds since the local player died
var _by := {}
var _result := {}
var _sub := ""
var _sub_t := 0.0
var _net := Kit.label("", 15, Kit.FOG, Kit.cond)
var _tick := 0
var _beat := 0


static func create(match_: Match, controls: Controls, stage_: Stage) -> Hud:
	var h := Hud.new()
	h.name = "Hud"
	h.m = match_
	h.c = controls
	h.stage = stage_
	return h


func _ready() -> void:
	Kit.fill(self)
	theme = Kit.theme()
	mouse_filter = MOUSE_FILTER_IGNORE
	for n: Control in [reticle, tags, status, feed, _wall, touch]:
		add_child(Kit.fill(n))
		n.mouse_filter = MOUSE_FILTER_IGNORE
	for n: Object in [radar, reticle, tags, status, feed, touch]:
		n.set("m", m)
		n.set("c", c)
		n.set("stage", stage)
	touch.status = status
	touch.board_held.connect(show_board)
	touch.pause_pressed.connect(toggle_pause)
	touch.paper_wanted.connect(_read)
	_wall.draw.connect(_draw_wall)
	add_child(radar)
	# pause and scoreboard in the corner nobody's thumb rests on
	_corner.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_corner)
	for b: Array in [["pause", func() -> void: toggle_pause()], ["board", func() -> void: show_board(not _board_box.visible)]]:
		var k := Kit.button("", b[1], "ghost", b[0])
		k.custom_minimum_size = Vector2(52, 52)
		k.position = Vector2(-52 if b[0] == "pause" else -108, 0)
		k.modulate.a = 0.8
		_corner.add_child(k)
	_board_box = Kit.panel(Color(Kit.INK, 0.90), 22.0, Vector2(20, 18))
	_board_box.add_child(board)
	_board_box.visible = false
	_board_box.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_board_box)
	add_child(_net)
	m.presented.connect(_on)
	Settings.changed.connect(func(_k: String) -> void: _place())
	resized.connect(_place)
	_place()


func _place() -> void:
	var e := Kit.insets(self)
	var k: float = Settings.v.hud_scale
	touch.margin = e
	for n: Control in [status, feed]:
		n.set_anchors_preset(PRESET_TOP_LEFT)
		n.scale = Vector2.ONE * k
		n.size = size / k
		n.set("margin", e / k)
	radar.size = Vector2(172, 172) * k
	radar.position = Vector2(size.x - e.z - radar.size.x, e.y) if Settings.v.left_handed else Vector2(e.x, e.y)
	feed.margin.y = (e.y + (radar.size.y - 50 * k if Settings.v.left_handed else 0.0)) / k
	_corner.position = Vector2(size.x - e.z - (radar.size.x + 8 if Settings.v.left_handed else 0.0), e.y)
	_board_box.size = Vector2(minf(size.x * 0.72, 980), 0)
	_board_box.position = Vector2((size.x - _board_box.size.x) * 0.5, size.y * 0.16)
	_net.position = Vector2(e.x + 4, e.y + radar.size.y + 4)


func _notification(what: int) -> void:
	match what:
		NOTIFICATION_WM_GO_BACK_REQUEST:
			if not is_visible_in_tree():  # a page lies over the match and takes this one
				pass
			elif _paper:
				_paper.shut()
			else:
				toggle_pause()
		NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED:
			if is_inside_tree():
				touch.release_all()


func _process(dt: float) -> void:
	_tick += 1
	var a := m.me()
	_died = _died + dt if a and not a.alive() else 0.0
	if _paper and _died > 0.0:
		_paper.shut()
	_sub_t -= dt
	var live := a != null and a.alive()
	radar.visible = live and m.phase != Match.Phase.OVER
	tags.visible = m.phase != Match.Phase.OVER
	reticle.visible = m.phase != Match.Phase.OVER
	if _board_box.visible and _tick % 15 == 0:
		board.read(m)
	_net.visible = Settings.v.show_net
	if _net.visible and _tick % 20 == 0:
		var h := Net.health()
		_net.text = "%d fps" % Engine.get_frames_per_second() + ("   %d ms  ±%d   loss %.1f%%   fixes %d" % [h.ping, h.jitter, h.loss, m.stats_net.corrections] if h else "")
	if m.phase == Match.Phase.COUNTDOWN:
		var n := ceili(m.clock)
		if n != _beat and n <= 3 and n > 0:
			Sfx.ui("count")
		_beat = n
	_wall.queue_redraw()


func show_board(on: bool) -> void:
	_board_box.visible = on
	if on:
		board.read(m)
		_board_box.size.y = 0


## Solo matches wait while somebody reads; shared ones do not.
func _read(doc: Dictionary) -> void:
	if _paper or _pause or c.frozen:
		return
	touch.release_all()
	c.frozen = true
	show_board(false)
	var new := Profile.found_paper(doc.id)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	get_tree().paused = Net.role == Net.Role.SOLO
	_paper = Reader.create(doc, func() -> void:
		_paper = null
		c.frozen = m.phase == Match.Phase.OVER
		get_tree().paused = false, new)
	add_child(_paper)
	Sfx.ui("paper")
	if new:
		feed.points(100, "paper")


func toggle_pause() -> void:
	if _pause:
		_pause.queue_free()
		_pause = null
		c.frozen = false
		get_tree().paused = false
		return
	if m.phase == Match.Phase.OVER:
		return
	touch.release_all()
	c.frozen = true
	show_board(false)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	get_tree().paused = Net.role == Net.Role.SOLO
	_pause = PauseMenu.create(self)
	add_child(_pause)


# ---------------------------------------------------------------- events

func _on(ev: int, args: Array) -> void:
	match ev:
		Match.Ev.MARK:
			reticle.mark(args[0], args[1])
			if args.size() > 3:
				tags.name_enemy(args[3])
			Sfx.ui("mark_kill" if args[0] else ("mark_head" if args[1] else "mark"))
		Match.Ev.HURT:
			reticle.struck(args[0], args[1])
		Match.Ev.SHOT:
			var a: Actor = m.actors.get(args[0])
			var me := m.me()
			if a and me and m.hostile(me, a) and not args[3]:
				radar.spotted(args[0], a.global_position)
		Match.Ev.KILL:
			var v: Actor = m.actors.get(args[0])
			if v == null:
				return
			var by: Actor = m.actors.get(args[1])
			feed.kill(v, by, args[2], args[3])
			if v.id == m.local_id:
				_by = {"name": by.display if by and by != v else "", "weapon": args[2], "hp": by.hp if by else 0.0, "head": args[3]}
		Match.Ev.POINTS:
			feed.points(args[0], args[1])
			if args[1] in ["capture", "plant", "defuse", "perk"]:
				Sfx.ui("award")
			elif args[1] in ["poor", "demoted"]:
				Sfx.ui("ui_no")
		Match.Ev.SAY:
			var me := m.me()
			if args[1] == -1 or (me and me.team == args[1]):
				feed.news(args[0])
				if Settings.v.subtitles and Sfx.SUBS.has(args[0]):
					_sub = Sfx.SUBS[args[0]]
					_sub_t = 3.0
		Match.Ev.STATE:
			if args[0].has("result") and _result.is_empty():
				_over(args[0].result)


func _over(r: Dictionary) -> void:
	_result = r
	touch.release_all()
	touch.visible = false
	c.frozen = true
	if _paper:
		_paper.shut()
	if _pause:
		toggle_pause()
	c.frozen = true
	show_board(false)
	var v := Hud.verdict(r, m.local_id, m.me().team if m.me() else 0)
	feed.banner(v[0], v[1], v[2])
	Sfx.music("mus_win" if v[2] == 1 else "mus_lose", 0.3)


## [headline, reason, tone] of a finished match from one player's point of view.
static func verdict(r: Dictionary, id: int, team: int) -> Array:
	var why: String = {"score": "Score limit reached", "time": "Time expired", "list": "Every weapon mastered", "overrun": "The squad was overrun", "detonated": "The charge went off", "defused": "The charge was defused", "eliminated": "The other side was eliminated"}.get(r.why, "")
	if r.mode == "zombies":
		return ["SURVIVED %d ROUND%s" % [r.extra.get("round", 0), "" if r.extra.get("round", 0) == 1 else "S"], why, 3]
	if r.winner == 0:
		return ["DRAW", why, 0]
	var won: bool = r.winner == (team if int(Data.meta.modes[r.mode].teams) == 2 else id)
	return ["VICTORY" if won else "DEFEAT", why, 1 if won else 2]


# ---------------------------------------------------------------- death card, countdown, subtitles

func _draw_wall() -> void:
	var w := _wall
	var mid := size * 0.5
	var a := m.me()
	if m.phase == Match.Phase.COUNTDOWN and a:
		var n := ceili(m.clock)
		var k := fposmod(m.clock, 1.0)
		var md: Dictionary = m.rules()
		Kit.write(w, Kit.title, Vector2(mid.x, size.y * 0.235), String(md.name).to_upper(), 46, Kit.BONE, 1)
		var side := ""
		if int(md.teams) == 2:
			side = ("VESPER" if a.team == 1 else "HALCYON") + "   "
		Kit.write(w, Kit.body, Vector2(mid.x, size.y * 0.235 + 30), side + str(md.desc), 20, Kit.FOG, 1)
		if n > 0:
			Kit.write(w, Kit.title, Vector2(mid.x, mid.y + 40), str(n), int(84 + 26 * k), Color(Kit.COPPER if n <= 3 else Kit.BONE, 0.35 + 0.65 * k), 1)
	elif a and not a.alive() and m.phase in [Match.Phase.LIVE, Match.Phase.BREAK] and _died > 0.5:
		_death(w, a)
	if a and a.move == Actor.Move.DOWNED:
		var left: float = m.mode.bleeding.get(a.id, 0.0)
		Kit.write(w, Kit.title, Vector2(mid.x, size.y * 0.66), "YOU ARE DOWN", 40, Kit.foe(), 1)
		Kit.write(w, Kit.body, Vector2(mid.x, size.y * 0.66 + 28), "Hold on. A squadmate can get you up." if m.actors.size() > 1 else "Nobody is coming.", 19, Kit.BONE, 1)
		w.draw_rect(Rect2(mid.x - 130, size.y * 0.66 + 42, 260, 5), Color(Kit.INK, 0.8))
		w.draw_rect(Rect2(mid.x - 130, size.y * 0.66 + 42, 260 * left / m.mode.BLEED, 5), Kit.foe())
	if _sub_t > 0.0 and _sub:
		var t := "CONTROL:  " + _sub
		var n := Kit.body.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, 18).x
		w.draw_rect(Rect2(mid.x - n * 0.5 - 12, size.y * 0.745 - 19, n + 24, 27), Color(Kit.INK, 0.6 * minf(_sub_t * 3.0, 1.0)))
		Kit.write(w, Kit.body, Vector2(mid.x, size.y * 0.745), t, 18, Color(Kit.BONE, minf(_sub_t * 3.0, 1.0)), 1, 0.3)


func _death(w: Control, a: Actor) -> void:
	var x := size.x * 0.5
	var y := size.y * 0.70
	var fade := clampf((_died - 0.5) * 3.0, 0.0, 1.0)
	w.draw_rect(Rect2(x - 230, y, 460, 92), Color(Kit.INK, 0.80 * fade))
	w.draw_rect(Rect2(x - 230, y, 4, 92), Color(Kit.foe(), fade))
	Kit.write(w, Kit.spaced(Kit.head, 2), Vector2(x - 212, y + 26), "ELIMINATED BY" if _by.get("name", "") else "ELIMINATED", 16, Color(Kit.FOG, fade))
	if _by.get("name", ""):
		Kit.write(w, Kit.title, Vector2(x - 212, y + 60), _by.name, 34, Color(Kit.BONE, fade))
		var id: String = _by.weapon
		Kit.write(w, Kit.cond, Vector2(x - 212, y + 81), (Data.weapons[id].name if Data.weapons.has(id) else {"knife": "Combat knife", "frag": "Frag grenade", "charge": "Charge"}.get(id, id.capitalize())) + (", headshot" if _by.head else ""), 17, Color(Kit.FOG, fade))
		var g := Kit.shape(id)
		if g:
			var k := minf(150.0 / g.get_width(), 46.0 / g.get_height())
			w.draw_texture_rect(g, Rect2(x + 60 + (150 - g.get_width() * k) * 0.5, y + 12 + (46 - g.get_height() * k) * 0.5, g.get_width() * k, g.get_height() * k), false, Color(Kit.BONE, 0.85 * fade))
	var back := ""
	if m.mode.can_respawn(a) and m.mode.respawn_delay(a) >= 0.0:
		back = "RETURN IN %d" % maxi(ceili(m.mode.respawn_delay(a) - _died), 0)
	elif m.cfg.mode == "zombies":
		back = "BACK NEXT ROUND"
	else:
		back = "WATCHING YOUR SQUAD"
	Kit.write(w, Kit.head, Vector2(x + 214, y + 80), back, 20, Color(Kit.COPPER, fade), 2)
