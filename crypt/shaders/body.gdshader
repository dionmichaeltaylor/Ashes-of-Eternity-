shader_type spatial;
render_mode ambient_light_disabled;
// People and creatures. Crypt probes are used only inside the crypt; the outdoor map uses its own lighting.
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D rough_tex : hint_default_white, filter_linear_mipmap;
uniform sampler2D probe_moon : filter_linear, repeat_disable;
uniform sampler2D probe_fire : filter_linear, repeat_disable;
uniform sampler2D probe_dir : filter_linear, repeat_disable;
uniform vec4 bounds = vec4(-12.0, -10.0, 24.0, 19.0);
uniform float lift = 3.8;
instance uniform vec4 mood : source_color = vec4(1.0, 1.0, 1.0, 0.0); // colour, and how hard it was just hit
instance uniform float burn = 0.0;
// Outdoor per-instance switch keeps the shared imported material cache intact.
instance uniform bool outdoor = false;
instance uniform float greyhaven_readability : hint_range(0.0, 1.7) = 0.0;
instance uniform float arrival_visibility = 1.0;
// Baked texture details should describe surface relief, not replace anatomical form.
uniform sampler2D emissive_tex : source_color, hint_default_black, filter_linear_mipmap;
instance uniform float frost = 0.0;
varying vec3 wpos;
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	// Staged alley entrances fade from actual moving silhouettes instead of
	// sudden mesh pop-in. Opaque depth rendering outside the short transition.
	if (arrival_visibility < 0.999) {
		float threshold = fract(52.9829189 * fract(dot(FRAGCOORD.xy,vec2(.06711056,.00583715))));
		if (threshold > arrival_visibility) discard;
	}
	vec2 q = clamp((wpos.xz - bounds.xy) / bounds.zw, 0.01, 0.99);
	vec3 a = texture(albedo_tex, UV).rgb * mood.rgb * (1.0 - 0.6 * burn); float ro = texture(rough_tex, UV).g;
	vec3 nm = texture(normal_tex, UV).xyz * 2.0 - 1.0;
	nm.xy *= outdoor ? 0.46 : 1.0;
	vec3 n = normalize(TANGENT * nm.x + BINORMAL * nm.y + normalize(NORMAL) * nm.z); NORMAL = n;
	vec3 wn = (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz, wv = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz;
	vec3 m = texture(probe_moon, q).rgb; m = m * m * 8.0; vec3 f = texture(probe_fire, q).rgb; f = f * f * 8.0; vec3 fd = normalize(texture(probe_dir, q).rgb * 2.0 - 1.0 + 1e-4);
	float fl = 0.92 + 0.08 * sin(TIME * 9.0 + wpos.x); float wrap = clamp(dot(wn, fd) * 0.68 + 0.32, 0.0, 1.0);
	float fr = pow(1.0 - clamp(dot(normalize(NORMAL), VIEW), 0.0, 1.0), 4.0); float g = clamp(1.0 - ro, 0.05, 0.9);
	vec3 amb = m * (0.40 + 0.45 * max(wn.y, 0.0)) + f * fl * (0.20 + 1.35 * wrap * wrap) + vec3(0.040, 0.040, 0.046);
	float s = pow(max(dot(wn, normalize(fd + wv)), 0.0), mix(10.0, 90.0, g));
	float ice = frost * smoothstep(0.15, 0.55, frost * 0.6 + a.g * 1.5 + wn.y * 0.25 + sin(wpos.y * 31.0 + wpos.x * 23.0) * 0.08); a = mix(a, vec3(0.075, 0.125, 0.165) + a * 0.35, ice * 0.85); ro = mix(ro, 0.12, ice);
	ALBEDO = a; ROUGHNESS = clamp(ro * 0.82, 0.18, 1.0); SPECULAR = 0.5;
	vec3 status_emission = ice * (vec3(0.10, 0.24, 0.36) * fr * 2.0 + vec3(0.012, 0.03, 0.045)) + (a + 0.015) * vec3(1.0, 0.72, 0.62) * mood.a * 1.6 + vec3(1.0, 0.24, 0.03) * burn * (0.05 + 0.75 * fr + 0.9 * smoothstep(0.62, 0.80, fract(sin(dot(floor(wpos * 26.0), vec3(12.9, 78.2, 37.7))) * 43758.5) * 0.35 + 0.5 * (0.5 + 0.5 * sin(wpos.y * 17.0 + wpos.x * 11.0 + TIME * 3.0)))) * (0.7 + 0.3 * sin(TIME * 21.0 + wpos.y * 9.0));
    if (outdoor) {
        // Strong overhead key comes from the outdoor DirectionalLight3D. Shaded
        // areas have only soft hemispherical fill; no clamped crypt gold spill.
        float hemi = mix(0.04, 0.20, smoothstep(-0.25, 0.85, wn.y));
        ALBEDO = a;
        ROUGHNESS = clamp(max(ro * 0.95, 0.42), 0.42, 1.0);
        SPECULAR = 0.38;
        EMISSION = a * hemi * vec3(0.86, 0.92, 1.0) + vec3(0.009, 0.012, 0.016) * fr * 0.25;
        // Low-intensity reflected-light surrogate on actual body materials:
        // preserves each albedo, no outline or status/VFX modification.
        EMISSION += a * (0.09 + 0.04 * max(wn.y,0.0)) * vec3(.98,.97,.94) * clamp(greyhaven_readability,0.0,1.0);
        // R3 diffuse broad reflected side light, albedo-scaled and bounded.
        // No luminous outline, constant emission, texture sample or extra pass.
        float r3 = clamp((greyhaven_readability-1.0)/.7,0.0,1.0);
        float side = smoothstep(-.25,.8,dot(wn,vec3(-.56,.78,.28)));
        EMISSION += a * (.06+.10*side) * vec3(.91,.96,1.0) * r3;
    } else {
        EMISSION = a * amb * lift + (f * fl * s * g * 1.5) + fr * (m * 0.22 + f * 0.30 + vec3(0.012, 0.014, 0.020));
    }
    EMISSION += status_emission + texture(emissive_tex, UV).rgb;

}
