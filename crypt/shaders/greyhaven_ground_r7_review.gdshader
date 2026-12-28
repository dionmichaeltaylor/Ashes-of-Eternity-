shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// R6: six photoscanned, source-grade PBR maps; rgb sRGB albedo, alpha linear roughness.
// Same sampler count, mask, and collision geometry as R4; no expensive parallax.
// No parallax, displacement, tessellation or transparent ground layers on mobile.
uniform sampler2D mud_ar : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D mud_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D scrub_ar : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D scrub_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D setts_ar : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D setts_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D street_mask : filter_linear_mipmap, repeat_disable;
varying vec3 world_position;

vec2 turn_texture(vec2 v) {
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
	// Existing fractal map provides organic mask boundaries and macro moisture variation.
	vec3 macro = texture(noise_tex, p * 0.031 + vec2(0.41,0.79)).rgb;
	vec3 fine = texture(noise_tex, p * 0.097 + vec2(0.93,0.27)).rgb;
	float patch = 0.68*macro.g + 0.32*fine.r;
	float edge = (macro.r - 0.5) * 2.3 + (fine.g - 0.5)*0.80;
	vec2 warp = (macro.rb - vec2(0.5))*0.60;

	// Winding mud track, branched village lanes, grassy clearing where Vessel awakens.
	// The original quest positions remain unchanged; only the material mask changes.
	float center = 0.42*sin(p.y*0.17) + 0.26*sin(p.y*0.39+0.60);
	float road_dist = abs(p.x-center);
	float road = smoothstep(1.65,4.27,road_dist + edge);
	road = mix(road,1.0,smoothstep(31.0,36.4,p.y));
	float cottage_lane = abs(p.y - 0.75*sin(p.x*0.13));
	float common_lane = abs(p.y + 15.0 - 0.45*sin(p.x*0.22));
	float lane = mix(1.0,smoothstep(1.05,3.81,min(cottage_lane,common_lane)+edge),
		1.0-smoothstep(22.0,27.0,abs(p.x)));
	float common = smoothstep(4.9,10.5,length(vec2((p.x+0.3)*0.78,p.y+15.0))+edge);
	float overgrowth = min(road,min(lane,common));
	// Irregular exposed soil in scrub, darker damp pockets near track shoulders.
	float scrub_cover = overgrowth * (0.63+0.37*smoothstep(0.16,0.67,patch));
	float rut_distance = (road_dist-0.90)/0.30;
	float rut = exp(-rut_distance*rut_distance) * (1.0-smoothstep(30.5,36.0,p.y)) *
		(0.40+0.60*macro.g);
	float wet = (1.0-overgrowth)*clamp(smoothstep(.56,.82,patch)*.59+rut*.23,0.0,1.0);
	// Continuous authored cobbled network from the gate, aligned to real
	// corridors/courtyards. The mask shares exact world coordinates with the
	// placement manifest: no stone track through a wall, no mud-only town.
	vec2 map_uv = (p + vec2(43.0,51.0))/vec2(86.0,96.0);
	vec3 paths = texture(street_mask,map_uv).rgb; // R7 review: same sample, B offline footprint-contact mask
	// Preserve the solid stone interior; soften the authored edge only.
	float cobble = smoothstep(0.05,0.91,paths.r);
	scrub_cover *= 1.0-paths.g*.85;
	scrub_cover *= 1.0-cobble;
	wet = mix(wet,clamp(.12+.38*patch,0.0,.50),cobble);

	// 4m material tiles; second rotated, incommensurate mud period breaks repetition.
	// The authored mud itself no longer contains the source scan's diagonal track pattern.
	vec2 uv0=p*.39+warp*.25;
	vec2 uv1=turn_texture(p)*.31+warp.yx*.25+vec2(.37,.71);
	vec2 uv_scrub=p*.46+warp*.23+vec2(.11,.39);
	// Photographic paved setts: roughly 0.25–0.35m individual stones.
	vec2 uv_setts=p*.417+warp*.025+vec2(.63,.19);
	vec4 ma=texture(mud_ar,uv0);
	vec4 mb=texture(mud_ar,uv1);
	// Spatially vary the repeat period without averaging away the actual photographed grain.
	float mud_mix=smoothstep(.28,.70,macro.r);
	vec4 mud=mix(ma,mb,mud_mix);
	vec4 scrub=texture(scrub_ar,uv_scrub);
	vec4 setts=texture(setts_ar,uv_setts);
	mud.rgb*= (0.83+0.30*macro.b)*(1.0-0.095*rut);
	scrub.rgb*= (0.91+0.17*macro.r)*vec3(.98,1.00,.96);
	// Darker rain-worn stone, softly varied by real multiscale moisture.
	// Leave source setts normal/roughness channel untouched; damp pockets
	// are not uniformly blue pavement and dry crests still read in shadow.
	float stone_damp = smoothstep(.28,.71,0.62*macro.b + 0.38*fine.b);
	setts.rgb *= mix(.86,.70,stone_damp) * mix(vec3(1.025,1.00,.97),vec3(.99,1.00,1.01),stone_damp);
	vec4 pal=mix(mud,scrub,scrub_cover);
	pal=mix(pal,setts,cobble);
	ALBEDO=pal.rgb * mix(vec3(1.04,1.02,0.98),vec3(.89,.91,.93),wet) * mix(.66,1.0,paths.b);
	ROUGHNESS=clamp(pal.a-wet*.13-cobble*stone_damp*.06,.43,.98);
	METALLIC=0.0;
	SPECULAR=mix(.27,.44,wet);

	vec3 nm0=texture(mud_n,uv0).xyz*2.0-1.0;
	vec3 nm1=texture(mud_n,uv1).xyz*2.0-1.0;
	nm1.xy=unturn_normal(nm1.xy);
	vec3 nm=normalize(mix(nm0,nm1,mud_mix)+vec3(0.0,0.0,0.0001));
	vec3 ng=texture(scrub_n,uv_scrub).xyz*2.0-1.0;
	vec3 ns=texture(setts_n,uv_setts).xyz*2.0-1.0;
	vec3 nrm=mix(mix(nm,ng,scrub_cover),ns,cobble);
	NORMAL_MAP=normalize(nrm+vec3(0.0,0.0,.0001))*.5+.5;
	NORMAL_MAP_DEPTH=mix(.84,1.00,cobble);
	// Subtle ambient contact attenuation in damp ground/stone recesses; direct lights still
	// drive shape, not painted high-frequency shadow lines.
	AO=clamp(.91+.07*pal.a-.05*wet,.83,1.0)*mix(.72,1.0,paths.b);
}
