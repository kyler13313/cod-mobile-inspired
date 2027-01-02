shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled;
// Bullet holes, scorch marks and stains. INSTANCE_CUSTOM: atlas cell, birth, life, seconds to spread. Colour: light at that spot.
#include "lit.gdshaderinc"
uniform sampler2D atlas : source_color, filter_linear_mipmap;
uniform sampler2D blood_tex : source_color, filter_linear_mipmap;
uniform sampler2D scorch_tex : source_color, filter_linear_mipmap;
uniform float now = 0.0;
varying flat vec2 cell;
varying flat float fade;
varying flat float kind; // 0-3 bullet marks, 4-7 blood, 8 scorch

void vertex() {
	float f = INSTANCE_CUSTOM.x;
	kind = f;
	f = mod(f, 4.0);
	cell = vec2(mod(f, 2.0), floor(f * 0.5));
	fade = clamp((INSTANCE_CUSTOM.y + INSTANCE_CUSTOM.z - now) * 0.5, 0.0, 1.0);
	// birth is a 16-bit number too; for things that stay half a minute that does not show
	float grow = INSTANCE_CUSTOM.w > 0.0 ? mix(0.2, 1.0, sqrt(clamp((now - INSTANCE_CUSTOM.y) / INSTANCE_CUSTOM.w, 0.0, 1.0))) : 1.0;
	vec3 v = (MODELVIEW_MATRIX * vec4(VERTEX * grow, 1.0)).xyz;
	POSITION = fade > 0.0 ? PROJECTION_MATRIX * vec4(v * 0.995, 1.0) : vec4(2.0, 2.0, 2.0, 1.0);
}

void fragment() {
	vec2 uv = (clamp(UV, 0.004, 0.996) + cell) * 0.5;
	vec4 t = kind > 7.5 ? texture(scorch_tex, UV) : (kind > 3.5 ? texture(blood_tex, uv) : texture(atlas, uv));
	ALBEDO = shown(from_srgb(t.rgb) * COLOR.rgb);
	ALPHA = t.a * fade * COLOR.a;
}
