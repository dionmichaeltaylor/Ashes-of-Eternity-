shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// Solid-width world-space astral armature, vertex-tapered ends.
instance uniform float reveal = 0.0;
void fragment() {
	float f = abs(dot(NORMAL,VIEW));
	float edge = pow(1.0-f,2.0);
	ALBEDO = mix(COLOR.rgb * 1.08, vec3(1.18,0.94,0.52),edge*0.27);
	ALPHA = COLOR.a * reveal;
}
