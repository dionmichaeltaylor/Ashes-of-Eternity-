shader_type canvas_item;
render_mode blend_add;
// In front of everything: embers on the wind, and the void leaking out of him in threads.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec2 size = vec2(1180.0, 820.0);
uniform float scale = 1.0;
uniform vec2 shift = vec2(0.0);
uniform vec2 look = vec2(0.0);
uniform float beat = 0.0;
uniform float fade = 1.0;
float N(vec2 p) { return texture(noise_tex, p).r; }
void fragment() {
	vec2 q = UV * size / scale; float t = TIME; vec3 c = vec3(0.0); vec2 k = q + vec2(shift.y, 0.0) - look * vec2(9.0, 5.0);
	for (int i = 0; i < 3; i++) { float f = float(i); vec2 d = k - vec2(1110.0, 400.0 + f * 26.0); float run = -d.x; float y0 = (N(vec2(run * 0.0011 - t * 0.030, f * 0.31)) - 0.5) * 260.0 * smoothstep(0.0, 260.0, run) + run * (0.10 + 0.22 * f) + (N(vec2(run * 0.004 - t * 0.06, f * 0.31 + 0.5)) - 0.5) * 40.0; float w = 2.2 + run * 0.012; float th = exp(-pow((d.y - y0) / w, 2.0)) + 0.16 * exp(-pow((d.y - y0) / (w * 7.0), 2.0)); c += vec3(0.42, 0.16, 0.95) * th * smoothstep(20.0, 120.0, run) * smoothstep(420.0, 180.0, run) * (0.28 + 0.55 * beat) * (0.35 + N(vec2(run * 0.006 - t * 0.35, f))); }
	vec2 s = q / 941.0; for (int i = 0; i < 4; i++) { float z = 1.0 + float(i) * 0.7; vec2 e = s * (6.0 * z) + vec2(-t * (0.35 + 0.16 * z), t * (0.42 + 0.15 * z)) + float(i) * 7.7; e.x += sin(e.y * 0.8 + t * 0.7) * 0.4; vec2 g = floor(e), f = fract(e) - 0.5; float h = fract(sin(dot(g, vec2(12.99, 78.23))) * 43758.5); vec2 o = (vec2(fract(h * 17.0), fract(h * 91.0)) - 0.5) * 0.6; vec2 r = f - o; r = vec2(r.x * 0.8 + r.y * 0.6, r.y * 0.8 - r.x * 0.6); c += vec3(1.0, 0.36, 0.09) * step(0.80, h) * smoothstep(0.040, 0.0, length(r * vec2(0.55, 1.3))) * (0.45 + 0.55 * sin(t * 5.0 + h * 60.0)) * 1.3 / z; }
	COLOR = vec4(max(c, vec3(0.0)) * fade, 1.0);
}
