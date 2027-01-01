extends Node
## One player's device in the network test (see _net in run.gd). Plays the real app without a picture, obeys orders from <dir>/<name>.do and reports to <dir>/<name>.json.

var me := ""
var file := ""
var nth := 0
var walk := 0.0
var trace := []  ## host: recent positions of everyone, to compare with what the others see
var heard := []
var puppet := Puppet.new()


class Puppet:
	var on := false
	var t := 0.0

	func sample(a: Actor) -> Cmd:
		var c := Cmd.new()
		t += 1.0 / 60.0
		if on:  # wander in wide curves, jump, slide and shoot: everything prediction has to get right
			c.my = 1.0
			c.mx = sin(t * 0.7) * 0.6
			c.yaw = fposmod(t * 0.55, TAU)
			c.btn = (Cmd.SPRINT if fmod(t, 5.0) < 2.5 else 0) | (Cmd.JUMP if fmod(t, 3.1) < 0.1 else 0) | (Cmd.FIRE if fmod(t, 2.3) < 0.4 else 0)
		else:
			c.yaw = a.yaw
		return c


func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	file = a[0].path_join(a[1])
	me = a[1]
	Settings.v.name = me
	App.start()
	Net.lost.connect(func(r: String) -> void: heard.append("lost: " + r))
	Net.joined.connect(func() -> void: heard.append("joined"))
	Net.failed.connect(func(r: String) -> void: heard.append("failed: " + r))
	Net.closed.connect(func(r: String) -> void: heard.append("closed: " + r))
	while true:
		_orders()
		_report()
		for i in 6:
			await get_tree().physics_frame


func _orders() -> void:
	if App.match_ and App.match_.controls == null:
		App.match_.controls = puppet
	var f := "%s.%d.do" % [file, nth]
	if not FileAccess.file_exists(f):
		return
	nth += 1
	var o: Dictionary = str_to_var(FileAccess.get_file_as_string(f))
	match o.what:
		"host":
			var c := Net.default_cfg(o.cfg.mode)
			c.merge(o.cfg, true)
			heard.append("host " + Net.open_host(c))
		"scan": Net.lan.open()
		"join": Net.join("127.0.0.1", o.port)
		"online":
			if o.has("account"):
				Profile.v.account = o.account
			Net.online.open(o.url)
		"queue": Net.online.queue(o.mode)
		"earn": Profile.add(o.xp)
		"start": Net.start()
		"walk": puppet.on = o.on
		"cut":  # the radio drops out without a goodbye
			multiplayer.multiplayer_peer.close()
			Net._host_gone()
		"use": App.match_.mode.use(App.match_.me(), o.id)
		"leave": App.leave()


func _report() -> void:
	var m := App.match_
	var s := {"online": {"state": Net.online.state, "error": Net.online.error, "synced": Net.online.synced, "people": Net.online.online, "full": Net.online.full}, "xp": Profile.xp(), "account": Profile.v.account, "name": me, "orders": nth, "role": Net.role, "live": Net.live, "port": Net.port, "mode": Net.cfg.get("mode", ""), "heard": heard, "slots": Net.slots.map(func(q: Dictionary) -> Array: return [q.id, q.name, q.bot or q.empty, q.team]), "mine": Net.me_id,
		"found": Net.lan.found.values().map(func(g: Dictionary) -> Array: return [g.name, g.port, g.players])}
	if m:
		var at := {}
		for id: int in m.actors:
			at[id] = m.actors[id].global_position
		if m.host:
			trace.append([m.tick, at])
			if trace.size() > 20:
				trace.pop_front()
		s.merge({"phase": m.phase, "clock": m.clock, "tick": m.tick, "seen": m.render_tick() if not m.host else float(m.tick), "at": at, "score": m.team_score, "kills": m.actors.values().map(func(a: Actor) -> int: return a.kills), "net": m.stats_net, "health": Net.health(), "trace": trace if m.host else [],
			"zeds": m.horde.zeds.size() if m.horde else 0, "doors": m.mode.opened.keys() if "opened" in m.mode else []})
	var f := FileAccess.open(file + ".tmp", FileAccess.WRITE)
	f.store_string(var_to_str(s))
	f.close()
	DirAccess.rename_absolute(file + ".tmp", file + ".json")
