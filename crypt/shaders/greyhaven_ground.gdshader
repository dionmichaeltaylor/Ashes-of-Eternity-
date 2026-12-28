shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform sampler2D dirt_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dirt_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grass_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grass_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cobble_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cobble_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D crack_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D crack_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
varying vec3 world_position;
void vertex() {
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	vec2 p = world_position.xz;
	vec2 uv = p * 0.46;
	// Main muddy road, branches through the cottages, then irregular hand-laid tavern common.
	float edge = (texture(noise_tex, p * 0.068).r - 0.5) * 1.9;
	float road = smoothstep(1.8, 4.6, abs(p.x) + edge);
	float lane = mix(1.0, smoothstep(1.0, 4.0, min(abs(p.y), abs(p.y+15.0)) + edge), 1.0-smoothstep(26.0,30.0, abs(p.x)));
	float common = smoothstep(6.5, 12.5, length(vec2(p.x * 0.78, p.y + 15.0)) + edge);
	float overgrowth = min(road, min(lane, common));
	float patch = 0.72 * texture(noise_tex, p * 0.043 + vec2(0.87,1.37)).g + 0.28 * texture(noise_tex, p * 0.13 + vec2(1.01,0.71)).r;
	float cobble = (1.0-common) * (0.28+0.69*smoothstep(0.24,0.68,patch));
	float gravel = smoothstep(0.18,0.32,patch) * 0.18 * (1.0-road) * (1.0-smoothstep(-5.0,12.0,p.y));
	cobble = max(cobble, gravel);
	vec3 dirt = texture(dirt_tex, uv*0.7).rgb;
	vec3 grass = texture(grass_tex,uv).rgb * vec3(0.86,0.93,0.72);
	float intact = smoothstep(0.60,0.82,patch) * 0.75 + 0.15;
	vec3 setts = mix(texture(crack_tex, uv*0.56).rgb, texture(cobble_tex, uv*0.85).rgb, intact);
	vec3 pal = mix(dirt, grass, overgrowth);
	pal = mix(pal, setts, cobble);
	float wet = (1.0-overgrowth) * smoothstep(0.65,0.86,patch);
	ALBEDO = pal * mix(vec3(0.64,0.58,0.51), vec3(0.53,0.54,0.55), wet) * (0.86+0.18*patch);
	ROUGHNESS = mix(0.91,0.35,wet*0.66) - cobble*0.11;
	METALLIC = 0.0;
	SPECULAR = 0.35;
	vec3 n0 = texture(dirt_normal,uv*0.7).xyz;
	vec3 n1 = texture(grass_normal,uv).xyz;
	vec3 n2 = mix(texture(crack_normal,uv*0.56).xyz, texture(cobble_normal,uv*0.85).xyz, intact);
	NORMAL_MAP = mix(mix(n0,n1,overgrowth),n2,cobble);
	NORMAL_MAP_DEPTH = mix(0.42,0.8,cobble);
}
