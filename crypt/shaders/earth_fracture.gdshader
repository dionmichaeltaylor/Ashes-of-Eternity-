shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// A local, dark surface fracture: a narrow jagged cavity and dusty chipped lip.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
void fragment() {
	float n = texture(noise_tex, vec2(UV.x * 2.9 + UV2.y, UV.y * 0.75)).r;
	float y = abs(UV.y * 2.0 - 1.0 + (n - 0.5) * 0.31);
	float cavity = 1.0 - smoothstep(0.25, 0.50, y);
	float lip = (1.0 - smoothstep(0.64, 0.97, y)) * (0.36 + 0.28 * n);
	float mask = max(cavity, lip);
	ALBEDO = mix(vec3(0.17, 0.13, 0.10), vec3(0.035, 0.027, 0.022), cavity);
	ALPHA = mask * COLOR.a * 0.82;
}
