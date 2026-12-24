shader_type spatial;
render_mode unshaded, depth_draw_never, shadows_disabled, cull_disabled, depth_test_disabled;
// Bends everything seen through it towards a black centre.
uniform sampler2D screen : hint_screen_texture, filter_linear, repeat_disable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
instance uniform float k = 1.0;
void vertex() { MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]); }
void fragment() {
	vec2 u = UV * 2.0 - 1.0; float r = length(u); if (r > 0.99) discard; float core = 0.17 * k; float edge = smoothstep(1.0, 0.55, r); float b = k * edge * 0.075 / (r + 0.18); vec2 o = normalize(u + 1e-4) * b * vec2(1.0, -1.0); float sw = k * edge * 0.10 / (r + 0.15); vec2 pr = vec2(-u.y, -u.x) * sw * 0.25; vec3 c = textureLod(screen, SCREEN_UV - o * vec2(VIEWPORT_SIZE.y / VIEWPORT_SIZE.x, 1.0) + pr * 0.4, 0.0).rgb;
	float a = atan(u.y, u.x) + 5.0 / (r + 0.25) * 0.35 - TIME * 3.2; float n = texture(noise_tex, vec2(a / 6.28318 * 2.0, r * 1.4 - TIME * 0.25)).r, n2 = texture(noise_tex, vec2(a / 6.28318 * 5.0, r * 2.4)).g; float disk = smoothstep(core * 1.0, core * 1.5, r) * smoothstep(0.80 * k + 0.02, core * 1.6, r); vec3 g = mix(vec3(0.42, 0.22, 1.0), vec3(1.0, 0.86, 0.66), smoothstep(0.55, 0.15, r)); c = c * (1.0 - 0.45 * k * edge * smoothstep(0.7, 0.1, r)) + g * disk * pow(smoothstep(0.30, 0.85, n * 0.65 + n2 * 0.45), 2.0) * 2.4 * k; c *= smoothstep(core * 0.86, core * 1.06, r); c += vec3(1.0, 0.92, 0.80) * smoothstep(core * 0.20, 0.0, abs(r - core * 1.08)) * 1.8 * k; ALBEDO = c; ALPHA = smoothstep(0.92, 0.62, r) * smoothstep(0.0, 0.15, k);
}
