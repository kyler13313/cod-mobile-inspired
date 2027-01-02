shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, specular_schlick_ggx;
// Window panes: reflections of the room or sky, a film of dirt towards the edges, rain streaks outside.
#include "lit.gdshaderinc"
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform float gain = 1.0;
uniform float wet = 0.0;
uniform int quality = 2;
varying vec3 v_light;
varying float dirt;

void vertex() {
	v_light = CUSTOM1.rgb * gain;
	dirt = float(uint(CUSTOM0.x) >> 16u) / 255.0; // packed by tools/build_map.gd
}

void fragment() {
	float n = texture(noise, UV * 0.35).r;
	float film = dirt * (0.06 + 0.30 * smoothstep(0.35, 0.95, n));
	vec3 nrm = NORMAL;
	if (wet > 0.0 && quality > 0) {
		// slow beads running down
		vec2 p = UV * vec2(9.0, 2.2);
		float col = floor(p.x);
		float r = fract(sin(col * 91.7) * 4375.5);
		float y = fract(p.y * (0.6 + r) - TIME * 0.05 * (0.4 + r) + r * 7.0);
		float bead = smoothstep(0.34, 0.0, abs(fract(p.x) - 0.5)) * smoothstep(0.10, 0.0, abs(y - 0.5)) * step(0.55, r) * wet * COLOR.a;
		nrm = normalize(nrm + TANGENT * (fract(p.x) - 0.5) * bead * 2.0);
		film += bead * 0.25;
	}
	float f = pow(1.0 - clamp(abs(dot(nrm, VIEW)), 0.0, 1.0), 4.0);
	ALBEDO = shown(COLOR.rgb * 0.5);
	ROUGHNESS = mix(0.05, 0.35, film);
	SPECULAR = 0.6;
	NORMAL = nrm;
	IRRADIANCE = vec4(v_light, 1.0);
	ALPHA = clamp(film + 0.10 + 0.55 * f, 0.0, 0.9);
}
