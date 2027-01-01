shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
// Ring projected on the floor around an objective. fill: 0..1 sweep of a capture in progress.
instance uniform vec4 tint : source_color = vec4(1.0);
instance uniform vec4 taker : source_color = vec4(1.0);
instance uniform float fill = 0.0;
instance uniform float alert = 0.0;

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float w = max(fwidth(r), 0.0012);
	float a = atan(p.x, -p.y) / 6.28318 + 0.5;
	float line = smoothstep(w, 0.0, abs(r - 0.965) - 0.006);
	float ticks = smoothstep(w, 0.0, abs(r - 0.925) - 0.014) * step(0.72, fract(a * 48.0));
	float glow = smoothstep(0.70, 0.96, r) * step(r, 0.965) * 0.10;
	float sweep = step(a, fill) * smoothstep(w, 0.0, abs(r - 0.965) - 0.016);
	vec3 c = tint.rgb * (line * 0.9 + ticks * 0.5 + glow);
	c = mix(c, taker.rgb * 2.2, sweep);
	c *= mix(1.0, 0.6 + 0.4 * sin(TIME * 9.0), alert);
	ALBEDO = c * 0.9;
	ALPHA = step(r, 1.0);
}
