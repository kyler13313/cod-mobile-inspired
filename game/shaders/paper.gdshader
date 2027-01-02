shader_type spatial;
render_mode blend_mix, depth_draw_opaque, specular_schlick_ggx;
// A sheet of paper with its own soft shadow: the page is UV 0..1, the rim around it is shade on whatever it lies on.
#include "lit.gdshaderinc"
uniform sampler2D page : source_color, filter_linear_mipmap_anisotropic;
instance uniform vec4 sh_r = vec4(0.0, 0.1, 0.0, 0.25);
instance uniform vec4 sh_g = vec4(0.0, 0.1, 0.0, 0.25);
instance uniform vec4 sh_b = vec4(0.0, 0.1, 0.0, 0.25);

void fragment() {
	vec2 off = max(max(-UV, UV - 1.0), vec2(0.0));
	float out_ = length(off) / 0.12;
	vec3 nw = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	ROUGHNESS = 0.85;
	SPECULAR = 0.2;
	if (out_ > 0.0) {
		ALBEDO = vec3(0.0);
		ALPHA = 0.5 * pow(clamp(1.0 - out_, 0.0, 1.0), 2.0);
	} else {
		ALBEDO = shown(from_srgb(texture(page, UV).rgb) * 0.92);
		ALPHA = 1.0;
		IRRADIANCE = vec4(probe(sh_r, sh_g, sh_b, nw), 1.0);
	}
}
