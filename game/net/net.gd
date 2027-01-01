extends Node
## Sessions. Solo play, phone hosting, dedicated servers and clients all go through here; the match code never talks to sockets.
## The host owns the roster. Every seat always has an occupant: a person, or a bot keeping it warm.

signal lobby_changed
signal starting  ## settings and roster are final: load the map
signal joined
signal failed(reason: String)
signal lost(reason: String)  ## connection dropped during a session; recovery has begun
signal ended  ## the match is over and everyone returns to the lobby
signal closed(reason: String)  ## the session is gone for good

const PORT := 27641
const PROTOCOL := 4
const PORT_TRIES := 4
const CHECKPOINT_EVERY := 5.0

enum Role { NONE, SOLO, HOST, CLIENT }

var role := Role.NONE
var cfg := {}
var slots: Array = []  ## [{id, name, team, bot, empty, peer, persona, loadout, key}]
var me_id := 0
var live := false  ## a match is running
var match_: Match
var token := Crypto.new().generate_random_bytes(16).hex_encode()  ## proves ownership of a seat when reconnecting
var lan := Lan.new()
var online := Online.new()
var port := PORT
var address := ""
var checkpoint := {}  ## client: latest state for taking over as host
var resume := {}  ## set when a match must continue from a checkpoint
var dedicated := false
var ticket := ""  ## online: admission ticket issued by the matchmaker
var tickets := {}  ## dedicated server: ticket -> when it runs out (empty = open to everybody)

var _ready_peers := {}  ## peers that finished loading
var _greeted := {}
var _save_t := 0.0
var _join_state := 0  ## 0 idle, 1 waiting, 2 accepted, 3 refused
var _refusal := ""
var _bot_names: Array = []
var _recovering := false

const CALLSIGNS := ["Argus", "Brandt", "Calder", "Dray", "Ekko", "Fenn", "Garrick", "Hollis", "Ives", "Juno", "Kessler", "Lund", "Marek", "Nyx", "Okafor", "Petra", "Quill", "Rook", "Sable", "Tarn", "Ursa", "Voss", "Wren", "Yarrow", "Zane", "Cinder", "Hale", "Moss", "Onyx", "Thorne"]
const SQUAD := [Bot.Persona.OBJECTIVE, Bot.Persona.AGGRESSIVE, Bot.Persona.SUPPORT, Bot.Persona.FLANKER, Bot.Persona.DEFENSIVE, Bot.Persona.CAUTIOUS]


func _ready() -> void:
	add_child(lan)
	lan.close()
	add_child(online)
	multiplayer.peer_disconnected.connect(_peer_left)
	multiplayer.connected_to_server.connect(_say_hello)
	multiplayer.connection_failed.connect(func() -> void: _join_state = 3; _refusal = "No answer from the host.")
	multiplayer.server_disconnected.connect(_host_gone)


func is_host() -> bool:
	return role == Role.SOLO or role == Role.HOST


# ---------------------------------------------------------------- opening a session

func default_cfg(mode := "tdm") -> Dictionary:
	var r: Dictionary = Data.meta.modes[mode]
	var maps: Array = Data.meta.maps.keys().filter(func(id: String) -> bool: return mode in Data.meta.maps[id].modes)
	return {"mode": mode, "map": maps[0], "diff": 1, "adaptive": true, "bots": mode != "zombies", "size": int(r.size), "score": int(r.score), "time": float(r.time), "seed": randi() % 100000, "drift": float(Profile.v.get("stats", {}).get("drift", 0.0))}


func open_solo(c: Dictionary) -> void:
	leave()
	role = Role.SOLO
	_seat_me(c)


## Opens a game on this phone. Returns an error text, or "" when people can join.
func open_host(c: Dictionary, first_port := PORT) -> String:
	leave()
	var peer := ENetMultiplayerPeer.new()
	var err := ERR_CANT_CREATE
	for i in PORT_TRIES:
		port = first_port + i
		err = peer.create_server(port, 16)
		if err == OK:
			break
	if err != OK:
		return "Could not open a game on this device (%s)." % error_string(err)
	peer.host.compress(ENetConnection.COMPRESS_RANGE_CODER)
	multiplayer.multiplayer_peer = peer
	role = Role.HOST
	_seat_me(c)
	lan.open(_describe)
	return ""


func _seat_me(c: Dictionary) -> void:
	cfg = c
	slots = []
	if not dedicated:
		slots = [{"id": 1, "name": Data.clean_name(Settings.v.name), "team": 1, "bot": false, "empty": false, "peer": 1, "persona": 0, "loadout": Profile.loadout(), "key": token.sha256_text()}]
	arrange()


