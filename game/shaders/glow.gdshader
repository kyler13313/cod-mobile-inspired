shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Halo around a lamp: a camera-facing card, one MultiMesh for the whole level. Instance colour = light colour, custom data x = flicker.
uniform sampler2D tex : source_color, filter_linear_mipmap;
uniform float haze = 1.0;

void vertex() {
	vec3 c = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec3 v = (VIEW_MATRIX * vec4(c, 1.0)).xyz;
	float s = length(MODEL_MATRIX[0].xyz);
	float d = length(v);
	float size = s * clamp(0.45 + d * 0.045, 0.45, 3.5);
	float f = INSTANCE_CUSTOM.x;
	float on = f > 1.5 ? step(0.55, fract(TIME * 0.7 + c.x)) : (f > 0.5 ? 0.35 + 0.65 * step(0.22, fract(sin(floor(TIME * 13.0) + c.x) * 437.5)) : 1.0);
	COLOR = vec4(COLOR.rgb * on, 1.0) * haze * smoothstep(0.25, 1.6, d);
	// pulled forward so that the fitting itself does not cut through it
	POSITION = PROJECTION_MATRIX * vec4(v * (1.0 - min(0.3, 0.4 / d)) + vec3(VERTEX.xy * size, 0.0), 1.0);
}

void fragment() {
	ALBEDO = texture(tex, UV).rgb * COLOR.rgb;
}
