shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Every spark, puff, flame and tracer of the game in one draw call. The flight path is computed here from the start values,
// so a live particle costs the CPU nothing. Instance data is not a transform:
//   column 0: velocity      column 1: gravity, drag, spin      column 2: first size, last size, stretch along the path;
//   a negative stretch is -(1000 + height of the floor): smoke thins out towards it instead of being cut off
//   column 3: start         INSTANCE_CUSTOM: birth / 4 rounded down, rest of it, life, kind + seed      COLOR: tint and opacity
// The engine keeps INSTANCE_CUSTOM in 16-bit floats: a birth time in one number would be off by half a second after ten minutes.
// Smoke, fire and dust are films of 64 pictures out of a fluid simulation (art/vfx.py): shade, heat, glow of the fire inside, opacity.
// shortcut: smoke still meets walls with a visible edge, read the depth buffer on High if that bothers anyone.
#include "lit.gdshaderinc"
uniform sampler2DArray books : filter_linear_mipmap;
uniform sampler2D spark_tex : source_color, filter_linear_mipmap;
uniform sampler2D glow_tex : source_color, filter_linear_mipmap;
uniform float now = 0.0;
varying flat vec4 film; // layer, first picture, second picture, mix
varying flat float kind;
varying float age;
varying float above; // height over the floor

const float DUST = 0.0, FIRE = 1.0, FLASH = 2.0, SPARK = 3.0, BLOOD = 4.0, GLOW = 5.0, JET = 6.0, FLARE = 7.0, FLAME = 8.0, STEAM = 9.0, RING = 10.0;

bool is(float k) {
	return abs(kind - k) < 0.5;
}

void vertex() {
	float t = now - INSTANCE_CUSTOM.x * 4.0 - INSTANCE_CUSTOM.y;
	float k = t / max(INSTANCE_CUSTOM.z, 0.001);
	kind = floor(INSTANCE_CUSTOM.w);
	float seed = (INSTANCE_CUSTOM.w - kind) * 1.0526;
	age = k;
	vec3 v0 = MODEL_MATRIX[0].xyz;
	vec3 q = MODEL_MATRIX[1].xyz;
	vec3 s = MODEL_MATRIX[2].xyz;
	float drag = max(q.y, 0.001);
	float decay = exp(-drag * t);
	vec3 p = MODEL_MATRIX[3].xyz + v0 * (1.0 - decay) / drag - vec3(0.0, 0.5 * q.x * t * t, 0.0);
	vec3 v = v0 * decay - vec3(0.0, q.x * t, 0.0);
	float size = mix(s.x, s.y, sqrt(clamp(k, 0.0, 1.0)));
	vec3 x;
	vec3 y;
	vec3 look = normalize(p - CAMERA_POSITION_WORLD);
	if (is(JET)) { // stands on the surface it was knocked out of and points away from it
		p = MODEL_MATRIX[3].xyz;
		vec3 d = normalize(v0 + vec3(0.00001));
		vec3 e = d - look * dot(d, look);
		float l = length(e);
		y = e / max(l, 0.001) * size * 0.5 * max(l, 0.6);
		x = normalize(cross(y, look)) * size * 0.5 * (seed > 0.5 ? 1.0 : -1.0);
		p += y * 0.97;
	} else if (is(FLARE)) { // fire along the barrel
		p = MODEL_MATRIX[3].xyz;
		x = normalize(v0 + vec3(0.00001)) * size * 0.5;
		y = normalize(cross(x, look) + vec3(0.00001)) * size * 0.5 * (seed > 0.5 ? 1.0 : -1.0);
		p += x * 0.90;
	} else if (is(FLAME) || is(STEAM)) { // upright, bends with the wind
		vec3 r = normalize(cross(vec3(0.0, 1.0, 0.0), look) + vec3(0.00001));
		x = r * size * 0.5 * (seed > 0.5 ? 1.0 : -1.0);
		y = vec3(0.0, size * 0.5, 0.0) + v0 * (is(STEAM) ? 1.0 : 0.0) * (VERTEX.y + 0.5) * size * 0.5;
		p = MODEL_MATRIX[3].xyz + vec3(0.0, size * 0.46, 0.0);
	} else if (is(RING)) { // flat on the ground
		vec3 n = normalize(v0 + vec3(0.0, 0.00001, 0.0));
		x = normalize(cross(n, vec3(0.31, 0.2, 0.93))) * size * 0.5;
		y = normalize(cross(n, x)) * size * 0.5;
		p = MODEL_MATRIX[3].xyz;
	} else if (s.z > 0.0) {
		vec3 d = normalize(v + vec3(0.0001));
		x = d * (size * 0.5 + length(v) * s.z);
		y = normalize(cross(d, look) + vec3(0.00001)) * size * 0.5;
	} else {
		float a = q.z * t + (is(DUST) || is(FIRE) ? (fract(seed * 7.3) - 0.5) * 0.9 : seed * 50.0); // light falls from above: no somersaults
		vec3 r = INV_VIEW_MATRIX[0].xyz * (seed > 0.5 ? 1.0 : -1.0);
		vec3 u = INV_VIEW_MATRIX[1].xyz;
		x = (r * cos(a) + u * sin(a)) * size * 0.5;
		y = (u * cos(a) - r * sin(a)) * size * 0.5;
	}
	// which pictures
	float f = k * 63.0;
	film = vec4(0.0, 0.0, 0.0, 0.0);
	if (is(DUST)) {
		f = mix(4.0, 62.0, pow(clamp(k, 0.0, 1.0), 0.75));
	} else if (is(FIRE)) {
		film.x = 1.0;
		f = pow(clamp(k, 0.0, 1.0), 0.85) * 62.0 + 0.5;
	} else if (is(JET)) {
		film.x = 2.0;
		f = mix(2.0, 62.0, pow(clamp(k, 0.0, 1.0), 0.7));
	} else if (is(FLAME) || is(STEAM)) {
		film.x = is(FLAME) ? 3.0 : 4.0;
		f = mod(t * (is(FLAME) ? 30.0 : 17.0) + seed * 64.0, 64.0);
	} else if (is(FLASH) || is(FLARE)) {
		film.x = 5.0;
		f = floor(seed * 3.999) * 8.0 + min(floor(k * 4.0), 3.0) + (is(FLASH) ? 4.0 : 0.0);
	} else if (is(BLOOD)) {
		film.x = 5.0;
		f = 32.0 + floor(seed * 3.999) * 8.0 + min(k * 7.0, 6.99);
	}
	film.y = floor(f);
	film.z = mod(film.y + 1.0, 64.0);
	film.w = is(FLASH) || is(FLARE) ? 0.0 : fract(f);
	above = s.z < -0.5 ? (p + x * VERTEX.x * 2.0 + y * VERTEX.y * 2.0).y + s.z + 1000.0 : 9.0;
	bool on = k >= 0.0 && k < 1.0;
	POSITION = on ? PROJECTION_MATRIX * (VIEW_MATRIX * vec4(p + x * VERTEX.x * 2.0 + y * VERTEX.y * 2.0, 1.0)) : vec4(2.0, 2.0, 2.0, 1.0);
}

