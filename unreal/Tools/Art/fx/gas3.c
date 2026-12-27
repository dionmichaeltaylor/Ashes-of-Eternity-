/* Burning gas and smoke in three dimensions, and a camera that films it from where the game's camera stands (50 degrees from above).
   Fuel burns where it is hot enough, burning makes heat, soot and room, heat rises, the air is pushed aside and curls. The film holds light and
   shadow apart: what the gas gives off itself (with the smoke lit from inside), how much it hides, how much of the sky reaches it, and which way it moves.
     gas3 KIND N FRAMES CELLW CELLH out.raw [seed]        kinds: blast, ground, comet, flame, wisp, dust
   Each frame: CELLW*CELLH*8 floats: r g b hidden sky mx my depth.     gcc -O3 -march=native -ffast-math -fopenmp gas3.c -lm      Public domain. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef float F;
static int NX, NY, NZ; static size_t NN;
#define I(x, y, z) ((size_t)(z) * NY * NX + (size_t)(y) * NX + (x))
static F *u, *v, *w, *T, *S, *Q, *p, *dv, *a1, *a2, *rx, *ry, *rz, *sky, *glow; static F *vx, *vy, *vz, *ca, *cb, *cc;
static inline F cl(F x, F l, F h) { return x < l ? l : x > h ? h : x; }
static inline F st(F a, F b, F x) { x = cl((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
static F *fld(void) { return calloc(NN, sizeof(F)); }
static inline F at(const F *q, F x, F y, F z) {
    x = cl(x, 0, NX - 1.001f); y = cl(y, 0, NY - 1.001f); z = cl(z, 0, NZ - 1.001f); int i = x, j = y, k = z; F f = x - i, g = y - j, h = z - k; const F *r = q + I(i, j, k), *s = r + (size_t)NX * NY;
    return ((r[0] * (1 - f) + r[1] * f) * (1 - g) + (r[NX] * (1 - f) + r[NX + 1] * f) * g) * (1 - h) + ((s[0] * (1 - f) + s[1] * f) * (1 - g) + (s[NX] * (1 - f) + s[NX + 1] * f) * g) * h; }
static unsigned rs = 1; static F rnd(void) { rs ^= rs << 13; rs ^= rs >> 17; rs ^= rs << 5; return (rs & 0xffffff) / (F)0x1000000; }
/* slopes instead of heights at the corners, and every octave turned: no grain along the axes */
static inline F sl(int i, int j, int k, F x, F y, F z) { unsigned h = (unsigned)i * 374761393u + (unsigned)j * 668265263u + (unsigned)k * 2147483647u; h = (h ^ h >> 13) * 1274126177u; h ^= h >> 16; F a = h & 8 ? -1 : 1, b = h & 16 ? -1 : 1; switch (h % 3) { case 0: return a * x + b * y; case 1: return a * x + b * z; default: return a * y + b * z; } }
static F gn(F x, F y, F z) { int i = floorf(x), j = floorf(y), k = floorf(z); F f = x - i, g = y - j, h = z - k, U = f * f * f * (f * (f * 6 - 15) + 10), V = g * g * g * (g * (g * 6 - 15) + 10), W = h * h * h * (h * (h * 6 - 15) + 10);
#define G(a, b, c) sl(i + a, j + b, k + c, f - a, g - b, h - c)
    return ((G(0, 0, 0) * (1 - U) + G(1, 0, 0) * U) * (1 - V) + (G(0, 1, 0) * (1 - U) + G(1, 1, 0) * U) * V) * (1 - W) + ((G(0, 0, 1) * (1 - U) + G(1, 0, 1) * U) * (1 - V) + (G(0, 1, 1) * (1 - U) + G(1, 1, 1) * U) * V) * W; }
