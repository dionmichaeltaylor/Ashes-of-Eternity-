shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// Parting earth, never an emissive spell circle: irregular physical shadowed
// fissures radiate through soil as the Hollow claws up at the actual spawn.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
instance uniform float phase = 0.0;
instance uniform float fade_out = 0.0;
varying vec2 local;
void vertex(){ local=UV*2.0-1.0; }
void fragment(){
 vec2 p=local; float r=length(p),a=atan(p.y,p.x);
 vec3 n=texture(noise_tex,p*.66+vec2(.31,.13)).rgb;
 float edge=texture(noise_tex,p*2.8+vec2(.19,.63)).g;
 float ang=a*1.114+ (n.r-.5)*2.1+(edge-.5)*.30;
 float id=floor(ang),branch=abs(fract(ang)-.5)*2.0;
 float end=.48+.47*fract(sin(id*27.9+4.21)*4381.57);
 float width=.12*max(0.,1.-r/max(.15,end))+.025;
 float slit=1.-smoothstep(width*.44,width,branch*max(r,.09));
 slit*=1.-smoothstep(end*.87,end,r);
 float reveal=smoothstep(r*.76,r*.76+.12,phase+.09);
 float chipped=(1.-smoothstep(.04,.15,abs(n.b-.53)))*(1.-smoothstep(.50,.95,r))*.34;
 float dark_core=(1.-smoothstep(.09,.45,r+(n.r-.5)*.13))*.65;
 float alpha=clamp(max(slit*.97+chipped,dark_core)*reveal,0.,.95)*(1.-fade_out);
 ALBEDO=mix(vec3(.075,.058,.042),vec3(.018,.013,.010),slit);
 ROUGHNESS=.98;SPECULAR=.12;METALLIC=0.;ALPHA=alpha;
}
