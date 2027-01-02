extends Node
## Player settings: graphics quality, controls, audio. Saved as JSON with an atomic replace.

signal changed(key: String)

const FILE := "user://settings.json"
enum { LOW, MEDIUM, HIGH }

var defaults := {
	"quality": -1, "fps": 60, "render_scale": 1.0, "bloom": true, "bloom_strength": 1.0, "dof": true, "brightness": 1.0, "shake": 1.0, "fov": 78.0,
	"sens_x": 1.0, "sens_y": 1.0, "sens_ads": 0.7, "sens_scope": 0.45, "accel": true, "invert_y": false, "aim_assist": true, "auto_sprint": true, "ads_toggle": true, "crouch_toggle": true, "fire_look": true, "left_handed": false, "auto_fire": false, "auto_lean": true,
	"hud_preset": 0, "hud_scale": 1.0, "hud_opacity": 0.75, "button_scale": 1.0, "layout": {},
	"master": 1.0, "music": 0.7, "sfx": 1.0, "voice": 1.0, "ui": 0.8, "haptics": true,
	"name": "", "colorblind": 0, "show_net": false, "subtitles": true, "hub": "",
}
var v := {}


func _ready() -> void:
	v = defaults.duplicate(true)
	var d: Variant = Store.read(FILE)
	if d is Dictionary:
		for k: String in d:
			if defaults.has(k) and (typeof(d[k]) == typeof(defaults[k]) or (defaults[k] is int and d[k] is float) or (defaults[k] is float and d[k] is int)):
				v[k] = int(d[k]) if defaults[k] is int else d[k]
	if v.quality < 0:
		v.quality = detect()
	if v.name == "":
		v.name = "Operator%03d" % randi_range(1, 999)
	apply()


func put(key: String, value: Variant) -> void:
	v[key] = value
	apply()
	changed.emit(key)
	save()


func save() -> void:
	Store.write(FILE, v)


## First-run preset. The player can always override it.
func detect() -> int:
	if OS.get_name() != "Android":
		return HIGH
	return tier_for(RenderingServer.get_video_adapter_name(), OS.get_memory_info().get("physical", 0) as float / 1073741824.0, OS.get_processor_count(), RenderingServer.get_rendering_device() != null)


## Conservative: little memory, few cores or no Vulkan means Low, otherwise the family and number of the graphics chip decide.
static func tier_for(gpu: String, ram: float, cores: int, vulkan: bool) -> int:
	if ram < 4.6 or cores < 8 or not vulkan:
		return LOW
	gpu = gpu.to_lower()
	var m := RegEx.create_from_string("\\d{2,4}").search(gpu)
	var n := int(m.get_string()) if m else 0
	if gpu.contains("adreno"):
		return HIGH if n >= 740 else (MEDIUM if n >= 618 else LOW)
	if gpu.contains("immortalis") or gpu.contains("xclipse"):
		return HIGH
	if gpu.contains("mali-t") or gpu.contains("rogue"):
		return LOW
	if gpu.contains("mali"):
		return HIGH if n in [715, 720, 725, 925] else (MEDIUM if n in [77, 78] or n >= 600 else LOW)
	return MEDIUM


func apply() -> void:
	Engine.max_fps = int(v.fps)
	var q: int = v.quality
	var vp := get_viewport()
	if vp:
		vp.scaling_3d_scale = v.render_scale * [0.72, 0.85, 1.0][q]
		vp.msaa_3d = [Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X][q]
		vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if q == LOW else Viewport.SCREEN_SPACE_AA_DISABLED
		vp.texture_mipmap_bias = [1.0, 0.0, -0.3][q]
		vp.mesh_lod_threshold = [3.0, 1.6, 1.0][q]
		vp.positional_shadow_atlas_size = [0, 1024, 2048][q]
		vp.anisotropic_filtering_level = [Viewport.ANISOTROPY_2X, Viewport.ANISOTROPY_4X, Viewport.ANISOTROPY_8X][q]
	RenderingServer.directional_shadow_atlas_set_size([1024, 2048, 2048][q], true)
	RenderingServer.directional_soft_shadow_filter_set_quality([RenderingServer.SHADOW_QUALITY_HARD, RenderingServer.SHADOW_QUALITY_SOFT_VERY_LOW, RenderingServer.SHADOW_QUALITY_SOFT_LOW][q])
	for b: String in ["master", "music", "sfx", "voice", "ui"]:
		var i := AudioServer.get_bus_index("Master" if b == "master" else b)
		if i >= 0:
			AudioServer.set_bus_volume_db(i, linear_to_db(maxf(v[b], 0.0001)))
			AudioServer.set_bus_mute(i, v[b] < 0.005)
