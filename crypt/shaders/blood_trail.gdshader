shader_type spatial;
render_mode blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
// Scene-lit tapered occult fluid. No EMISSION, additive blend, or colored point light.
void fragment() {
	float edge = abs(UV.y * 2.0 - 1.0);
	float swell = 0.92 + 0.08 * sin(UV.x * 13.0 - TIME * 8.0 + UV2.y * 6.283);
	float mask = 1.0 - smoothstep(0.70, 1.0, edge / swell);
	ALBEDO = COLOR.rgb * (0.73 + 0.27 * pow(1.0 - edge, 2.0));
	ROUGHNESS = 0.30;
	SPECULAR = 0.56;
	METALLIC = 0.0;
	ALPHA = mask * COLOR.a;
}
