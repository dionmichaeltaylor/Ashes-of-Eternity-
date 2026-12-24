shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, cull_disabled;
#include "res://shaders/baked.gdshaderinc"
uniform sampler2D blood_tex : filter_linear_mipmap;
uniform sampler2D probe_moon : filter_linear, repeat_disable;
uniform sampler2D probe_fire : filter_linear, repeat_disable;
uniform sampler2D probe_dir : filter_linear, repeat_disable;
varying vec3 w; varying float al; varying float cell; varying float sd;
void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; al = COLOR.a; cell = floor(COLOR.r * 5.99); sd = COLOR.g; vec4 v = MODELVIEW_MATRIX * vec4(VERTEX, 1.0); v.xyz += normalize(-v.xyz) * 0.14; POSITION = PROJECTION_MATRIX * v; }
void fragment() {
	vec2 wob = vec2(sin(UV.y * 9.0 + sd * 40.0), sin(UV.x * 8.0 + sd * 60.0)) * 0.045 * sin(UV.x * 3.1416) * sin(UV.y * 3.1416); vec2 u = (clamp((sd > 0.5 ? vec2(1.0 - UV.x, UV.y) : UV) + wob, 0.01, 0.99) + vec2(mod(cell, 3.0), floor(cell / 3.0))) / vec2(3.0, 2.0); vec4 t = texture(blood_tex, u); vec2 q = clamp((w.xz - probe_rect.xy) / probe_rect.zw, 0.01, 0.99);
	vec3 m = texture(probe_moon, q).rgb, f = texture(probe_fire, q).rgb; m = moons(m); f = fires(f, w.xz); vec3 d = normalize(texture(probe_dir, q).rgb * 2.0 - 1.0); vec3 wv = normalize(CAMERA_POSITION_WORLD - w); vec3 n = normalize(vec3((t.a - 0.5) * 0.35 + (texture(blood_tex, u + 0.006).a - t.a) * 3.0, 1.0, (texture(blood_tex, u + vec2(0.0, 0.006)).a - t.a) * 3.0)); float s = pow(max(dot(n, normalize(d + wv)), 0.0), 60.0) + pow(max(dot(n, normalize(vec3(0.435, 0.87, -0.365) + wv)), 0.0), 60.0) * 0.15;
	ALBEDO = mix(vec3(0.030, 0.0030, 0.0026), vec3(0.062, 0.0040, 0.0034), smoothstep(0.35, 0.9, t.a)) * (m * 0.6 + f * 0.8 + 0.04) * 1.35 + (f * vec3(1.0, 0.8, 0.7) + m * 0.25) * s * 0.10; ALPHA = smoothstep(0.18, 0.55, t.a) * al * 0.94;
}
