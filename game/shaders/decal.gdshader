shader_type spatial;
render_mode blend_mix, depth_draw_never, specular_disabled, shadows_disabled;
// Signs, stains and screens, laid a few millimetres above the surface. COLOR.rgb tint, COLOR.a exposure to rain,
// CUSTOM0 emission and opacity (packed by tools/build_map.gd), CUSTOM1 baked light.
#include "lit.gdshaderinc"
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic;
uniform float gain = 1.0;
uniform float wet = 0.0;
uniform vec3 moon_dir = vec3(0.0, 1.0, 0.0); // the moon without its real light, on the Low preset
uniform vec3 moon = vec3(0.0);
varying vec3 v_light;
varying vec3 v_look; // opacity, emission, rain

void vertex() {
	v_light = CUSTOM1.rgb * gain + moon * max(dot(mat3(MODEL_MATRIX) * NORMAL, moon_dir), 0.0) * COLOR.a * COLOR.a;
	uint pack = uint(CUSTOM0.x);
	float glow = float(pack >> 8u & 255u) / 255.0;
	v_look = vec3(float(pack >> 16u) / 255.0, glow * glow * 40.0, COLOR.a);
	vec3 v = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	// pulled towards the eye so that it never flickers into the wall behind it
	POSITION = PROJECTION_MATRIX * vec4(v * (1.0 - 0.0035), 1.0);
}

void fragment() {
	vec4 c = texture(atlas, UV);
	c.rgb = from_srgb(c.rgb);
	ALBEDO = shown(c.rgb * COLOR.rgb * (1.0 - 0.35 * wet * v_look.z));
	ALPHA = c.a * v_look.x;
	ROUGHNESS = 0.9;
	IRRADIANCE = vec4(v_light, 1.0);
	EMISSION = shown(c.rgb * v_look.y);
}
