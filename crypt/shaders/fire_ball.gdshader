shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
// The burning skin of the meteor: it streams back from the direction of travel.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 back = vec3(0.0, 1.0, 0.0);
uniform float len = 2.4;
uniform float fade = 1.0;
varying float tail;
varying vec3 o;
void vertex() { o = VERTEX; float k = max(dot(normalize(VERTEX), back), 0.0); float n = textureLod(noise_tex, VERTEX.xz * 0.35 + vec2(TIME * 0.9, TIME * 0.6), 0.0).r; tail = k; VERTEX += back * k * k * len * (0.55 + n) + NORMAL * (n - 0.4) * 0.30; }
void fragment() {
	float n = texture(noise_tex, vec2(atan(o.x, o.z) * 0.32, dot(o, back) * 0.25 - TIME * 1.7)).r; float m = texture(noise_tex, vec2(atan(o.x, o.z) * 0.64 + 0.5, dot(o, back) * 0.5 - TIME * 2.6)).g; float f = smoothstep(0.34 + tail * 0.26, 0.80, n * 0.6 + m * 0.5 + 0.12);
	float r = pow(1.0 - abs(dot(NORMAL, VIEW)), 1.3); vec3 c = mix(vec3(1.0, 0.13, 0.01), vec3(1.0, 0.62, 0.16), f);
	ALBEDO = c * f * (1.0 - smoothstep(0.55, 1.0, tail) * 0.8) * (0.7 + 1.5 * r) * 2.6 * fade;
}
