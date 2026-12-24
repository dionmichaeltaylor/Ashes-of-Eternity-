shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, cull_back;
// Thin as breath in the middle, bright at the rim, with slow lines of light crossing it.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
instance uniform vec4 tint = vec4(0.66, 0.46, 1.0, 1.0);
void fragment() { float nv = clamp(dot(NORMAL, VIEW), 0.0, 1.0); float r = pow(1.0 - nv, 3.0); float n = texture(noise_tex, UV * vec2(2.0, 1.0) + vec2(TIME * 0.05, -TIME * 0.09)).r; float l = smoothstep(0.035, 0.0, abs(n - 0.5)); ALBEDO = tint.rgb * (r * 0.75 + l * (0.05 + 0.35 * r)) * tint.a; }
