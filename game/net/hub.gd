extends Node
## Matchmaking service for online play. Run on any machine with open ports:
##   godot --headless --path game -- --hub --public=203.0.113.7 [--port=27650] [--servers=4] [--first=27700]
## It starts the match servers itself, puts waiting players into running matches with free seats first, and opens new ones with bots
## when nobody else is around, so a queue never takes long. Progress is stored per account and merged without conflicts.

const SEATS_WAIT := 5.0  ## seconds a lone player waits for company before bots fill the match
const MAX_FRAME := 32768
const MAX_PER_IP := 12

var port := 27650
var public := "127.0.0.1"
var first := 27700
var count := 2
var secret := Crypto.new().generate_random_bytes(16).hex_encode()
var people: Array[Dictionary] = []  ## {ws, ip, id, name, mode, since, hello, budget}
var servers := {}  ## port -> {ws, cfg, people (in it or expected), sent, seen (tickets), idle}
var _tcp := TCPServer.new()
var _t := 0.0
var _children: Array[int] = []


func _ready() -> void:
	Engine.max_fps = 30
	for a in OS.get_cmdline_user_args():
		var v := a.get_slice("=", 1)
		match a.get_slice("=", 0):
			"--port": port = int(v)
			"--public": public = v
			"--first": first = int(v)
			"--servers": count = clampi(int(v), 1, 64)
	var err := _tcp.listen(port)
	if err != OK:
		printerr("Hub cannot listen on port %d: %s" % [port, error_string(err)])
		get_tree().quit(1)
		return
	DirAccess.make_dir_recursive_absolute("user://accounts")
	for i in count:
		_launch(first + i)
	print("Hub listening on %d. Match servers %d to %d, announced as %s" % [port, first, first + count - 1, public])


func _launch(p: int) -> void:
	var args := ["--headless"]
	if not OS.has_feature("template"):
		args += ["--path", ProjectSettings.globalize_path("res://")]
	args += ["--", "--server", "--port=%d" % p, "--hub=ws://127.0.0.1:%d" % port, "--secret=" + secret]
	_children.append(OS.create_process(OS.get_executable_path(), args))


func _notification(what: int) -> void:
	if what in [NOTIFICATION_WM_CLOSE_REQUEST, NOTIFICATION_PREDELETE]:
		for pid in _children:
			OS.kill(pid)
		_children.clear()


func _say(p: Dictionary, d: Dictionary) -> void:
	(p.ws as WebSocketPeer).send_text(JSON.stringify(d))


func _process(dt: float) -> void:
	while _tcp.is_connection_available():
		var s := _tcp.take_connection()
		var ip := s.get_connected_host()
		if people.filter(func(p: Dictionary) -> bool: return p.ip == ip).size() >= MAX_PER_IP + (count if ip == "127.0.0.1" else 0):
			s.disconnect_from_host()
			continue
		var ws := WebSocketPeer.new()
		ws.inbound_buffer_size = MAX_FRAME * 2
		ws.accept_stream(s)
		people.append({"ws": ws, "ip": ip, "id": "", "name": "", "mode": "", "since": 0.0, "hello": false, "budget": 30.0, "born": Time.get_ticks_msec(), "server": 0})
	for p in people.duplicate():
		var ws: WebSocketPeer = p.ws
		ws.poll()
		p.budget = minf(p.budget + dt * 10.0, 30.0)
		var st := ws.get_ready_state()
		if st == WebSocketPeer.STATE_OPEN:
			while ws.get_available_packet_count() > 0:
				var b := ws.get_packet()
				p.budget -= 1.0
				if b.size() > MAX_FRAME or p.budget < 0:
					ws.close(1008, "Too much traffic")
					break
				var d: Variant = JSON.parse_string(b.get_string_from_utf8())
				if d is Dictionary and d.get("t") is String:
					_hear(p, d)
		elif st == WebSocketPeer.STATE_CLOSED:
			_gone(p)
		if not p.hello and Time.get_ticks_msec() - p.born > 10000:
			ws.close(1008, "No greeting")
	_t += dt
	if _t > 1.0:
		_t = 0.0
		_match()


func _gone(p: Dictionary) -> void:
	people.erase(p)
	if p.server:
		print("Match server %d went away, starting it again" % p.server)
		servers.erase(p.server)
		get_tree().create_timer(2.0).timeout.connect(_launch.bind(p.server))


