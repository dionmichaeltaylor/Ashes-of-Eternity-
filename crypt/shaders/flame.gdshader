shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform float power = 1.0;
varying float seed;
void vertex() {
	vec3 c = MODEL_MATRIX[3].xyz; float s = length(MODEL_MATRIX[1].xyz), w = length(MODEL_MATRIX[0].xyz); seed = fract(c.x * 3.7 + c.z * 9.1);
	vec3 r = INV_VIEW_MATRIX[0].xyz; float sway = sin(TIME * (5.0 + seed * 4.0) + seed * 40.0) * 0.10 * max(VERTEX.y + 0.5, 0.0);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(c + r * (VERTEX.x + sway) * w + mix(vec3(0.0, 1.0, 0.0), INV_VIEW_MATRIX[1].xyz, 0.45) * (VERTEX.y + 0.42) * s, 1.0)).xyz;
}
void fragment() {
	vec2 u = UV * 2.0 - 1.0; float y = 1.0 - UV.y; float n = texture(noise_tex, vec2(UV.x * 0.35 + seed, UV.y * 0.30 + TIME * (0.75 + 0.3 * seed))).r - 0.5;
	u.x += n * 0.9 * y; float w = 0.62 * sqrt(max(y, 0.0)) * pow(max(1.0 - y, 0.0), 0.75) * 1.9; float b = 1.0 - smoothstep(w * 0.25, w + 0.02, abs(u.x)); b *= smoothstep(0.0, 0.10, y) * smoothstep(1.0, 0.55, y + n * 0.5);
	float core = smoothstep(0.35, 1.0, b) * smoothstep(0.75, 0.15, y); float halo = exp(-dot(u * vec2(1.3, 1.0) + vec2(0.0, -0.35), u * vec2(1.3, 1.0) + vec2(0.0, -0.35)) * 3.2) * 0.10;
	ALBEDO = (mix(vec3(1.0, 0.20, 0.02), vec3(1.0, 0.62, 0.20), b) * b * 2.2 + vec3(1.0, 0.86, 0.55) * core * 3.5 + vec3(1.0, 0.36, 0.09) * halo) * power;
}
