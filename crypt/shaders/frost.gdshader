shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, shadows_disabled, cull_disabled;
// Ice creeping over the stones, thin and broken at the edge, then melting back.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
instance uniform float age = 0.0;
instance uniform float seed = 0.0;
varying vec2 p; varying vec3 w;
void vertex() { p = UV * 2.0 - 1.0; w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; vec4 v = MODELVIEW_MATRIX * vec4(VERTEX, 1.0); v.xyz += normalize(-v.xyz) * 0.15; POSITION = PROJECTION_MATRIX * v; }
void fragment() {
	float n = texture(noise_tex, p * 0.5 + seed).r, m = texture(noise_tex, p * 1.7 + seed).g, k = texture(noise_tex, p * 4.0 - seed).b; float grow = 1.0 - pow(1.0 - clamp(age / 0.35, 0.0, 1.0), 3.0); float melt = smoothstep(3.0, 5.0, age); float d = length(p) + (n - 0.5) * 0.75 + (m - 0.5) * 0.25;
	float a = smoothstep(0.82 * grow, 0.62 * grow, d + melt * 0.9); float v = pow(1.0 - abs(m - 0.5) * 2.0, 18.0) + 0.6 * pow(1.0 - abs(k - 0.5) * 2.0, 16.0); float lip = smoothstep(0.62, 0.80, d / max(grow, 0.01)) * a; vec3 c = vec3(0.045, 0.075, 0.095) * (0.5 + n) + vec3(0.20, 0.34, 0.42) * v * 0.55 + vec3(0.16, 0.28, 0.34) * lip * k; ALBEDO = c * a; ALPHA = a * (0.30 + 0.35 * v + 0.2 * lip);
}
