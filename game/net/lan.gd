class_name Lan
extends Node
## Finding each other on a local network. Players ask by broadcast and every host answers them directly,
## so it works on routers and on a phone's own hotspot. Where broadcast is filtered, a short join code carries the address.

signal found_changed

const PORTS := [27642, 27643, 27644]  ## several, so that more than one host can run on one device
const ASK := "IRONVESPER?"
const ALPHABET := "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  ## Crockford base 32: no I, L, O or U to misread

var found := {}  ## "ip:port" -> {name, mode, map, players, size, live, port, proto, ip, t}
var describe: Callable  ## set on hosts: returns the advertised information
var _sock := PacketPeerUDP.new()
var _t := 0.0


## Hosts answer questions; everyone else asks them.
func open(describe_ := Callable()) -> void:
	describe = describe_
	_sock.close()
	_sock.set_broadcast_enabled(true)  # on Android this also takes the multicast lock that lets broadcasts through
	if describe.is_valid():
		for p: int in PORTS:
			if _sock.bind(p) == OK:
				break
	else:
		_sock.bind(0)
	_t = 0.0
	set_process(true)


func close() -> void:
	_sock.close()
	found.clear()
	set_process(false)


func _process(dt: float) -> void:
	if not _sock.is_bound():
		return
	while _sock.get_available_packet_count() > 0:
		var data := _sock.get_packet()
		var ip := _sock.get_packet_ip()
		if describe.is_valid():
			if data.size() < 64 and data.get_string_from_utf8() == ASK:
				_sock.set_dest_address(ip, _sock.get_packet_port())
				_sock.put_packet(JSON.stringify(describe.call()).to_utf8_buffer())
		elif data.size() < 1024:
			_hear(ip, JSON.parse_string(data.get_string_from_utf8()))
	if describe.is_valid():
		return
	_t -= dt
	if _t <= 0:
		_t = 1.0
		for target in targets():
			for p: int in PORTS:
				_sock.set_dest_address(target, p)
				_sock.put_packet(ASK.to_utf8_buffer())
		for k: String in found.keys():
			if Time.get_ticks_msec() - found[k].t > 4000:
				found.erase(k)
				found_changed.emit()


func _hear(ip: String, d: Variant) -> void:
	if not (d is Dictionary and d.get("name") is String and d.get("mode") is String and Data.meta.modes.has(d.mode) and d.get("map") is String and Data.meta.maps.has(d.map)):
		return
	var port := int(d.get("port", 0))
	if port < 1024 or port > 65535:
		return
	found["%s:%d" % [ip, port]] = {"ip": ip, "port": port, "name": Data.clean_name(d.name), "mode": d.mode, "map": d.map, "players": clampi(int(d.get("players", 0)), 0, 32), "size": clampi(int(d.get("size", 0)), 0, 32), "live": d.get("live") == true, "proto": int(d.get("proto", 0)), "t": Time.get_ticks_msec()}
	found_changed.emit()


static func targets() -> Array[String]:
	var out: Array[String] = ["255.255.255.255"]
	for ip in addresses():
		out.append(ip.rsplit(".", true, 1)[0] + ".255")
	if OS.has_feature("editor") or OS.is_debug_build():
		out.append("127.0.0.1")
	return out


## Local IPv4 addresses, the most likely one for a shared network first. Mobile data interfaces come last.
static func addresses() -> Array[String]:
	var rated := []
	for i: Dictionary in IP.get_local_interfaces():
		for ip: String in i.addresses:
			if ip.count(".") != 3 or ip.begins_with("127.") or ip.begins_with("169.254."):
				continue
			var n: String = (i.name + i.get("friendly", "")).to_lower()
			var v := 4 if ip.begins_with("192.168.") else (2 if ip.begins_with("10.") or ip.begins_with("172.") else 0)
			if n.contains("wlan") or n.contains("ap") or n.contains("wi") or n.contains("eth"):
				v += 5
			if n.contains("rmnet") or n.contains("ccmni") or n.contains("tun") or n.contains("ppp"):
				v -= 9
			rated.append([v, ip])
	rated.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	var out: Array[String] = []
	for r: Array in rated:
		if not r[1] in out:
			out.append(r[1])
	return out


# ---------------------------------------------------------------- join codes

static func _check(v: int, mask: int) -> int:
	return hash("iv%d" % v) & mask


## 192.168.x.y fits in five characters, any other address in eight. Both carry a check value, so a mistyped code is caught.
static func encode(ip: String, port_offset: int) -> String:
	var p := ip.split(".")
	var value := 0
	var chars := 8
	if ip.begins_with("192.168."):
		value = (int(p[2]) << 8 | int(p[3])) << 2 | port_offset
		value = value << 7 | _check(value, 127)
		chars = 5
	else:
		value = (int(p[0]) << 24 | int(p[1]) << 16 | int(p[2]) << 8 | int(p[3])) << 2 | port_offset
		value = value << 6 | _check(value, 63)
	var out := ""
	for i in chars:
		out = ALPHABET[value & 31] + out
		value >>= 5
	return out


## Returns [ip, port offset], or an empty array when the code is not valid.
static func decode(code: String) -> Array:
	var c := code.to_upper().replace("O", "0").replace("I", "1").replace("L", "1").replace("-", "").replace(" ", "")
	if c.length() != 5 and c.length() != 8:
		return []
	var v := 0
	for ch in c:
		var i := ALPHABET.find(ch)
		if i < 0:
			return []
		v = v << 5 | i
	var bits := 7 if c.length() == 5 else 6
	var body := v >> bits
	if _check(body, (1 << bits) - 1) != v & ((1 << bits) - 1):
		return []
	var a := body >> 2
	if c.length() == 5:
		return ["192.168.%d.%d" % [a >> 8 & 255, a & 255], body & 3]
	return ["%d.%d.%d.%d" % [a >> 24 & 255, a >> 16 & 255, a >> 8 & 255, a & 255], body & 3]
