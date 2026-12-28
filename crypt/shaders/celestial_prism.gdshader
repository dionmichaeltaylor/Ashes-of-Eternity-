shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
// Faceted solid radiant dart. Gold planes, ivory focal edge, no screen glow.
void fragment() {
	float facing = clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0);
	float rim = pow(1.0 - facing, 3.0);
	ALBEDO = mix(COLOR.rgb * 0.94, vec3(1.08, 0.96, 0.62), rim * 0.54);
}
