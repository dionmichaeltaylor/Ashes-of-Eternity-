shader_type spatial;
render_mode cull_disabled, shadows_disabled;
// Authored, non-emissive geological material. Real mesh facets carry shape.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
varying vec3 local_p;
void vertex() { local_p = VERTEX; }
void fragment() {
	float grain = texture(noise_tex, local_p.xz * 3.5 + local_p.y * vec2(0.6, 1.2)).r;
	float strata = texture(noise_tex, vec2(local_p.x * 0.7 + local_p.z * 0.9, local_p.y * 9.0)).g;
	float base = 0.78 + grain * 0.25;
	float mineral = smoothstep(0.72, 0.92, strata) * 0.15;
	ALBEDO = COLOR.rgb * base + vec3(0.12, 0.095, 0.065) * mineral;
	ROUGHNESS = 0.78 + grain * 0.14;
	SPECULAR = 0.25;
	METALLIC = 0.0;
}
