shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Falling rain or snow in a box that follows the camera; every drop is placed here, so it costs the CPU nothing.
// VERTEX.xyz = random place in the box (0..1), UV = corner of the card. Drops below a roof are dropped with the height map.
uniform sampler2D roof : filter_nearest, repeat_disable;
uniform vec4 area; // x, z of the map corner; width, depth
uniform vec3 box = vec3(22.0, 12.0, 22.0);
uniform float speed = 15.0;
uniform float flake = 0.0; // 0 rain, 1 snow
uniform vec3 tint : source_color = vec3(0.62, 0.70, 0.80);
uniform float alpha = 0.16;
varying float a;

void vertex() {
	vec3 cam = CAMERA_POSITION_WORLD;
	vec3 p = VERTEX * box;
	p.y -= TIME * speed * (0.85 + 0.3 * fract(VERTEX.x * 71.3));
	if (flake > 0.5) {
		p.x += sin(TIME * 0.9 + VERTEX.z * 40.0) * 0.5 + TIME * 2.2;
		p.z += cos(TIME * 0.7 + VERTEX.x * 40.0) * 0.5;
	} else {
		p.x += TIME * 1.6;
	}
	vec3 lo = cam - box * vec3(0.5, 0.4, 0.5);
	p = lo + mod(p - lo, box);
	vec2 uv = (p.xz - area.xy) / area.zw;
	float top = all(greaterThan(uv, vec2(0.0))) && all(lessThan(uv, vec2(1.0))) ? textureLod(roof, uv, 0.0).r : -10.0;
	vec3 to = p - cam;
	float d = length(to);
	vec3 side = normalize(cross(to, vec3(0.0, 1.0, 0.0)) + vec3(0.0001));
	vec3 up = flake > 0.5 ? normalize(cross(side, to)) : vec3(0.09, 1.0, 0.0);
	float w = flake > 0.5 ? 0.014 + 0.014 * fract(VERTEX.z * 91.0) : 0.0022 + d * 0.00045;
	float h = flake > 0.5 ? w : 0.30;
	vec3 q = p + side * (UV.x - 0.5) * 2.0 * w + up * (UV.y - 0.5) * 2.0 * h;
	a = p.y < top ? 0.0 : smoothstep(0.6, 2.0, d) * smoothstep(box.x * 0.5, box.x * 0.3, d);
	POSITION = a > 0.0 ? PROJECTION_MATRIX * (VIEW_MATRIX * vec4(q, 1.0)) : vec4(2.0, 2.0, 2.0, 1.0);
}

void fragment() {
	float s = flake > 0.5 ? smoothstep(0.5, 0.1, distance(UV, vec2(0.5))) : (1.0 - abs(UV.x - 0.5) * 2.0) * (1.0 - abs(UV.y - 0.5) * 2.0);
	ALBEDO = tint;
	ALPHA = s * a * alpha * (flake > 0.5 ? 4.0 : 2.0);
}
