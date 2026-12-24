shader_type canvas_item;
// The painting, alive: fires burn, banners and cape stir, water falls, and the void in his chest turns.
uniform sampler2D back : filter_linear, repeat_disable;
uniform sampler2D knight : filter_linear, repeat_disable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec2 size = vec2(1180.0, 820.0);
uniform float scale = 1.0;
uniform vec2 shift = vec2(0.0);
uniform vec2 look = vec2(0.0);
uniform float beat = 0.0;
uniform float fade = 1.0;
const vec2 ART = vec2(1672.0, 941.0);
float N(vec2 p) { return texture(noise_tex, p).r; }
void fragment() {
	vec2 q = UV * size / scale; float t = TIME;
	vec2 b = q + vec2(shift.x, 0.0) - look * vec2(4.0, 2.0); b = mix(ART * 0.5, b, 0.988);
	float ban = smoothstep(175.0, 150.0, b.x) * smoothstep(90.0, 330.0, b.y) * smoothstep(440.0, 400.0, b.y) * smoothstep(38.0, 60.0, b.x); b.x += ban * (sin(t * 1.1 + b.y * 0.018) * 3.0 + sin(t * 2.3 + b.y * 0.04) * 1.2);
	float cap = smoothstep(480.0, 640.0, b.x) * smoothstep(860.0, 740.0, b.x) * smoothstep(660.0, 800.0, b.y); b += cap * vec2(sin(t * 1.6 + b.x * 0.03), sin(t * 2.1 + b.x * 0.045)) * 2.2;
	vec3 c = texture(back, b / ART).rgb; float hot = smoothstep(0.22, 0.60, c.r - c.b);
	b += hot * vec2(N(vec2(b.x * 0.006, b.y * 0.006 + t * 0.55)) - 0.5, N(vec2(b.x * 0.007 + 0.4, b.y * 0.005 + t * 0.7)) - 0.5) * vec2(9.0, 16.0); // heat
	float fall = smoothstep(698.0, 706.0, b.x) * smoothstep(764.0, 756.0, b.x) * smoothstep(520.0, 530.0, b.y) * smoothstep(690.0, 640.0, b.y); c = texture(back, b / ART).rgb;
	c *= 1.0 + hot * (0.10 + 0.22 * sin(t * 7.0 + floor(b.x / 90.0) * 2.1) * N(vec2(t * 0.31, b.x * 0.004)) + 0.10 * sin(t * 2.7 + b.x * 0.02)); c += fall * (N(vec2(b.x * 0.05, b.y * 0.006 - t * 0.55)) - 0.45) * 0.30;
	c += vec3(1.0, 0.24, 0.10) * smoothstep(0.35, 0.8, c.r - c.g) * 0.12 * (0.5 + 0.5 * sin(t * 0.8)) * step(b.y, 230.0); // the ring of the eclipse
	float fog = N(vec2(b.x * 0.00055 + t * 0.010, b.y * 0.0011)) * 0.6 + N(vec2(b.x * 0.0013 - t * 0.014, b.y * 0.0023 + 0.3)) * 0.4; float fy = smoothstep(300.0, 720.0, b.y); c = mix(c, vec3(0.235, 0.185, 0.215) + vec3(0.12, 0.03, 0.0) * smoothstep(600.0, 900.0, b.y), smoothstep(0.42, 0.80, fog) * fy * 0.42);
	vec2 sm = (b - vec2(392.0, 560.0)) / vec2(290.0, 250.0); float smk = exp(-dot(sm * sm, sm * sm) * 0.8); float cl = N(vec2(b.x * 0.0009 - t * 0.012, b.y * 0.0016 + t * 0.004)) * 0.65 + N(vec2(b.x * 0.0026 + t * 0.018, b.y * 0.0042)) * 0.35; c = mix(c, mix(vec3(0.052, 0.040, 0.050), vec3(0.205, 0.150, 0.165), smoothstep(0.25, 0.80, cl)), smk * 0.80); // drifting smoke behind the buttons
	vec2 k = q + vec2(shift.y, 0.0) - look * vec2(9.0, 5.0); k = mix(vec2(1200.0, 941.0), k, 0.994 - 0.002 * sin(t * 0.9)); // he breathes
	float cape = smoothstep(1560.0, 1640.0, k.x) * smoothstep(240.0, 280.0, k.y) * smoothstep(520.0, 400.0, k.y); float skirt = smoothstep(700.0, 860.0, k.y) * smoothstep(960.0, 1000.0, k.x) * smoothstep(1130.0, 1100.0, k.x); k += cape * vec2(sin(t * 1.7 + k.x * 0.05), sin(t * 2.2 + k.x * 0.07) * 1.4) * 2.4; k.x += skirt * sin(t * 1.2 + k.y * 0.02) * 3.0;
	vec2 u = (k - vec2(760.0, 0.0)) / vec2(912.0, 941.0); vec4 a = texture(knight, u); a.a *= step(0.0, u.x); float vio = smoothstep(0.05, 0.35, min(a.r * 1.25, a.b) - a.g + (a.b - a.r) * 0.35);
	vec2 h = (k - vec2(1140.0, 385.0)) / vec2(120.0, 160.0); float hole = smoothstep(1.15, 0.6, length(h)); float dark = smoothstep(0.22, 0.06, max(a.r, a.g)) * hole; // inside the wound
	vec2 v = (k - vec2(1140.0, 400.0)) * 0.0021; float n1 = N(v * 1.6 + vec2(t * 0.012, -t * 0.020)), n2 = N(v * 3.7 - vec2(t * 0.022, t * 0.034)); vec3 deep = vec3(0.30, 0.06, 0.85) * pow(smoothstep(0.38, 0.86, n1 * 0.6 + n2 * 0.45), 1.6) * (0.55 + 1.1 * beat); float st = smoothstep(0.90, 0.97, texture(noise_tex, v * 9.0).b) * (0.5 + 0.5 * sin(t * 2.5 + k.x * 0.7));
	a.rgb += dark * (deep + vec3(0.7, 0.6, 1.0) * st * 0.55) + a.rgb * vio * (0.10 + 0.75 * beat + 0.18 * (n2 - 0.5)); float edge = hole * (1.0 - dark) * smoothstep(1.3, 0.8, length(h)); a.rgb += vec3(0.30, 0.10, 0.75) * edge * beat * 0.10;
	float glow = exp(-dot(h * 0.42, h * 0.42)) * (0.05 + 0.10 * beat); c += vec3(0.34, 0.12, 0.72) * glow; c = mix(c, a.rgb, a.a);
	vec2 e = UV - 0.5; c *= 1.0 - smoothstep(0.30, 0.85, dot(e, e) * 1.9) * 0.55; COLOR = vec4(c * fade + (fract(sin(dot(FRAGCOORD.xy + fract(t) * 91.0, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) * 0.016, 1.0);
}
