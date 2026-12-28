shader_type spatial;
render_mode cull_disabled, shadows_disabled;
// Dark weathered shale, directional sediment strata, broken mineral faces.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
varying vec3 local_p;
void vertex() { local_p = VERTEX; }
void fragment() {
	float fine = texture(noise_tex, local_p.xz * 17.0 + local_p.y * vec2(3.2, 4.1)).r;
	float broad = texture(noise_tex, local_p.xz * 2.8 + local_p.y * vec2(0.8, 1.3)).g;
	float stratum = texture(noise_tex, vec2(local_p.x * 1.1 + local_p.z * 1.6, local_p.y * 14.0)).r;
	float weather = smoothstep(0.18,0.89,broad * 0.55 + fine * 0.45);
	float facet = clamp(COLOR.r * 1.6, 0.25, 0.68);
	vec3 shale = mix(vec3(0.055,0.044,0.034), vec3(0.21,0.16,0.113), weather);
	float seams = 1.0 - smoothstep(0.025,0.095,abs(stratum - 0.49));
	float mineral = smoothstep(0.84,0.98,fine) * smoothstep(0.52,0.82,broad);
	ALBEDO = shale * (0.80 + facet * 0.42) * (1.0 - seams * 0.28) + vec3(0.14,0.10,0.055) * mineral;
	ROUGHNESS = 0.87 + fine * 0.10;
	SPECULAR = 0.19;
	METALLIC = 0.0;
}
