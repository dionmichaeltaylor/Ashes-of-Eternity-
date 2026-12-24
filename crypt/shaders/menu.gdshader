shader_type canvas_item;
// The start menu: storm, burning castle, and the knight with the void pouring out of the armour. Every light is separate, so all of it can move.
uniform sampler2D castle : filter_linear, repeat_disable;   // firelight, and the shape
uniform sampler2D castle_bolt : filter_linear, repeat_disable; // the same place under lightning
uniform sampler2D knight : filter_linear, repeat_disable;   // firelight, and the shape
uniform sampler2D knight_void : filter_linear_mipmap, repeat_disable; // violet light, and lightning in the alpha
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec2 size = vec2(1180.0, 820.0);
uniform float bolt = 0.0;
uniform vec2 bolt_at = vec2(0.3, 0.2);
uniform float bolt_seed = 0.0;
uniform float fade = 1.0;
uniform vec2 look = vec2(0.0);
float N(vec2 p) { return texture(noise_tex, p).r; }
float fb(vec2 p) { return N(p) * 0.55 + N(p * 2.1 + 0.3) * 0.28 + N(p * 4.7 + 0.7) * 0.17; }
vec3 dec(vec3 c) { return c * c * 4.0; }
void fragment() {
	float as = size.x / size.y; vec2 s = vec2((UV.x - 0.5) * as, UV.y - 0.5); // height is always 1
	float t = TIME;
	// sky
	vec2 c0 = vec2(-0.10, 0.14); vec2 d = s - c0; float near = exp(-dot(d * vec2(0.9, 1.5), d * vec2(0.9, 1.5)) * 3.0);
	vec2 sp = vec2(s.x * 0.42, s.y * 0.95 + s.y * s.y * 0.35) + look * 0.004; float w = fb(sp * 0.55 + vec2(t * 0.004, 0.0)); float cl = fb(sp * 0.9 + vec2(t * 0.009, t * 0.002) + (w - 0.5) * 0.55); float ed = fb(sp * 0.9 + vec2(t * 0.009, t * 0.002) + (w - 0.5) * 0.55 + normalize(d + 1e-4) * 0.045); float rim = smoothstep(0.0, 1.0, clamp((cl - ed) * 2.6, 0.0, 1.0));
	float dens = smoothstep(0.34, 0.66, cl); vec3 col = mix(vec3(0.30, 0.040, 0.014), vec3(0.020, 0.010, 0.014), dens) * (0.35 + 2.1 * near) + vec3(1.0, 0.20, 0.045) * rim * (0.10 + 1.5 * near) + vec3(1.0, 0.26, 0.06) * exp(-dot(d, d) * 16.0) * 0.55 * (1.0 - dens * 0.55);
	vec2 bd = s - bolt_at; col += vec3(0.62, 0.70, 1.0) * bolt * (exp(-dot(bd, bd) * 9.0) * (0.10 + 0.42 * (1.0 - dens) + 0.5 * rim) + 0.012 + rim * 0.05);
	{ // the bolt itself
		float y = (s.y - bolt_at.y + 0.30); float wob = (N(vec2(y * 0.9 + bolt_seed, bolt_seed)) - 0.5) * 0.30 + (N(vec2(y * 3.7 + bolt_seed, 0.3)) - 0.5) * 0.09 + (N(vec2(y * 13.0, bolt_seed)) - 0.5) * 0.022; float x = abs(s.x - bolt_at.x - wob); float on = step(0.0, y) * smoothstep(0.62, 0.35, y); float br = abs(s.x - bolt_at.x - wob - max(y - 0.16, 0.0) * 0.55 - (N(vec2(y * 5.0, bolt_seed + 0.4)) - 0.5) * 0.12); col += vec3(0.75, 0.82, 1.0) * on * bolt * bolt * (0.0016 / (x + 0.0010) + 0.0007 / (br + 0.0012) * step(0.16, y) * smoothstep(0.48, 0.2, y)); }
	// castle
	{ vec2 u = (s - vec2(-0.10, 0.075) - look * 0.012) / 0.90; u = vec2(u.x / 2.0 + 0.5, u.y + 0.5); vec4 k = texture(castle, u); float in_ = step(0.0, u.y) * smoothstep(0.0, 0.10, u.x) * smoothstep(1.0, 0.90, u.x); vec3 l = dec(k.rgb) * (0.88 + 0.12 * sin(t * 1.7) + 0.08 * sin(t * 5.3)) + vec3(0.62, 0.70, 1.0) * dec(texture(castle_bolt, u).rrr).r * bolt * 0.5; float haze = 0.10 + 0.34 * smoothstep(0.35, 0.9, u.y) * fb(vec2(s.x * 0.6 + t * 0.012, s.y * 0.8)); l = mix(l, vec3(0.22, 0.030, 0.011) * (0.3 + 1.1 * near) + vec3(0.018, 0.022, 0.034) * bolt, haze); float a = k.a * in_; col = col * (1.0 - a) + l * a; }
	// smoke between the mountains
	{ float m = fb(vec2(s.x * 0.45 + t * 0.013, s.y * 1.1 - t * 0.004)); float b = smoothstep(0.10, 0.42, s.y) * smoothstep(0.36, 0.70, m); col = mix(col, vec3(0.095, 0.014, 0.008) * (0.5 + 1.7 * near) + vec3(0.020, 0.024, 0.036) * bolt, b * 0.72); }
	// the knight
	{
		float shift = clamp((as - 1.33) * 0.10, 0.0, 0.10); vec2 b0 = s - vec2(shift - 0.02, 0.022) - look * 0.030; vec2 u = vec2(b0.x / 2.0 + 0.5, b0.y + 0.5);
		float cape = smoothstep(0.70, 0.98, u.x) * smoothstep(0.95, 0.6, u.y) * smoothstep(0.35, 0.6, u.y); u += cape * vec2(sin(t * 1.9 + u.x * 30.0) * 0.0030, sin(t * 2.6 + u.x * 42.0 + u.y * 10.0) * 0.0045);
		vec4 k = texture(knight, u), v = texture(knight_void, u); float pul = 0.80 + 0.20 * sin(t * 1.6) + 0.10 * sin(t * 4.3);
		vec3 sm = vec3(0.0), hz = vec3(0.0); // violet smoke climbs from every glowing seam
		for (int i = 1; i <= 14; i++) { float q = float(i) / 14.0; float n = N(vec2(u.x * 2.3 + q * 0.13, u.y * 1.2 + t * 0.075 + q * 0.10)) - 0.5, n2 = N(vec2(u.x * 6.0 + 0.4, u.y * 3.0 + t * 0.16)) - 0.5; vec2 o = u + vec2((n * 0.11 + n2 * 0.03 - 0.035) * q, q * 0.25); vec3 g = dec(textureLod(knight_void, o, 1.0 + q * 4.5).rgb); sm += g * (1.0 - q) * (0.55 + 1.6 * (n + n2 * 0.6)); }
		sm = max(sm, 0.0) * 0.17 * smoothstep(0.30, 0.66, fb(vec2(u.x * 1.9, u.y * 1.4 + t * 0.10))); hz = dec(textureLod(knight_void, u, 6.0).rgb) * 0.22;
		vec3 l = dec(k.rgb) + dec(v.rgb) * pul + vec3(0.62, 0.70, 1.0) * v.a * v.a * 4.0 * bolt * 0.8; col = col * (1.0 - k.a) + (sm * 0.9 + hz) * pul * (1.0 - k.a) + l * max(k.a, 0.0); col += sm * k.a * 0.45 * pul;
	}
	// embers on the wind
	for (int i = 0; i < 3; i++) { float z = 1.0 + float(i) * 0.75; vec2 e = s * (7.0 * z) + vec2(-t * (0.9 + 0.3 * z), t * (0.55 + 0.2 * z)) + float(i) * 7.7; e.x += sin(e.y * 0.7 + t) * 0.35; vec2 g = floor(e), f = fract(e) - 0.5; float h = fract(sin(dot(g, vec2(12.99, 78.23))) * 43758.5); vec2 o = (vec2(fract(h * 17.0), fract(h * 91.0)) - 0.5) * 0.7; float r = length((f - o) * vec2(1.0, 1.4)); col += vec3(1.0, 0.34, 0.07) * step(0.83, h) * smoothstep(0.055, 0.0, r) * (0.5 + 0.5 * sin(t * 7.0 + h * 60.0)) * 1.6 / z; }
	col *= 1.0 - smoothstep(0.35, 1.15, length(s * vec2(0.85, 1.1))) * 0.75; col *= mix(1.0, 0.45, smoothstep(0.10, -0.75, s.x + as * 0.18) * smoothstep(-0.1, 0.5, s.y));
	col *= 1.25 * fade; col = (col * (2.51 * col + 0.03)) / (col * (2.43 * col + 0.59) + 0.14); COLOR = vec4(pow(clamp(col, 0.0, 1.0), vec3(1.0 / 2.2)) + (fract(sin(dot(FRAGCOORD.xy + fract(t) * 91.0, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) * 0.02, 1.0);
}
