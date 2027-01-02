shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Every spark, puff and tracer of the game in one draw call. The flight path is computed here from the start values,
// so a live particle costs the CPU nothing. Instance data is not a transform:
//   column 0: velocity      column 1: gravity, drag, spin      column 2: first size, last size, stretch along the path
//   column 3: start         INSTANCE_CUSTOM: birth, life, kind, seed      COLOR: tint and opacity
#include "lit.gdshaderinc"
uniform sampler2D smoke_tex : source_color, filter_linear_mipmap;
uniform sampler2D fire_tex : source_color, filter_linear_mipmap;
uniform sampler2D flash_tex : source_color, filter_linear_mipmap;
uniform sampler2D blood_tex : source_color, filter_linear_mipmap;
uniform sampler2D spark_tex : source_color, filter_linear_mipmap;
uniform sampler2D glow_tex : source_color, filter_linear_mipmap;
uniform float now = 0.0;
varying flat vec2 cell;
varying flat float kind;
varying float age;

void vertex() {
	float t = now - INSTANCE_CUSTOM.x;
	float k = t / max(INSTANCE_CUSTOM.y, 0.001);
	kind = floor(INSTANCE_CUSTOM.z + 0.5);
	age = k;
	float f = floor(INSTANCE_CUSTOM.w * 3.999);
	cell = vec2(mod(f, 2.0), floor(f * 0.5));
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
	if (s.z > 0.0) {
		vec3 d = normalize(v + vec3(0.0001));
		x = d * (size * 0.5 + length(v) * s.z);
		y = normalize(cross(d, p - CAMERA_POSITION_WORLD) + vec3(0.00001)) * size * 0.5;
	} else {
		float a = q.z * t + INSTANCE_CUSTOM.w * 50.0;
		vec3 r = INV_VIEW_MATRIX[0].xyz;
		vec3 u = INV_VIEW_MATRIX[1].xyz;
		x = (r * cos(a) + u * sin(a)) * size * 0.5;
		y = (u * cos(a) - r * sin(a)) * size * 0.5;
	}
	bool on = k >= 0.0 && k < 1.0;
	POSITION = on ? PROJECTION_MATRIX * (VIEW_MATRIX * vec4(p + x * VERTEX.x * 2.0 + y * VERTEX.y * 2.0, 1.0)) : vec4(2.0, 2.0, 2.0, 1.0);
}

void fragment() {
	vec2 uv = (UV + cell) * 0.5;
	vec3 c;
	float a;
	float out_ = 1.0 - age;
	if (kind < 0.5) { // smoke and dust
		vec4 t = texture(smoke_tex, uv);
		a = t.a * COLOR.a * out_ * smoothstep(0.0, 0.12, age);
		c = shown(from_srgb(t.rgb) * COLOR.rgb) * a;
	} else if (kind < 1.5) { // fire
		vec4 t = texture(fire_tex, uv);
		float burn = smoothstep(age * 1.1 - 0.25, age * 1.1 + 0.1, t.a);
		vec3 hot = from_srgb(t.rgb);
		c = shown(hot * hot * COLOR.rgb * burn * out_ * 5.0);
		a = t.a * burn * out_ * 0.55;
	} else if (kind < 2.5) { // muzzle flash
		vec4 t = texture(flash_tex, uv);
		c = shown(from_srgb(t.rgb) * t.a * COLOR.rgb * 7.0);
		a = 0.0;
	} else if (kind < 3.5) { // spark, tracer
		c = texture(spark_tex, UV).r * COLOR.rgb * COLOR.a * (0.35 + out_);
		a = 0.0;
	} else if (kind < 4.5) { // blood
		vec4 t = texture(blood_tex, uv);
		a = t.a * COLOR.a * out_;
		c = shown(from_srgb(t.rgb) * COLOR.rgb) * a;
	} else { // glow
		c = texture(glow_tex, UV).rgb * COLOR.rgb * COLOR.a * out_ * out_;
		a = 0.0;
	}
	ALBEDO = c;
	ALPHA = clamp(a, 0.0, 1.0);
}
