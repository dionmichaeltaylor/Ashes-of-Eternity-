shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, cull_disabled;
// The dark under anything that stands on the ground. Without it, things float.
void vertex() { vec4 v = MODELVIEW_MATRIX * vec4(VERTEX, 1.0); v.xyz += normalize(-v.xyz) * 0.10; POSITION = PROJECTION_MATRIX * v; }
void fragment() { float r = length(UV * 2.0 - 1.0); ALBEDO = vec3(0.004, 0.003, 0.004); ALPHA = (0.62 * pow(max(1.0 - r, 0.0), 1.6) + 0.30 * smoothstep(0.45, 0.05, r)) * COLOR.a; }
