shader_type spatial;
render_mode cull_disabled, shadows_disabled;
// Actual opaque scene-lit liquid tube. A directional material sheen is derived
// from the genuine radial normals rather than an emitted red halo or billboard.
void fragment() {
    vec3 N = normalize(NORMAL);
    vec3 V = normalize(VIEW);
    N *= dot(N,V) < 0.0 ? -1.0 : 1.0;
    float roundness = clamp(dot(N,V),0.0,1.0);
    float streak = sin(UV.x * 24.0 - TIME * 6.0 + UV.y * 7.0 + UV2.y * 6.283);
    float ripples = 0.83 + 0.17*streak;
    vec3 key = normalize(V + vec3(-0.42,0.49,0.32));
    vec3 fill = normalize(V + vec3(0.65,-0.12,0.12));
    float broad = pow(clamp(dot(N,key),0.0,1.0),4.5);
    float gloss = pow(clamp(dot(N,key),0.0,1.0),24.0)*ripples;
    float glint = pow(clamp(dot(N,fill),0.0,1.0),45.0)*(0.48+0.52*ripples);
    vec3 body = COLOR.rgb * mix(0.34,1.08,roundness) * (0.87+0.15*streak);
    vec3 sheen = vec3(0.16,0.073,0.062)*broad + vec3(0.37,0.25,0.22)*gloss + vec3(0.13,0.10,0.08)*glint;
    ALBEDO = body + sheen;
    ROUGHNESS = 0.15 + 0.065*(1.0-ripples);
    SPECULAR = 0.78;
    METALLIC = 0.0;
}
