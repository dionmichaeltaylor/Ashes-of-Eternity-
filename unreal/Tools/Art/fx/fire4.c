/* Fire that burns only where fuel meets air, so it stands in sheets and tongues instead of balls. The solver is gas3.c's; what burns, and how it is filmed, is new.
     fire4 KIND N FRAMES CELLW CELLH out.raw [seed]     kinds: strike (a bolt meets the ground, seen from the game's camera), jet (one tongue thrown to the right, seen from the side),
     comet (what flies, seen from the side), bed (flames standing on the ground)
   Each picture: CELLW*CELLH*6 floats: r g b hidden lit heat.       gcc -O3 -march=native -ffast-math -fopenmp fire4.c -lm     Public domain. */
#define main gas3_main
#include "gas3.c"
#undef main
static F *E;
typedef struct { F x, y, z, a, b, c, r, fuel, push; int from, life; } Lump;
static F rn(F a, F b) { return a + (b - a) * rnd(); }
int main(int c, char **g) {
    const char *kind = g[1]; int N = atoi(g[2]), frames = atoi(g[3]), CW = atoi(g[4]), CH = atoi(g[5]); FILE *o = fopen(g[6], "wb"); rs = 7919 * (c > 7 ? atoi(g[7]) : 1) + 13; for (int i = 0; i < 40; i++) rnd();
    int strike = !strcmp(kind, "strike"), jet = !strcmp(kind, "jet"), comet = !strcmp(kind, "comet"), bed = !strcmp(kind, "bed");
    F burn = .42f, heat = .72f, soot = .62f, cool = .034f, buoy = .0021f, conf = .20f, curl = .0042f, drag = .975f, grow = .50f, fade = .980f, wind = 0, smoke = 58, ember = 150, edim = .70f, mix = .022f; int sub = 3;
    NX = N; NY = strike ? N * 7 / 8 : bed ? N : N / 2; NZ = strike ? N * 5 / 8 : bed ? N * 3 / 2 : N / 2;
    if (jet) { buoy = .0011f; grow = .30f; cool = .046f; smoke = 30; drag = .985f; sub = 7; mix = .030f; }
    if (comet) { wind = .046f; buoy = .0002f; grow = .34f; cool = .11f; smoke = 14; drag = 1; edim = .62f; curl = .0100f; conf = .30f; burn = .30f; }
    if (bed) { buoy = .0075f; grow = .12f; cool = .034f; smoke = 12; drag = 1; sub = 5; conf = .06f; edim = .70f; mix = .050f; ember = 60; }
    NX = (NX + 15) / 16 * 16; NY = (NY + 15) / 16 * 16; NZ = (NZ + 15) / 16 * 16; NN = (size_t)NX * NY * NZ; solid_floor = strike || bed;
    F **all[] = {&u, &v, &w, &T, &S, &Q, &dv, &a1, &a2, &rx, &ry, &rz, &sky, &glow, &vx, &vy, &vz, &ca, &cb, &cc, &E}; for (int i = 0; i < 21; i++) *all[i] = fld();
    levels = 0; for (int nx = NX, ny = NY, nz = NZ; levels < LV; levels++) { X[levels] = nx; Y[levels] = ny; Zn[levels] = nz; P[levels] = calloc((size_t)nx * ny * nz, sizeof(F)); R[levels] = calloc((size_t)nx * ny * nz, sizeof(F)); if (levels == 3 || nx % 2 || ny % 2 || nz % 2 || nz <= 8 || ny <= 8) { levels++; break; } nx /= 2; ny /= 2; nz /= 2; }
    for (int i = 0; i < 1024; i++) hot(i / 1023.f * 1.25f, ramp[i]);
    static Lump L[96]; int n = 0; F cx = NX * .5f, cy = NY * .5f, cz = 0; F ox = rnd() * 20, oy = rnd() * 20;
    if (strike) { cz = .02f * N; L[n++] = (Lump){0, 0, .05f, 0, 0, .020f, .075f, 1.7f, .8f, 0, 3};
        for (int i = 0; i < 64; i++) { F a = (i + rn(-.5f, .5f)) * 6.2832f / 64 * 5.f, el = rn(.10f, 1.f); el = i % 3 ? el * .75f : .8f + .5f * el; F big = rnd(); big *= big; F sp = rn(.030f, .088f) * (1.15f - .40f * el) * (1.1f - .35f * big); L[n++] = (Lump){rn(-.02f, .02f), rn(-.02f, .02f), .035f, cosf(a) * cosf(el) * sp, sinf(a) * cosf(el) * sp, sinf(el) * sp, .013f + .017f * big, rn(1.0f, 1.9f), 1.8f, (int)rn(0, 1.9f), (int)rn(4, 9) + (int)(big * 2)}; } }
    if (jet) { cx = NX * .10f; for (int i = 0; i < 9; i++) { F sp = rn(.045f, .115f); L[n++] = (Lump){0, rn(-.02f, .02f), rn(-.02f, .02f), sp, rn(-.013f, .013f) * (.4f + sp * 6), rn(-.012f, .014f) * (.4f + sp * 6), rn(.013f, .030f), rn(1.2f, 1.9f), 2.2f, (int)rn(0, 5), (int)rn(7, 13)}; } }
    if (comet) cx = NX * .80f;
    F pitch = strike ? 50 * M_PI / 180 : bed ? 28 * M_PI / 180 : 0; F sp = sinf(pitch), cp = cosf(pitch), fy = cp, fz = -sp, uy = sp, uz = cp; F look_z = strike ? N * .13f : bed ? NZ * .275f : NZ * .5f; if (!strike && !bed) cz = NZ * .5f;
    int before = comet || bed ? 60 : 0; F *buf = malloc(sizeof(F) * CW * CH * 6); size_t A = (size_t)NX * NY;
    for (int f = -before; f < frames; f++) {
        for (int k1 = 0; k1 < sub; k1++) { F t = f + k1 / (F)sub, dt = 1.f / sub;
            for (int i = 0; i < n; i++) { Lump *l = L + i; if (t < l->from || t > l->from + l->life) continue; F age = (t - l->from) / l->life, r = l->r * N * (1.05f - .75f * age); F way = sqrtf(l->a * l->a + l->b * l->b + l->c * l->c) * N * dt; int steps = 1 + (int)(way / (r * .4f + .5f)); for (int st1 = 0; st1 < steps; st1++) { F on = st1 / (F)steps * dt; F px = cx + (l->x + l->a * on) * N, py = cy + (l->y + l->b * on) * N, pz = cz + (l->z + l->c * on) * N; int R1 = r * 1.6f + 2;
                for (int z = fmaxf(0, pz - R1); z <= fminf(NZ - 1, pz + R1); z++) for (int y = fmaxf(0, py - R1); y <= fminf(NY - 1, py + R1); y++) for (int x = fmaxf(0, px - R1); x <= fminf(NX - 1, px + R1); x++) { size_t k = I(x, y, z); F d = sqrtf((x - px) * (x - px) + (y - py) * (y - py) + (z - pz) * (z - pz)) / r; d += .55f * gn(x * 5.f / r * .5f + i * 3, y * 5.f / r * .5f, z * 5.f / r * .5f + t); F q = cl((1.25f - d) * 2.2f, 0, 1); if (q <= 0) continue;
                    Q[k] = fmaxf(Q[k], q * l->fuel * (1 - .5f * age)); T[k] = fmaxf(T[k], q * .95f); E[k] = fmaxf(E[k], q * (1.6f - 1.1f * age)); F e = q * l->push * dt * 2; e = fminf(e, 1); u[k] += (l->a * N - u[k]) * e; v[k] += (l->b * N - v[k]) * e; w[k] += (l->c * N - w[k]) * e; } }
                l->x += l->a * dt; l->y += l->b * dt; l->z += l->c * dt; F q = powf(.90f, dt); l->a *= q; l->b *= q; l->c = l->c * q - .0011f * dt; if (solid_floor && l->z < .018f) { l->z = .018f; l->c = fabsf(l->c) * .3f; } }
            if (comet) ALL { size_t k = I(x, y, z); F X1 = (x - cx) / N, Y1 = (y - cy) / N, Z1 = (z - cz) / N, e = (X1 * X1 + Y1 * Y1 + Z1 * Z1) / (.044f * .044f); if (e > 4) continue; F q = cl(1.45f - sqrtf(e) + 1.1f * gn(x * 15.f / N + t * .45f, y * 15.f / N, z * 15.f / N - t * .37f), 0, 1); F q2 = q * cl(1.9f - sqrtf(e) * 1.3f, 0, 1); Q[k] = fmaxf(Q[k], q2 * 1.05f); T[k] = fmaxf(T[k], q * 1.2f); E[k] = fmaxf(E[k], q * 1.7f); }
            if (bed) ALL { if (z > N * .06f) continue; size_t k = I(x, y, z); F X1 = (x - cx) / N, Y1 = (y - cy) / N, e = sqrtf(X1 * X1 + Y1 * Y1) / .20f; if (e > 1.3f) continue; F q = cl(1.1f - e - .25f + 1.3f * gn(x * 9.f / N, y * 9.f / N, t * .055f), 0, 1) * cl(1 - z / (N * .05f), 0, 1); Q[k] = fmaxf(Q[k], q * 1.3f); T[k] = fmaxf(T[k], q * .6f); }
            ALL { size_t k = I(x, y, z); F air = cl(1.15f - Q[k], .03f, 1); air *= air; F r = Q[k] > .002f && T[k] > .10f ? fminf(Q[k], burn * dt * air * (.35f + T[k])) : 0; Q[k] -= r; T[k] += r * heat; S[k] += r * soot; E[k] += r * 3.2f; dv[k] = r * grow + (strike && t < 5 ? .16f * expf(-t * .7f) * cl(T[k] * 1.5f - .3f, 0, 1) * dt * 3 : 0);
                F q = T[k]; T[k] = fmaxf(0, q - dt * cool * (.20f + q * q * 1.5f)); S[k] *= powf(fade, dt); E[k] *= powf(edim, dt); }
            { F *all4[] = {T, Q, E, S}; for (int i = 0; i < 4; i++) { F *q = all4[i]; INNER { size_t k = I(x, y, z); a2[k] = q[k] + mix * (q[k - 1] + q[k + 1] + q[k - NX] + q[k + NX] + q[k - A] + q[k + A] - 6 * q[k]); } INNER { size_t k = I(x, y, z); q[k] = a2[k]; } } }
            middles(0); memcpy(ca, vx, NN * sizeof(F)); memcpy(cb, vy, NN * sizeof(F)); memcpy(cc, vz, NN * sizeof(F));
            INNER { size_t k = I(x, y, z); F X1 = cc[k + NX] - cc[k - NX] - cb[k + A] + cb[k - A], Y1 = ca[k + A] - ca[k - A] - cc[k + 1] + cc[k - 1], Z1 = cb[k + 1] - cb[k - 1] - ca[k + NX] + ca[k - NX]; vx[k] = X1 * .5f; vy[k] = Y1 * .5f; vz[k] = Z1 * .5f; a1[k] = sqrtf(X1 * X1 + Y1 * Y1 + Z1 * Z1) * .5f; }
            INNER { size_t k = I(x, y, z); F in = cl((S[k] + T[k]) * 3, 0, 1); if (in < .002f) continue; F gx = a1[k + 1] - a1[k - 1], gy = a1[k + NX] - a1[k - NX], gz = a1[k + A] - a1[k - A], l = 1 / (sqrtf(gx * gx + gy * gy + gz * gz) + 1e-5f), e = conf * dt * in; gx *= l * e; gy *= l * e; gz *= l * e;
                u[k] += gy * vz[k] - gz * vy[k]; v[k] += gz * vx[k] - gx * vz[k]; w[k] += gx * vy[k] - gy * vx[k];
                F m = curl * N * dt * in * (strike || jet ? .5f + 3.6f * expf(-t * .14f) : 1), a = 12.f / N, b = t * .05f; F qx = x * a + ox, qy = y * a + oy, qz = z * a + b;
                F n1 = ng(qx, qy + .31f, qz) - ng(qx, qy - .31f, qz), n2 = ng(qx + 9, qy, qz + .31f) - ng(qx + 9, qy, qz - .31f), n3 = ng(qx + .31f, qy + 9, qz) - ng(qx - .31f, qy + 9, qz); a *= 2.1f; qx = x * a + oy; qy = y * a; qz = z * a + b * 3;
                n1 += .6f * (ng(qx, qy + .31f, qz) - ng(qx, qy - .31f, qz)); n2 += .6f * (ng(qx + 9, qy, qz + .31f) - ng(qx + 9, qy, qz - .31f)); n3 += .6f * (ng(qx + .31f, qy + 9, qz) - ng(qx - .31f, qy + 9, qz)); u[k] += m * n1; v[k] += m * n2; w[k] += m * n3 + buoy * N * dt * (T[k] - .05f * S[k]); }
            if (drag < 1) { F dr = powf(drag, dt); ALL { size_t k = I(x, y, z); u[k] *= dr; v[k] *= dr; w[k] *= dr; } }
            project(); middles(-wind * N);
            carry(T, dt, 1, 0); carry(S, dt, 1, 0); carry(Q, dt, 1, 0); carry(E, dt, 1, 0); carry(u, dt, 1, 1); carry(v, dt, 1, 2); carry(w, dt, 1, 3);
            ALL { int e = x < y ? x : y; e = fminf(e, fminf(NX - 1 - x, fminf(NY - 1 - y, NZ - 1 - z))); if (!solid_floor) e = fminf(e, z); if (e < 6) { size_t k = I(x, y, z); F m = e / 6.f; T[k] *= m; S[k] *= m; Q[k] *= m; E[k] *= m; } }
        }
        if (f < 0) continue;
        F ks = smoke / N;
#pragma omp parallel for schedule(static)
        for (int y = 0; y < NY; y++) for (int x = 0; x < NX; x++) { F t = 0; for (int z = NZ - 1; z >= 0; z--) { size_t k = I(x, y, z); t += S[k] * ks; sky[k] = expf(-t * .7f); } }
        { int gx = NX / 4, gy = NY / 4, gz = NZ / 4; size_t gn1 = (size_t)gx * gy * gz; F *e = calloc(gn1, sizeof(F)), *b = calloc(gn1, sizeof(F)), *t1 = malloc(gn1 * sizeof(F));
            for (int z = 0; z < NZ; z++) for (int y = 0; y < NY; y++) for (int x = 0; x < NX; x++) { size_t k = I(x, y, z); e[((size_t)(z / 4) * gy + y / 4) * gx + x / 4] += E[k] * (.2f + T[k]) / 64; }
            F weight[3] = {.5f, .35f, .25f}; int reach[3] = {1, 3, 6}; static F line[2048]; for (int q = 0; q < 3; q++) { memcpy(t1, e, gn1 * sizeof(F)); for (int pass = 0; pass < 2; pass++) for (int ax = 0; ax < 3; ax++) { int m = ax == 0 ? gx : ax == 1 ? gy : gz; size_t step = ax == 0 ? 1 : ax == 1 ? gx : (size_t)gx * gy; int R1 = reach[q];
                    for (size_t k0 = 0; k0 < gn1; k0++) { int ix = k0 % gx, iy = k0 / gx % gy, iz = k0 / gx / gy; if ((ax == 0 ? ix : ax == 1 ? iy : iz)) continue; F sum = 0; for (int i = 0; i < m; i++) line[i] = t1[k0 + i * step]; for (int i = -R1; i <= R1; i++) sum += i >= 0 && i < m ? line[i] : 0; for (int i = 0; i < m; i++) { t1[k0 + i * step] = sum / (2 * R1 + 1); sum += (i + R1 + 1 < m ? line[i + R1 + 1] : 0) - (i - R1 >= 0 ? line[i - R1] : 0); } } }
                for (size_t k = 0; k < gn1; k++) b[k] += weight[q] * t1[k]; }
            ALL { F X1 = cl(x / 4.f - .375f, 0, gx - 1.001f), Y1 = cl(y / 4.f - .375f, 0, gy - 1.001f), Z1 = cl(z / 4.f - .375f, 0, gz - 1.001f); int i = X1, j = Y1, k = Z1; F fx = X1 - i, fy1 = Y1 - j, fz1 = Z1 - k; const F *r = b + ((size_t)k * gy + j) * gx + i, *q = r + (size_t)gx * gy; glow[I(x, y, z)] = ((r[0] * (1 - fx) + r[1] * fx) * (1 - fy1) + (r[gx] * (1 - fx) + r[gx + 1] * fx) * fy1) * (1 - fz1) + ((q[0] * (1 - fx) + q[1] * fx) * (1 - fy1) + (q[gx] * (1 - fx) + q[gx + 1] * fx) * fy1) * fz1; } free(e); free(b); free(t1); }
        F scale = strike ? NX * .98f / CW : bed ? NZ * .62f / CH : (F)NX / CW, H = .7f;
#pragma omp parallel for schedule(dynamic, 8)
        for (int py = 0; py < CH; py++) for (int px = 0; px < CW; px++) { F a = (px + .5f - CW * .5f) * scale, b = (CH * .5f - py - .5f) * scale; F X0 = NX * .5f + a, Y0 = cy + b * uy, Z0 = look_z + b * uz; F r[3] = {0, 0, 0}, tr = 1, lit = 0, hh1 = 0;
            F reach = NY + NZ; for (F q = -reach; q < reach; q += H) { F x = X0, y = Y0 + q * fy, z = Z0 + q * fz; if (x < 1 || y < 1 || z < 0 || x > NX - 2 || y > NY - 2 || z > NZ - 2) continue; size_t k = I((int)(x + .5f), (int)(y + .5f), (int)(z + .5f)); if (S[k] + E[k] < .003f) { q += H; continue; }
                F d = at(S, x, y, z), h = at(T, x, y, z), e = at(E, x, y, z); F ext = d * ks * H, sh = 1 - expf(-ext); int ri = cl(.14f + h * .74f, 0, 1.2f) / 1.25f * 1023; F em = e * e / (e + .22f) * ember / N * H; F gl = at(glow, x, y, z) * ext * 2.2f;
                for (int i = 0; i < 3; i++) r[i] += tr * em * ramp[ri][i]; r[0] += tr * gl; r[1] += tr * gl * .20f; r[2] += tr * gl * .02f; hh1 += tr * em; lit += tr * sh * at(sky, x, y, z); tr *= 1 - sh; if (tr < .004f) break; }
            F *O = buf + ((size_t)py * CW + px) * 6; O[0] = r[0]; O[1] = r[1]; O[2] = r[2]; O[3] = 1 - tr; O[4] = lit; O[5] = hh1; }
        fwrite(buf, sizeof(F) * 6, (size_t)CW * CH, o); fflush(o); if (f % 6 == 0) { F mt = 0, ms = 0, me = 0; for (size_t k = 0; k < NN; k++) { mt = fmaxf(mt, T[k]); ms = fmaxf(ms, S[k]); me = fmaxf(me, E[k]); } fprintf(stderr, "%s %d heat %.2f soot %.2f burning %.2f\n", kind, f, mt, ms, me); } }
    fclose(o); return 0; }
