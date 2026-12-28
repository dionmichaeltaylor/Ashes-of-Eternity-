shader_type canvas_item;
// Approved distinct transparent R2 art. No UV sway or artificial warping.
uniform float fade = 1.0;
void fragment(){
 vec4 c=texture(TEXTURE,UV);
 float violet=smoothstep(.08,.35,c.b-c.g)*smoothstep(.30,.75,c.b);
 float pulse=.035+.025*sin(TIME*1.25);
 c.rgb+=vec3(.36,.13,.72)*violet*pulse;
 COLOR=vec4(c.rgb,c.a*fade);
}