func _describe() -> Dictionary:
	return {"name": Settings.v.name, "mode": cfg.mode, "map": cfg.map, "players": people(), "size": cfg.size, "live": live, "port": port, "proto": PROTOCOL}


func join_code() -> String:
	var a := Lan.addresses()
	return Lan.encode(a[0], clampi(port - PORT, 0, 3)) if a else ""


func leave() -> void:
	if role == Role.HOST and multiplayer.multiplayer_peer is ENetMultiplayerPeer:
		for p in multiplayer.get_peers():
			_closing.rpc_id(p, live)
		multiplayer.multiplayer_peer.host.flush()
	if multiplayer.multiplayer_peer is ENetMultiplayerPeer:
		multiplayer.multiplayer_peer.close()
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	lan.close()
	role = Role.NONE
	live = false
	slots = []
	me_id = 0
	checkpoint = {}
	resume = {}
	_ready_peers.clear()
	_greeted.clear()
	_recovering = false


# ---------------------------------------------------------------- roster (host)

func people() -> int:
	return slots.filter(func(s: Dictionary) -> bool: return not s.bot and not s.empty).size()


func _bot(id: int, team: int, n: int) -> Dictionary:
	if _bot_names.is_empty():
		_bot_names = CALLSIGNS.duplicate()
		_bot_names.shuffle()
	return {"id": id, "name": _bot_names.pop_back(), "team": team, "bot": true, "empty": not cfg.bots, "peer": 0, "persona": SQUAD[n % SQUAD.size()], "loadout": {}, "key": ""}


## Rebuilds the seating for the current mode: people keep their side where possible, bots take what is left.
func arrange() -> void:
	var teams := int(Data.meta.modes[cfg.mode].teams)
	cfg.size = clampi(int(cfg.size), maxi(people(), 2 if teams != 1 else 1), 12 if teams != 1 else 4)
	var old := slots
	var out := []
	for i in int(cfg.size):
		out.append(_bot(i + 1, 0 if teams == 0 else (1 if teams == 1 else i % 2 + 1), i / 2 if teams == 2 else i))
	for s: Dictionary in old:
		if s.bot or s.empty:
			continue
		var pick := -1
		for i in out.size():
			if out[i].bot and (pick < 0 or (teams == 2 and out[i].team == s.team and out[pick].team != s.team)):
				pick = i
		if pick < 0:
			continue
		var seat: Dictionary = out[pick]
		out[pick] = s.merged({"id": seat.id, "team": seat.team, "persona": seat.persona}, true)
	slots = out
	_publish()


func change(c: Dictionary) -> void:
	if not is_host() or live:
		return
	cfg.merge(c, true)
	var maps: Dictionary = Data.meta.maps
	if not cfg.mode in maps[cfg.map].modes:
		cfg.map = maps.keys().filter(func(id: String) -> bool: return cfg.mode in maps[id].modes)[0]
	arrange()


func slot_of_peer(p: int) -> Dictionary:
	for s: Dictionary in slots:
		if s.peer == p and not s.bot:
			return s
	return {}


func slot_of(id: int) -> Dictionary:
	for s: Dictionary in slots:
		if s.id == id:
			return s
	return {}


## Trades places with a bot on the other side.
func switch_team(id: int) -> void:
	var s := slot_of(id)
	if not s or live or int(Data.meta.modes[cfg.mode].teams) != 2:
		return
	for o: Dictionary in slots:
		if o.bot and o.team != s.team:
			var seat := {"id": o.id, "team": o.team, "persona": o.persona}
			var mine := {"id": s.id, "team": s.team, "persona": s.persona}
			s.merge(seat, true)
			o.merge(mine, true)
			slots.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.id < b.id)
			_publish()
			return


func set_loadout(l: Dictionary) -> void:
	if role == Role.CLIENT:
		_wish.rpc_id(1, "loadout", l)
	elif is_host() and slot_of_peer(1):
		_apply_loadout(slot_of_peer(1), l)


func _apply_loadout(s: Dictionary, l: Variant) -> void:
	s.loadout = Data.clean_loadout(l)
	if match_ and match_.actors.has(s.id):
		match_.actors[s.id].loadout = s.loadout
	_publish()


func wish(what: String, value: Variant = null) -> void:
	if role == Role.CLIENT:
		_wish.rpc_id(1, what, value)
	elif is_host():
		_grant(slot_of_peer(1), what, value)