vec4 book(vec2 uv) {
	vec2 a = vec2(mod(film.y, 8.0), floor(film.y / 8.0));
	vec2 b = vec2(mod(film.z, 8.0), floor(film.z / 8.0));
	return mix(texture(books, vec3((uv + a) * 0.125, film.x)), texture(books, vec3((uv + b) * 0.125, film.x)), film.w);
}

vec3 burning(float h) {
	return mix(vec3(1.0, 0.15, 0.012), vec3(1.0, 0.60, 0.22), h) * h * h;
}

void fragment() {
	float out_ = 1.0 - age;
	vec3 c; // what is added, already weighted
	vec3 body = vec3(0.0); // colour of what covers the picture by a
	float a;
	if (is(SPARK)) { // spark, tracer
		c = texture(spark_tex, UV).r * COLOR.rgb * COLOR.a * (0.35 + out_);
		a = 0.0;
	} else if (is(GLOW)) {
		c = texture(glow_tex, UV).rgb * COLOR.rgb * COLOR.a * out_ * out_;
		a = 0.0;
	} else if (is(RING)) { // a ripple, or the front of a blast that runs over the ground
		float r = length(UV * 2.0 - 1.0);
		float w = mix(0.30, 0.12, age);
		float e = smoothstep(1.0 - w, 1.0 - w * 0.35, r) * smoothstep(1.0, 1.0 - w * 0.35, r);
		a = e * COLOR.a * out_;
		body = COLOR.rgb;
		c = vec3(0.0);
	} else {
		vec4 t = book(clamp(UV, 0.004, 0.996));
		if (is(FIRE)) {
			a = t.a * COLOR.a * smoothstep(0.0, 0.18, out_);
			a *= smoothstep(0.0, 0.6, above);
			body = COLOR.rgb * (0.25 + 1.0 * t.r) + vec3(1.0, 0.30, 0.06) * t.b * t.b * 1.5;
			c = burning(t.g) * 6.0 * (0.25 + 0.75 * out_);
		} else if (is(FLAME)) {
			float e = smoothstep(0.0, 0.08, age) * smoothstep(0.0, 0.25, out_);
			a = t.a * 0.5 * COLOR.a * e;
			body = vec3(0.02);
			c = burning(t.g) * 5.0 * COLOR.rgb * e;
		} else if (is(FLASH) || is(FLARE)) {
			c = mix(vec3(1.0, 0.55, 0.22), vec3(1.0, 0.92, 0.78), t.g) * t.g * t.g * COLOR.rgb * COLOR.a * 9.0;
			a = 0.0;
		} else if (is(BLOOD)) {
			a = t.a * COLOR.a * smoothstep(0.0, 0.3, out_);
			body = t.rgb * t.rgb * COLOR.rgb;
			c = vec3(0.0);
		} else { // dust, smoke, steam
			float e = is(STEAM) ? smoothstep(0.0, 0.2, age) * smoothstep(0.0, 0.3, out_) : smoothstep(0.0, 0.35, out_) * smoothstep(0.0, 0.03, age);
			a = t.a * COLOR.a * e * smoothstep(0.0, 0.6, above);
			body = COLOR.rgb * (0.30 + 0.98 * t.r);
			c = vec3(0.0);
		}
		c = shown(c);
	}
	ALBEDO = shown(body) * a + c; // encoded one by one: Compatibility blends encoded colours
	ALPHA = clamp(a, 0.0, 1.0);
}
