shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Visible light under a lamp in damp air. Cone from y = 0 (lamp) to y = -1; instance colour = light colour.
uniform float power = 0.05;
varying vec3 c;
varying float fade;

void vertex() {
	c = COLOR.rgb;
	vec3 n = normalize((MODELVIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 v = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	fade = pow(abs(dot(n, normalize(-v))), 1.5) * smoothstep(0.5, 3.0, length(v));
}

void fragment() {
	float d = UV.y;
	ALBEDO = c * power * fade * (1.0 - d) * (1.0 - d) / (0.25 + d);
}
