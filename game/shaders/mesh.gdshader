shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, specular_disabled;
// Chain link (kind 0) and steel grating (kind 1). The pattern is computed, so it stays clean at any distance and fades to an even tone.
#include "lit.gdshaderinc"
uniform float gain = 1.0;
uniform vec3 moon_dir = vec3(0.0, 1.0, 0.0); // the moon without its real light, on the Low preset
uniform vec3 moon = vec3(0.0);
varying vec3 v_light;
varying flat float kind;

void vertex() {
	v_light = CUSTOM1.rgb * gain + moon * abs(dot(mat3(MODEL_MATRIX) * NORMAL, moon_dir)) * COLOR.a * COLOR.a;
	kind = float(uint(CUSTOM0.x) & 31u); // packed by tools/build_map.gd
}

float bars(float x, float width) {
	float w = fwidth(x);
	float d = abs(fract(x) - 0.5);
	float line = 1.0 - smoothstep(width * 0.5 - w * 0.5, width * 0.5 + w * 0.5, d);
	return mix(line, width, clamp(w * 1.6 - 0.35, 0.0, 1.0));
}

void fragment() {
	float a;
	vec3 tone = COLOR.rgb;
	if (kind < 0.5) {
		vec2 p = UV * 14.0;
		p.x += sin(p.y * 6.2832) * 0.02;
		float u = bars(p.x + p.y, 0.11);
		float v = bars(p.x - p.y, 0.11);
		a = max(u, v);
		tone *= 0.8 + 0.4 * u;
	} else {
		a = max(bars(UV.x * 26.0, 0.20), bars(UV.y * 9.0, 0.11));
	}
	ALBEDO = shown(tone);
	ALPHA = a;
	ROUGHNESS = 0.7;
	IRRADIANCE = vec4(v_light, 1.0);
}
