global uniform vec3 sun_dir;
global uniform vec3 moon_k;
global uniform vec3 low_light; // what the sky gives even the darkest corner outdoors
global uniform vec3 fire_a;
global uniform vec3 fire_b;
global uniform float fire_two;
global uniform vec3 blaze; // where the burning began, and how far it has come
global uniform vec4 probe_rect;
// Outdoors the picture of the fires holds small lamps in red and whatever burns in green. The crypt keeps its own colours.
vec3 fires(vec3 raw, vec2 at) { vec3 f = raw * raw * 8.0; float b = 1.0 - smoothstep(blaze.z - 7.0, blaze.z, distance(at, blaze.xy)); return mix(f, f.r * fire_a + f.g * fire_b * b, fire_two); }
vec3 moons(vec3 raw) { return raw * raw * 8.0 * moon_k + low_light; }
