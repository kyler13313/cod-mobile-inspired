// Level geometry. All surfaces share two texture arrays, so a whole chunk of map is one draw call.
// Vertex data: COLOR.rgb tint, COLOR.a exposure to weather, CUSTOM0 layer, light page, emission and "kept clear of settled snow" in one number (tools/build_map.gd).
// LIGHTMAPPED meshes read baked light from an atlas through UV2; small props carry it in their vertices instead.

#include "lit.gdshaderinc"

uniform sampler2DArray surf_a : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray surf_n : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable; // normal xy, roughness, cavity
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform float metal[24];
uniform int quality = 2;
uniform float wet = 0.0; // rain on exposed surfaces
uniform float snow = 0.0; // settled snow on upward faces
uniform vec3 moon_dir = vec3(0.0, 1.0, 0.0); // towards the moon; only used when its real-time light is off
uniform vec3 moon = vec3(0.0);
uniform float gain = 1.0; // brings baked light into the exposure range of the scene
#ifdef LIGHTMAPPED
uniform sampler2DArray lm_light : hint_default_black, filter_linear, repeat_disable; // sqrt(light / range)
uniform sampler2DArray lm_dir : hint_default_white, filter_linear, repeat_disable;
uniform float lm_range = 8.0;
varying flat float page;
#else
varying vec3 v_light;
varying vec3 v_ratio;
#endif
varying flat float layer;
varying flat float bare;
varying float glow;
varying vec3 w_pos;
varying vec3 w_nrm;

void vertex() {
	uint pack = uint(CUSTOM0.x);
	layer = float(pack & 31u);
	glow = float(pack >> 8u & 255u) / 255.0;
	bare = float(pack >> 16u) / 255.0;
	w_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	w_nrm = mat3(MODEL_MATRIX) * NORMAL;
#ifdef LIGHTMAPPED
	page = float(pack >> 5u & 7u);
#else
	v_light = CUSTOM1.rgb;
	uint towards = uint(CUSTOM2.x);
	v_ratio = vec3(uvec3(towards & 255u, towards >> 8u & 255u, towards >> 16u)) / 63.5 - 2.0;
#endif
}

void fragment() {
	vec3 uvw = vec3(UV, layer);
	vec4 a = texture(surf_a, uvw);
	vec4 s = texture(surf_n, uvw);
	vec3 albedo = from_srgb(a.rgb) * COLOR.rgb;
	float rough = s.b;
	float cav = s.a;
	float metallic = metal[int(layer)] * 0.6; // not pure metal: bare steel would vanish in rooms with little to reflect
	vec2 nxy = (s.rg * 2.0 - 1.0);
	vec3 n_flat = normalize(w_nrm);
#ifdef LIGHTMAPPED
	vec3 uv2 = vec3(UV2, page);
	vec4 dir = texture(lm_dir, uv2);
	float out_ = dir.a;
#else
	float out_ = COLOR.a;
#endif
	if (quality > 0) {
		// large soft variation hides the repeat of tiling textures
		vec2 mp = (abs(n_flat.y) > 0.5 ? w_pos.xz : vec2(w_pos.x + w_pos.z, w_pos.y)) * 0.071;
		float m = texture(noise, mp).r;
		albedo *= 0.80 + 0.4 * m;
		rough = clamp(rough + (m - 0.5) * 0.22, 0.05, 1.0);
	}
#ifdef SNOWY
	float pile = smoothstep(0.55, 0.8, n_flat.y + (cav - 0.5) * 0.35 + (texture(noise, w_pos.xz * 0.23).r - 0.5) * 0.5) * out_ * snow * (1.0 - bare);
	if (pile > 0.01) {
		albedo = mix(albedo, vec3(0.80, 0.85, 0.92), pile);
		rough = mix(rough, 0.72, pile);
		metallic *= 1.0 - pile;
		nxy *= 1.0 - pile * 0.7;
	}
#endif
	if (wet > 0.0) {
		float w = wet * out_;
		float flat_ = smoothstep(0.75, 0.95, n_flat.y);
		// water darkens porous surfaces, smooths everything, and gathers in low spots as standing puddles
		float pool = 0.0;
		if (flat_ > 0.0) {
			float dip = texture(noise, w_pos.xz * 0.043 + 0.31).r * 0.75 + texture(noise, w_pos.xz * 0.19).r * 0.25;
			pool = smoothstep(0.50, 0.60, dip + (1.0 - cav) * 0.12) * w * flat_;
		}
		albedo *= mix(1.0, 0.62 + 0.3 * metallic, w * rough);
		rough = mix(rough, rough * 0.42 + 0.05, w);
		if (pool > 0.0) {
			albedo *= 1.0 - 0.35 * pool;
			rough = mix(rough, 0.045, pool);
			nxy *= 1.0 - pool;
			cav = mix(cav, 1.0, pool);
			if (quality > 1) {
				// expanding rings from falling drops, two layers out of step
				for (int i = 0; i < 2; i++) {
					vec2 p = w_pos.xz * (2.6 + float(i) * 0.9) + float(i) * 7.3;
					vec2 cell = floor(p);
					vec2 rnd = fract(sin(vec2(dot(cell, vec2(127.1, 311.7)), dot(cell, vec2(269.5, 183.3)))) * 43758.5453);
					float t = fract(TIME * 1.1 + rnd.x * 9.0);
					vec2 d = fract(p) - 0.3 - rnd * 0.4;
					float r = length(d);
					nxy += d / max(r, 0.02) * sin((r - t * 0.45) * 42.0) * exp(-abs(r - t * 0.45) * 22.0) * (1.0 - t) * 0.28 * pool;
				}
			}
		}
	}
	vec3 n_ts = vec3(nxy, sqrt(max(1.0 - dot(nxy, nxy), 0.04)));
	vec3 nv = normalize(TANGENT * n_ts.x + BINORMAL * n_ts.y + NORMAL * n_ts.z);
	vec3 nw = (INV_VIEW_MATRIX * vec4(nv, 0.0)).xyz;
#ifdef LIGHTMAPPED
	vec3 light = texture(lm_light, uv2).rgb;
	light *= light * lm_range;
	vec3 ratio = dir.rgb * 4.0 - 2.0;
#else
	vec3 light = v_light;
	vec3 ratio = v_ratio;
#endif
	light *= gain;
	vec3 lit = bent(light, ratio, nw, n_flat) + moon * max(dot(nw, moon_dir), 0.0) * out_ * out_;
	ALBEDO = shown(albedo);
	METALLIC = metallic;
	ROUGHNESS = rough;
	AO = cav;
	AO_LIGHT_AFFECT = 0.4;
	NORMAL = nv;
	IRRADIANCE = vec4(lit, 1.0);
	vec3 glowing = albedo * glow * glow * 40.0;
	float k = length(ratio);
	if (quality > 0 && k > 0.25) {
		vec3 l = ratio / k;
		vec3 v = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz;
		vec3 from = light / max(dot(n_flat, l), 0.25) * smoothstep(0.25, 1.1, k);
		glowing += highlight(nw, v, l, max(rough, 0.16), f0_of(albedo, metallic)) * from * cav;
	}
	EMISSION = shown(glowing);
}
