shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, skip_vertex_transform;
// Grass, wheat, flowers, brush and leaves: pictures on cards, moved by the wind and pushed aside by whoever walks through.
#include "res://shaders/baked.gdshaderinc"
global uniform vec4 cut;
global uniform vec3 stride;
global uniform float gale;
uniform sampler2D card : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D probe_moon : filter_linear, repeat_disable;
uniform sampler2D probe_fire : filter_linear, repeat_disable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec2 cells = vec2(2.0, 2.0);
uniform float leaf = 0.0;
uniform vec3 sunlight = vec3(1.0);
uniform vec3 skylight = vec3(0.4);
uniform float lift = 1.0;
uniform sampler2D soil_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform vec3 soil_tint = vec3(1.0);
varying vec3 wpos; varying float up; varying flat vec4 tone; varying vec3 lit;
void vertex() {
	tone = COLOR; wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; up = 1.0 - UV.y; float t = TIME * (0.9 + 0.5 * gale); float gust = textureLod(noise_tex, wpos.xz * 0.018 - vec2(TIME * 0.035, TIME * 0.012) * (1.0 + gale), 0.0).r;
	float b = (sin(t * 1.7 + wpos.x * 0.7 + wpos.z * 0.5) * 0.35 + (gust - 0.35) * 2.2) * gale;
	if (leaf < 0.5) { // tufts always show their broad side, and lean back when looked down on
		vec3 o = MODEL_MATRIX[3].xyz; float sz = length(MODEL_MATRIX[1].xyz); float sgn = tone.r > 0.5 ? 1.0 : -1.0; vec3 rt = normalize(vec3(INV_VIEW_MATRIX[0].x, 0.0, INV_VIEW_MATRIX[0].z)); float tw = (tone.g - 0.5) * 1.1; rt = normalize(rt + vec3(-rt.z, 0.0, rt.x) * tw);
		vec3 top = normalize(mix(vec3(0.0, 1.0, 0.0), INV_VIEW_MATRIX[1].xyz, 0.62)); wpos = o + rt * VERTEX.x * sgn * sz + top * VERTEX.y * sz;
		float k = up * up; vec2 d = wpos.xz - stride.xz; float n = length(d); vec2 away = d / max(n, 0.01) * smoothstep(0.85, 0.15, n) * smoothstep(1.2, 0.2, abs(wpos.y - stride.y)); wpos += vec3(b * 0.13 + away.x * 0.42, -length(away) * 0.22, b * 0.05 + away.y * 0.42) * k;
		vec2 q = clamp((o.xz - probe_rect.xy) / probe_rect.zw, 0.01, 0.99); lit = moons(textureLod(probe_moon, q, 0.0).rgb) + fires(textureLod(probe_fire, q, 0.0).rgb, o.xz) * 0.9;
	} else { wpos += vec3(sin(t * 2.1 + wpos.y * 1.7 + wpos.x) * 0.045 + b * 0.05, sin(t * 2.7 + wpos.x * 2.0) * 0.022, cos(t * 1.9 + wpos.z * 1.3) * 0.035) * gale; vec3 n = normalize(MODEL_NORMAL_MATRIX * NORMAL); lit = (sunlight * (0.30 + 0.70 * abs(dot(n, sun_dir))) * (0.45 + 0.55 * tone.a) + skylight) * moon_k; }
	VERTEX = (VIEW_MATRIX * vec4(wpos, 1.0)).xyz; NORMAL = normalize((VIEW_MATRIX * vec4(MODEL_NORMAL_MATRIX * NORMAL, 0.0)).xyz);
}
void fragment() {
	vec2 c = vec2(mod(floor(tone.b * 3.99), 2.0), floor(tone.b * 3.99 / 2.0)); vec2 uv = leaf > 0.5 ? UV : (UV + c) / cells; vec4 t = texture(card, uv);
	if (leaf > 0.5) { float l = length(cut.xyz); vec3 d = cut.xyz / l; float al = dot(VERTEX, d); float rr = length(VERTEX - d * al); float n = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715)))); if (n < (1.0 - smoothstep(3.0, 5.6, rr)) * (1.0 - smoothstep(l - 2.0, l - 0.5, al)) * 0.97) discard; }
	float low = 0.0;
	if (leaf < 0.5) { // it comes up out of the soil, and has no bottom edge
		low = smoothstep(0.30, 0.02, up); float nn = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715)))); vec2 px = fwidth(uv) * 1024.0; t.a *= 1.0 + 0.28 * max(0.0, log2(max(px.x, px.y))); // far off, thin blades must not vanish
		if (t.a * smoothstep(-0.02, 0.16, up + (nn - 0.5) * 0.12) < 0.40) discard;
	} else if (t.a < 0.42) discard;
	vec3 hue = leaf > 0.5 ? mix(vec3(1.0), vec3(1.55, 0.62, 0.30), tone.r) * (0.62 + 0.7 * tone.g) : vec3(0.80 + 0.32 * tone.r, 0.86 + 0.18 * tone.g, 0.86 + 0.16 * tone.g) * (0.62 + 0.75 * up);
	vec3 c0 = t.rgb * hue; if (leaf < 0.5) c0 = mix(c0, texture(soil_tex, wpos.xz * 0.36).rgb * soil_tint * 0.62, low); else c0 = mix(vec3(dot(c0, vec3(0.3, 0.55, 0.15))), c0, 0.62);
	ALBEDO = c0 * lit * lift;
}
