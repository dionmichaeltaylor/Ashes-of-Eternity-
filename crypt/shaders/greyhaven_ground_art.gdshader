shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Ground art: source-grade CC0 scans, height-aware irregular paving-to-earth transitions.
// Ground remains one opaque plane, no parallax/extra draw call; authored contextual channels.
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
uniform float architecture_contact : hint_range(0.0, 1.0) = 0.0;
uniform float contact_darkness : hint_range(0.0, 0.5) = 0.18;
// Reversible palette/microrelief correction; no new fetch, pass or texture.
uniform float ground_style_r2 : hint_range(0.0, 1.0) = 0.0;
// R3 builds on the R2 relief, preserving exact R2 with zero.
uniform float ground_style_r3 : hint_range(0.0, 1.0) = 0.0;
// R2 relief benchmark: same 4 albedo/normal pairs, sampled once per layer.
uniform float surface_relief_style : hint_range(0.0, 1.0) = 0.0;
uniform sampler2D ground_context : filter_linear_mipmap, repeat_disable;
uniform sampler2D cobble_height_ao : filter_linear_mipmap, repeat_enable;
uniform sampler2D litter_ar : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D litter_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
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
	vec3 paths = texture(street_mask,map_uv).rgb;
	// R7/R8 packed B is actual footprint-contact shading; retain it with
	// slightly softer attenuation in the R2 damp, source-scanned ground.
	float footprint_contact=mix(1.0,mix(1.0-contact_darkness,1.0,paths.b),architecture_contact);
	// Preserve the solid stone interior; soften the authored edge only.
	vec3 ctx=texture(ground_context,map_uv).rgb;
	if(surface_relief_style > 0.5) {
		// Exact R2 scan material scales in metres: 2.35m mud, 2.51m grass,
		// 2.4m uneven setts and 2m mossy cobble. Actual authored street mask
		// aligns to EVERY district, not a separate floating strip or box.
		vec2 uvm=p/2.35; vec2 uvg=p/2.51; vec2 uvs=p/2.4; vec2 uvl=p/2.0;
		vec2 ha=texture(cobble_height_ao,uvs).rg;
		float verge=4.0*paths.r*(1.0-paths.r);
		float edge_relief=(ha.r-.45)*.30 + (fine.r-.5)*.14;
		float roadstone=smoothstep(.13,.86,paths.r+edge_relief*verge)*(1.0-ctx.r*.96);
		float wear=smoothstep(.24,.76,macro.r);
		float moss=(1.0-smoothstep(.45,.88,paths.r))*.72;
		moss=max(moss,ctx.g*.24 + smoothstep(.46,.74,macro.g)*.15);
		moss=clamp(moss,0.0,.88);
		float town=1.0-max(smoothstep(20.,24.,p.y),smoothstep(30.,35.,abs(p.x)));
		// More plantable shoulder area in all town districts; dirt around
		// footprints and traffic, never indiscriminate grass over a lane.
		float grassland=overgrowth*(.28+.72*smoothstep(.30,.69,patch));
		grassland=clamp(max(grassland*.7,ctx.g*.58)*(.94-.26*town)*(1.0-ctx.r*.83)*paths.b,0.,1.);
		vec4 soil=texture(mud_ar,uvm);
		vec4 grass=texture(scrub_ar,uvg);
		vec4 stone=texture(setts_ar,uvs);
		vec4 mossstone=texture(litter_ar,uvl);
		soil.rgb=mix(soil.rgb,vec3(dot(soil.rgb,vec3(.2126,.7152,.0722))),.20)*.77;
		grass.rgb=mix(grass.rgb,vec3(dot(grass.rgb,vec3(.2126,.7152,.0722))),.24)*.60;
		stone.rgb=mix(stone.rgb,vec3(dot(stone.rgb,vec3(.2126,.7152,.0722))),.27)*.60;
		mossstone.rgb=mix(mossstone.rgb,vec3(dot(mossstone.rgb,vec3(.2126,.7152,.0722))),.26)*.72;
		vec4 surface=mix(mix(soil,grass,grassland),mix(stone,mossstone,moss),roadstone);
		float humidity=clamp(.15+.38*wear+ctx.b*.22,0.0,.66);
		ALBEDO=surface.rgb*mix(.81,1.12,patch)*mix(1.0,.82,humidity)*footprint_contact;
		ROUGHNESS=clamp(surface.a*.86-humidity*.06,.40,.98);
		METALLIC=0.0;SPECULAR=mix(.24,.32,humidity);
		vec3 nm=normalize(mix(texture(mud_n,uvm).xyz,texture(scrub_n,uvg).xyz,grassland)*2.-1.);
		vec3 ns=normalize(mix(texture(setts_n,uvs).xyz,texture(litter_n,uvl).xyz,moss)*2.-1.);
		NORMAL_MAP=normalize(mix(nm,ns,roadstone)+vec3(0.,0.,.0001))*.5+.5;
		NORMAL_MAP_DEPTH=mix(.82,.92,roadstone);
		AO=mix(.90,.82+.18*ha.g,roadstone)*mix(.87,1.0,paths.b);
	} else {
	// Material choices derive from the actual planted plots and shaded foundation
	// edges. No separate rectangular geometry overlays or full-floor fake noise.
	float verge=4.0*paths.r*(1.0-paths.r);
	float town=1.0-max(smoothstep(20.0,24.0,p.y),smoothstep(30.0,35.0,abs(p.x)));
	float dirt_core=clamp(ctx.r*.97,0.0,1.0);
	float litter_cover=max(ctx.g*.66,verge*.25*smoothstep(.31,.71,macro.g));
	litter_cover=max(litter_cover,dirt_core*.25);
	float field_scrub=scrub_cover*(1.0-town);

	// Source-ground scales: 2.35m moist forest soil, 3m leaf litter, 2.4m source setts.
	vec2 uv0=p*.4255+warp*.14;
	vec2 uv1=turn_texture(p)*.365+warp.yx*.14+vec2(.37,.71);
	vec2 uv_scrub=p*.46+warp*.23+vec2(.11,.39);
	vec2 uv_litter=p*.333+warp*.07+vec2(.14,.43);
	vec2 uv_setts=p*.417+vec2(.63,.19);
	// Actual scan height enables discrete raised stone remnants at road shoulders;
	// the cobble interior remains solid and intact. No displacement to collision.
	vec2 ha=texture(cobble_height_ao,uv_setts).rg;
	float edge_height=(ha.r-.47)*.44;
	float cobble=smoothstep(.15,.85,paths.r+edge_height*verge+(fine.g-.5)*.09*verge);
	cobble*=1.0-dirt_core*.97;
	litter_cover*=1.0-cobble*.92;
	field_scrub*=1.0-cobble;
	float mud_mix=smoothstep(.28,.70,macro.r);
	vec4 mud=mix(texture(mud_ar,uv0),texture(mud_ar,uv1),mud_mix);
	vec4 scrub=texture(scrub_ar,uv_scrub);
	vec4 litter=texture(litter_ar,uv_litter);
	vec4 setts=texture(setts_ar,uv_setts);
	// The source images retain surface-specific grain and colors; only restrained
	// palette correction in linear space reproduces overcast gothic stone/earth.
	mud.rgb=mix(mud.rgb,vec3(dot(mud.rgb,vec3(.2126,.7152,.0722))),.35)*mix(.94,.84,dirt_core)*vec3(.93,.97,1.02);
	litter.rgb=mix(litter.rgb,vec3(dot(litter.rgb,vec3(.2126,.7152,.0722))),.29)*vec3(.48,.57,.49);
	setts.rgb=mix(setts.rgb,vec3(dot(setts.rgb,vec3(.2126,.7152,.0722))),.43)*vec3(.67,.71,.76);
	if (ground_style_r2 > 0.0) {
		// Correct existing palette in linear space: no blue cast on the stone.
		// Broad weather/moisture patches interrupt the repeating setts pattern
		// using the already sampled noise; source stone joints stay visible.
		vec3 neutral_setts = setts.rgb * vec3(.76/.67,.73/.71,.69/.76);
		float weather = smoothstep(.25,.76,macro.g);
		neutral_setts *= mix(.88,1.07,weather);
		setts.rgb = mix(setts.rgb,neutral_setts,ground_style_r2);
		// A small albedo-dependent neutral earthy mix reduces the extreme high
		// frequency speckle without altering the boundaries or normal texture.
		vec3 earth_mid = vec3(.090,.076,.059)*mix(.78,1.16,patch);
		mud.rgb = mix(mud.rgb,mix(mud.rgb*vec3(1.04,.99,.92),earth_mid,.16),ground_style_r2);
	}
	// Locally tint the existing stone, never the entire image. Reuse the broad
	// noise samples already in the shader for meter-scale moisture patches.
	float r3_weather = smoothstep(.26,.76,.65*macro.g+.35*fine.b);
	if (ground_style_r3 > 0.0) {
		vec3 cooler_setts=setts.rgb*vec3(.68/.76,.73/.73,.82/.69);
		// Gently widen inter-stone group variation without smearing the joints.
		cooler_setts*=mix(.86,1.09,r3_weather)/mix(.88,1.07,smoothstep(.25,.76,macro.g));
		setts.rgb=mix(setts.rgb,cooler_setts,ground_style_r3);
		// Re-establish the approved dark damp soil, with restrained green edges.
		// Reduce earth luminance, not saturation of nearby foliage or stone.
		mud.rgb=mix(mud.rgb,mud.rgb*mix(.63,.72,r3_weather)*vec3(.94,1.0,1.07),ground_style_r3);
		litter.rgb=mix(litter.rgb,litter.rgb*.78,ground_style_r3);
		field_scrub*=mix(1.0,.92,ground_style_r3);
	}
	float stone_wet=clamp(.27+.35*smoothstep(.32,.72,macro.g)+ctx.b*.42,.08,.88);
	wet=mix(wet,stone_wet,cobble);
	wet=max(wet,ctx.b*.82);
	vec4 pal=mix(mud,scrub,field_scrub);
	pal=mix(pal,litter,litter_cover);
	pal=mix(pal,setts,cobble);
	// Water darkens only actual damp patches; roughness changes rather than
	// indiscriminate blue/gloss tinting. Ambient/local lamp still drive highlights.
	vec3 wet_tint=mix(vec3(.64,.71,.79),vec3(.70,.69,.66),ground_style_r2);
	wet_tint=mix(wet_tint,mix(vec3(.64,.69,.73),vec3(.67,.70,.75),cobble),ground_style_r3);
	ALBEDO=pal.rgb*mix(vec3(1.025,1.015,1.0),wet_tint,wet)*footprint_contact;
	ROUGHNESS=clamp(mix(mix(pal.a-.06*cobble,.29,wet*.86),mix(pal.a-.03*cobble,.47,wet*.66),ground_style_r2)+ground_style_r3*cobble*(r3_weather-.5)*.06,.29,.98);
	METALLIC=0.0;
	SPECULAR=mix(mix(.30,.51,wet),mix(.26,.38,wet),ground_style_r2);
	vec3 nm0=texture(mud_n,uv0).xyz*2.0-1.0;
	vec3 nm1=texture(mud_n,uv1).xyz*2.0-1.0;
	nm1.xy=unturn_normal(nm1.xy);
	vec3 nm=normalize(mix(nm0,nm1,mud_mix)+vec3(0,0,.0001));
	vec3 ng=texture(scrub_n,uv_scrub).xyz*2.0-1.0;
	vec3 nl=texture(litter_n,uv_litter).xyz*2.0-1.0;
	vec3 ns=texture(setts_n,uv_setts).xyz*2.0-1.0;
	vec3 nrm=mix(mix(mix(nm,ng,field_scrub),nl,litter_cover),ns,cobble);
	NORMAL_MAP=normalize(nrm+vec3(0,0,.0001))*.5+.5;
	NORMAL_MAP_DEPTH=mix(mix(.88,1.09,cobble),mix(.69,.78,cobble),ground_style_r2);
	AO=clamp(mix(.94-.06*ctx.g,.80+.20*ha.g,cobble)-.04*wet,.78,1.0)*mix(.90,1.0,footprint_contact);
	}
}
