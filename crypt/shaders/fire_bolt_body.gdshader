shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

// Layered, alpha-composited fire silhouette for the isometric camera.
// UV.x increases toward the real projectile contact. Nothing here owns damage.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
instance uniform float seed = 0.0;
instance uniform float fade = 1.0;
instance uniform float power = 1.0;
void fragment() {
    float x = UV.x;
    float y = UV.y * 2.0 - 1.0;
    float n = texture(noise_tex, vec2(x * 1.9 + TIME * 0.95 + seed, UV.y * 1.25 + seed * 0.6)).r;
    float n2 = texture(noise_tex, vec2(x * 4.6 + TIME * 1.85 + seed * 2.0, UV.y * 2.2 - TIME * 0.12)).g;
    // A compressed hot head and three uneven tongues pulling away behind it.
    float rise = pow(smoothstep(0.015, 0.72, x), 0.48);
    float nose = sqrt(max(0.0, 1.0 - smoothstep(0.70, 0.99, x)));
    float width = 0.82 * rise * nose;
    float curl = (sin(x * 12.0 + TIME * 8.0 + seed * 17.0) * 0.20
                + (n - 0.5) * 0.26) * (1.0 - x);
    float bodydist = abs(y - curl) / max(0.035, width * (0.84 + 0.26 * n2));
    float body = 1.0 - smoothstep(0.67, 1.0, bodydist);
    float tailwidth = 0.15 * nose * smoothstep(0.0, 0.24, x);
    float split = sin(x * 7.0 + seed * 6.0) * (1.0 - x);
    float lobe_a = 1.0 - smoothstep(tailwidth * 0.35, tailwidth + 0.018,
        abs(y - curl - split * 0.56));
    float lobe_b = 1.0 - smoothstep(tailwidth * 0.38, tailwidth + 0.016,
        abs(y - curl + split * 0.43));
    float tongues = max(lobe_a, lobe_b) * smoothstep(0.01, 0.12, x)
        * (1.0 - smoothstep(0.53, 0.84, x));
    tongues *= smoothstep(0.08, 0.50, n + n2 * 0.26);
    float a = max(body, tongues * 0.82) * fade;
    // Not additive white haze: incandescent amber is kept visible on gray/bright ground.
    float heat = clamp((1.0 - bodydist) * 0.9 + n * 0.32 + n2 * 0.12, 0.0, 1.0);
    float hot_head = smoothstep(0.48, 0.75, x) * (1.0 - smoothstep(0.84, 1.0, x));
    float inner = smoothstep(0.68, 0.94, heat) * (0.36 + hot_head * 0.64);
    vec3 outer = vec3(0.58, 0.055, 0.008);
    vec3 amber = vec3(1.15, 0.34, 0.026);
    vec3 gold = vec3(1.18, 0.73, 0.16);
    vec3 ivory = vec3(1.12, 1.00, 0.65);
    vec3 c = mix(outer, amber, smoothstep(0.08, 0.48, heat));
    c = mix(c, gold, smoothstep(0.47, 0.85, heat));
    c = mix(c, ivory, inner);
    ALBEDO = c * power;
    ALPHA = min(a, 0.97);
}
