shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Weather in a box that follows the camera; every drop is placed here, so it costs the CPU nothing.
// flake: 0 rain, 1 snow, 2 rain bursting on roofs and ground, 3 snow blown along the ground, 4 dust in the air under a roof.
// VERTEX.xyz = random place in the box (0..1), UV = corner of the card. Drops below a roof are dropped with the height map.
uniform sampler2D roof : filter_nearest, repeat_disable;
uniform vec4 area; // x, z of the map corner; width, depth
uniform vec3 box = vec3(22.0, 12.0, 22.0);
uniform float speed = 15.0;
uniform float flake = 0.0;
uniform vec3 tint : source_color = vec3(0.62, 0.70, 0.80);
uniform float alpha = 0.16;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
varying float a;
varying float phase;
varying flat float pick;

void vertex() {
	vec3 cam = CAMERA_POSITION_WORLD;
	vec3 p = VERTEX * box;
	phase = 0.0;
	pick = fract(VERTEX.x * 57.1 + VERTEX.z * 13.7);
	if (flake > 1.5 && flake < 3.5) { // one place per beat
		float beat = TIME * speed * (0.8 + 0.4 * fract(VERTEX.x * 71.3)) + VERTEX.y * 17.0;
		phase = fract(beat);
		p.xz = fract(VERTEX.xz + vec2(0.754877, 0.569840) * floor(beat)) * box.xz;
	} else {
		p.y -= TIME * speed * (0.85 + 0.3 * fract(VERTEX.x * 71.3));
	}
	if (flake > 3.5) {
		p.x += sin(TIME * 0.31 + VERTEX.z * 40.0) * 0.6;
		p.z += cos(TIME * 0.27 + VERTEX.x * 40.0) * 0.6;
	} else if (flake > 1.5) {
		p.x += flake > 2.5 ? phase * 2.6 : 0.0;
	} else if (flake > 0.5) {
		p.x += sin(TIME * 0.9 + VERTEX.z * 40.0) * 0.5 + TIME * 2.2;
		p.z += cos(TIME * 0.7 + VERTEX.x * 40.0) * 0.5;
	} else {
		p.x += TIME * 1.6;
	}
	vec3 lo = cam - box * vec3(0.5, 0.4, 0.5);
	p = lo + mod(p - lo, box);
	vec2 uv = (p.xz - area.xy) / area.zw;
	float top = all(greaterThan(uv, vec2(0.0))) && all(lessThan(uv, vec2(1.0))) ? textureLod(roof, uv, 0.0).r : -10.0;
	if (flake > 1.5 && flake < 3.5) {
		p.y = top + (flake > 2.5 ? 0.10 : 0.03);
	}
	vec3 to = p - cam;
	float d = length(to);
	vec3 side = normalize(cross(to, vec3(0.0, 1.0, 0.0)) + vec3(0.0001));
	vec3 up = flake > 0.5 ? normalize(cross(side, to)) : vec3(0.09, 1.0, 0.0);
	float w = flake > 0.5 ? 0.014 + 0.014 * fract(VERTEX.z * 91.0) : 0.0022 + d * 0.00045;
	float h = flake > 0.5 ? w : 0.30;
	vec3 q;
	if (flake > 3.5) {
		w = 0.0012 + d * 0.0009;
		q = p + side * (UV.x - 0.5) * 2.0 * w + normalize(cross(side, to)) * (UV.y - 0.5) * 2.0 * w;
		a = p.y > top - 0.3 ? 0.0 : smoothstep(0.35, 0.9, d) * smoothstep(box.x * 0.5, box.x * 0.2, d) * (0.5 + 0.5 * sin(TIME * 0.8 + VERTEX.y * 60.0));
	} else if (flake > 2.5) { // wisps, long with the wind
		float l = 0.9 + 1.1 * pick;
		q = p + vec3((UV.x - 0.5) * 2.0 * l, (UV.y - 0.25) * 0.42, 0.0) + side * (UV.y - 0.5) * 0.25;
		a = top < -5.0 ? 0.0 : sin(phase * 3.14159) * smoothstep(1.0, 3.5, d) * smoothstep(box.x * 0.5, box.x * 0.32, d);
	} else if (flake > 1.5) { // a crown of water, standing on the ground
		w = mix(0.012, 0.055, phase) * (0.7 + 0.6 * pick);
		q = p + side * (UV.x - 0.5) * 2.0 * w + vec3(0.0, UV.y * w * 1.5, 0.0);
		a = top < -5.0 || cam.y < top - 0.5 ? 0.0 : (1.0 - phase) * smoothstep(0.5, 1.2, d) * smoothstep(box.x * 0.5, box.x * 0.25, d);
	} else {
		q = p + side * (UV.x - 0.5) * 2.0 * w + up * (UV.y - 0.5) * 2.0 * h;
		a = p.y < top ? 0.0 : smoothstep(0.6, 2.0, d) * smoothstep(box.x * 0.5, box.x * 0.3, d);
	}
	POSITION = a > 0.0 ? PROJECTION_MATRIX * (VIEW_MATRIX * vec4(q, 1.0)) : vec4(2.0, 2.0, 2.0, 1.0);
}

void fragment() {
	if (flake > 2.5 && flake < 3.5) {
		vec2 u = vec2(UV.x * 1.3 + pick * 7.0 - phase * 0.25, UV.y * 0.16 + pick * 3.0);
		float m = texture(noise, u).r * texture(noise, u * 2.3 + 0.37).r;
		ALBEDO = tint;
		ALPHA = clamp((m - 0.16) * 2.6, 0.0, 1.0) * a * alpha * (1.0 - pow(abs(UV.x * 2.0 - 1.0), 2.0)) * smoothstep(1.0, 0.25, UV.y) * smoothstep(0.0, 0.12, UV.y);
	} else if (flake > 1.5 && flake < 2.5) {
		vec2 u = vec2(abs(UV.x - 0.5) * 2.0, UV.y);
		float wall = smoothstep(0.20, 0.0, abs(u.x - (0.45 + 0.5 * u.y))) * smoothstep(1.0, 0.2, u.y);
		float beads = smoothstep(0.16, 0.05, distance(vec2(fract(UV.x * 3.0 + pick), UV.y), vec2(0.5, 0.35 + 0.6 * phase)));
		ALBEDO = tint;
		ALPHA = clamp(wall + beads, 0.0, 1.0) * a * alpha;
	} else {
	float s = flake > 0.5 ? smoothstep(0.5, 0.1, distance(UV, vec2(0.5))) : (1.0 - abs(UV.x - 0.5) * 2.0) * (1.0 - abs(UV.y - 0.5) * 2.0);
	ALBEDO = tint;
	ALPHA = s * a * alpha * (flake > 0.5 ? 4.0 : 2.0);
	}
}
