shader_type spatial;
render_mode unshaded, shadows_disabled;
// Spent cases, chips of stone, splinters: they fly, bounce twice and stay where they fell. Everything follows from the start values.
// Columns: velocity; spin axis times number of half turns; size, height of the floor, length. INSTANCE_CUSTOM: birth / 4 rounded down, rest of it, life, bounce.
#include "lit.gdshaderinc"
uniform float now = 0.0;
varying vec3 n;

void vertex() {
	float t = now - INSTANCE_CUSTOM.x * 4.0 - INSTANCE_CUSTOM.y;
	float life = INSTANCE_CUSTOM.z;
	float keep = INSTANCE_CUSTOM.w;
	vec3 v0 = MODEL_MATRIX[0].xyz;
	vec3 spin = MODEL_MATRIX[1].xyz;
	vec3 size = MODEL_MATRIX[2].xyz;
	vec3 p = MODEL_MATRIX[3].xyz;
	float floor_ = min(size.y + size.x * 0.16, p.y);
	float end = (v0.y + sqrt(v0.y * v0.y + 19.6 * (p.y - floor_))) / 9.8; // first contact
	float hit = (9.8 * end - v0.y) * keep; // speed after it
	float second = 2.0 * hit / 9.8;
	float third = second * keep;
	float rest = end + second + third;
	float u = clamp(t, 0.0, rest);
	vec3 flat_ = vec3(v0.x, 0.0, v0.z);
	vec3 at = p + flat_ * (min(u, end) + 0.45 * clamp(u - end, 0.0, second) + 0.2 * clamp(u - end - second, 0.0, third));
	if (u < end) {
		at.y = p.y + v0.y * u - 4.9 * u * u;
	} else if (u < end + second) {
		float w = u - end;
		at.y = floor_ + hit * w - 4.9 * w * w;
	} else {
		float w = u - end - second;
		at.y = floor_ + hit * keep * w - 4.9 * w * w;
	}
	at.y = max(at.y, floor_);
	float turns = floor(length(spin)) + 0.5; // ends lying on its side
	float a = turns * 3.14159 * (1.0 - pow(1.0 - u / max(rest, 0.01), 1.6));
	vec3 k = normalize(vec3(spin.x, 0.0, spin.z) + vec3(0.0001));
	vec3 v = VERTEX * vec3(1.0, size.z, 1.0) * size.x * smoothstep(life, life - 0.5, t);
	v = v * cos(a) + cross(k, v) * sin(a) + k * dot(k, v) * (1.0 - cos(a));
	n = NORMAL * cos(a) + cross(k, NORMAL) * sin(a) + k * dot(k, NORMAL) * (1.0 - cos(a));
	POSITION = t >= 0.0 && t < life ? PROJECTION_MATRIX * (VIEW_MATRIX * vec4(at + v, 1.0)) : vec4(2.0, 2.0, 2.0, 1.0);
}

void fragment() {
	vec3 m = normalize(n);
	ALBEDO = shown(COLOR.rgb * (0.30 + 0.70 * max(m.y, 0.0)) + COLOR.rgb * pow(max(dot(m, vec3(0.3, 0.8, 0.5)), 0.0), 12.0) * 2.0 * COLOR.a);
}
