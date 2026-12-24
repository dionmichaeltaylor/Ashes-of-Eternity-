shader_type spatial;
render_mode cull_back;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
instance uniform vec4 tint = vec4(0.4, 0.75, 1.0, 1.0);
instance uniform float heat = 1.0;
varying vec3 o;
void vertex() { o = VERTEX; }
void fragment() {
	float nv = clamp(dot(NORMAL, VIEW), 0.0, 1.0), fr = pow(1.0 - nv, 2.2); vec2 u = o.xy * 1.3 + o.z + NORMAL.xy * 0.18; float n = texture(noise_tex, u).r, v = pow(1.0 - abs(texture(noise_tex, u * 1.9 + 0.3).g - 0.5) * 2.0, 14.0);
	float dull = 1.0 - smoothstep(0.0, 0.1, heat); ALBEDO = tint.rgb * mix(0.10, 0.9, dull) * (0.5 + n); ROUGHNESS = mix(0.10 + 0.25 * n, 0.85, dull); SPECULAR = 0.8; EMISSION = mix(1.0, 0.45, dull) * tint.rgb * (0.05 + 0.35 * fr + 0.18 * n * n + v * 0.8 * tint.a * heat) + vec3(0.8, 0.9, 1.0) * fr * fr * 0.18 * (1.0 - dull) + tint.rgb * heat * tint.a * 0.5 * smoothstep(0.5, 0.0, o.y);
}
