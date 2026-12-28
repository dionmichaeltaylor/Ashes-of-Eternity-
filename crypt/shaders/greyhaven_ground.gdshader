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

vec2 turn_texture(vec2 v) {
	// A second, incommensurate angle and repeat period breaks the source scan's diagonal tracks.
	return vec2(0.759*v.x - 0.651*v.y, 0.651*v.x + 0.759*v.y);
}
vec2 unturn_normal(vec2 v) {
	return vec2(0.759*v.x + 0.651*v.y, -0.651*v.x + 0.759*v.y);
}
void vertex() {
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	vec2 p = world_position.xz;
	// Low-frequency fractal field and finer weathering reuse existing RGB noise; two samples.
	vec3 macro = texture(noise_tex, p * 0.033 + vec2(0.41,0.79)).rgb;
	vec3 fine = texture(noise_tex, p * 0.092 + vec2(0.93,0.27)).rgb;
	float patch = 0.72*macro.g + 0.28*fine.r;
	float edge = (macro.r - 0.5) * 1.9 + (fine.g - 0.5)*0.65;
	vec2 warp = (macro.rb - vec2(0.5))*0.75;
	vec2 uv = p*0.46 + warp;
	vec2 uv_mud0 = p*0.34 + warp;
	vec2 uv_mud1 = turn_texture(p)*0.24 + warp.yx + vec2(0.37,0.71);

	// Coherent organic road winding along the actual approach, then worn branches to
	// cottages and the common. Edge is irregular, not a repeating rectangular carpet.
	float center = 0.42*sin(p.y*0.17) + 0.26*sin(p.y*0.39+0.60);
	float road_dist = abs(p.x-center);
	float road = smoothstep(1.65,4.25,road_dist + edge);
	float cottage_lane = abs(p.y - 0.75*sin(p.x*0.13));
	float common_lane = abs(p.y + 15.0 - 0.45*sin(p.x*0.22));
	float lane = mix(1.0,smoothstep(1.0,3.7,min(cottage_lane,common_lane)+edge),
		1.0-smoothstep(22.0,27.0,abs(p.x)));
	float common = smoothstep(5.1,10.8,length(vec2((p.x+0.3)*0.73,p.y+15.0))+edge);
	float overgrowth = min(road,min(lane,common));
	// Slightly damp, longitudinal wheel ruts and muddy shoulders, never the strong
	// baked diagonal scan pattern from the first candidate.
	float rut_distance = (road_dist-0.92)/0.26;
	float rut = exp(-rut_distance*rut_distance) *
		(1.0-smoothstep(8.0,13.0,-p.y))*(0.45+0.55*macro.g);
	float wet = (1.0-overgrowth) * clamp(smoothstep(0.60,0.84,patch)*0.65+rut*0.25,0.0,1.0);
	float town = 1.0-smoothstep(11.0,17.0,p.y);
	float broken_patch = 0.20+0.68*smoothstep(0.23,0.73,patch);
	float plaza = (1.0-common)*broken_patch;
	float road_gravel = (1.0-road)*town*(0.08+0.25*smoothstep(0.34,0.73,patch));
	float cobble = clamp(max(plaza,road_gravel),0.0,0.88);

	// Preserve fine photographic dirt, but compress the high contrast of the repeating
	// baked wheel tracks. Rotated second sample breaks their orientation and period.
	vec3 mud0=texture(dirt_tex,uv_mud0).rgb;
	vec3 mud1=texture(dirt_tex,uv_mud1).rgb;
	vec3 mud_scan=mix(mud0,mud1,0.50);
	vec3 dirt=mix(vec3(0.132,0.116,0.090),mud_scan*vec3(1.02,0.98,0.90),0.35);
	dirt *= (0.83+0.29*macro.b)*(1.0-0.10*rut);
	vec3 grass=texture(grass_tex,uv).rgb * mix(vec3(0.82,0.91,0.72),vec3(1.03,1.02,0.89),macro.r);
	float intact = 0.10+0.72*smoothstep(0.56,0.83,patch);
	vec3 worn_flags = texture(crack_tex,turn_texture(p)*0.27+warp).rgb;
	vec3 laid_setts = texture(cobble_tex,uv*0.72).rgb;
	vec3 setts=mix(worn_flags,laid_setts,intact)*(0.73+0.25*macro.b);
	vec3 pal=mix(dirt,grass,overgrowth);
	pal=mix(pal,setts,cobble);
	ALBEDO=pal*mix(vec3(0.82,0.79,0.74),vec3(0.69,0.69,0.70),wet);
	ROUGHNESS=clamp(mix(0.94,0.57,wet)-cobble*0.07,0.47,0.98);
	METALLIC=0.0;
	SPECULAR=mix(0.27,0.41,wet);
	vec3 nm0=texture(dirt_normal,uv_mud0).xyz*2.0-1.0;
	vec3 nm1=texture(dirt_normal,uv_mud1).xyz*2.0-1.0;
	nm1.xy=unturn_normal(nm1.xy);
	vec3 dirt_n=normalize(mix(nm0,nm1,0.5))*0.5+0.5;
	vec3 grass_n=texture(grass_normal,uv).xyz;
	vec3 crack_n=texture(crack_normal,turn_texture(p)*0.27+warp).xyz*2.0-1.0;
	crack_n.xy=unturn_normal(crack_n.xy);
	vec3 cobble_n=mix(normalize(crack_n)*0.5+0.5,texture(cobble_normal,uv*0.72).xyz,intact);
	NORMAL_MAP=mix(mix(dirt_n,grass_n,overgrowth),cobble_n,cobble);
	NORMAL_MAP_DEPTH=mix(0.36,0.73,cobble);
}
