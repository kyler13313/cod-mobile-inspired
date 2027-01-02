// Everything that moves: soldiers, infected, weapons, grenades. Lit by the probe grid at its position plus real-time lights.

#include "lit.gdshaderinc"

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic; // alpha: where camouflage may go (weapons)
uniform sampler2D orm_tex : hint_default_white, filter_linear_mipmap;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic;
instance uniform vec4 sh_r = vec4(0.0, 0.1, 0.0, 0.25);
instance uniform vec4 sh_g = vec4(0.0, 0.1, 0.0, 0.25);
instance uniform vec4 sh_b = vec4(0.0, 0.1, 0.0, 0.25);
#ifdef CAMO
uniform sampler2D camo_tex : hint_default_black, filter_linear_mipmap, repeat_enable;
uniform vec3 camo_a : source_color = vec3(0.1);
uniform vec3 camo_b : source_color = vec3(0.2);
uniform vec3 camo_c : source_color = vec3(0.3);
uniform float camo_scale = 0.0;
uniform float camo_metal = 0.0;
varying vec3 m_pos;
varying vec3 m_nrm;
#endif
#ifdef FLESH
instance uniform float ember = 1.0; // glow of eyes and veins
uniform sampler2D glow_tex : source_color, hint_default_black, filter_linear_mipmap;
#endif
#ifdef VIEWMODEL
uniform float view_fov = 0.0;
uniform float wetness = 0.0;
#endif

void vertex() {
#ifdef CAMO
	m_pos = VERTEX;
	m_nrm = abs(NORMAL);
#endif
#ifdef VIEWMODEL
	// own field of view and a squeezed depth range: hands never poke through walls and keep their size when the world zooms
	if (view_fov > 0.0) {
		float s = 1.0 / tan(radians(view_fov) * 0.5);
		float k = PROJECTION_MATRIX[1][1] < 0.0 ? -s : s;
		PROJECTION_MATRIX[0][0] *= k / PROJECTION_MATRIX[1][1];
		PROJECTION_MATRIX[1][1] = k;
	}
	Z_CLIP_SCALE = 0.3;
#endif
}

void fragment() {
	vec4 a = texture(albedo_tex, UV);
	vec3 orm = texture(orm_tex, UV).rgb;
	vec2 nxy = texture(normal_tex, UV).rg * 2.0 - 1.0;
	vec3 albedo = from_srgb(a.rgb);
	float rough = orm.g;
	float metallic = orm.b;
#ifdef CAMO
	if (camo_scale > 0.0) {
		vec2 p = m_nrm.x > max(m_nrm.y, m_nrm.z) ? m_pos.zy : (m_nrm.y > m_nrm.z ? m_pos.xz : m_pos.xy);
		float c = texture(camo_tex, p * camo_scale).r;
		vec3 paint = from_srgb(c < 0.38 ? camo_a : (c < 0.62 ? camo_b : camo_c));
		// worn edges keep their bare metal because the mask fades there
		albedo = mix(albedo, paint * (0.55 + 0.45 * orm.r), a.a);
		rough = mix(rough, mix(0.58, 0.28, camo_metal), a.a * 0.8);
		metallic = mix(metallic, camo_metal, a.a);
	}
#endif
#ifdef VIEWMODEL
	rough = mix(rough, rough * 0.55, wetness);
#endif
	vec3 n_ts = vec3(nxy, sqrt(max(1.0 - dot(nxy, nxy), 0.04)));
	vec3 nv = normalize(TANGENT * n_ts.x + BINORMAL * n_ts.y + NORMAL * n_ts.z);
	vec3 nw = (INV_VIEW_MATRIX * vec4(nv, 0.0)).xyz;
	vec3 v = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz;
	ALBEDO = shown(albedo);
	ROUGHNESS = rough;
	METALLIC = metallic;
	AO = orm.r;
	AO_LIGHT_AFFECT = 0.5;
	NORMAL = nv;
	IRRADIANCE = vec4(probe(sh_r, sh_g, sh_b, nw), 1.0);
	vec3 l1 = sh_r.xyz * 0.3 + sh_g.xyz * 0.59 + sh_b.xyz * 0.11;
	float k = length(l1);
	vec3 shine = vec3(0.0);
	if (k > 0.0001) {
		vec3 l = l1 / k;
		vec3 from = probe(sh_r, sh_g, sh_b, l);
		shine = highlight(nw, v, l, max(rough, 0.2), f0_of(albedo, metallic)) * from * orm.r;
	}
#ifdef FLESH
	shine += from_srgb(texture(glow_tex, UV).rgb) * ember;
#endif
	EMISSION = shown(shine);
}
