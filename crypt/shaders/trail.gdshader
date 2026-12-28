shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
// Every ribbon of light in the game in one draw. UV2.x picks the kind: 0 flame, 1 reserved for separately scene-lit blood, 2 lightning, 3 starlight, 4 roots.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
void fragment() {
	float y = abs(UV.y * 2.0 - 1.0), k = UV2.x, a = COLOR.a; vec3 c = COLOR.rgb; float n = texture(noise_tex, vec2(UV.x * 0.55 - TIME * 0.9, UV.y * 0.30 + UV2.y)).r, n2 = texture(noise_tex, vec2(UV.x * 1.3 - TIME * 1.7, UV.y * 0.6 + UV2.y)).g; vec3 o;
	if (k < 0.5) {
		// A thin discontinuous ember wake; the dense fire head is separately alpha-composited.
		float ridge = (1.0 - smoothstep(0.11, 0.91, y + (1.0 - a) * 0.62 + (n - 0.5) * 0.72));
		float curl = smoothstep(0.13, 0.62, n * 0.7 + n2 * 0.38);
		o = mix(vec3(0.95, 0.095, 0.012), vec3(1.0, 0.52, 0.08), ridge * ridge)
			* ridge * curl * a * 0.58;
	}
	else if (k < 1.5) { o = vec3(0.0); } // Blood uses blood_trail.gdshader.
	else if (k < 2.5) {
		// Lightning has a sharp cold core and a short, narrow envelope.
		float core = 1.0 - smoothstep(0.06, 0.25, y);
		float halo = pow(max(1.0 - y, 0.0), 3.6);
		o = (vec3(0.92, 0.97, 1.0) * core * 1.62 + c * halo * 0.56) * a;
	}
	else if (k < 3.5) { float core = pow(max(1.0 - y, 0.0), 3.5); float tw = smoothstep(0.80, 0.93, n2); o = (c * core * 1.4 + vec3(1.0, 0.95, 0.85) * tw * smoothstep(1.0, 0.3, y) * 2.2) * a; }
	else { float v = smoothstep(0.75, 0.0, y + (n - 0.5) * 0.7); o = c * v * a * (0.7 + 0.6 * sin(UV.x * 9.0 - TIME * 6.0)); }
	ALBEDO = max(o, vec3(0.0));
}
