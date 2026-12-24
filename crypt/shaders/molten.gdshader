shader_type spatial;
render_mode unshaded, shadows_disabled;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D rock_tex : source_color, filter_linear_mipmap, repeat_enable;
instance uniform float heat = 1.0;
varying vec3 o;
void vertex() { o = VERTEX; }
void fragment() { vec2 u = o.xy * 3.1 + vec2(o.z * 2.3, -o.z * 1.7); float n = texture(noise_tex, u * 0.55).r, m = texture(noise_tex, u * 1.3 + 0.4).g; float c = smoothstep(0.075, 0.0, abs(n - 0.5)) + smoothstep(0.055, 0.0, abs(m - 0.5)) * 0.7; ALBEDO = texture(rock_tex, u).rgb * 0.16 * (0.4 + 0.6 * clamp(NORMAL.y, 0.0, 1.0)) + mix(vec3(1.0, 0.16, 0.02), vec3(1.0, 0.72, 0.28), clamp(c, 0.0, 1.0)) * c * 4.2 * heat + vec3(0.9, 0.13, 0.02) * heat * 0.35; }
