class_name Online
extends Node
## Client side of the matchmaking hub: sign in, keep progression in step, queue, and get sent to a match server.
## The match itself uses exactly the same connection code as local play.

signal changed

enum { OFF, CONNECTING, READY, QUEUED, FOUND }

var state := OFF
var error := ""
var online := 0  ## people signed in
var waiting := 0  ## people in the same queue
var mode := ""
var since := 0  ## when queueing began
var synced := false
var _ws := WebSocketPeer.new()
var _opened := 0


func _ready() -> void:
	set_process(false)


func open(url: String) -> void:
	close()
	url = url.strip_edges()
	if not url.contains("://"):
		url = "ws://" + url
	if url.count(":") < 2:
		url += ":27650"
	_ws = WebSocketPeer.new()
	_ws.inbound_buffer_size = 1 << 18
	if _ws.connect_to_url(url) != OK:
		error = "That is not a usable server address."
		changed.emit()
		return
	_opened = Time.get_ticks_msec()
	state = CONNECTING
	error = ""
	set_process(true)
	changed.emit()


func close() -> void:
	if _ws.get_ready_state() != WebSocketPeer.STATE_CLOSED:
		_ws.close()
	state = OFF
	synced = false
	set_process(false)


func queue(m: String) -> void:
	if state == READY:
		mode = m
		since = Time.get_ticks_msec()
		state = QUEUED
		_send({"t": "queue", "mode": m})
		changed.emit()


func cancel() -> void:
	if state == QUEUED:
		state = READY
		_send({"t": "cancel"})
		changed.emit()


func sync() -> void:
	if state in [READY, QUEUED]:
		_send({"t": "sync", "profile": Profile.v})


func _send(d: Dictionary) -> void:
	_ws.send_text(JSON.stringify(d))


func _fail(why: String) -> void:
	close()
	error = why
	changed.emit()


func _process(_dt: float) -> void:
	_ws.poll()
	match _ws.get_ready_state():
		WebSocketPeer.STATE_OPEN:
			if state == CONNECTING and _opened > 0:
				_opened = 0
				_send({"t": "hello", "proto": Net.PROTOCOL, "digest": Data.digest, "id": Profile.v.account, "name": Settings.v.name})
			while _ws.get_available_packet_count() > 0:
				var d: Variant = JSON.parse_string(_ws.get_packet().get_string_from_utf8())
				if d is Dictionary:
					_hear(d)
		WebSocketPeer.STATE_CLOSED:
			if state != FOUND:
				_fail(error if error else ("The server cannot be reached." if state == CONNECTING else "The connection to the server was lost."))
		WebSocketPeer.STATE_CONNECTING:
			if Time.get_ticks_msec() - _opened > 8000:
				_fail("The server does not answer.")


func _hear(d: Dictionary) -> void:
	match d.get("t"):
		"ok":
			if state == CONNECTING:
				state = READY
				sync()
			online = int(d.get("people", 0))
		"no":
			_fail(str(d.get("why", "The server refused the connection.")))
			return
		"wait":
			waiting = int(d.get("n", 0))
			online = int(d.get("people", online))
		"profile":
			if d.get("profile") is Dictionary:
				Profile.merge(d.profile)
				synced = true
		"go":
			if state == QUEUED and d.get("ip") is String:
				state = FOUND
				changed.emit()
				Net.ticket = str(d.get("ticket", ""))
				var ok := await Net.join(d.ip, int(d.get("port", 0)))
				state = READY
				if not ok:
					error = "The match server did not answer. " + Net._refusal
	changed.emit()
