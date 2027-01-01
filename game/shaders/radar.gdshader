shader_type canvas_item;
// Rotating section of the level's top view inside an octagonal frame.
uniform vec2 centre = vec2(0.5); // player position on the picture
uniform vec2 span = vec2(0.3); // part of the picture that is visible
uniform float turn = 0.0;

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float edge = max(max(abs(p.x), abs(p.y)), (abs(p.x) + abs(p.y)) * 0.74);
	float s = sin(turn);
	float c = cos(turn);
	vec2 q = vec2(p.x * c - p.y * s, p.x * s + p.y * c);
	vec2 at = centre + q * span * 0.5;
	vec4 m = texture(TEXTURE, at);
	m.a *= step(0.0, at.x) * step(0.0, at.y) * step(at.x, 1.0) * step(at.y, 1.0);
	vec3 base = vec3(0.045, 0.056, 0.066);
	vec3 col = mix(base, m.rgb, m.a);
	float line = smoothstep(0.965, 0.975, edge) * (1.0 - smoothstep(0.992, 1.0, edge));
	COLOR = vec4(mix(col, vec3(0.89, 0.88, 0.83), line * 0.5), (1.0 - smoothstep(0.992, 1.0, edge)) * mix(0.78, 1.0, line) * COLOR.a);
}
