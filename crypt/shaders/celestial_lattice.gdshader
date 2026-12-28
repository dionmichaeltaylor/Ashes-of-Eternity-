shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, cull_disabled;
// Open precisely aligned orbital facets, rather than a full-screen lens copy.
// The underlying real gameplay pull is visible through the empty aperture.
instance uniform float k = 0.0;
void vertex() {
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}
void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float a = atan(p.y, p.x);
	float phase = TIME * 0.58;
	float sector = 1.04719755;
	float poly = r * cos(mod(a + phase + sector * 0.5, sector) - sector * 0.5);
	float poly2 = r * cos(mod(a - phase * 0.68 + sector * 0.5, sector) - sector * 0.5);
	float outer = 1.0 - smoothstep(0.008, 0.023, abs(poly - 0.69));
	float inner = 1.0 - smoothstep(0.008, 0.018, abs(poly2 - (0.31 + 0.10 * k)));
	float segment = smoothstep(0.22, 0.46, abs(sin(a * 3.0 + phase)));
	float threads = (1.0 - smoothstep(0.019, 0.045, abs(sin(a * 3.0 + phase))))
		* smoothstep(0.39, 0.48, r) * (1.0 - smoothstep(0.74, 0.82, r));
	float nodes = (1.0 - smoothstep(0.0, 0.047, abs(poly - 0.69)))
		* (1.0 - smoothstep(0.0, 0.11, abs(sin(a * 3.0 + phase))));
	float pin = (1.0 - smoothstep(0.016, 0.057, r)) * 0.48;
	float m = max(max(outer * segment, inner * 0.72), max(threads * 0.55, nodes)) + pin;
	vec3 gold = vec3(0.64,0.39,0.10);
	vec3 ivory = vec3(1.06,0.92,0.56);
	vec3 steelblue = vec3(0.39,0.45,0.61);
	ALBEDO = mix(mix(gold, steelblue, inner * 0.55), ivory, max(nodes, inner * 0.45));
	ALPHA = clamp(m * k * 0.92, 0.0, 0.90);
}
