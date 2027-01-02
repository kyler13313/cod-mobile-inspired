extends Node
## Every sound goes through here: pooled voices, a cap per sound so that gunfire never clips, distance and wall muffling, music and the announcer.

const DIR := "res://assets/audio/"
const VOICES_3D := 28
const VOICES_2D := 10

## What the announcer says, line by line. Subtitles use the same table the recordings were made from.
static var SUBS: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/lines.json"))

var bank := {}  ## name -> [AudioStream, ...]
var ear := Vector3.ZERO
var world: World3D  ## for occlusion rays; set by the stage
var _v3: Array[AudioStreamPlayer3D] = []
var _v2: Array[AudioStreamPlayer] = []
var _last := {}
var _took := {}
var _music: Array[AudioStreamPlayer] = []
var _track := ""
var _amb := AudioStreamPlayer.new()
var _voice := AudioStreamPlayer.new()
var _lines: Array = []


func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	if DisplayServer.get_name() == "headless":
		return
	for f in ResourceLoader.list_directory(DIR):
		var base := f.get_basename()
		var n := base.rsplit("-", true, 1)[0]  # step_metal-2.ogg is variation 2 of step_metal
		bank.get_or_add(n, []).append(DIR + f)
	for i in VOICES_3D:
		var p := AudioStreamPlayer3D.new()
		p.bus = "sfx"
		p.attenuation_filter_db = -18.0
		p.doppler_tracking = AudioStreamPlayer3D.DOPPLER_TRACKING_DISABLED
		add_child(p)
		_v3.append(p)
	for i in VOICES_2D:
		var p := AudioStreamPlayer.new()
		add_child(p)
		_v2.append(p)
	for i in 2:
		var p := AudioStreamPlayer.new()
		p.bus = "music"
		add_child(p)
		_music.append(p)
	_amb.bus = "sfx"
	add_child(_amb)
	_voice.bus = "voice"
	add_child(_voice)


func has(n: String) -> bool:
	return bank.has(n)


func _stream(n: String) -> AudioStream:
	if not bank.has(n):
		return null
	var takes: Array = bank[n]
	var i := randi() % takes.size()
	if takes.size() > 1 and i == int(_took.get(n, -1)):
		i = (i + 1 + randi() % (takes.size() - 1)) % takes.size()  # never the same take twice in a row
	_took[n] = i
	if takes[i] is String:
		takes[i] = load(takes[i])
	return takes[i]


func _too_soon(n: String, gap: float) -> bool:
	var now := Time.get_ticks_msec()
	if now - int(_last.get(n, -9999)) < int(gap * 1000):
		return true
	_last[n] = now
	return false


## Plays at a place in the world. loud: metres at which it is still at full volume.
func at(n: String, pos: Vector3, vol := 0.0, loud := 6.0, reach := 60.0, pitch := 1.0, muffle := true) -> void:
	var s := _stream(n)
	if s == null or _too_soon(n, 0.03):
		return
	var d := pos.distance_to(ear)
	if d > reach:
		return
	var best: AudioStreamPlayer3D = null
	var top := -1.0
	for p in _v3:
		if not p.playing:
			best = p
			break
		# steal the voice that matters least: far away and nearly finished
		var v := p.global_position.distance_to(ear) + p.get_playback_position() * 25.0
		if v > top:
			top = v
			best = p
	best.stop()
	best.stream = s
	best.global_position = pos
	best.unit_size = loud
	best.max_distance = reach
	best.volume_db = vol
	best.pitch_scale = pitch * randf_range(0.96, 1.04)
	best.attenuation_filter_cutoff_hz = 9000.0
	if muffle and world and d > 2.0:
		var q := PhysicsRayQueryParameters3D.create(pos + Vector3(0, 0.4, 0), ear, 1)
		if world.direct_space_state.intersect_ray(q):
			best.attenuation_filter_cutoff_hz = 1400.0
			best.volume_db -= 5.0
	best.play()


## Plays flat, for the player's own hands and the interface.
func flat(n: String, vol := 0.0, pitch := 1.0, bus := "sfx", vary := 0.03) -> void:
	var s := _stream(n)
	if s == null or _too_soon(n, 0.02):
		return
	var best := _v2[0]
	for p in _v2:
		if not p.playing:
			best = p
			break
		if p.get_playback_position() > best.get_playback_position():
			best = p
	best.stream = s
	best.bus = bus
	best.volume_db = vol
	best.pitch_scale = pitch * randf_range(1 - vary, 1 + vary)
	best.play()


func ui(n: String, vol := 0.0) -> void:
	flat(n, vol, 1.0, "ui", 0.0)


func music(n: String, fade := 1.6) -> void:
	if n == _track or _music.is_empty():
		return
	_track = n
	_music.reverse()
	var inn := _music[0]
	var out := _music[1]
	var tw := create_tween().set_parallel()
	tw.tween_property(out, "volume_db", -60.0, fade)
	tw.tween_callback(out.stop).set_delay(fade)
	var s := _stream(n) if n else null
	if s:
		if s is AudioStreamOggVorbis:
			s.loop = true
		inn.stream = s
		inn.volume_db = -40.0
		inn.play()
		tw.tween_property(inn, "volume_db", -8.0, fade)


func ambience(n: String) -> void:
	var s := _stream(n) if n else null
	_amb.stop()
	if s:
		if s is AudioStreamOggVorbis:
			s.loop = true
		_amb.stream = s
		_amb.volume_db = -9.0
		_amb.play()


## Announcer lines wait for each other instead of overlapping, and old news is dropped.
func say(n: String, urgent := false) -> void:
	if not bank.has("vo_" + n):
		return
	if urgent:
		_lines.clear()
		_voice.stop()
	_lines.append(["vo_" + n, Time.get_ticks_msec()])


func _process(_dt: float) -> void:
	if _lines and not _voice.playing:
		var l: Array = _lines.pop_front()
		if Time.get_ticks_msec() - l[1] < 4500:
			_voice.stream = _stream(l[0])
			_voice.play()