static F fine(F x, F y, F z) { F s = 0, a = .62f; for (int o = 0; o < 3; o++) { s += a * gn(x, y, z); F X = .36f * x + .48f * y - .80f * z, Y = -.80f * x + .60f * y, Z = .48f * x + .64f * y + .60f * z; x = X * 2.13f + 3.1f; y = Y * 2.13f + 1.7f; z = Z * 2.13f + 5.3f; a *= .58f; } return cl(s * 1.15f, -1, 1); }
static F fb2(F x, F y, F z) { return cl(.5f + .70f * gn(x, y, z) + .28f * gn(.6f * x + 1.9f * y + 4, 1.9f * x - .6f * y, 2.0f * z + 2), 0, 1); }
static inline F ng(F x, F y, F z) { return cl(.5f + .66f * gn(x, y, z), 0, 1); }
static F fb(F x, F y, F z) { F s = 0, a = .50f; for (int o = 0; o < 4; o++) { s += a * gn(x, y, z); F X = .36f * x + .48f * y - .80f * z, Y = -.80f * x + .60f * y, Z = .48f * x + .64f * y + .60f * z; x = X * 2.07f + 3.1f; y = Y * 2.07f + 1.7f; z = Z * 2.07f + 5.3f; a *= .56f; } return cl(.5f + .78f * s, 0, 1); }
#define ALL _Pragma("omp parallel for schedule(static)") for (int z = 0; z < NZ; z++) for (int y = 0; y < NY; y++) for (int x = 0; x < NX; x++)
#define INNER _Pragma("omp parallel for schedule(static)") for (int z = 1; z < NZ - 1; z++) for (int y = 1; y < NY - 1; y++) for (int x = 1; x < NX - 1; x++)
/* there and back again (MacCormack), held between its neighbours: detail survives being carried */
/* ax: 0 carries what sits in the middle of a cell; 1, 2, 3 carry the speed through its left, front and lower wall */
static void carry(F *q, F dt, int sharp, int ax) { const size_t up = ax == 1 ? 1 : ax == 2 ? NX : ax == 3 ? (size_t)NX * NY : 0;
#define WAY(k) size_t k0 = (ax == 1 ? x : ax == 2 ? y : ax == 3 ? z : 1) ? k - up : k; F dx = ax ? .5f * (vx[k] + vx[k0]) * dt : vx[k] * dt, dy = ax ? .5f * (vy[k] + vy[k0]) * dt : vy[k] * dt, dz = ax ? .5f * (vz[k] + vz[k0]) * dt : vz[k] * dt;
    ALL { size_t k = I(x, y, z); WAY(k) a1[k] = at(q, x - dx, y - dy, z - dz); }
    if (!sharp) { memcpy(q, a1, NN * sizeof(F)); return; }
    ALL { size_t k = I(x, y, z); WAY(k) F b = at(a1, x + dx, y + dy, z + dz), r = a1[k] + .5f * (q[k] - b); F X = cl(x - dx, 0, NX - 1.001f), Y = cl(y - dy, 0, NY - 1.001f), Z = cl(z - dz, 0, NZ - 1.001f);
        const F *c = q + I((int)X, (int)Y, (int)Z), *d = c + (size_t)NX * NY; F lo = c[0], hi = c[0]; const F n[7] = {c[1], c[NX], c[NX + 1], d[0], d[1], d[NX], d[NX + 1]}; for (int i = 0; i < 7; i++) { lo = fminf(lo, n[i]); hi = fmaxf(hi, n[i]); } a2[k] = cl(r, lo, hi); }
    memcpy(q, a2, NN * sizeof(F)); }
static void middles(F wind) { size_t A = (size_t)NX * NY; ALL { size_t k = I(x, y, z); vx[k] = .5f * (u[k] + (x < NX - 1 ? u[k + 1] : u[k])) + wind; vy[k] = .5f * (v[k] + (y < NY - 1 ? v[k + NX] : v[k])); vz[k] = .5f * (w[k] + (z < NZ - 1 ? w[k + A] : w[k])); } }
/* pressure, coarse to fine. The floor is solid, the other walls are open air. */
#define LV 6
static F *P[LV], *R[LV]; static int X[LV], Y[LV], Zn[LV], levels, solid_floor = 1;
static void smooth(int l, int n) { int nx = X[l], ny = Y[l], nz = Zn[l]; F *q = P[l]; const F *b = R[l]; size_t a = (size_t)nx * ny;
    for (int it = 0; it < n * 2; it++) {
#pragma omp parallel for schedule(static)
        for (int z = 0; z < nz; z++) for (int y = 0; y < ny; y++) { size_t k = (size_t)z * a + (size_t)y * nx; for (int x = (y + z + it) & 1; x < nx; x += 2) { F s = 0, c = 6; s += x ? q[k + x - 1] : 0; s += x < nx - 1 ? q[k + x + 1] : 0; s += y ? q[k + x - nx] : 0; s += y < ny - 1 ? q[k + x + nx] : 0;
            if (z) s += q[k + x - a]; else if (solid_floor) c -= 1; s += z < nz - 1 ? q[k + x + a] : 0; q[k + x] = (s - b[k + x]) / c; } } } }
