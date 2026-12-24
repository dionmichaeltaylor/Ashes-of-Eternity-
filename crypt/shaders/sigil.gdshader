shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, cull_disabled;
// A circle of signs burnt into the floor by whatever the staff is calling.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
instance uniform vec4 tint = vec4(0.7, 0.6, 1.0, 1.0);
instance uniform float open = 1.0;
float h(float n) { return fract(sin(n * 91.7) * 4375.5); }
float ring(float r, float at, float w) { return smoothstep(w, 0.0, abs(r - at)); }
void vertex() { vec4 v = MODELVIEW_MATRIX * vec4(VERTEX, 1.0); v.xyz += normalize(-v.xyz) * 0.15; POSITION = PROJECTION_MATRIX * v; }
void fragment() {
	vec2 p = UV * 2.0 - 1.0; float r = length(p) / max(open, 0.02), a = atan(p.y, p.x); if (r > 1.0) discard; float L = 0.0;
	L += ring(r, 0.95, 0.012) + ring(r, 0.76, 0.009) + ring(r, 0.42, 0.010) * 0.8; float a1 = a + TIME * 0.35; float c = a1 / 6.28318 * 18.0; float id = floor(c); vec2 g = vec2(fract(c) - 0.5, (r - 0.855) / 0.17); // signs between the rings
	float s1 = h(id), s2 = h(id + 7.0), s3 = h(id + 13.0); float st = smoothstep(0.07, 0.02, abs(g.x - (s1 - 0.5) * 0.3)) * step(abs(g.y), 0.36); st = max(st, smoothstep(0.09, 0.02, abs(g.y - (s2 - 0.5) * 0.5 - g.x * (s3 - 0.5) * 2.0)) * step(abs(g.x), 0.26)); st = max(st, step(0.5, s3) * smoothstep(0.07, 0.02, abs(length(g * vec2(1.0, 0.9) - vec2(0.0, (s1 - 0.5) * 0.3)) - 0.16))); L += st * 0.9;
	float a2 = a - TIME * 0.55; for (int i = 0; i < 2; i++) { float b = mod(a2 + float(i) * 0.4488, 0.8976) - 0.4488; float e = cos(0.4488) * 0.74 / max(cos(b), 0.2); L += smoothstep(0.012, 0.0, abs(r - e)) * 0.6; }
	float n = texture(noise_tex, p * 0.8 + TIME * 0.05).r; float glow = exp(-r * r * 3.0) * 0.10 + ring(r, 0.86, 0.16) * 0.06; ALBEDO = (tint.rgb * L * smoothstep(0.22, 0.75, n) * 0.62 + mix(tint.rgb, vec3(1.0), 0.5) * L * L * smoothstep(0.45, 0.8, n) * 0.22 + tint.rgb * glow) * tint.a;
}
