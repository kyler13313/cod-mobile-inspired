extends Node
## One dedicated match process. It waits for the hub's orders, runs matches without anyone playing on it, and goes idle when empty.

const BREAK := 14.0  ## seconds between two matches

var port := 27700
var hub := "ws://127.0.0.1:27650"
var secret := ""
var _ws := WebSocketPeer.new()
var _hello := false
var _t := 0.0
var _next := 0.0
var _empty := 0.0
var _seen := 0  ## tickets received since the start, so the hub knows which of its guests are already counted


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var v := a.trim_prefix(a.get_slice("=", 0) + "=")
		match a.get_slice("=", 0):
			"--port": port = int(v)
			"--hub": hub = v
			"--secret": secret = v
	Engine.max_fps = 60
	Net.dedicated = true
	Settings.v.name = "Server"
	_ws.connect_to_url(hub)


func _process(dt: float) -> void:
	_ws.poll()
	match _ws.get_ready_state():
		WebSocketPeer.STATE_OPEN:
			if not _hello:
				_hello = true
				_ws.send_text(JSON.stringify({"t": "server", "port": port, "secret": secret}))
			while _ws.get_available_packet_count() > 0:
				var d: Variant = JSON.parse_string(_ws.get_packet().get_string_from_utf8())
				if d is Dictionary:
					_hear(d)
		WebSocketPeer.STATE_CLOSED:
			print("The hub is gone, stopping")
			get_tree().quit()
			return
	# tickets that were never used expire
	for k: String in Net.tickets.keys():
		if k and Net.tickets[k] < Time.get_unix_time_from_system():
			Net.tickets.erase(k)
	if Net.role != Net.Role.HOST:
		return
	_empty = 0.0 if Net.people() > 0 else _empty + dt
	if _empty > 40.0:
		_empty = 0.0
		Net.leave()
		App._drop_match()
		_report(true)
		return
	if not Net.live:
		_next -= dt
		if _next <= 0.0 and Net.people() > 0:
			var fit: Array = Data.meta.maps.keys().filter(func(id: String) -> bool: return Net.cfg.mode in Data.meta.maps[id].modes)
			Net.change({"map": fit[(fit.find(Net.cfg.map) + 1) % fit.size()]})
			_next = BREAK
			Net.start()
	else:
		_next = BREAK
	_t += dt
	if _t > 1.0:
		_t = 0.0
		_report(false)


func _report(idle: bool) -> void:
	_ws.send_text(JSON.stringify({"t": "state", "people": Net.people() + maxi(Net.tickets.size() - 1, 0), "seen": _seen, "idle": idle}))


func _hear(d: Dictionary) -> void:
	match d.get("t"):
		"host":
			Net.tickets = {"": 0.0}  # the blank entry never lets anyone in and keeps the list from being empty, which would mean "open"
			var err := Net.open_host(d.cfg, port)
			if err:
				printerr(err)
				_report(true)
				return
			Net.start()
		"admit":
			_seen += 1
			Net.tickets[str(d.ticket)] = Time.get_unix_time_from_system() + 45.0
