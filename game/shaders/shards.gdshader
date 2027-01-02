shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
// A broken window. Every corner knows its shard: where its middle sits, how it flies, when it lands and how far it turns until then (view/panes.gd).
#include "lit.gdshaderinc"
instance uniform float since = -1.0; // seconds since the pane gave way; below zero it is only cracked
instance uniform vec3 light = vec3(0.3);
varying float rim;
varying float odd;

void vertex() {
	vec3 mid = vec3(CUSTOM0.xy, 0.0);
	vec3 o = VERTEX - mid;
	vec3 n = vec3(0.0, 0.0, 1.0);
	float land = CUSTOM0.z;
	if (since >= 0.0 && land > 0.0) {
		float t = clamp(since - UV2.x, 0.0, land);
		float k = t / land;
		float r = (UV.y - 0.5) * 7.0 * k;
		o.xy = mat2(vec2(cos(r), sin(r)), vec2(-sin(r), cos(r))) * o.xy;
		float p = UV2.y * k; // ends lying flat
		float y = CUSTOM0.w * k;
		mat3 m = mat3(vec3(cos(y), 0.0, -sin(y)), vec3(0.0, 1.0, 0.0), vec3(sin(y), 0.0, cos(y))) * mat3(vec3(1.0, 0.0, 0.0), vec3(0.0, cos(p), sin(p)), vec3(0.0, -sin(p), cos(p)));
		o = m * o;
		n = m * n;
		mid += CUSTOM1.xyz * t - vec3(0.0, 4.9 * t * t, 0.0);
	}
	VERTEX = mid + o;
	NORMAL = n;
	rim = UV.x;
	odd = UV.y;
}

void fragment() {
	vec3 n = normalize(NORMAL);
	float px = fwidth(rim);
	float edge = (1.0 - smoothstep(0.001, 0.003 + max(0.002, px * 1.1), rim)) * clamp(0.008 / max(px, 0.001), 0.3, 1.0);
	float bevel = 1.0 - smoothstep(0.0, 0.022, rim); // light bent along the broken rim
	float f = pow(1.0 - abs(dot(n, VIEW)), 4.0);
	vec3 up = (VIEW_MATRIX * vec4(0.2, 1.0, 0.1, 0.0)).xyz;
	float glint = pow(abs(dot(n, normalize(VIEW + normalize(up)))), 60.0) * (0.3 + odd);
	vec3 c = light * vec3(0.84, 0.97, 1.0) * (0.35 + 1.9 * edge + 0.5 * bevel + 3.2 * glint + 1.2 * f);
	ALBEDO = shown(c);
	ALPHA = clamp(0.07 + 0.07 * odd + 0.55 * edge + 0.13 * bevel + 0.5 * glint + 0.45 * f, 0.0, 0.92);
}
