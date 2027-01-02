shader_type spatial;
render_mode unshaded, shadows_disabled;
// Spent cases: ballistic path and tumble computed from the start values. Columns: velocity, spin axis and rate, size.
#include "lit.gdshaderinc"
uniform float now = 0.0;
varying vec3 n;

void vertex() {
	float t = now - INSTANCE_CUSTOM.x;
	vec3 v0 = MODEL_MATRIX[0].xyz;
	vec3 s = MODEL_MATRIX[1].xyz;
	float size = MODEL_MATRIX[2].x;
	float a = length(s) * t;
	vec3 k = normalize(s + vec3(0.0001));
	vec3 v = VERTEX * size;
	v = v * cos(a) + cross(k, v) * sin(a) + k * dot(k, v) * (1.0 - cos(a));
	n = NORMAL * cos(a) + cross(k, NORMAL) * sin(a) + k * dot(k, NORMAL) * (1.0 - cos(a));
	vec3 p = MODEL_MATRIX[3].xyz + v0 * t - vec3(0.0, 4.9 * t * t, 0.0) + v;
	POSITION = t >= 0.0 && t < INSTANCE_CUSTOM.y ? PROJECTION_MATRIX * (VIEW_MATRIX * vec4(p, 1.0)) : vec4(2.0, 2.0, 2.0, 1.0);
}

void fragment() {
	ALBEDO = shown(COLOR.rgb * (0.35 + 0.65 * max(n.y, 0.0)) + COLOR.rgb * pow(max(dot(normalize(n), vec3(0.3, 0.8, 0.5)), 0.0), 12.0) * 2.0);
}