@rpc("any_peer", "call_remote", "reliable")
func _wish(what: String, value: Variant) -> void:
	if is_host():
		_grant(slot_of_peer(multiplayer.get_remote_sender_id()), what, value)


func _grant(s: Dictionary, what: String, value: Variant) -> void:
	if not s:
		return
	match what:
		"loadout": _apply_loadout(s, value)
		"team": switch_team(s.id)


func roster() -> Array:
	var out := []
	for s: Dictionary in slots:
		if not s.empty:
			out.append({"id": s.id, "name": s.name, "team": s.team, "bot": s.bot, "peer": s.peer, "persona": s.persona, "loadout": s.loadout})
	return out


func _publish() -> void:
	if not is_host():
		return
	me_id = slot_of_peer(1).get("id", 0)
	var open_ := slots.map(func(s: Dictionary) -> Dictionary:
		var c := s.duplicate()
		c.erase("key")
		return c)
	for p: int in _greeted:
		_lobby.rpc_id(p, cfg, open_, slot_of_peer(p).get("id", 0))
	lobby_changed.emit()


@rpc("authority", "call_remote", "reliable")
func _lobby(c: Dictionary, list: Array, mine: int) -> void:
	cfg = c
	slots = list
	me_id = mine
	lobby_changed.emit()


# ---------------------------------------------------------------- joining

## Connects and waits for a seat. Emits joined or failed.
func join(ip: String, at_port := PORT, ticket_ := "") -> bool:
	leave()
	ticket = ticket_
	_refusal = "No answer from the host."
	if await _try(ip, at_port, 6.0):
		joined.emit()
		return true
	leave()
	failed.emit(_refusal)
	return false


func _try(ip: String, at_port: int, patience: float) -> bool:
	if multiplayer.multiplayer_peer is ENetMultiplayerPeer:
		multiplayer.multiplayer_peer.close()
	var peer := ENetMultiplayerPeer.new()
	if peer.create_client(ip, at_port) != OK:
		return false
	peer.host.compress(ENetConnection.COMPRESS_RANGE_CODER)
	role = Role.CLIENT
	_join_state = 1
	multiplayer.multiplayer_peer = peer
	address = ip
	port = at_port
	var until := Time.get_ticks_msec() + int(patience * 1000)
	while _join_state == 1 and Time.get_ticks_msec() < until:
		await get_tree().process_frame
	if _join_state == 2:
		_impatient(1)
	return _join_state == 2


## ENet waits up to half a minute before it gives up on a silent device. In a firefight a few seconds have to do.
func _impatient(p: int) -> void:
	var e := (multiplayer.multiplayer_peer as ENetMultiplayerPeer).get_peer(p)
	if e:
		e.set_timeout(32, 3000, 6000)


func _say_hello() -> void:
	_hello.rpc_id(1, PROTOCOL, Data.digest, Settings.v.name, token, Profile.loadout(), ticket)


@rpc("any_peer", "call_remote", "reliable")
func _hello(proto: int, digest: String, name_: String, key: String, loadout: Dictionary, ticket_: String) -> void:
	if not is_host():
		return
	var p := multiplayer.get_remote_sender_id()
	if _greeted.has(p):
		return
	var why := ""
	if proto != PROTOCOL or digest != Data.digest:
		why = "That game runs a different version."
	elif key.length() != 32:
		why = "Malformed request."
	elif tickets and tickets.get(ticket_, 0.0) < Time.get_unix_time_from_system() and not slots.any(func(s: Dictionary) -> bool: return s.key == key.sha256_text()):
		why = "This server needs a ticket from matchmaking."
	var seat := {} if why else _seat_for(key.sha256_text())
	if not why and not seat:
		why = "The game is full."
	if why:
		_refuse.rpc_id(p, why)
		get_tree().create_timer(1.0).timeout.connect(func() -> void:
			if multiplayer.multiplayer_peer is ENetMultiplayerPeer and p in multiplayer.get_peers():
				multiplayer.multiplayer_peer.disconnect_peer(p))
		return
	tickets.erase(ticket_)
	seat.merge({"name": Data.clean_name(name_), "bot": false, "empty": false, "peer": p, "loadout": Data.clean_loadout(loadout), "key": key.sha256_text()}, true)
	_greeted[p] = true
	_impatient(p)
	_welcome.rpc_id(p)
	_publish()
	if live:
		_start.rpc_id(p, cfg)
		if match_:
			match_.roster_changed()


