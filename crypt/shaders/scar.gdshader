shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, shadows_disabled, cull_disabled;
// What the meteor leaves behind: burnt stone, and cracks that glow and slowly go out.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
instance uniform float age = 0.0;
instance uniform float seed = 0.0;
instance uniform vec4 hue = vec4(1.0, 0.30, 0.05, 1.0);
varying vec2 p;
void vertex() { p = UV * 2.0 - 1.0; POSITION = PROJECTION_MATRIX * (MODELVIEW_MATRIX * vec4(VERTEX, 1.0) + vec4(normalize(-(MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz) * 0.16, 0.0)); }
void fragment() {
	float r = length(p), a = atan(p.y, p.x); float w = texture(noise_tex, p * 0.31 + seed).r - 0.5, w2 = texture(noise_tex, p * 0.9 + seed).g - 0.5; float k = a * 1.7507 + w * 3.4 + w2 * 0.8; float id = floor(k); float c = abs(fract(k) - 0.5) * 2.0;
	float reach = 0.55 + 0.42 * fract(sin(id * 17.3 + seed * 31.0) * 43.7); float wid = 0.20 * (1.0 - r / reach) + 0.02; float cr = smoothstep(1.0 - wid * 0.55 / max(r, 0.12), 1.0, c) * step(r, reach); float n = texture(noise_tex, p * 0.62 + seed + 0.3).r; float vein = smoothstep(0.050, 0.0, abs(n - 0.5)) * smoothstep(0.72, 0.15, r);
	float hot = clamp(cr + vein, 0.0, 1.0) * exp(-age * 0.55) * smoothstep(0.0, 0.05, age + 0.03); cr *= smoothstep(0.10, 0.34, r + w2 * 0.5) * smoothstep(0.20, 0.55, texture(noise_tex, p * 1.6 + seed + 0.7).r + 0.18); float core = exp(-r * r * 9.0) * exp(-age * 1.9); float burnt = (1.0 - smoothstep(0.30, 0.95, r + w * 0.55)) * 0.84; float out_ = 1.0 - smoothstep(22.0, 28.0, age);
	vec3 col = mix(hue.rgb * vec3(1.0, 0.35, 0.3), mix(hue.rgb, vec3(1.0, 0.85, 0.6), 0.35), hot) * hot * 3.4 + hue.rgb * core * 2.0; ALBEDO = col * out_; ALPHA = clamp(max(burnt, cr * 0.95 * step(r, reach)), 0.0, 1.0) * out_;
}
