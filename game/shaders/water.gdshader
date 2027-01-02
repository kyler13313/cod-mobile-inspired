shader_type spatial;
render_mode specular_schlick_ggx, shadows_disabled, ambient_light_disabled;
// Harbour water: two drifting layers of ripples over a dark body; the sky and lamps do the rest through reflection.
#include "lit.gdshaderinc"
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform vec3 body : source_color = vec3(0.016, 0.028, 0.034);
uniform float chop = 1.0;
uniform vec3 glitter = vec3(0.0); // colour of lamps along the shore
varying vec3 w_pos;

void vertex() {
	w_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = w_pos.xz;
	float e = 0.35;
	vec2 a = p * 0.060 + vec2(TIME * 0.011, TIME * 0.007);
	vec2 b = p * 0.021 - vec2(TIME * 0.005, -TIME * 0.006);
	float h0 = texture(noise, a).r + texture(noise, b).r * 1.5;
	float hx = texture(noise, a + vec2(e * 0.06, 0.0)).r + texture(noise, b + vec2(e * 0.021, 0.0)).r * 1.5;
	float hy = texture(noise, a + vec2(0.0, e * 0.06)).r + texture(noise, b + vec2(0.0, e * 0.021)).r * 1.5;
	float far = clamp(1.0 - length(VERTEX) / 160.0, 0.12, 1.0);
	vec3 n = normalize(vec3((h0 - hx) * 0.9 * chop * far, 1.0, (h0 - hy) * 0.9 * chop * far));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ALBEDO = body;
	ROUGHNESS = mix(0.30, 0.10, far);
	SPECULAR = 0.5;
	IRRADIANCE = vec4(vec3(0.10), 1.0);
	EMISSION = shown(glitter * pow(clamp(h0 - 1.45, 0.0, 1.0), 3.0));
}