func _hear(p: Dictionary, d: Dictionary) -> void:
	if d.t == "server":
		if p.ip != "127.0.0.1" or d.get("secret") != secret:
			p.ws.close(1008, "Not a match server")
			return
		p.hello = true
		p.server = int(d.port)
		servers[p.server] = {"ws": p.ws, "cfg": {}, "people": 0, "idle": true, "sent": 0, "seen": 0}
		print("Match server %d is ready" % p.server)
		return
	if p.server:
		if d.t == "state":
			var s: Dictionary = servers[p.server]
			s.people = int(d.people)
			s.seen = int(d.seen)
			s.idle = d.idle == true
			if s.idle:
				s.cfg = {}
		return
	if not p.hello:
		if d.t != "hello":
			return
		if int(d.get("proto", 0)) != Net.PROTOCOL or d.get("digest") != Data.digest:
			_say(p, {"t": "no", "why": "This server runs a different version of the game."})
			return
		if not (d.get("id") is String and (d.id as String).length() == 32 and (d.id as String).is_valid_hex_number()):
			_say(p, {"t": "no", "why": "Malformed account."})
			return
		p.hello = true
		p.id = (d.id as String).sha256_text()
		p.name = Data.clean_name(d.get("name"))
		_say(p, {"t": "ok", "people": _online()})
		return
	match d.t:
		"queue":
			if d.get("mode") is String and Data.meta.modes.has(d.mode):
				p.mode = d.mode
				p.since = Time.get_ticks_msec() / 1000.0
		"cancel":
			p.mode = ""
		"sync":
			if d.get("profile") is Dictionary and Time.get_ticks_msec() > p.get("synced", 0) + 1000:
				p.synced = Time.get_ticks_msec()
				_sync(p, d.profile)


func _online() -> int:
	return people.filter(func(p: Dictionary) -> bool: return p.hello and not p.server).size()


## Merges what the phone has with what is stored. Counters only ever grow, per device, so nothing is lost or counted twice.
func _sync(p: Dictionary, sent: Dictionary) -> void:
	var file := "user://accounts/%s.json" % p.id
	var book: Node = (load("res://core/profile.gd") as GDScript).new()
	book.load_from(Store.read(file))
	book.absorb(sent)
	book.v.account = ""
	book.v.device = ""
	Store.write(file, book.v)
	_say(p, {"t": "profile", "profile": book.v})
	book.free()


func _match() -> void:
	var now := Time.get_ticks_msec() / 1000.0
	var queues := {}
	for p in people:
		if p.mode:
			queues.get_or_add(p.mode, []).append(p)
	for mode: String in queues:
		var q: Array = queues[mode]
		# seats in matches that are already running
		for port_: int in servers:
			var s: Dictionary = servers[port_]
			while q and not s.idle and s.cfg.get("mode") == mode and _taken(s) < int(s.cfg.size):
				_send_to(q.pop_front(), port_)
		if not q:
			continue
		var size: int = int(Data.meta.modes[mode].size)
		var longest: float = now - q.map(func(p: Dictionary) -> float: return p.since).min()
		if q.size() >= size or longest > SEATS_WAIT:
			for port_: int in servers:
				var s: Dictionary = servers[port_]
				if s.idle:
					var cfg := Net.default_cfg(mode)
					var fit: Array = Data.meta.maps.keys().filter(func(id: String) -> bool: return mode in Data.meta.maps[id].modes)
					cfg.map = fit.pick_random()
					cfg.bots = true
					s.cfg = cfg
					s.idle = false
					s.people = 0
					s.ws.send_text(JSON.stringify({"t": "host", "cfg": cfg}))
					for i in mini(q.size(), size):
						_send_to(q.pop_front(), port_)
					break
		for p: Dictionary in q:
			_say(p, {"t": "wait", "n": q.size(), "people": _online(), "full": not servers.values().any(func(s: Dictionary) -> bool: return s.idle)})


## People in a match plus those on their way to it.
func _taken(s: Dictionary) -> int:
	return s.people + s.sent - s.seen


func _send_to(p: Dictionary, port_: int) -> void:
	var ticket := Crypto.new().generate_random_bytes(12).hex_encode()
	servers[port_].ws.send_text(JSON.stringify({"t": "admit", "ticket": ticket}))
	servers[port_].sent += 1
	p.mode = ""
	_say(p, {"t": "go", "ip": public, "port": port_, "ticket": ticket})
	print("%s -> match server %d (%s)" % [p.name, port_, servers[port_].cfg.mode])
