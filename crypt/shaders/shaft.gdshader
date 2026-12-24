shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 color = vec3(0.30, 0.44, 0.75);
uniform float strength = 0.10;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float e = smoothstep(0.0, 0.32, UV.x) * smoothstep(1.0, 0.68, UV.x) * smoothstep(1.0, 0.55, UV.y) * smoothstep(0.0, 0.12, UV.y);
	float n = texture(noise_tex, vec2(UV.x * 0.9 + 0.1 * sin(TIME * 0.05), 0.3 + UV.y * 0.02)).r; float d = texture(noise_tex, wp.xy * 0.10 + vec2(TIME * 0.010, -TIME * 0.006)).g;
	ALBEDO = color * strength * e * smoothstep(0.32, 0.72, n) * (0.55 + 0.9 * d);
}
