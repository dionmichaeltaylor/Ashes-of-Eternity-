shader_type spatial;
render_mode ambient_light_disabled;
// Blackened steel, silver edges, torn cloth, and the void inside. UV2.x says which.
uniform sampler2D rock_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cloth_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D probe_moon : filter_linear, repeat_disable;
uniform sampler2D probe_fire : filter_linear, repeat_disable;
uniform sampler2D probe_dir : filter_linear, repeat_disable;
uniform vec4 bounds = vec4(-12.0, -10.0, 24.0, 19.0);
uniform vec3 magic = vec3(0.42, 0.10, 1.0);
instance uniform vec4 mood : source_color = vec4(1.0, 1.0, 1.0, 0.0);
instance uniform bool outdoor = false;
instance uniform float pulse = 0.0; // how hard the void is beating
varying vec3 wpos;
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	int id = int(floor(UV2.x * 8.0)); float wear = COLOR.r, ao = COLOR.g, gl = COLOR.b * COLOR.b * 9.0;
	vec2 q = clamp((wpos.xz - bounds.xy) / bounds.zw, 0.01, 0.99); vec3 m = texture(probe_moon, q).rgb; m *= m * 8.0; vec3 f = texture(probe_fire, q).rgb; f *= f * 8.0 * (0.92 + 0.08 * sin(TIME * 9.0 + wpos.x)); vec3 fd = normalize(texture(probe_dir, q).rgb * 2.0 - 1.0 + 1e-4);
	bool cloth = id == 2 || id == 5; vec3 nm = (cloth ? texture(cloth_n, UV * 3.0).xyz : texture(rock_n, UV * 2.4).xyz) * 2.0 - 1.0; // Forged plate is planar and faceted; geological relief must not create a rocky silhouette.
    nm.xy *= outdoor ? (cloth ? 0.42 : 0.13) : (cloth ? 0.9 : 0.62); vec3 n = normalize(TANGENT * nm.x + BINORMAL * nm.y + normalize(NORMAL) * nm.z); if (id == 3) n = normalize(NORMAL);
	vec3 wn = (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz, wv = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz; float nv = clamp(dot(n, VIEW), 0.0, 1.0), fr = pow(1.0 - nv, 4.0); vec3 vio = mix(magic, vec3(0.42, 0.10, 1.0), 0.75);
	if (id == 3 && gl < 4.0) { // looking into it: stars and slow violet cloud, deeper than the chest could be
		vec3 vp = VERTEX; vec2 s = (vp.xy - (VIEW_MATRIX * vec4(NODE_POSITION_WORLD, 1.0)).xy) * 1.4 + n.xy * 0.35; float a = texture(noise_tex, s * 0.55 + vec2(TIME * 0.012, -TIME * 0.02)).r, b = texture(noise_tex, s * 1.3 - vec2(TIME * 0.02, TIME * 0.05)).g; float c = smoothstep(0.42, 0.85, a * 0.6 + b * 0.5); float st = smoothstep(0.965, 0.99, texture(noise_tex, s * 5.0).b) * (0.5 + 0.5 * sin(TIME * 3.0 + s.x * 50.0));
		ALBEDO = vec3(0.0); ROUGHNESS = 1.0; SPECULAR = 0.0; EMISSION = (vec3(0.05, 0.008, 0.16) + mix(vec3(0.20, 0.03, 0.75), vec3(0.75, 0.40, 1.0), c) * c * c * 2.2) * (0.9 + 1.8 * pulse) + vec3(0.8, 0.75, 1.0) * st * 1.6;
	} else if (id == 3) { ALBEDO = vec3(0.0); EMISSION = vec3(0.58, 0.26, 1.0) * gl * (0.75 + 0.8 * pulse); }
	else if (cloth) {
		vec3 a = (id == 5 ? vec3(0.062, 0.0050, 0.0062) : vec3(0.020, 0.017, 0.021)) * (0.55 + 0.9 * texture(noise_tex, UV * 1.7).r) * mood.rgb; float wrap = clamp(dot(wn, fd) * 0.7 + 0.3, 0.0, 1.0);
		ALBEDO = a; ROUGHNESS = 0.92; SPECULAR = 0.25;
        if (outdoor) {
          // Worn charcoal fabric and muted red, with matte shaded folds.
          ALBEDO *= mix(0.55, 1.0, ao);
          EMISSION = a * (0.03 + 0.22 * max(wn.y, 0.0)) * ao;
        } else {
          EMISSION = a * (m * (0.45 + 0.5 * max(wn.y, 0.0)) + f * (0.25 + 1.3 * wrap * wrap) + 0.05) * 3.6 * ao + fr * (m * 0.03 + f * 0.05) * ao;
        }
	} else {
		float t = texture(rock_tex, UV * 2.4).g, t2 = texture(noise_tex, UV * vec2(9.0, 1.6)).r; float w = smoothstep(0.40, 0.95, wear + (t - 0.35) * 1.1 + (t2 - 0.5) * 0.35); vec3 base = id == 1 ? vec3(0.23, 0.195, 0.165) : id == 4 ? vec3(0.030, 0.029, 0.033) : vec3(0.034, 0.033, 0.039) * (0.55 + 1.0 * t); base = mix(base, vec3(0.42, 0.405, 0.41), w * (id == 4 ? 0.2 : 0.85)) * mood.rgb;
		float ro = clamp(mix(0.44, 0.24, w) + (t - 0.4) * 0.8, 0.16, 0.85); vec3 r = reflect(-wv, wn); float sh = mix(26.0, 5.0, ro);
		vec3 e = vec3(0.045, 0.045, 0.055) + m * (0.30 + 1.9 * pow(max(r.y, 0.0), 2.0)) + f * (0.30 + 3.4 * pow(max(dot(r, fd), 0.0), sh * 0.5)) + vec3(0.46, 0.46, 0.52) * pow(max(dot(r, normalize(vec3(-0.45, 0.80, 0.42))), 0.0), sh) + vec3(0.34, 0.16, 0.62) * pow(max(dot(r, normalize(vec3(0.75, 0.25, -0.60))), 0.0), 4.0) * 0.55;
        if (outdoor) {
            // Distinguish blackened steel, bright edge trim, and flexible mail.
            // Use fine grained forging variation; retain authored edge wear, but
            // don't let the coarse rock texture create random glowing patches.
            float fine = texture(noise_tex, UV * vec2(24.0, 3.0)).g;
            float edge = smoothstep(0.55, 0.94, wear + 0.08 * (fine - 0.5));
            vec3 metal_base = id == 1 ? vec3(0.29, 0.25, 0.21) : id == 4 ? vec3(0.032, 0.035, 0.042) : vec3(0.068, 0.075, 0.085);
            vec3 steel = mix(metal_base, vec3(0.38, 0.40, 0.43), edge * (id == 4 ? 0.07 : 0.72));
            steel *= (0.93 + 0.16 * fine) * mood.rgb;
            ALBEDO = steel * mix(0.54, 1.0, ao);
            METALLIC = id == 4 ? 0.40 : 0.87;
            ROUGHNESS = id == 4 ? 0.66 : mix(0.49, 0.29, edge) + 0.045 * (fine - 0.5);
            SPECULAR = 0.5;
            // A low intensity fake sky term is safe on mobile without requiring
            // another environment probe, and does not illuminate the underside.
            float skytop = max(r.y, 0.0);
            EMISSION = steel * (0.045 + 0.20 * skytop * skytop) * ao
                + vio * gl * (0.56 + 1.1 * pulse) + magic * pulse * fr * 0.10;
        } else {
		ALBEDO = base; METALLIC = 0.65; ROUGHNESS = ro; SPECULAR = 0.6; EMISSION = (base * e * 3.4 + e * fr * 0.10) * ao + vio * gl * (0.9 + 1.6 * pulse) * 1.5 + magic * pulse * fr * 0.16;
        }
	}
	EMISSION += (ALBEDO + 0.02) * vec3(1.0, 0.55, 0.45) * mood.a * 1.2;
}
