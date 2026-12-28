shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

// A compressed incandescent head with semi-transparent, turbulent flame vapour.
// Contour and colour are separate; no hard white polygon/star or additive fog.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
instance uniform float seed = 0.0;
instance uniform float fade = 1.0;
instance uniform float power = 1.0;
void fragment() {
    float x = UV.x;
    float y = UV.y * 2.0 - 1.0;
    float n = texture(noise_tex, vec2(x * 2.8 + TIME * 1.6 + seed, UV.y * 1.8 + seed * 0.6)).r;
    float n2 = texture(noise_tex, vec2(x * 6.9 + TIME * 2.3 + seed * 2.0, UV.y * 3.0 - TIME * 0.24)).g;
    float n3 = texture(noise_tex, vec2(x * 1.1 + TIME * 0.8, UV.y * 2.5 + seed * 3.0)).r;
    float rise = pow(smoothstep(0.015, 0.69, x), 0.66);
    float nose = sqrt(max(0.0,1.0-smoothstep(0.72,0.99,x)));
    float width = 0.77 * rise * nose;
    float curl = ((n - 0.5) * 0.32 + sin(x * 10.0 + TIME * 7.0 + seed * 13.0) * 0.10) * (1.0-x);
    float contour = abs(y-curl) / max(0.035,width*(0.80+0.43*n2));
    float feather = 1.0-smoothstep(0.39,1.19,contour);
    float gust = smoothstep(0.05,0.63,n*0.72+n3*0.35);
    float body = feather * (0.35+0.65*gust);
    float lobe_width = 0.075 + 0.06*n2;
    float branch = sin(x*8.0 + seed*8.0 + TIME*4.0) * (1.0-x) * 0.35;
    float lick = (1.0 - smoothstep(lobe_width*0.25,lobe_width+0.07,abs(y-curl-branch)))
        * smoothstep(0.015,0.14,x)*(1.0-smoothstep(0.48,0.82,x))*gust;
    float haze = (1.0-smoothstep(0.72,1.48,contour))*smoothstep(0.04,0.29,x)
        *(1.0-smoothstep(0.77,0.98,x))*0.19;
    float heat = clamp((1.0-contour)*0.70 + n*0.25+n2*0.18,0.0,1.0);
    float head = smoothstep(0.48,0.69,x)*(1.0-smoothstep(0.81,0.99,x));
    float core = smoothstep(0.69,0.95,heat)*head;
    vec3 ember = vec3(0.39,0.035,0.004);
    vec3 flame = vec3(1.03,0.22,0.012);
    vec3 amber = vec3(1.12,0.52,0.061);
    vec3 hot = vec3(1.10,0.89,0.45);
    vec3 c = mix(ember,flame,smoothstep(0.04,0.31,heat));
    c = mix(c,amber,smoothstep(0.32,0.74,heat));
    c = mix(c,hot,core*0.75);
    ALBEDO = c*power;
    ALPHA = min(max(body,lick*0.62)+haze,0.88)*fade;
}