## A returning player gets their own seat back. Anyone else replaces a bot on the side with fewer people.
func _seat_for(key: String) -> Dictionary:
	for s: Dictionary in slots:
		if s.key == key and (s.bot or s.empty):
			return s
	var n := [0, 0, 0]
	for s: Dictionary in slots:
		if not s.bot and not s.empty:
			n[s.team] += 1
	var best := {}
	for s: Dictionary in slots:
		if (s.bot or s.empty) and (not best or n[s.team] < n[best.team] or (n[s.team] == n[best.team] and best.key != "" and s.key == "")):
			best = s
	return best


@rpc("authority", "call_remote", "reliable")
func _welcome() -> void:
	_join_state = 2


@rpc("authority", "call_remote", "reliable")
func _refuse(reason: String) -> void:
	_refusal = reason
	_join_state = 3


func _peer_left(p: int) -> void:
	_ready_peers.erase(p)
	_greeted.erase(p)
	if not is_host():
		return
	var s := slot_of_peer(p)
	if not s:
		return
	if live:
		# the seat keeps its score and its owner's key; a bot plays on until they return
		s.bot = true
		s.peer = 0
		s.empty = not cfg.bots
		s.loadout = {}
		if match_:
			match_.roster_changed()
	else:
		s.merge(_bot(s.id, s.team, s.id), true)
	_publish()


# ---------------------------------------------------------------- match life cycle

func start() -> void:
	if not is_host() or live:
		return
	cfg.seed = randi() % 1000000
	live = true
	_ready_peers.clear()
	_publish()
	for p: int in _greeted:
		_start.rpc_id(p, cfg)
	starting.emit()


@rpc("authority", "call_remote", "reliable")
func _start(c: Dictionary) -> void:
	cfg = c
	live = true
	starting.emit()


## The local map is loaded. A client reports it; the host waits for the others, but not forever.
func loaded() -> void:
	if role == Role.CLIENT:
		_loaded.rpc_id(1)
		return
	var until := Time.get_ticks_msec() + 25000
	while live and role == Role.HOST and not _greeted.keys().all(func(p: int) -> bool: return _ready_peers.has(p)) and Time.get_ticks_msec() < until:
		await get_tree().process_frame
	if live and match_:
		if resume:
			match_.restore(resume)
			resume = {}
		else:
			match_.begin()


@rpc("any_peer", "call_remote", "reliable")
func _loaded() -> void:
	var p := multiplayer.get_remote_sender_id()
	if is_host() and _greeted.has(p) and not _ready_peers.has(p):
		_ready_peers[p] = true
		if match_ and match_.phase != Match.Phase.WAIT:
			match_.welcome(p)


func finish() -> void:
	if is_host():
		live = false
		for p: int in _greeted:
			_ended.rpc_id(p)
		cfg.size = int(cfg.size)
		arrange()
		ended.emit()


@rpc("authority", "call_remote", "reliable")
func _ended() -> void:
	live = false
	checkpoint = {}
	ended.emit()


func _physics_process(dt: float) -> void:
	if role != Role.HOST or dedicated or not live or match_ == null or not has_clients():
		return
	_save_t -= dt
	if _save_t <= 0 and match_.phase != Match.Phase.WAIT:
		_save_t = CHECKPOINT_EVERY
		var line := []
		for s: Dictionary in slots:
			if not s.bot and not s.empty and s.peer > 1:
				var e: ENetPacketPeer = multiplayer.multiplayer_peer.get_peer(s.peer)
				line.append([s.id, e.get_remote_address(), PORT + line.size() + 1])
		var b := var_to_bytes({"match": match_.checkpoint(), "slots": slots, "line": line})
		for p: int in _ready_peers:
			_checkpoint.rpc_id(p, b)


@rpc("authority", "call_remote", "reliable")
func _checkpoint(b: PackedByteArray) -> void:
	var d: Variant = bytes_to_var(b)
	if d is Dictionary:
		checkpoint = d


# ---------------------------------------------------------------- losing the host

@rpc("authority", "call_remote", "reliable")
func _closing(mid_match: bool) -> void:
	_join_state = 3
	if mid_match and checkpoint:
		_recover(false)
	else:
		leave()
		closed.emit("The host closed the game.")


func _host_gone() -> void:
	if role != Role.CLIENT or _recovering:
		return
	if live:
		_recover(true)
	else:
		leave()
		closed.emit("Connection to the host was lost.")


