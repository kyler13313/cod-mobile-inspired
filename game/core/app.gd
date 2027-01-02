extends Node
## Moves the player between menu, loading, match and results. Owns the running match and the picture of it.

signal screen_changed

const FADE := 0.16

var match_: Match
var stage: Stage
var hud: Hud
var controls: Controls
var backdrop: Backdrop
var screen: Control
var maps := {}  ## map id -> PackedScene, kept so a rematch starts quickly
var headless := DisplayServer.get_name() == "headless"
var last := {}  ## result of the last match, with what the player earned
var _layer := CanvasLayer.new()
var _over := CanvasLayer.new()
var _pages: Array[Control] = []  ## open overlays, the newest last
var _curtain := ColorRect.new()
var _tally := {}  ## weapon -> experience earned with it
var _busy := false
var _again := false  ## a new match was announced while this phone was still loading the last one
var _result := {}


## Brings up the interface. Tools and tests never call this.
func start() -> void:
	get_tree().auto_accept_quit = true
	get_tree().quit_on_go_back = false
	process_mode = PROCESS_MODE_ALWAYS
	add_child(_layer)
	_over.layer = 20
	add_child(_over)
	_curtain.color = Kit.INK
	_curtain.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_over.add_child(Kit.fill(_curtain))
	Net.starting.connect(_play)
	Net.ended.connect(_ended)
	Net.lost.connect(_lost)
	Net.joined.connect(_back_in)
	Net.closed.connect(_closed)
	var args := OS.get_cmdline_user_args()
	for a in args:
		if a == "--server" or a == "--hub":
			_serve(a)
			return
	for a in args:
		if a.begins_with("--auto="):  # straight into a match: --auto=mode:map
			var p := a.trim_prefix("--auto=").split(":")
			var cfg := Net.default_cfg(p[0])
			if p.size() > 1:
				cfg.map = p[1]
			Net.open_solo(cfg)
			Net.start()
			return
	home()


func _serve(what: String) -> void:
	var n: Node = (load("res://net/server.gd" if what == "--server" else "res://net/hub.gd") as GDScript).new()
	n.name = "Service"
	add_child(n)


# ---------------------------------------------------------------- screens

## Replaces the current screen. The curtain hides the swap.
func show_screen(s: Control, quick := false) -> void:
	if not quick:
		await _cover(true)
	if screen:
		screen.queue_free()
	screen = s
	if s:
		_layer.add_child(Kit.fill(s))
	screen_changed.emit()
	_cover(false)


func _cover(on: bool) -> void:
	_curtain.mouse_filter = Control.MOUSE_FILTER_STOP if on else Control.MOUSE_FILTER_IGNORE
	var tw := create_tween()
	tw.tween_property(_curtain, "color:a", 1.0 if on else 0.0, FADE)
	await tw.finished


func home() -> void:
	_drop_match()
	Sfx.music("mus_menu")
	await show_screen(HomeScreen.new())
	_ensure_backdrop()


func _ensure_backdrop() -> void:
	if backdrop == null:
		backdrop = Backdrop.new()
		add_child(backdrop)


func pose(what: String, detail: Variant = null) -> void:
	if backdrop:
		backdrop.pose(what, detail)


func lobby() -> void:
	_drop_match()
	_ensure_backdrop()
	Sfx.music("mus_menu")
	show_screen(LobbyScreen.new())


## Full-screen message that the player has to acknowledge.
func notice(title: String, text: String, action := "Continue", then := Callable()) -> void:
	var box := Kit.fill(Control.new())
	var dim := ColorRect.new()
	dim.color = Color(Kit.INK, 0.8)
	box.add_child(Kit.fill(dim))
	var p := Kit.panel(Color(Kit.METAL, 0.98), 22.0, Vector2(34, 28))
	p.custom_minimum_size.x = 620
	p.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	p.grow_horizontal = Control.GROW_DIRECTION_BOTH
	p.grow_vertical = Control.GROW_DIRECTION_BOTH
	var c := Kit.column(14)
	c.add_child(Kit.label(title, 38, Kit.BONE, Kit.title))
	c.add_child(Kit.label(text, 21, Kit.FOG, Kit.text, true))
	c.add_child(Kit.space(0, 6))
	c.add_child(Kit.button(action, func() -> void:
		box.queue_free()
		if then.is_valid():
			then.call(), "main"))
	p.add_child(c)
	box.add_child(p)
	box.theme = Kit.theme()
	_over.add_child(box)


# ---------------------------------------------------------------- match

