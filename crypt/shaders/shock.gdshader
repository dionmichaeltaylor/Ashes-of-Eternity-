shader_type spatial;
render_mode unshaded, depth_draw_never, depth_test_disabled, shadows_disabled, cull_disabled;
uniform sampler2D screen : hint_screen_texture, filter_linear, repeat_disable;
instance uniform float k = 0.0;
void fragment() { vec2 u = UV * 2.0 - 1.0; float r = length(u); float b = smoothstep(k - 0.24, k, r) * smoothstep(k + 0.07, k, r) * (1.0 - k); if (b < 0.004) discard; vec2 o = normalize(u) * b * 0.055 * vec2(1.0, -1.0); ALBEDO = textureLod(screen, SCREEN_UV - o, 0.0).rgb + vec3(1.0, 0.45, 0.15) * b * 0.10; }