## Tries the old host again (a Wi-Fi drop heals itself), then the agreed line of successors. The first one in it carries on as host.
func _recover(same_host: bool) -> void:
	_recovering = true
	lost.emit("Connection lost. Reconnecting" if same_host else "Host left. Moving the match")
	var save := checkpoint
	var me := me_id
	if same_host:
		# without a network of its own this phone is the one that dropped out: the match goes on elsewhere, so wait instead of taking over
		for i in 30:
			if Lan.addresses():
				break
			await get_tree().create_timer(1.0).timeout
			if not _recovering:
				return
		for i in (2 if save.get("line") else 10):  # nobody could take over: then patience is all there is
			if await _try(address, port, 2.0):
				_recovering = false
				joined.emit()
				return
			if not _recovering:
				return
	for s: Array in save.get("line", []):
		if s[0] == me:
			_take_over(save, s[2])
			return
		for i in 4:
			if await _try(s[1], s[2], 2.5):
				_recovering = false
				joined.emit()
				return
			if not _recovering:
				return
	var server := ticket != ""
	leave()
	closed.emit("The match server cannot be reached any more." if server else "The host left and the match could not be moved to another phone.")


func _take_over(save: Dictionary, at: int) -> void:
	var c: Dictionary = save["match"].cfg
	if multiplayer.multiplayer_peer is ENetMultiplayerPeer:
		multiplayer.multiplayer_peer.close()
	var peer := ENetMultiplayerPeer.new()
	if peer.create_server(at, 16) != OK:
		leave()
		closed.emit("The host left and this phone could not take over.")
		return
	peer.host.compress(ENetConnection.COMPRESS_RANGE_CODER)
	multiplayer.multiplayer_peer = peer
	port = at
	role = Role.HOST
	cfg = c
	slots = save.slots
	_greeted.clear()
	_ready_peers.clear()
	for s: Dictionary in slots:
		if s.key == token.sha256_text():
			s.peer = 1
		elif not s.bot:
			s.bot = true  # until its owner arrives
			s.peer = 0
			s.empty = not cfg.bots
			s.loadout = {}
	resume = save["match"]
	live = true
	_recovering = false
	_publish()
	lan.open(_describe)
	starting.emit()


# ---------------------------------------------------------------- traffic

func has_clients() -> bool:
	return role == Role.HOST and not _ready_peers.is_empty()


func client_peers() -> Array:
	return _ready_peers.keys() if role == Role.HOST else []


func ping_of(p: int) -> int:
	if p <= 1 or not multiplayer.multiplayer_peer is ENetMultiplayerPeer or not p in multiplayer.get_peers():
		return 0
	return int((multiplayer.multiplayer_peer as ENetMultiplayerPeer).get_peer(p).get_statistic(ENetPacketPeer.PEER_ROUND_TRIP_TIME))


## Ping, loss and bandwidth for the diagnostics overlay.
func health() -> Dictionary:
	if role != Role.CLIENT or not multiplayer.multiplayer_peer is ENetMultiplayerPeer or not 1 in multiplayer.get_peers():
		return {}
	var e := (multiplayer.multiplayer_peer as ENetMultiplayerPeer).get_peer(1)
	return {"ping": int(e.get_statistic(ENetPacketPeer.PEER_ROUND_TRIP_TIME)), "jitter": int(e.get_statistic(ENetPacketPeer.PEER_ROUND_TRIP_TIME_VARIANCE)), "loss": e.get_statistic(ENetPacketPeer.PEER_PACKET_LOSS) / float(ENetPacketPeer.PACKET_LOSS_SCALE) * 100.0}


func send_event(p: int, b: PackedByteArray, reliable: bool) -> void:
	for to: int in ([p] if p > 0 else _ready_peers.keys()):
		if _ready_peers.has(to):
			if reliable:
				_event.rpc_id(to, b)
			else:
				_event_fast.rpc_id(to, b)


func send_snapshot(p: int, b: PackedByteArray) -> void:
	_snapshot.rpc_id(p, b)


func send_cmds(b: PackedByteArray) -> void:
	if role == Role.CLIENT and _join_state == 2:
		_cmds.rpc_id(1, b)


@rpc("authority", "call_remote", "reliable", 1)
func _event(b: PackedByteArray) -> void:
	if match_:
		match_.receive_event(b)


@rpc("authority", "call_remote", "unreliable", 2)
func _event_fast(b: PackedByteArray) -> void:
	if match_:
		match_.receive_event(b)


@rpc("authority", "call_remote", "unreliable", 3)
func _snapshot(b: PackedByteArray) -> void:
	if match_:
		match_.receive_snapshot(b)


@rpc("any_peer", "call_remote", "unreliable", 4)
func _cmds(b: PackedByteArray) -> void:
	if match_ and is_host():
		match_.receive_cmds(multiplayer.get_remote_sender_id(), b)
