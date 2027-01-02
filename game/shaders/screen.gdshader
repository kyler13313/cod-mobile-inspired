shader_type canvas_item;
render_mode unshaded;
// Full-screen effects that sit on the eye: injury, blinding light, telescopic sight. Hidden when nothing is active.
uniform float hurt = 0.0;
uniform float blind = 0.0;
uniform float scope = 0.0;
uniform float downed = 0.0;
uniform float aspect = 1.78;
uniform sampler2D drops : filter_linear_mipmap, repeat_enable; // four stains; shifted by half a picture they sit on the rim of the view

void fragment() {
	vec2 p = (UV * 2.0 - 1.0) * vec2(aspect, 1.0);
	vec4 o = vec4(0.0);
	if (scope > 0.5) {
		float r = length(p);
		float w = fwidth(r);
		float tube = smoothstep(0.90, 0.90 + w * 2.0, r);
		float shade = smoothstep(0.62, 0.90, r) * 0.75;
		vec2 a = abs(p);
		float hair = max(step(a.x, w * 0.75) * step(0.018, a.y), step(a.y, w * 0.75) * step(0.018, a.x));
		float post = max(step(a.x, 0.006) * step(0.42, a.y), step(a.y, 0.006) * step(0.42, a.x));
		float m = mod(a.y + 0.03, 0.06) - 0.03;
		float n = mod(a.x + 0.03, 0.06) - 0.03;
		float mil = max(step(abs(m), w * 0.7) * step(a.x, 0.012) * step(0.04, a.y) * step(a.y, 0.40), step(abs(n), w * 0.7) * step(a.y, 0.012) * step(0.04, a.x) * step(a.x, 0.40));
		float dark = clamp(max(hair, max(post, mil)), 0.0, 1.0) * step(r, 0.9);
		float dot_ = smoothstep(0.008 + w, 0.008, r);
		o = vec4(0.0, 0.0, 0.0, max(max(tube, shade), dark * 0.92));
		o = mix(o, vec4(0.95, 0.25, 0.12, 1.0), dot_);
	}
	float v = smoothstep(0.55, 1.55, length(p / vec2(aspect, 1.0)) * 1.15);
	vec4 red = vec4(0.30, 0.012, 0.008, v * hurt);
	o = vec4(mix(o.rgb, red.rgb, red.a), max(o.a, red.a));
	if (hurt > 0.0) { // what sticks to the eye after a hit
		vec4 t = texture(drops, UV * vec2(1.5, 1.0) + vec2(0.25, 0.5));
		float a = t.a * smoothstep(0.50, 1.15, length(p / vec2(aspect, 1.0))) * smoothstep(0.12, 0.75, hurt) * 0.92;
		o = vec4(mix(o.rgb, t.rgb * 1.5, a), max(o.a, a));
	}
	vec4 cold = vec4(0.03, 0.05, 0.07, (0.25 + 0.65 * v) * downed);
	o = vec4(mix(o.rgb, cold.rgb, cold.a), max(o.a, cold.a));
	o = mix(o, vec4(0.97, 0.98, 1.0, 1.0), blind);
	COLOR = o;
}
