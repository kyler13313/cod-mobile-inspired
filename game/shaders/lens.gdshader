shader_type spatial;
render_mode blend_mix, depth_draw_never, unshaded, shadows_disabled;
// Sight glass. The reticle is drawn at infinity: it stays on target when the sight sways, like a real collimated dot.
#include "lit.gdshaderinc"
uniform int kind = 0; // 0 dot, 1 ring and dot, 2 chevron, 3 none (full-screen scope)
uniform vec3 tint : source_color = vec3(1.0, 0.28, 0.12);
uniform float view_fov = 0.0;
uniform float power = 1.0;
varying vec3 ax;
varying vec3 ay;

void vertex() {
	ax = normalize((MODELVIEW_MATRIX * vec4(1.0, 0.0, 0.0, 0.0)).xyz);
	ay = normalize((MODELVIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	if (view_fov > 0.0) {
		float s = 1.0 / tan(radians(view_fov) * 0.5);
		float k = PROJECTION_MATRIX[1][1] < 0.0 ? -s : s;
		PROJECTION_MATRIX[0][0] *= k / PROJECTION_MATRIX[1][1];
		PROJECTION_MATRIX[1][1] = k;
	}
	Z_CLIP_SCALE = 0.3;
}

void fragment() {
	vec3 d = normalize(VERTEX);
	vec2 p = vec2(dot(d, ax), dot(d, ay)) * 57.3; // degrees away from the bore
	float r = length(p);
	float px = fwidth(r) * 1.2;
	float m = 0.0;
	if (kind == 0) {
		m = smoothstep(0.13 + px, 0.13 - px, r);
	} else if (kind == 1) {
		m = smoothstep(0.08 + px, 0.08 - px, r) + smoothstep(0.07 + px, 0.05, abs(r - 1.05)) * step(0.16, min(abs(p.x), abs(p.y)) + step(1.0, r) * 0.0);
	} else if (kind == 2) {
		float v = abs(p.y + abs(p.x) * 1.1);
		m = smoothstep(0.07 + px, 0.04, v) * step(abs(p.x), 0.42) * step(p.y, 0.05);
		m = max(m, smoothstep(0.03 + px, 0.02, abs(p.x)) * step(p.y, -0.7) * step(-2.6, p.y));
	}
	float halo = exp(-r * 3.0) * 0.10 * float(kind < 3);
	// faint coated glass with a brighter rim
	float rim = smoothstep(0.35, 0.5, distance(UV, vec2(0.5)));
	ALBEDO = shown(mix(vec3(0.16, 0.24, 0.30), from_srgb(tint) * 3.2 * power, clamp(m + halo, 0.0, 1.0)));
	ALPHA = clamp(m + halo + 0.05 + rim * 0.22, 0.0, 1.0);
}
