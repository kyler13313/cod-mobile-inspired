shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx;
// A flag in the wind. UV.x runs from the pole to the free edge.
#include "lit.gdshaderinc"
uniform sampler2D emblem : filter_linear_mipmap; // white on black: first side's mark on the left half, second side's on the right
instance uniform vec4 sh_r = vec4(0.0, 0.1, 0.0, 0.25);
instance uniform vec4 sh_g = vec4(0.0, 0.1, 0.0, 0.25);
instance uniform vec4 sh_b = vec4(0.0, 0.1, 0.0, 0.25);
instance uniform vec4 tint : source_color = vec4(0.5, 0.5, 0.5, 1.0);
instance uniform float side = 0.0;

void vertex() {
	float w = UV.x;
	float t = TIME * 3.1 + MODEL_MATRIX[3].x;
	float a = w * 7.0 - t * 1.7 + UV.y * 1.2;
	float b = w * 3.1 - t;
	VERTEX.z += (sin(a) * 0.10 + sin(b) * 0.16) * w;
	VERTEX.x -= w * w * 0.10 * (1.0 + 0.5 * sin(t * 0.7));
	VERTEX.y -= w * w * 0.16 * (1.1 + 0.4 * sin(t * 0.6));
	NORMAL = normalize(vec3(-(cos(a) * 0.45 + cos(b) * 0.32) * w, 0.15, 1.0));
}

void fragment() {
	vec3 n = NORMAL;
	float m = side > 0.5 ? texture(emblem, vec2(UV.x * 0.5 + (side > 1.5 ? 0.5 : 0.0), UV.y)).r : 0.0;
	float hem = smoothstep(0.0, 0.05, min(UV.y, 1.0 - UV.y)) * smoothstep(1.0, 0.96, UV.x);
	vec3 albedo = mix(from_srgb(tint.rgb), vec3(0.74, 0.72, 0.66), m) * mix(0.72, 1.0, hem);
	ALBEDO = shown(albedo);
	ROUGHNESS = 0.85;
	SPECULAR = 0.25;
	vec3 nw = (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz;
	IRRADIANCE = vec4(probe(sh_r, sh_g, sh_b, nw) + probe(sh_r, sh_g, sh_b, -nw) * 0.35, 1.0);
	EMISSION = shown(albedo * 0.10);
}
