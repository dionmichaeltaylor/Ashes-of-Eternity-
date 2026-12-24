shader_type spatial;
render_mode ambient_light_disabled;
#include "res://shaders/baked.gdshaderinc"
// People and creatures. They pick up the crypt's baked light from a small map of the floor.
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : filter_linear_mipmap_anisotropic;
uniform sampler2D rough_tex : filter_linear_mipmap;
uniform sampler2D probe_moon : filter_linear, repeat_disable;
uniform sampler2D probe_fire : filter_linear, repeat_disable;
uniform sampler2D probe_dir : filter_linear, repeat_disable;
uniform float lift = 3.8;
global uniform float body_k;
uniform float painted = 0.0; // 1: the colour is in the vertices, and the picture only gives it grain
instance uniform vec4 mood : source_color = vec4(1.0, 1.0, 1.0, 0.0); // colour, and how hard it was just hit
instance uniform float burn = 0.0;
instance uniform float frost = 0.0;
varying vec3 wpos;
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 q = clamp((wpos.xz - probe_rect.xy) / probe_rect.zw, 0.01, 0.99);
	vec4 pic = texture(albedo_tex, UV); vec3 a = mix(pic.rgb, COLOR.rgb * (0.35 + 2.6 * pic.g), painted) * mood.rgb * (1.0 - 0.6 * burn); float ro = mix(texture(rough_tex, UV).g, COLOR.a, painted);
	vec3 nm = texture(normal_tex, UV).xyz * 2.0 - 1.0; vec3 n = normalize(TANGENT * nm.x + BINORMAL * nm.y + normalize(NORMAL) * nm.z); NORMAL = n;
	vec3 wn = (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz, wv = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz;
	vec3 m = texture(probe_moon, q).rgb; m = moons(m); vec3 f = fires(texture(probe_fire, q).rgb, wpos.xz); vec3 fd = normalize(texture(probe_dir, q).rgb * 2.0 - 1.0 + 1e-4);
	float fl = 0.92 + 0.08 * sin(TIME * 9.0 + wpos.x); float wrap = clamp(dot(wn, fd) * 0.68 + 0.32, 0.0, 1.0);
	float fr = pow(1.0 - clamp(dot(normalize(NORMAL), VIEW), 0.0, 1.0), 4.0); float g = clamp(1.0 - ro, 0.05, 0.9);
	float hide = mix(0.34, 1.0, smoothstep(-0.05, 0.85, wpos.y - NODE_POSITION_WORLD.y)) * (0.55 + 0.45 * smoothstep(-0.9, 0.35, wn.y)) * mix(0.55, 1.25, smoothstep(0.02, 0.45, a.g + 0.05)); // light does not reach under things, or into folds
	vec3 amb = (m * (0.24 + 0.62 * max(wn.y, 0.0) + 0.55 * pow(max(dot(wn, sun_dir), 0.0), 1.3)) + f * fl * (0.12 + 1.55 * wrap * wrap) + vec3(0.026, 0.026, 0.030)) * hide;
	float s = pow(max(dot(wn, normalize(fd + wv)), 0.0), mix(10.0, 90.0, g));
	float ice = frost * smoothstep(0.15, 0.55, frost * 0.6 + a.g * 1.5 + wn.y * 0.25 + sin(wpos.y * 31.0 + wpos.x * 23.0) * 0.08); a = mix(a, vec3(0.075, 0.125, 0.165) + a * 0.35, ice * 0.85); ro = mix(ro, 0.12, ice);
	ALBEDO = a; ROUGHNESS = clamp(ro * 0.82, 0.18, 1.0); SPECULAR = 0.5;
	EMISSION = a * amb * lift * body_k + ice * (vec3(0.10, 0.24, 0.36) * fr * 2.0 + vec3(0.012, 0.03, 0.045)) + (f * fl * s * g * 0.8 * hide) + fr * (m * 0.035 + f * 0.05) * hide + (a + 0.015) * vec3(1.0, 0.72, 0.62) * mood.a * 0.7 + vec3(1.0, 0.24, 0.03) * burn * (0.05 + 0.75 * fr + 0.9 * smoothstep(0.62, 0.80, fract(sin(dot(floor(wpos * 26.0), vec3(12.9, 78.2, 37.7))) * 43758.5) * 0.35 + 0.5 * (0.5 + 0.5 * sin(wpos.y * 17.0 + wpos.x * 11.0 + TIME * 3.0)))) * (0.7 + 0.3 * sin(TIME * 21.0 + wpos.y * 9.0));
}