static void vcycle(int l) { if (l == levels - 1) { smooth(l, 24); return; } smooth(l, 2); int nx = X[l], ny = Y[l], nz = Zn[l]; size_t a = (size_t)nx * ny; F *q = P[l]; const F *b = R[l]; int cx = X[l + 1], cy = Y[l + 1], cz = Zn[l + 1]; memset(P[l + 1], 0, sizeof(F) * cx * cy * cz);
#pragma omp parallel for schedule(static)
    for (int Z = 0; Z < cz; Z++) for (int j = 0; j < cy; j++) for (int i = 0; i < cx; i++) { F s = 0; for (int e = 0; e < 8; e++) { int x = i * 2 + (e & 1), y = j * 2 + (e >> 1 & 1), z = Z * 2 + (e >> 2); size_t k = z * a + (size_t)y * nx + x; F m = 0, c = 6; m += x ? q[k - 1] : 0; m += x < nx - 1 ? q[k + 1] : 0; m += y ? q[k - nx] : 0; m += y < ny - 1 ? q[k + nx] : 0; if (z) m += q[k - a]; else if (solid_floor) c -= 1; m += z < nz - 1 ? q[k + a] : 0; s += b[k] - (m - c * q[k]); } R[l + 1][((size_t)Z * cy + j) * cx + i] = s * .5f; }
    vcycle(l + 1); const F *g = P[l + 1];
#pragma omp parallel for schedule(static)
    for (int z = 0; z < nz; z++) for (int y = 0; y < ny; y++) for (int x = 0; x < nx; x++) { int i = x >> 1, j = y >> 1, k = z >> 1, di = x & 1 ? 1 : -1, dj = y & 1 ? 1 : -1, dk = z & 1 ? 1 : -1; F s = 0;
        for (int e = 0; e < 8; e++) { int ii = i + (e & 1 ? di : 0), jj = j + (e & 2 ? dj : 0), kk = k + (e & 4 ? dk : 0); F W = (e & 1 ? .25f : .75f) * (e & 2 ? .25f : .75f) * (e & 4 ? .25f : .75f); if (kk < 0) { if (!solid_floor) continue; kk = 0; } if (ii < 0 || jj < 0 || ii >= cx || jj >= cy || kk >= cz) continue; s += W * g[((size_t)kk * cy + jj) * cx + ii]; } q[(size_t)z * a + (size_t)y * nx + x] += s; }
    smooth(l, 2); }
static void project(void) { size_t a = (size_t)NX * NY; if (solid_floor) memset(w, 0, a * sizeof(F));
    ALL { size_t k = I(x, y, z); R[0][k] = (x < NX - 1 ? u[k + 1] - u[k] : 0) + (y < NY - 1 ? v[k + NX] - v[k] : 0) + (z < NZ - 1 ? w[k + a] - w[k] : 0) - dv[k]; }
    vcycle(0); vcycle(0); F *q = P[0];
    ALL { size_t k = I(x, y, z); u[k] -= q[k] - (x ? q[k - 1] : 0); v[k] -= q[k] - (y ? q[k - NX] : 0); w[k] -= z ? q[k] - q[k - a] : solid_floor ? 0 : q[k]; } }
