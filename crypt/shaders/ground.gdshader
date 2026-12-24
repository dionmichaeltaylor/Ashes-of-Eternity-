shader_type spatial;
render_mode ambient_light_disabled, cull_back;
// Open ground: grass, trodden mud, turned soil and standing water, mixed by a painted map and by how high each one sits.
#include "res://shaders/baked.gdshaderinc"
uniform sampler2D mask_tex : filter_linear_mipmap, repeat_disable;
uniform vec4 mask_rect;
uniform sampler2D grass_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grass_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D mud_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D mud_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D moss_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D moon_map : filter_linear, repeat_disable;
uniform sampler2D fire_map : filter_linear, repeat_disable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 grass_tint = vec3(1.0);
uniform vec3 mud_tint = vec3(1.0);
uniform vec3 sky = vec3(0.6, 0.4, 0.42);
uniform float forest = 0.0;
varying vec3 wpos; varying vec3 shade;
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 p = wpos.xz; vec3 k = texture(mask_tex, (p - mask_rect.xy) / mask_rect.zw).rgb; vec3 big = texture(noise_tex, p * 0.031).rgb, mid = texture(noise_tex, p * 0.17).rgb;
	vec3 g1 = texture(grass_tex, p * 0.36).rgb, g2 = texture(moss_tex, p * 0.21 + 0.3).rgb, m1 = texture(mud_tex, p * 0.42).rgb;
	vec3 g3 = texture(grass_tex, p.yx * 0.113 + 0.4).rgb; g1 = g1 * (0.45 + 1.7 * g3.g); g1 = mix(vec3(dot(g1, vec3(0.3, 0.55, 0.15))), g1, 0.72);
	vec3 gr = mix(g1, g2, smoothstep(0.35, 0.65, big.g * 0.6 + mid.r * 0.4)) * grass_tint * (0.55 + 0.9 * big.b);
	float hm = m1.g + mid.g * 0.25, hg = g1.g * 0.8 + mid.b * 0.25; float w = clamp((k.r * 1.5 - 0.35 + (hm - hg) * 0.55) * 2.2, 0.0, 1.0);
	vec3 mud = m1 * mud_tint * (0.55 + 0.75 * big.r); float rut = k.r * (1.0 - smoothstep(0.42, 0.58, mid.r));
	mud *= 1.0 - 0.42 * rut; vec3 a = mix(gr, mud, w); float till = k.g * (1.0 - k.r); a = mix(a, mix(mud * 0.8, gr * vec3(0.9, 0.72, 0.5), forest), till * 0.8);
	float pud = smoothstep(0.50, 0.72, k.b * 1.10 - m1.g * 0.75 + (mid.g - 0.5) * 0.75 + (texture(noise_tex, p * 0.55).b - 0.5) * 0.35) * w; float damp = w * (0.45 + 0.55 * k.b);
	vec3 nm = mix(texture(grass_n, p * 0.36).xyz, texture(mud_n, p * 0.42).xyz, w) * 2.0 - 1.0; nm.xy *= mix(1.7, 2.1, w) * (1.0 - 0.97 * pud);
	vec3 wg = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz); vec3 wn = normalize(wg + vec3(nm.x, 0.0, -nm.y) * 0.8); if (pud > 0.5) wn = normalize(vec3(sin(p.x * 9.0 + TIME * 1.4) * 0.012, 1.0, cos(p.y * 11.0 + TIME * 1.1) * 0.012)); NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);
	vec3 wv = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz;
	vec3 m = moons(texture(moon_map, UV2).rgb), f = fires(texture(fire_map, UV2).rgb, wpos.xz) * (0.92 + 0.08 * sin(TIME * 9.0 + wpos.x));
	vec3 fd = normalize(COLOR.gba * 2.0 - 1.0 + 1e-4);
	m *= clamp((max(dot(wn, sun_dir), 0.0) + 0.30) / (max(dot(wg, sun_dir), 0.0) + 0.30), 0.35, 2.1); f *= clamp((max(dot(wn, fd), 0.0) + 0.25) / (max(dot(wg, fd), 0.0) + 0.25), 0.30, 2.4);
	a *= COLOR.r * 1.3 * (1.0 - 0.35 * damp); a = mix(a, a * 0.22 + vec3(0.010, 0.008, 0.006), pud * 0.90); shade = m * 0.80 + f * 0.30;
	vec3 r = reflect(-wv, wn); float fr = 0.04 + 0.96 * pow(1.0 - max(dot(wv, wn), 0.0), 4.0); vec3 cloud = sky * (0.55 + 0.9 * texture(noise_tex, r.xz * 0.35 + p * 0.02).g) * mix(vec3(1.0), moon_k, 0.35) * (0.5 + 0.9 * smoothstep(0.3, 0.7, texture(noise_tex, r.xz * 0.12 + p * 0.09).b));
	float ss = pow(max(dot(r, sun_dir), 0.0), mix(18.0, 260.0, pud)); float sf = pow(max(dot(r, fd), 0.0), mix(14.0, 60.0, pud));
	ALBEDO = a; ROUGHNESS = mix(0.95, 0.10, max(pud, damp * 0.45)); SPECULAR = 0.3 + 0.4 * pud;
	EMISSION = a * (m + f) + (mix(vec3(dot(cloud, vec3(0.33))), cloud, 0.45) * (0.030 + 0.80 * fr) + m * ss * 1.2 + f * sf * 1.0) * pud + (m * ss * 0.35 + f * sf * 0.25) * damp * (1.0 - pud);
}
void light() {
	if (LIGHT_IS_DIRECTIONAL) { DIFFUSE_LIGHT -= (1.0 - ATTENUATION) * shade * 0.72; }
	else { float nl = clamp(dot(NORMAL, LIGHT), 0.0, 1.0); DIFFUSE_LIGHT += nl * ATTENUATION * LIGHT_COLOR * 0.3183; float s = pow(max(dot(NORMAL, normalize(LIGHT + VIEW)), 0.0), mix(12.0, 180.0, 1.0 - ROUGHNESS)); SPECULAR_LIGHT += s * nl * ATTENUATION * LIGHT_COLOR * (1.0 - ROUGHNESS) * 0.10; }
}