func _play() -> void:
	if _busy:
		_again = true
		return
	_again = false
	_busy = true
	_result = {}
	_tally = {}
	var load_ := LoadingScreen.new()
	load_.cfg = Net.cfg
	if not headless:
		await show_screen(load_)
	_drop_match()
	if backdrop:
		backdrop.queue_free()
		backdrop = null
	Sfx.music("")
	await get_tree().process_frame
	var id: String = Net.cfg.map
	if not maps.has(id):
		maps.clear()
		var path := "res://maps/%s/%s.scn" % [id, id]
		ResourceLoader.load_threaded_request(path)
		var prog := []
		while ResourceLoader.load_threaded_get_status(path, prog) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			load_.progress = prog[0] * 0.7
			await get_tree().process_frame
		maps[id] = ResourceLoader.load_threaded_get(path)
	load_.progress = 0.75
	await get_tree().process_frame
	if not Net.live:
		_busy = false
		return
	var map: GameMap = maps[id].instantiate()
	match_ = Match.create(Net.cfg, Net.is_host())
	add_child(match_)
	match_.setup(map)
	for info: Dictionary in Net.roster():
		match_.add_actor(info)
	match_.local_id = Net.me_id
	load_.progress = 0.85
	await get_tree().process_frame
	if not headless:
		controls = Controls.new()
		match_.controls = controls
		stage = Stage.create(match_, controls)
		add_child(stage)
		hud = Hud.create(match_, controls, stage)
		hud.leave_pressed.connect(leave)
		hud.settings_pressed.connect(func() -> void: overlay(OptionsScreen.new()))
	match_.presented.connect(_watch)
	match_.finished.connect(func(_r: Dictionary) -> void: Net.finish())
	while NavigationServer3D.map_get_iteration_id(map.nav) == 0:
		await get_tree().physics_frame
	load_.progress = 1.0
	# a few frames behind the curtain give the renderer time to build what it is about to draw
	for i in 6:
		await get_tree().process_frame
	_busy = false
	if _again and Net.live:
		_play()
		return
	if not Net.live:
		return
	Net.match_ = match_
	Net.loaded()
	if headless:
		load_.free()
		return
	while match_ and match_.phase == Match.Phase.WAIT and Net.live:
		load_.waiting = true
		await get_tree().process_frame
	if match_:
		show_screen(hud)


## Opens a whole page on top of whatever is there, for example settings during a match. What is below stays as it is but does not shine through.
func overlay(s: Control) -> void:
	var under: Control = _pages.back() if _pages else screen
	under.hide()
	_pages.append(s)
	s.tree_exited.connect(func() -> void:
		_pages.erase(s)
		if is_instance_valid(under):
			under.show())
	s.process_mode = PROCESS_MODE_ALWAYS
	_over.add_child(Kit.fill(s))
	_over.move_child(_curtain, -1)


func _watch(ev: int, args: Array) -> void:
	match ev:
		Match.Ev.KILL:
			if args[1] == match_.local_id and args[0] != args[1] and Data.weapons.has(args[2]):
				_tally[args[2]] = _tally.get(args[2], 0) + (150 if args[3] else 100)
		Match.Ev.ZDIE:
			if args.size() > 4 and args[4] == match_.local_id:
				var g: String = match_.me().gun.item().get("id", "")
				if Data.weapons.has(g):
					_tally[g] = _tally.get(g, 0) + 12
		Match.Ev.STATE:
			if args[0].has("result") and _result.is_empty():
				_result = args[0].result
				_reward()


func _reward() -> void:
	var me := match_.me()
	if me == null:
		return
	var v := Hud.verdict(_result, me.id, me.team)
	var earned := int(me.score * (0.25 if _result.mode == "zombies" else 1.0))
	var lines := [["Score", earned], ["Match completed", 100]]
	if v[2] == 1:
		lines.append(["Victory", 250])
	if _result.mode == "zombies":
		lines.append(["Rounds survived", 60 * int(_result.extra.round)])
		Profile.v.best_round = maxi(int(Profile.v.best_round), int(_result.extra.round))
		if _result.extra.get("egg", false):
			Profile.v.eggs[_result.map] = true
			lines.append(["Subject Zero", 2000])
	var total := 0
	for l: Array in lines:
		total += l[1]
	var was := Profile.xp()
	var guns := {}
	for id: String in _tally:
		guns[id] = Profile.weapon_level(id)
	if match_.director and me and not me.bot:
		Profile.v.stats["drift"] = match_.director.drift
	Profile.add(total, _tally)
	last = {"result": _result, "verdict": v, "me": me.id, "lines": lines, "total": total, "was": was, "guns": guns}


func _ended() -> void:
	if headless:
		_drop_match()
		return
	if _result.is_empty() or hud == null:
		if Net.role == Net.Role.SOLO or Net.role == Net.Role.NONE:
			home()
		else:
			lobby()
		return
	var r := ResultsScreen.new()
	r.data = last
	await show_screen(r)
	hud = null
	_drop_match()
	_ensure_backdrop()
	Sfx.music("mus_menu", 3.0)


func _drop_match() -> void:
	Net.match_ = null
	if match_:
		get_tree().paused = false
		match_.queue_free()
		match_ = null
	if stage:
		stage.queue_free()
		stage = null
	if hud and screen != hud:
		hud.queue_free()
	hud = null
	controls = null
	if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func leave() -> void:
	Net.leave()
	home()


# ---------------------------------------------------------------- connection trouble

var _banner: Control


func _lost(reason: String) -> void:
	_clear_banner()
	_banner = Kit.panel(Color(Kit.INK, 0.94), 16.0, Vector2(26, 16), 4.0)
	_banner.theme = Kit.theme()
	_banner.add_child(Kit.label(reason, 24, Kit.BONE, Kit.head))
	_over.add_child(_banner)
	_banner.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_banner.position.y = 120
	_banner.grow_horizontal = Control.GROW_DIRECTION_BOTH


func _clear_banner() -> void:
	if _banner:
		_banner.queue_free()
		_banner = null


func _back_in() -> void:
	_clear_banner()


func _closed(reason: String) -> void:
	_clear_banner()
	_drop_match()
	home()
	notice("Disconnected", reason)
