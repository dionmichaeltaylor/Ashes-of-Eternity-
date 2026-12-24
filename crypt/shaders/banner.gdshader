shader_type spatial;
render_mode ambient_light_disabled, cull_disabled;
#include "res://shaders/baked.gdshaderinc"
global uniform float gale;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D cloth_n : filter_linear_mipmap, repeat_enable;
uniform sampler2D probe_moon : filter_linear, repeat_disable;
uniform sampler2D probe_fire : filter_linear, repeat_disable;
varying vec3 wpos;
void vertex() { float k = UV.y; VERTEX.z += (sin(TIME * 2.3 - UV.y * 4.0 + UV.x * 1.5) * 0.10 + sin(TIME * 4.1 - UV.y * 9.0) * 0.03) * k * gale - 0.10 * k * k * gale; VERTEX.x += sin(TIME * 1.3 - UV.y * 2.0) * 0.05 * k * gale; wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float n = texture(noise_tex, UV * vec2(0.5, 1.1) + 0.2).r, n2 = texture(noise_tex, UV * vec2(2.0, 3.0)).g; float e = abs(UV.x - 0.5) * 2.0; if (UV.y > 0.80 + 0.18 * n2 - 0.25 * abs(fract(UV.x * 3.0) - 0.5) || n < 0.16 + 0.05 * e * UV.y) discard;
	vec2 p = (UV - vec2(0.5, 0.42)) * vec2(1.0, 2.1); float r = length(p), a = atan(p.x, p.y); // the realm's mark: a ring broken by a falling blade
	float mk = smoothstep(0.022, 0.010, abs(r - 0.27)) * step(0.35, abs(a)) + smoothstep(0.012, 0.006, abs(p.x) - 0.030 * smoothstep(-0.42, 0.30, -p.y)) * step(abs(p.y), 0.42) + smoothstep(0.022, 0.012, abs(p.y + 0.10)) * step(abs(p.x), 0.13); mk += smoothstep(0.90, 0.92, e) * step(e, 0.965);
	vec3 c = mix(vec3(0.070, 0.017, 0.017), vec3(0.200, 0.158, 0.095), clamp(mk, 0.0, 1.0) * (0.45 + 0.6 * n2)) * (0.55 + 0.75 * n2) * (1.0 - 0.45 * UV.y * n);
	vec2 q = clamp((wpos.xz - probe_rect.xy) / probe_rect.zw, 0.01, 0.99); vec3 l = moons(texture(probe_moon, q).rgb) * 1.3 + fires(texture(probe_fire, q).rgb, wpos.xz) + 0.05; ALBEDO = c; ROUGHNESS = 0.95; EMISSION = c * l * 1.7 * (0.75 + 0.5 * sin(UV.x * 9.0 + TIME * 1.1));
}
