shader_type spatial;
render_mode ambient_light_disabled, cull_back;
#include "res://shaders/baked.gdshaderinc"
// Everything in the crypt. Its light was worked out ahead of time and is stored in two pictures: moonlight and firelight.
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D moon_map : filter_linear, repeat_disable;
uniform sampler2D fire_map : filter_linear, repeat_disable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 tint = vec3(1.0);
uniform float tex_mix = 1.0;
uniform float scale = 0.45;
uniform float bump = 1.0;
uniform float gloss = 0.15;
uniform float puddles = 0.0;
uniform float torn = 0.0;
uniform float glow_through = 0.0;
global uniform vec4 cut;
uniform float moss = 0.0;
uniform sampler2D moss_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float over = 1.5; // nothing below this height is ever cut away
uniform float dark = 0.0;
uniform float base_y = 0.0;
varying vec3 wpos;
varying vec3 shade;
float flick(vec3 p) { float a = p.x * 0.9 + p.z * 1.3; return 0.90 + 0.07 * sin(TIME * 9.0 + a) + 0.05 * sin(TIME * 23.0 + a * 2.7) + 0.05 * sin(TIME * 3.1 + a * 0.6); }
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	{ // whatever stands between you and the camera dissolves
		float l = length(cut.xyz); vec3 d = cut.xyz / l; float al = dot(VERTEX, d); float rr = length(VERTEX - d * al);
		float n = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
		float k = (1.0 - smoothstep(cut.w * 0.45, cut.w, rr)) * (1.0 - smoothstep(l - 2.4, l - 0.9, al)) * smoothstep(over - 0.5, over, wpos.y - base_y);
		if (n < k * 0.93) discard;
	}
	if (torn > 0.0) { float e = texture(noise_tex, UV * vec2(0.42, 0.50) + 0.13).r; float ed = abs(UV.x - 0.5) * 2.0; if (e < torn * (0.62 + 0.55 * ed * ed * ed)) discard; }
	vec2 uv = UV * scale;
	vec3 t = texture(albedo_tex, uv).rgb;
	vec3 big = texture(noise_tex, wpos.xz * 0.043 + wpos.y * 0.05).rgb; vec3 fine = texture(noise_tex, UV * 0.23 + wpos.yy * 0.07).rgb;
	float wear = COLOR.r * 1.3;
	vec3 a = mix(vec3(1.0), t * 2.1, tex_mix) * tint * wear * (0.70 + 0.62 * big.g) * (0.62 + 0.80 * fine.r); { float grime = smoothstep(0.42, 0.75, fine.g * 0.7 + big.r * 0.4) * 0.45; a = mix(a, a * vec3(0.42, 0.36, 0.30), grime); a = mix(vec3(dot(a, vec3(0.3, 0.55, 0.15))), a, 0.78); } // years of soot, rain and hands
	float pud = puddles * smoothstep(0.53, 0.66, texture(noise_tex, wpos.xz * 0.061 + 0.37).r) * smoothstep(0.55, 0.15, t.g);
	vec3 nm = texture(normal_tex, uv).xyz * 2.0 - 1.0; nm.xy *= bump * 1.25 * (1.0 - 0.9 * pud);
	vec3 gn = normalize(NORMAL); vec3 n = normalize(TANGENT * nm.x + BINORMAL * nm.y + gn * max(nm.z, 0.25)); NORMAL = n;
	vec3 wn = (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz, wg = (INV_VIEW_MATRIX * vec4(gn, 0.0)).xyz, wv = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz;
	vec3 m = texture(moon_map, UV2).rgb; m = moons(m); vec3 f = fires(texture(fire_map, UV2).rgb, wpos.xz) * flick(wpos);
	vec3 fd = normalize(COLOR.gba * 2.0 - 1.0 + 1e-4);
	m *= clamp((max(dot(wn, sun_dir), 0.0) + 0.30) / (max(dot(wg, sun_dir), 0.0) + 0.30), 0.35, 2.1);
	f *= clamp((max(dot(wn, fd), 0.0) + 0.25) / (max(dot(wg, fd), 0.0) + 0.25), 0.30, 2.4);
	if (moss > 0.0) { float k = smoothstep(0.35, 0.75, wg.y * 0.75 + (big.r - 0.5) * 1.5 + (t.g - 0.4) * 0.6) * moss; a = mix(a, texture(moss_tex, wpos.xz * 0.45).rgb * vec3(0.62, 0.70, 0.42) * (0.6 + 0.8 * big.g), k); }
	float g = clamp(gloss + pud * 0.85 + (t.g - 0.4) * 0.25 * gloss, 0.0, 1.0); float p = mix(14.0, 220.0, g * g);
	float sf = pow(max(dot(wn, normalize(fd + wv)), 0.0), p), sm = pow(max(dot(wn, normalize(sun_dir + wv)), 0.0), p);
	a *= 1.0 - 0.55 * pud; shade = m * 0.80 + f * 0.30;
	ALBEDO = a; ROUGHNESS = mix(0.92, 0.12, g); SPECULAR = 0.35 + 0.4 * pud;
	EMISSION = (a * (m + f) + (f * sf + m * sm * 0.45) * g * (0.35 + p * 0.012) + a * f * glow_through) * (1.0 - dark);
}
void light() {
	if (LIGHT_IS_DIRECTIONAL) { DIFFUSE_LIGHT -= (1.0 - ATTENUATION) * shade * 0.72; }
	else {
		float nl = clamp(dot(NORMAL, LIGHT), 0.0, 1.0); DIFFUSE_LIGHT += nl * ATTENUATION * LIGHT_COLOR * 0.3183;
		float s = pow(max(dot(NORMAL, normalize(LIGHT + VIEW)), 0.0), mix(12.0, 180.0, 1.0 - ROUGHNESS)); SPECULAR_LIGHT += s * nl * ATTENUATION * LIGHT_COLOR * (1.0 - ROUGHNESS) * 0.8;
	}
}
