shader_type spatial;
render_mode cull_disabled, shadows_disabled;
// Opaque, scene-lit occult fluid tube. Depth is written by real mesh geometry.
// No additive blend, EMISSION, colored light or flat translucent ribbon.
void fragment() {
    float streak = sin(UV.x * 28.0 - TIME * 6.0 + UV.y * 9.0 + UV2.y * 6.283);
    float broad = 0.93 + 0.07 * streak;
    ALBEDO = COLOR.rgb * broad;
    ROUGHNESS = 0.23 + 0.055 * streak;
    SPECULAR = 0.68;
    METALLIC = 0.0;
}
