shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
// Every ribbon of light in the game in one draw. UV2.x picks the kind: 0 flame, 1 water, 2 lightning, 3 starlight, 4 roots.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
void fragment() {
	float y = abs(UV.y * 2.0 - 1.0), k = UV2.x, a = COLOR.a; vec3 c = COLOR.rgb; float n = texture(noise_tex, vec2(UV.x * 0.55 - TIME * 0.9, UV.y * 0.30 + UV2.y)).r, n2 = texture(noise_tex, vec2(UV.x * 1.3 - TIME * 1.7, UV.y * 0.6 + UV2.y)).g; vec3 o;
	if (k < 0.5) { float f = smoothstep(1.0, 0.1, y + (1.0 - a) * 0.6 + (n - 0.5) * 1.3); o = mix(c, vec3(1.0, 0.75, 0.35), f * f * a) * f * (0.6 + 2.2 * f * a); }
	else if (k < 1.5) { float film = smoothstep(1.0, 0.80, y) * (0.10 + 0.9 * pow(y, 5.0)); float ca = pow(1.0 - abs(n - 0.5) * 2.0, 9.0) + 0.6 * pow(1.0 - abs(n2 - 0.5) * 2.0, 12.0); o = (c * (film * 0.9 + 0.12 * smoothstep(1.0, 0.4, y)) + vec3(0.75, 0.93, 1.0) * ca * smoothstep(1.0, 0.7, y) * 0.75) * smoothstep(0.0, 0.35, a + (n - 0.5) * 0.35); }
	else if (k < 2.5) { float core = smoothstep(0.30, 0.0, y), halo = pow(max(1.0 - y, 0.0), 2.6); o = (vec3(0.92, 0.95, 1.0) * core * 3.4 + c * halo * 1.15) * a; }
	else if (k < 3.5) { float core = pow(max(1.0 - y, 0.0), 3.5); float tw = smoothstep(0.80, 0.93, n2); o = (c * core * 1.4 + vec3(1.0, 0.95, 0.85) * tw * smoothstep(1.0, 0.3, y) * 2.2) * a; }
	else { float v = smoothstep(0.75, 0.0, y + (n - 0.5) * 0.7); o = c * v * a * (0.7 + 0.6 * sin(UV.x * 9.0 - TIME * 6.0)); }
	ALBEDO = max(o, vec3(0.0));
}
