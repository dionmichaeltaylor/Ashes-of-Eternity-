shader_type spatial;
render_mode ambient_light_disabled;
#include "res://shaders/baked.gdshaderinc"
// Blackened steel, silver edges, torn cloth, and the void inside. UV2.x says which.
uniform sampler2D rock_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cloth_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D probe_moon : filter_linear, repeat_disable;
uniform sampler2D probe_fire : filter_linear, repeat_disable;
uniform sampler2D probe_dir : filter_linear, repeat_disable;
uniform vec3 magic = vec3(0.42, 0.10, 1.0);
instance uniform vec4 mood : source_color = vec4(1.0, 1.0, 1.0, 0.0);
instance uniform float pulse = 0.0; // how hard the void is beating
varying vec3 wpos;
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	int id = int(floor(UV2.x * 8.0)); float wear = COLOR.r, ao = COLOR.g, gl = COLOR.b * COLOR.b * 9.0;
	vec2 q = clamp((wpos.xz - probe_rect.xy) / probe_rect.zw, 0.01, 0.99); vec3 m = texture(probe_moon, q).rgb; m = moons(m); vec3 f = fires(texture(probe_fire, q).rgb, wpos.xz) * (0.92 + 0.08 * sin(TIME * 9.0 + wpos.x)); vec3 fd = normalize(texture(probe_dir, q).rgb * 2.0 - 1.0 + 1e-4);
	bool cloth = id == 2 || id == 5; vec3 nm = (cloth ? texture(cloth_n, UV * 3.0).xyz : texture(rock_n, UV * 2.4).xyz) * 2.0 - 1.0; nm.xy *= cloth ? 0.9 : 0.62; vec3 n = normalize(TANGENT * nm.x + BINORMAL * nm.y + normalize(NORMAL) * nm.z); if (id == 3) n = normalize(NORMAL);
	vec3 wn = (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz, wv = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz; float nv = clamp(dot(n, VIEW), 0.0, 1.0), fr = pow(1.0 - nv, 4.0); vec3 vio = mix(magic, vec3(0.42, 0.10, 1.0), 0.75);
	if (id == 3 && gl < 4.0) { // looking into it: stars and slow violet cloud, deeper than the chest could be
		vec3 vp = VERTEX; vec2 s = (vp.xy - (VIEW_MATRIX * vec4(NODE_POSITION_WORLD, 1.0)).xy) * 1.4 + n.xy * 0.35; float a = texture(noise_tex, s * 0.55 + vec2(TIME * 0.012, -TIME * 0.02)).r, b = texture(noise_tex, s * 1.3 - vec2(TIME * 0.02, TIME * 0.05)).g; float c = smoothstep(0.42, 0.85, a * 0.6 + b * 0.5); float st = smoothstep(0.965, 0.99, texture(noise_tex, s * 5.0).b) * (0.5 + 0.5 * sin(TIME * 3.0 + s.x * 50.0));
		ALBEDO = vec3(0.0); ROUGHNESS = 1.0; SPECULAR = 0.0; EMISSION = (vec3(0.05, 0.008, 0.16) + mix(vec3(0.20, 0.03, 0.75), vec3(0.75, 0.40, 1.0), c) * c * c * 2.2) * (0.9 + 1.8 * pulse) + vec3(0.8, 0.75, 1.0) * st * 1.6;
	} else if (id == 3) { ALBEDO = vec3(0.0); EMISSION = vec3(0.58, 0.26, 1.0) * gl * (0.75 + 0.8 * pulse); }
	else if (cloth) {
		vec3 a = (id == 5 ? vec3(0.062, 0.0050, 0.0062) : vec3(0.020, 0.017, 0.021)) * (0.55 + 0.9 * texture(noise_tex, UV * 1.7).r) * mood.rgb; float wrap = clamp(dot(wn, fd) * 0.7 + 0.3, 0.0, 1.0);
		ALBEDO = a; ROUGHNESS = 0.92; SPECULAR = 0.25; EMISSION = a * (m * (0.45 + 0.5 * max(wn.y, 0.0)) + f * (0.25 + 1.3 * wrap * wrap) + 0.05) * 3.6 * ao + fr * (m * 0.03 + f * 0.05) * ao;
	} else {
		float t = texture(rock_tex, UV * 2.4).g, t2 = texture(noise_tex, UV * vec2(9.0, 1.6)).r; float w = smoothstep(0.62, 1.10, wear + (t - 0.35) * 1.1 + (t2 - 0.5) * 0.35); vec3 base = id == 1 ? vec3(0.23, 0.195, 0.165) : id == 4 ? vec3(0.030, 0.029, 0.033) : vec3(0.034, 0.033, 0.039) * (0.55 + 1.0 * t); base = mix(base, vec3(0.27, 0.262, 0.262), w * (id == 4 ? 0.2 : 0.70)) * mood.rgb;
		float ro = clamp(mix(0.62, 0.40, w) + (t - 0.4) * 0.9 + (t2 - 0.5) * 0.25, 0.30, 0.95); vec3 r = reflect(-wv, wn); float sh = mix(26.0, 5.0, ro);
		vec3 e = vec3(0.045, 0.045, 0.055) + m * (0.30 + 1.9 * pow(max(r.y, 0.0), 2.0)) + f * (0.30 + 3.4 * pow(max(dot(r, fd), 0.0), sh * 0.5)) + vec3(0.20, 0.20, 0.225) * pow(max(dot(r, normalize(vec3(-0.45, 0.80, 0.42))), 0.0), sh) + vec3(0.12, 0.07, 0.20) * pow(max(dot(r, normalize(vec3(0.75, 0.25, -0.60))), 0.0), 4.0) * 0.55;
		ALBEDO = base; METALLIC = 0.65; ROUGHNESS = ro; SPECULAR = 0.6; EMISSION = (base * e * 3.4 + e * fr * 0.04) * ao * mix(0.45, 1.0, smoothstep(0.0, 0.9, wpos.y - NODE_POSITION_WORLD.y)) + vio * gl * (0.55 + 1.1 * pulse) + magic * pulse * fr * 0.16;
	}
	EMISSION += vec3(0.30, 0.36, 0.52) * pow(1.0 - nv, 3.0) * smoothstep(-0.1, 0.7, wn.y) * (id == 3 ? 0.0 : cloth ? 0.015 : 0.055) * ao; // a cold edge of light, so he stands out from the dark
	EMISSION += (ALBEDO + 0.02) * vec3(1.0, 0.55, 0.45) * mood.a * 0.6;
}
