shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
uniform sampler2D pic : source_color, filter_linear, repeat_enable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform float ash = 0.0;
uniform float power = 1.0;
varying vec3 dir;
void vertex() { dir = VERTEX; }
void fragment() {
	vec3 d = normalize(dir); vec2 u = vec2(atan(d.x, -d.z) / 6.2831853 + 0.5, clamp(0.62 - d.y * 0.9, 0.002, 0.998)); vec3 c = texture(pic, u).rgb;
	float s = texture(noise_tex, vec2(u.x * 5.0 + TIME * 0.006, u.y * 2.4 - TIME * 0.008)).r * 0.6 + texture(noise_tex, vec2(u.x * 11.0 - TIME * 0.009, u.y * 6.0)).g * 0.4; float smoke = smoothstep(0.30, 0.62, s + d.y * 0.55 + ash * 0.25);
	vec3 red = mix(vec3(0.85, 0.10, 0.035), vec3(0.035, 0.010, 0.012), clamp(d.y * 3.2 + (s - 0.5) * 1.4, 0.0, 1.0)); float land = smoothstep(0.10, 0.02, dot(c, vec3(0.33))); vec3 f = mix(mix(red, vec3(0.020, 0.012, 0.014), smoke * 0.8), c * vec3(0.5, 0.2, 0.2), land * 0.8);
	ALBEDO = mix(c, f, ash) * power;
}
