// Shared lighting. Lamps are baked in Blender as irradiance / pi plus a dominant direction, so surfaces still react to them
// through normal maps and highlights at run time, for two texture reads and no real-time lights.

// All our light is computed in linear values. The Compatibility renderer (phones without Vulkan) hands over source_color textures and
// colours undecoded and decodes ALBEDO and EMISSION itself, so there they are decoded on the way in and encoded on the way out.
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
vec3 from_srgb(vec3 c) {
	return c * (c * (c * 0.305306011 + 0.682171111) + 0.012522878);
}
vec3 shown(vec3 c) {
	return max(1.055 * pow(max(c, vec3(0.0)), vec3(0.416666667)) - 0.055, vec3(0.0));
}
#else
vec3 from_srgb(vec3 c) {
	return c;
}
vec3 shown(vec3 c) {
	return c;
}
#endif

// Highlight of one light. GGX with the cheap visibility term common on mobile. Result is multiplied by the light's irradiance / pi.
vec3 highlight(vec3 n, vec3 v, vec3 l, float rough, vec3 f0) {
	vec3 h = normalize(v + l);
	float nl = clamp(dot(n, l), 0.0, 1.0);
	float nh = clamp(dot(n, h), 0.0, 1.0);
	float lh = clamp(dot(l, h), 0.0, 1.0);
	float a = max(rough * rough, 0.0064);
	float d = nh * nh * (a * a - 1.0) + 1.00001;
	return f0 * nl * min(a * a / (d * d * max(0.1, lh * lh) * (a * 4.0 + 2.0)), 24.0);
}

// Baked light arriving on a surface, bent by its normal map. ratio: first-order light vector divided by its average.
vec3 bent(vec3 flat_light, vec3 ratio, vec3 n, vec3 n_flat) {
	return flat_light * clamp((1.0 + dot(ratio, n)) / max(1.0 + dot(ratio, n_flat), 0.3), 0.0, 2.6);
}

// First-order spherical harmonics from the probe grid, for everything that moves.
vec3 probe(vec4 r, vec4 g, vec4 b, vec3 n) {
	return max(vec3(dot(r.xyz, n) + r.w, dot(g.xyz, n) + g.w, dot(b.xyz, n) + b.w), vec3(0.0));
}

vec3 f0_of(vec3 albedo, float metallic) {
	return mix(vec3(0.04), albedo, metallic);
}
