shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, cull_disabled;
// Narrow luminous eclipse corona. The centre remains open to enemies.
instance uniform float k = 0.0;
void vertex() {
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}
void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float a = atan(p.y,p.x);
	float phase = TIME * 1.45;
	float wrinkle = sin(a * 7.0 - phase * 1.2) * 0.012 + sin(a * 17.0 + phase * 1.1) * 0.007;
	float ring_radius = 0.25 + wrinkle;
	float edge = 1.0 - smoothstep(0.004,0.018,abs(r - ring_radius));
	float inner_haze = (1.0 - smoothstep(0.01,0.10,abs(r - ring_radius))) * 0.19;
	float arm = sin(4.0*a - phase*0.74 - 10.0*r + sin(a*9.0)*0.22);
	float wisp = smoothstep(0.38,0.98,arm) * smoothstep(0.23,0.34,r) * (1.0 - smoothstep(0.39,0.69,r));
	float secondary = smoothstep(0.55,0.98,sin(7.0*a+phase*0.88-16.0*r)) *
		smoothstep(0.30,0.41,r)*(1.0-smoothstep(0.46,0.72,r));
	float spokes = smoothstep(0.78,1.0,sin(a*19.0 + phase)) * smoothstep(0.26,0.33,r) * (1.0-smoothstep(0.34,0.54,r));
	float aperture = smoothstep(0.12,0.22,r);
	vec3 bronze = vec3(0.47,0.23,0.07);
	vec3 gold = vec3(0.99,0.66,0.22);
	vec3 ivory = vec3(1.18,1.02,0.67);
	ALBEDO = mix(mix(bronze,gold,max(wisp,secondary)),ivory,max(edge,spokes*0.4));
	ALPHA = aperture * clamp(edge*0.69+inner_haze+wisp*0.27+secondary*0.10+spokes*0.14,0.0,0.75) * k;
}