/* a body as hot as this, in red, green and blue. t: 0 is 640 K, 1 is 2050 K */
static void hot(F t, F *c) { F k = 640 + 1410 * t; F a = 1.438e7f / k; c[0] = expf(a * (1 / 2050.f * k / 610 - 1 / 610.f)); c[1] = .36f * expf(a * (1 / 2050.f * k / 545 - 1 / 545.f)); c[2] = .05f * expf(a * (1 / 2050.f * k / 465 - 1 / 465.f)); }
static F ramp[1024][3];
typedef struct { F wide, up, cy, cz, curl, conf, buoy, cool, burn, heat, soot, grow, drag, fade, smoke, ember, detail, ign, wind; int sub; } Set;
int main(int c, char **g) {
    const char *kind = g[1]; int N = atoi(g[2]), frames = atoi(g[3]), CW = atoi(g[4]), CH = atoi(g[5]); FILE *o = fopen(g[6], "wb"); rs = 7919 * (c > 7 ? atoi(g[7]) : 1) + 13; for (int i = 0; i < 40; i++) rnd();
    F ox = rnd() * 20, oy = rnd() * 20, oz = rnd() * 20; int blast = !strcmp(kind, "blast"), comet = !strcmp(kind, "comet"), flame = !strcmp(kind, "flame"), dust = !strcmp(kind, "dust"), ground = !strcmp(kind, "ground"), veil = !strcmp(kind, "veil"); comet |= veil;
    /* lengths are shares of the picture's width; speeds are widths a frame */
    Set s = {.wide = 1, .up = .8f, .cz = .20f, .curl = .0034f, .conf = .30f, .buoy = .0011f, .cool = .021f, .burn = .085f, .heat = 1.0f, .soot = .9f, .grow = 1.7f, .drag = .975f, .fade = .968f, .smoke = 64, .ember = 52, .detail = .55f, .ign = .12f, .sub = 3};
    if (comet) { s.up = .5f; s.cz = .25f; s.wind = .036f; s.buoy = .0004f; s.grow = .10f; s.cool = .060f; s.sub = 3; s.smoke = 12; s.soot = .45f; s.curl = .004f; }
    if (veil) { s.wind = .022f; s.curl = .0052f; s.conf = .10f; s.detail = 0; s.smoke = 9; s.fade = .982f; s.buoy = 0; }
    if (flame) { s.up = 1.5f; s.cz = .12f; s.buoy = .0098f; s.grow = .10f; s.cool = .034f; s.smoke = 9; s.soot = .45f; s.curl = .0042f; s.sub = 4; s.detail = .10f; s.conf = .06f; }
    if (dust) { s.up = .45f; s.cz = .02f; s.buoy = -.0002f; s.fade = .995f; s.smoke = 20; s.drag = .965f; }
    NX = N; NY = comet ? N / 2 : N; NZ = ((int)(N * s.up) + 15) / 16 * 16; if (NZ < 16) NZ = 16; NN = (size_t)NX * NY * NZ; solid_floor = !comet; F **all[] = {&u, &v, &w, &T, &S, &Q, &dv, &a1, &a2, &rx, &ry, &rz, &sky, &glow, &vx, &vy, &vz, &ca, &cb, &cc}; for (int i = 0; i < 20; i++) *all[i] = fld();
    levels = 0; for (int nx = NX, ny = NY, nz = NZ; levels < LV; levels++) { X[levels] = nx; Y[levels] = ny; Zn[levels] = nz; P[levels] = calloc((size_t)nx * ny * nz, sizeof(F)); R[levels] = calloc((size_t)nx * ny * nz, sizeof(F)); if (nx % 2 || ny % 2 || nz % 2 || nz <= 8 || ny <= 8) { levels++; break; } nx /= 2; ny /= 2; nz /= 2; }
    for (int i = 0; i < 1024; i++) hot(i / 1023.f * 1.25f, ramp[i]);
    F cx = NX * .5f, cy = NY * .5f, cz = NZ > 0 ? N * s.cz : 0; if (comet) cx = N * .80f;
    ALL { size_t k = I(x, y, z); rx[k] = x; ry[k] = y; rz[k] = z; }
    if (blast || ground) ALL { size_t k = I(x, y, z); F X1 = (x - cx) / N, Y1 = (y - cy) / N, Z1 = (z - cz) / N, r = sqrtf(X1 * X1 + Y1 * Y1 + Z1 * Z1) + 1e-6f, dx = X1 / r, dy = Y1 / r, dz = Z1 / r; F e = .140f * (.42f + 1.25f * fb(dx * 2.3f + ox, dy * 2.3f + oy, dz * 2.3f + oz)); F q = cl((e - r) * N / 2.2f, 0, 1);
        Q[k] = q * (.9f + 1.5f * fb2(x * 13.f / N + oy, y * 13.f / N, z * 13.f / N + ox)); T[k] = q * (.8f + .7f * fb2(x * 17.f / N, y * 17.f / N + ox, z * 17.f / N)); S[k] = q * .5f; F kick = .036f * N * q * (.4f + 1.3f * fb(dx * 3.1f + oz, dy * 3.1f, dz * 3.1f + ox)); u[k] = dx * kick; v[k] = dy * kick; w[k] = dz * kick + .006f * N * q; }
    if (dust) ALL { size_t k = I(x, y, z); F X1 = (x - cx) / N, Y1 = (y - cy) / N, r = sqrtf(X1 * X1 + Y1 * Y1) + 1e-6f, an = atan2f(Y1, X1), h = z / (F)N; F e = .10f * (.6f + .8f * fb(cosf(an) * 3 + ox, sinf(an) * 3 + oy, h * 20)); F q = cl((e - r) * N / 3, 0, 1) * cl((.045f - h) * N / 2, 0, 1); S[k] = q * (.6f + .9f * fb(x * 18.f / N, y * 18.f / N, z * 18.f / N)); F kick = .034f * N * q * (.35f + 1.3f * fb(cosf(an) * 4 + oz, sinf(an) * 4, h * 10)); u[k] = X1 / r * kick; v[k] = Y1 / r * kick; w[k] = kick * .28f; }
    /* where the camera stands: 50 degrees up. A film of something flying is taken square from the side. */
    F pitch = comet ? 0 : flame ? 28 * M_PI / 180 : 50 * M_PI / 180; F sp = sinf(pitch), cp = cosf(pitch); F fy = cp, fz = -sp /* into the picture */, uy = sp, uz = cp /* up the picture */; F look_z = flame ? NZ * .47f : comet ? cz : blast ? N * .24f : N * .10f;
    int before = comet || flame ? 70 : 0; F *buf = malloc(sizeof(F) * CW * CH * 8); size_t A = (size_t)NX * NY;
    for (int f = -before; f < frames; f++) {
        for (int sub = 0; sub < s.sub; sub++) { F t = (f * s.sub + sub) / (F)s.sub, dt = 1.f / s.sub;
            F early = expf(-t * .16f), mix = .012f + (blast || ground ? .16f * expf(-t * .30f) : 0); /* while it swells, the creases of the grid are ironed out */
            ALL { size_t k = I(x, y, z); F X1 = (x - cx) / N, Y1 = (y - cy) / N, Z1 = (z - cz) / N;
                if (comet || flame) { F wob = .016f * sinf(t * .31f) + .010f * sinf(t * .83f + 2); F e = comet ? (X1 * X1 + (Y1) * (Y1) + Z1 * Z1) / (.066f * .066f) : ((X1 - wob) * (X1 - wob) + (Y1 - wob * .6f) * (Y1 - wob * .6f)) / (.150f * .150f) + Z1 * Z1 / (.055f * .055f);
                    if (e < 7.5f) { F src = expf(-e) * (.35f + 1.3f * fb(x * (comet ? 16.f : 7.f) / N + (comet ? t * .35f : 0), y * (comet ? 16.f : 7.f) / N, z * (comet ? 16.f : 7.f) / N - t * (comet ? .30f : .16f))); if (veil) { F rd = 1 - fabsf(2 * fb(y * 26.f / N + t * .02f, z * 26.f / N, x * 5.f / N - t * .05f) - 1); S[k] = fmaxf(S[k], expf(-e * .8f) * powf(cl(rd, 0, 1), 5) * 1.5f); } else { Q[k] = fmaxf(Q[k], src * (comet ? 1.5f : 1.1f)); T[k] = fmaxf(T[k], src * (comet ? 1.25f : .95f)); } } }
                F r = Q[k] > 0 && T[k] > s.ign ? fminf(Q[k], s.burn * dt * (.4f + T[k])) : 0; Q[k] -= r; T[k] += r * s.heat; S[k] += r * s.soot; dv[k] = r * s.grow * (blast || ground ? .35f + 1.9f * early : 1);
                F lap = 0, lap2 = 0; if (x && y && z && x < NX - 1 && y < NY - 1 && z < NZ - 1) { lap = T[k - 1] + T[k + 1] + T[k - NX] + T[k + NX] + T[k - A] + T[k + A] - 6 * T[k]; lap2 = S[k - 1] + S[k + 1] + S[k - NX] + S[k + NX] + S[k - A] + S[k + A] - 6 * S[k]; }
                F q = T[k]; a2[k] = fmaxf(0, q + dt * (mix * lap - s.cool * (.18f + q * q * q * 1.6f))); a1[k] = fmaxf(0, S[k] * powf(s.fade, dt) + dt * mix * lap2); }
            memcpy(T, a2, NN * sizeof(F)); memcpy(S, a1, NN * sizeof(F));
            /* curl: strength in a1 */
            middles(0); memcpy(ca, vx, NN * sizeof(F)); memcpy(cb, vy, NN * sizeof(F)); memcpy(cc, vz, NN * sizeof(F));
            INNER { size_t k = I(x, y, z); F X1 = cc[k + NX] - cc[k - NX] - cb[k + A] + cb[k - A], Y1 = ca[k + A] - ca[k - A] - cc[k + 1] + cc[k - 1], Z1 = cb[k + 1] - cb[k - 1] - ca[k + NX] + ca[k - NX]; vx[k] = X1 * .5f; vy[k] = Y1 * .5f; vz[k] = Z1 * .5f; a1[k] = sqrtf(X1 * X1 + Y1 * Y1 + Z1 * Z1) * .5f; }
            INNER { size_t k = I(x, y, z); F in = cl((S[k] + T[k]) * 3, 0, 1); if (in < .002f) continue; F gx = a1[k + 1] - a1[k - 1], gy = a1[k + NX] - a1[k - NX], gz = a1[k + A] - a1[k - A], l = 1 / (sqrtf(gx * gx + gy * gy + gz * gz) + 1e-5f), e = s.conf * dt * in; gx *= l * e; gy *= l * e; gz *= l * e;
                u[k] += gy * vz[k] - gz * vy[k]; v[k] += gz * vx[k] - gx * vz[k]; w[k] += gx * vy[k] - gy * vx[k];
                F m = s.curl * N * dt * in * (blast || ground || dust ? .35f + 2.2f * early : 1), a = 11.f / N, b = t * .05f; F qx = x * a + ox, qy = y * a + oy, qz = z * a + b; /* gusts */
                F n1 = ng(qx, qy + .31f, qz) - ng(qx, qy - .31f, qz), n2 = ng(qx + 9, qy, qz + .31f) - ng(qx + 9, qy, qz - .31f), n3 = ng(qx + .31f, qy + 9, qz) - ng(qx - .31f, qy + 9, qz); a *= 1.9f; qx = x * a + oz; qy = y * a; qz = z * a + b * 3;
                n1 += .6f * (ng(qx, qy + .31f, qz) - ng(qx, qy - .31f, qz)); n2 += .6f * (ng(qx + 9, qy, qz + .31f) - ng(qx + 9, qy, qz - .31f)); n3 += .6f * (ng(qx + .31f, qy + 9, qz) - ng(qx - .31f, qy + 9, qz)); u[k] += m * n1; v[k] += m * n2; w[k] += m * n3 + s.buoy * N * dt * (T[k] - .10f * S[k]); }
            F dr = powf(s.drag, dt); if (!comet && !flame) ALL { size_t k = I(x, y, z); u[k] *= dr; v[k] *= dr; w[k] *= dr; }
            project(); middles(-s.wind * N);
            carry(T, dt, 1, 0); carry(S, dt, 1, 0); carry(Q, dt, 1, 0); carry(rx, dt, 0, 0); carry(ry, dt, 0, 0); carry(rz, dt, 0, 0); carry(u, dt, 1, 1); carry(v, dt, 1, 2); carry(w, dt, 1, 3);
            ALL { size_t k = I(x, y, z); F b = .012f; if (comet || flame) b = .03f; rx[k] += b * dt * (x - rx[k]); ry[k] += b * dt * (y - ry[k]); rz[k] += b * dt * (z - rz[k]);
                int e = x < y ? x : y; e = fminf(e, fminf(NX - 1 - x, fminf(NY - 1 - y, NZ - 1 - z))); if (e < 5) { F m = e / 5.f; T[k] *= m; S[k] *= m; Q[k] *= m; } }
        }
        if (f < 0) continue;
        /* light: how much sky comes down to each place, and how much of its own fire each place sees */
        F ks = s.smoke / N;
#pragma omp parallel for schedule(static)
        for (int y = 0; y < NY; y++) { F *near_ = calloc(NX * 2, sizeof(F)), *next = near_ + NX; for (int z = NZ - 1; z >= 0; z--) { for (int x = 0; x < NX; x++) { size_t k = I(x, y, z); F X1 = x - .75f; int i = floorf(X1); F f1 = X1 - i; F side = (i >= 0 ? near_[i] : 0) * (1 - f1) + (i + 1 >= 0 ? near_[i + 1] : 0) * f1; next[x] = side + S[k] * ks * 1.25f; a1[k] = next[x]; } memcpy(near_, next, NX * sizeof(F)); } free(near_); }
#pragma omp parallel for schedule(static)
        for (int y = 0; y < NY; y++) for (int x = 0; x < NX; x++) { F t = 0; for (int z = NZ - 1; z >= 0; z--) { size_t k = I(x, y, z); t += S[k] * ks; sky[k] = .38f * expf(-t * .5f) + .62f * expf(-a1[k] * .9f); } }
        { int gx = NX / 4, gy = NY / 4, gz = NZ / 4; size_t gn = (size_t)gx * gy * gz; F *e = calloc(gn, sizeof(F)), *b = calloc(gn, sizeof(F)), *t1 = malloc(gn * sizeof(F)); ALL { if ((x & 3) || (y & 3) || (z & 3)) continue; F m = 0; for (int i = 0; i < 64; i += 3) { size_t k = I(x + (i & 3), y + (i >> 2 & 3), z + (i >> 4)); int r = cl(T[k], 0, 1.2f) / 1.25f * 1023; m += (S[k] + .12f) * ramp[r][0] * st(.03f, .10f, T[k]); } e[((size_t)(z / 4) * gy + y / 4) * gx + x / 4] = m / 22; }
            F weight[4] = {.50f, .30f, .20f, .12f}; int reach[4] = {1, 2, 4, 7}; for (int q = 0; q < 4; q++) { F *A1 = t1; memcpy(A1, e, gn * sizeof(F)); static F line[2048]; for (int pass = 0; pass < 2; pass++) for (int ax = 0; ax < 3; ax++) { int n = ax == 0 ? gx : ax == 1 ? gy : gz; size_t step = ax == 0 ? 1 : ax == 1 ? gx : (size_t)gx * gy; int R1 = reach[q];
                    for (size_t k0 = 0; k0 < gn; k0++) { int ix = k0 % gx, iy = k0 / gx % gy, iz = k0 / gx / gy; if ((ax == 0 ? ix : ax == 1 ? iy : iz)) continue; F sum = 0; for (int i = 0; i < n; i++) line[i] = A1[k0 + i * step]; for (int i = -R1; i <= R1; i++) sum += i >= 0 && i < n ? line[i] : 0; for (int i = 0; i < n; i++) { A1[k0 + i * step] = sum / (2 * R1 + 1); sum += (i + R1 + 1 < n ? line[i + R1 + 1] : 0) - (i - R1 >= 0 ? line[i - R1] : 0); } } }
                for (size_t k = 0; k < gn; k++) b[k] += weight[q] * A1[k]; }
            int ox1 = NX, oy1 = NY; ALL { F X1 = cl(x / 4.f - .375f, 0, gx - 1.001f), Y1 = cl(y / 4.f - .375f, 0, gy - 1.001f), Z1 = cl(z / 4.f - .375f, 0, gz - 1.001f); int i = X1, j = Y1, k = Z1; F fx = X1 - i, fy1 = Y1 - j, fz1 = Z1 - k; const F *r = b + ((size_t)k * gy + j) * gx + i, *q = r + (size_t)gx * gy; glow[I(x, y, z)] = ((r[0] * (1 - fx) + r[1] * fx) * (1 - fy1) + (r[gx] * (1 - fx) + r[gx + 1] * fx) * fy1) * (1 - fz1) + ((q[0] * (1 - fx) + q[1] * fx) * (1 - fy1) + (q[gx] * (1 - fx) + q[gx + 1] * fx) * fy1) * fz1; } (void)ox1; (void)oy1; free(e); free(b); free(t1); }
        F scale = (F)N / CW * (flame ? 1.f : 1.f); if (flame) scale = (F)NZ * 1.02f / CH;
#pragma omp parallel for schedule(dynamic, 8)
        for (int py = 0; py < CH; py++) for (int px = 0; px < CW; px++) { F a = (px + .5f - CW * .5f) * scale, b = (CH * .5f - py - .5f) * scale; F X0 = NX * .5f + a, Y0 = cy + b * uy, Z0 = look_z + b * uz; F r[3] = {0, 0, 0}, tr = 1, lit = 0, m1 = 0, m2 = 0, mw = 0, dep = 0;
            F reach = NY + NZ; for (F q = -reach; q < reach; q += 1.f) { F x = X0, y = Y0 + q * fy, z = Z0 + q * fz; if (x < 1 || y < 1 || z < 0 || x > NX - 2 || y > NY - 2 || z > NZ - 2) continue; int ci = x + .5f, cj = y + .5f, ck = z + .5f; size_t k = I(ci, cj, ck); if (S[k] + T[k] < .004f) continue;
                F d = at(S, x, y, z), h = at(T, x, y, z); if (d + h < .006f) continue; F X1 = at(rx, x, y, z), Y1 = at(ry, x, y, z), Z1 = at(rz, x, y, z), sc = 34.f / N; F n = fine(X1 * sc + .4f * Z1 * sc, Y1 * sc - .3f * X1 * sc, Z1 * sc);
                /* the last detail, finer than the grid: it eats into thin places and leaves thick ones whole */
                F dd = fmaxf(0, d * (1 + s.detail * 1.7f * n) - .05f * s.detail * (1 - n)); F hh = fmaxf(0, h * (1 + s.detail * .42f * n)); F ext = dd * ks; F sh = 1 - expf(-ext); int ri = cl(hh, 0, 1.2f) / 1.25f * 1023; F on = st(.05f, .22f, hh); F em = (dd * .8f + .10f * st(.1f, .5f, hh)) * s.ember / N * on;
                F gl = at(glow, x, y, z), in = gl * ext * .55f; for (int i = 0; i < 3; i++) r[i] += tr * em * ramp[ri][i]; r[0] += tr * in; r[1] += tr * in * .33f; r[2] += tr * in * .055f;
                lit += tr * sh * (at(sky, x, y, z) * .85f + .15f); F we = tr * (sh + em * .2f); m1 += we * at(vx, x, y, z); F VY = at(vy, x, y, z), VZ = at(vz, x, y, z); m2 += we * (VY * uy + VZ * uz); dep += we * q; mw += we; tr *= 1 - sh; if (tr < .004f) break; }
            F *O = buf + ((size_t)py * CW + px) * 8; O[0] = r[0]; O[1] = r[1]; O[2] = r[2]; O[3] = 1 - tr; O[4] = lit; O[5] = mw > 1e-5f ? m1 / mw / scale : 0; O[6] = mw > 1e-5f ? -m2 / mw / scale : 0; O[7] = mw > 1e-5f ? dep / mw / N : 0; }
        fwrite(buf, sizeof(F) * 8, (size_t)CW * CH, o); if (f % 8 == 0) { F mt = 0, ms = 0, mv = 0; for (size_t k = 0; k < NN; k++) { mt = fmaxf(mt, T[k]); ms = fmaxf(ms, S[k]); mv = fmaxf(mv, fabsf(u[k]) + fabsf(w[k])); } fprintf(stderr, "%s %d heat %.2f soot %.2f speed %.1f\n", kind, f, mt, ms, mv); } }
    fclose(o); return 0; }
