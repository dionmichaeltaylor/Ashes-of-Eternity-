shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
instance uniform vec4 tint = vec4(1.0, 0.4, 0.1, 1.0);
void fragment() { float nv = clamp(dot(NORMAL, VIEW), 0.0, 1.0); float n = texture(noise_tex, UV * vec2(1.6, 0.8) + vec2(TIME * 0.7, -TIME * 0.45)).r, k = texture(noise_tex, UV * vec2(3.0, 1.6) - vec2(TIME * 1.1, TIME * 0.6)).g; float a = pow(nv, 1.4); ALBEDO = (tint.rgb * a * smoothstep(0.25, 0.75, n * 0.6 + k * 0.5) * 2.0 + mix(tint.rgb, vec3(1.0), 0.7) * pow(nv, 7.0) * 1.5) * tint.a; }
