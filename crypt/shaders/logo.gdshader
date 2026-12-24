shader_type canvas_item;
// The tentacles in the title curl and uncurl; the letters stay where they are.
uniform sampler2D sway : filter_linear_mipmap, repeat_disable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform float fade = 1.0;
void fragment() {
	float t = TIME; float w = textureLod(sway, UV, 3.5).r; w = max(w, textureLod(sway, UV, 5.0).r * 1.3); vec2 u = UV; vec2 a = vec2(texture(noise_tex, UV * 0.9 + vec2(t * 0.020, 0.0)).r, texture(noise_tex, UV * 0.9 + vec2(0.4, t * 0.024)).g) - 0.5;
	u += w * (a * 0.075 + vec2(sin(t * 1.1 + UV.x * 14.0), sin(t * 1.4 + UV.x * 11.0 + 1.0)) * 0.0055); vec4 c = texture(TEXTURE, u); float vio = smoothstep(0.08, 0.35, c.b - c.g) * smoothstep(0.35, 0.8, c.b);
	float bone = 1.0 - smoothstep(0.10, 0.34, max(c.r, c.b) - min(c.g, min(c.r, c.b)) * 0.92); c.rgb = mix(c.rgb * 1.12, pow(c.rgb, vec3(0.80)) * vec3(1.62, 1.56, 1.52), bone);
	c.rgb += vec3(0.45, 0.18, 0.9) * vio * (0.25 + 0.45 * sin(t * 1.25)); float wet = pow(max(0.0, 1.0 - abs(fract(UV.x * 0.8 + UV.y * 0.35 - t * 0.09) - 0.5) * 14.0), 2.0); c.rgb += c.rgb * wet * 0.55;
	float sh = texture(TEXTURE, u + vec2(-0.006, -0.012)).a * 0.6 + textureLod(TEXTURE, u, 5.0).a * 0.55; COLOR = vec4(c.rgb * c.a, max(c.a, min(sh, 1.0) * 0.8)); COLOR.rgb /= max(COLOR.a, 0.001); COLOR.a *= fade;
}
