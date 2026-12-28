shader_type canvas_item;
// Approved distinct transparent R2 art. No UV sway or artificial warping.
uniform float fade = 1.0;
void fragment(){
 vec4 c=texture(TEXTURE,UV);
 float violet=smoothstep(.08,.35,c.b-c.g)*smoothstep(.30,.75,c.b);
 float pulse=.035+.025*sin(TIME*1.25);
 // Modest metallic lift, alpha and the owner-approved silhouette unchanged.
 float luma=dot(c.rgb,vec3(.2126,.7152,.0722));
 float lift=1.14+.09*smoothstep(.10,.65,luma);
 c.rgb=min(c.rgb*lift,vec3(1.0));
 c.rgb+=vec3(.36,.13,.72)*violet*pulse;
 COLOR=vec4(c.rgb,c.a*fade);
}
