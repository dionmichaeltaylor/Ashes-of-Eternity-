shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
instance uniform float t = 0.0;
void fragment() { float x = UV.x, y = UV.y; float head = t * 1.5; float a = smoothstep(head - 0.75, head - 0.05, x) * smoothstep(head + 0.02, head - 0.03, x); float n = texture(noise_tex, vec2(x * 0.8 - t * 0.5, y * 0.35 + t * 0.7)).r; float e = smoothstep(0.0, 0.20 + n * 0.45, y) * smoothstep(1.0, 0.90, y); float f = a * e * smoothstep(0.28, 0.62, n + y * 0.35 - (1.0 - a) * 0.25); ALBEDO = (mix(vec3(1.0, 0.14, 0.01), vec3(1.0, 0.70, 0.26), f * y) * f * 1.9 + vec3(1.0, 0.85, 0.6) * smoothstep(0.80, 0.93, y) * smoothstep(1.0, 0.95, y) * a * 1.3) * (1.0 - smoothstep(0.7, 1.0, t)); }
