/* Blood as a liquid: particles that keep their distance, hold together at the surface and drag on one another (position based fluids with cohesion),
   then drawn as one smooth wet surface seen by the game's camera. Lengths in centimetres, seconds.
   liquid KIND seed frames W H out.raw        float32 per pixel: nx, ny, thickness (cm), cover       KIND: burst | fly | break
   gcc -O3 -march=native -ffast-math -fopenmp -o liquid liquid.c -lm          Public domain. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <omp.h>
#define MAXN 70000
#define NB 48
typedef float F; typedef struct { F x, y, z; } V;
static V p[MAXN], q[MAXN], v[MAXN], dp[MAXN], nrm_[MAXN], w_[MAXN]; static F lam[MAXN], rho[MAXN], skin[MAXN], age[MAXN]; static int nb[MAXN][NB], nn[MAXN]; static unsigned char dead[MAXN], fix[MAXN];
static int n; static unsigned rs = 1; static F rnd(void) { rs ^= rs<<13; rs ^= rs>>17; rs ^= rs<<5; return (rs&0xffffff)/(F)0x1000000; } static F gau(void) { return (rnd()+rnd()+rnd()+rnd()-2)*1.732f; }
static F cl(F x, F a, F b) { return x < a ? a : x > b ? b : x; } static F sm(F x, F a, F b) { x = cl((x-a)/(b-a), 0, 1); return x*x*(3-2*x); }
static V add(V a, V b) { return (V){a.x+b.x, a.y+b.y, a.z+b.z}; } static V sub(V a, V b) { return (V){a.x-b.x, a.y-b.y, a.z-b.z}; } static V mul(V a, F k) { return (V){a.x*k, a.y*k, a.z*k}; } static F dot(V a, V b) { return a.x*b.x+a.y*b.y+a.z*b.z; } static F len(V a) { return sqrtf(dot(a, a)+1e-12f); }
/* smooth noise, for the uneven air and the uneven blow */
static unsigned h3(int x, int y, int z) { unsigned h = x*374761393u+y*668265263u+z*2147483647u; h = (h^(h>>13))*1274126177u; return h^(h>>16); }
static F ns(F x, F y, F z) { int i = floorf(x), j = floorf(y), k = floorf(z); F a = x-i, b = y-j, c = z-k; a = a*a*(3-2*a); b = b*b*(3-2*b); c = c*c*(3-2*c); F r = 0; for (int o = 0; o < 8; o++) { int X = o&1, Y = o>>1&1, Z = o>>2; r += (h3(i+X, j+Y, k+Z)&0xffff)/32768.f*(X ? a : 1-a)*(Y ? b : 1-b)*(Z ? c : 1-c); } return r-1; }
static V air(V a, F s, F t) { return (V){ns(a.x*s+t, a.y*s, a.z*s), ns(a.x*s+31, a.y*s+t, a.z*s), ns(a.x*s, a.y*s+57, a.z*s+t)}; }
#define HS (1<<18)
static int head[HS], next_[MAXN]; static F H, D0, R0, W0; static unsigned key(int a, int b, int c) { return ((unsigned)a*73856093u^(unsigned)b*19349663u^(unsigned)c*83492791u)&(HS-1); }
static F W(F r) { F a = H*H-r*r; return a <= 0 ? 0 : a*a*a; } /* unnormalised poly6: only ever used against the rest value */
static void hash(void) {
    memset(head, -1, sizeof head); for (int i = 0; i < n; i++) if (!dead[i]) { unsigned k = key(floorf(q[i].x/H), floorf(q[i].y/H), floorf(q[i].z/H)); next_[i] = head[k]; head[k] = i; }
    #pragma omp parallel for schedule(dynamic, 512)
    for (int i = 0; i < n; i++) { nn[i] = 0; if (dead[i]) continue; int a = floorf(q[i].x/H), b = floorf(q[i].y/H), c = floorf(q[i].z/H); for (int o = 0; o < 27 && nn[i] < NB; o++) { int A = a+o%3-1, B = b+o/3%3-1, C = c+o/9-1; for (int j = head[key(A, B, C)]; j >= 0 && nn[i] < NB; j = next_[j]) { if (j == i || (int)floorf(q[j].x/H) != A || (int)floorf(q[j].y/H) != B || (int)floorf(q[j].z/H) != C) continue; V d = sub(q[i], q[j]); if (dot(d, d) < H*H) nb[i][nn[i]++] = j; } } }
}
static F GR = 0, COH = 0, VIS = 0, DRAG = 0, FLOOR = -1e9f; static V WIND = {0, 0, 0}; static F now = 0;
static void step(F dt) {
    #pragma omp parallel for
    for (int i = 0; i < n; i++) { if (dead[i]) continue; F k = DRAG*skin[i]*dt; V a = add(WIND, mul(air(p[i], .055f, now*1.7f), WIND.x || WIND.y ? .16f*len(WIND) : 70.f)); a = add(a, mul(air(p[i], .16f, now*3), 26.f)); v[i] = add(v[i], mul(sub(a, v[i]), k/(1+k))); v[i].z -= GR*dt; if (fix[i]) v[i] = (V){0, 0, 0}; q[i] = add(p[i], mul(v[i], dt)); }
    hash(); const F eps = .06f/(D0*D0);
    for (int it = 0; it < 3; it++) {
        #pragma omp parallel for schedule(static, 1024)
        for (int i = 0; i < n; i++) { if (dead[i]) continue; F r = W(0), g2 = 0; V gi = {0, 0, 0}; for (int m = 0; m < nn[i]; m++) { V d = sub(q[i], q[nb[i][m]]); F l = len(d), a = H-l; if (a <= 0) continue; r += W(l); V g = mul(d, -3*a*a/(H*H*H)/l*2.4f/D0*.10f); g2 += dot(g, g); gi = add(gi, g); } rho[i] = r/R0; F C = rho[i]-1; if (C < 0) C *= .0f; lam[i] = -C/(g2+dot(gi, gi)+eps*.02f); }
        #pragma omp parallel for schedule(static, 1024)
        for (int i = 0; i < n; i++) { if (dead[i]) continue; V s = {0, 0, 0}; for (int m = 0; m < nn[i]; m++) { int j = nb[i][m]; V d = sub(q[i], q[j]); F l = len(d), a = H-l; if (a <= 0) continue; F sc = W(l)/W0; sc = -.0008f*D0*D0*sc*sc*sc*sc; s = add(s, mul(d, (lam[i]+lam[j]+sc)*(-3*a*a/(H*H*H)/l*2.4f/D0*.10f))); } F L = len(s); if (L > .30f*D0) s = mul(s, .30f*D0/L); dp[i] = s; }
        #pragma omp parallel for
        for (int i = 0; i < n; i++) if (!dead[i] && !fix[i]) { q[i] = add(q[i], dp[i]); if (q[i].z < FLOOR+D0*.5f) q[i].z = FLOOR+D0*.5f; }
    }
    /* which way out: for the skin, and to pull the skin in */
    #pragma omp parallel for schedule(static, 1024)
    for (int i = 0; i < n; i++) { if (dead[i]) continue; v[i] = mul(sub(q[i], p[i]), 1/dt); V s = {0, 0, 0}; F wt = 0; for (int m = 0; m < nn[i]; m++) { V d = sub(q[i], q[nb[i][m]]); F w = W(len(d)); s = add(s, mul(d, w)); wt += w; } nrm_[i] = mul(s, H/(R0)); skin[i] = nn[i] < 5 ? 1 : cl(len(nrm_[i])*1.6f/(H*H)+.02f, 0, 1); }
    #pragma omp parallel for schedule(static, 1024)
    for (int i = 0; i < n; i++) { if (dead[i]) continue; V a = {0, 0, 0}, x = {0, 0, 0}; F sw = 0; for (int m = 0; m < nn[i]; m++) { int j = nb[i][m]; V d = sub(q[j], q[i]); F l = len(d), r = l/H; if (r >= 1) continue; F c = r > .5f ? powf((1-r)*r, 3)*64 : 2*powf((1-r)*r, 3)*64-1; /* pulls when apart, pushes when close (Akinci) */ a = add(a, mul(d, COH*c/l)); a = add(a, mul(sub(nrm_[j], nrm_[i]), COH*.9f/(H*H))); F w = (1-r)*(1-r); x = add(x, mul(sub(v[j], v[i]), w)); sw += w; } F L = len(a), top = 9e4f; if (L > top) a = mul(a, top/L); w_[i] = add(mul(a, dt), sw > 0 ? mul(x, VIS/(sw+.8f)) : x); }
    #pragma omp parallel for
    for (int i = 0; i < n; i++) { if (dead[i]) continue; if (fix[i]) { v[i] = (V){0, 0, 0}; p[i] = q[i]; continue; } v[i] = add(v[i], w_[i]); if (q[i].z < FLOOR+D0*.6f) { F k = expf(-14*dt); v[i].x *= k; v[i].y *= k; if (v[i].z < 0) v[i].z = 0; } p[i] = q[i]; age[i] += dt; }
    now += dt;
}
/* ---- drawing: every drop is stretched along what it is part of, then the near surface is smoothed as one skin */
static void eig(F m[3][3], F e[3], F r[3][3]) { for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) r[i][j] = i == j; for (int s = 0; s < 8; s++) for (int a = 0; a < 2; a++) for (int b = a+1; b < 3; b++) { if (fabsf(m[a][b]) < 1e-9f) continue; F t = (m[b][b]-m[a][a])/(2*m[a][b]); t = (t < 0 ? -1 : 1)/(fabsf(t)+sqrtf(t*t+1)); F c = 1/sqrtf(t*t+1), z = t*c; for (int k = 0; k < 3; k++) { F x = m[k][a], y = m[k][b]; m[k][a] = c*x-z*y; m[k][b] = z*x+c*y; } for (int k = 0; k < 3; k++) { F x = m[a][k], y = m[b][k]; m[a][k] = c*x-z*y; m[b][k] = z*x+c*y; } for (int k = 0; k < 3; k++) { F x = r[k][a], y = r[k][b]; r[k][a] = c*x-z*y; r[k][b] = z*x+c*y; } } for (int i = 0; i < 3; i++) e[i] = m[i][i]; }
static void draw(FILE *o, int w, int h, V right, V up, V eye, F cx, F cy, F pxcm, F grow) {
    const int S = 2; int X = w*S, Y = h*S; F k = pxcm*S; static F *z, *t, *z2, *z3; if (!z) { z = malloc(4*(size_t)X*Y); t = malloc(4*(size_t)X*Y); z2 = malloc(4*(size_t)X*Y); z3 = malloc(4*(size_t)X*Y); } for (int i = 0; i < X*Y; i++) { z[i] = -1e9f; t[i] = 0; }
    for (int i = 0; i < n; i++) { if (dead[i]) continue; F c[3][3] = {{0}}, wt = 0; V m = p[i]; F w0 = 1; V s = p[i]; for (int a = 0; a < nn[i]; a++) { V d = sub(p[nb[i][a]], p[i]); F l = len(d)/H; F g = l < 1 ? 1-l*l*l : 0; s = add(s, mul(p[nb[i][a]], g)); w0 += g; } m = mul(s, 1/w0); for (int a = -1; a < nn[i]; a++) { V d = a < 0 ? sub(p[i], m) : sub(p[nb[i][a]], m); F l = a < 0 ? 0 : len(sub(p[nb[i][a]], p[i]))/H; F g = l < 1 ? 1-l*l*l : 0; F u[3] = {d.x, d.y, d.z}; for (int x = 0; x < 3; x++) for (int y = 0; y < 3; y++) c[x][y] += g*u[x]*u[y]; wt += g; }
        F e[3] = {1, 1, 1}, r[3][3] = {{1, 0, 0}, {0, 1, 0}, {0, 0, 1}}; F rad[3]; V at = p[i]; if (nn[i] >= 6) { for (int x = 0; x < 3; x++) for (int y = 0; y < 3; y++) c[x][y] /= wt; eig(c, e, r); F big = fmaxf(e[0], fmaxf(e[1], e[2])); for (int x = 0; x < 3; x++) e[x] = sqrtf(fmaxf(e[x], big*.05f)); F g = cbrtf(e[0]*e[1]*e[2]); for (int x = 0; x < 3; x++) rad[x] = D0*grow*cl(e[x]/g, .42f, 2.1f); at = add(mul(p[i], .15f), mul(m, .85f)); } else for (int x = 0; x < 3; x++) rad[x] = D0*grow*(nn[i] < 2 ? .66f : .82f);
        /* M = R diag(1/r2) R', seen along eye */ F M[3][3]; V ax[3] = {right, up, eye}; F Q[3][3]; for (int x = 0; x < 3; x++) for (int y = 0; y < 3; y++) { M[x][y] = 0; for (int a = 0; a < 3; a++) M[x][y] += r[x][a]*r[y][a]/(rad[a]*rad[a]); } for (int a = 0; a < 3; a++) for (int b = 0; b < 3; b++) { F u[3] = {ax[a].x, ax[a].y, ax[a].z}, g[3] = {ax[b].x, ax[b].y, ax[b].z}; Q[a][b] = 0; for (int x = 0; x < 3; x++) for (int y = 0; y < 3; y++) Q[a][b] += u[x]*M[x][y]*g[y]; }
        F px = dot(at, right)*k+cx*X, py = cy*Y-dot(at, up)*k, pz = dot(at, eye), R = fmaxf(rad[0], fmaxf(rad[1], rad[2]))*k+1; int x0 = cl(px-R, 0, X), x1 = cl(px+R+1, 0, X), y0 = cl(py-R, 0, Y), y1 = cl(py+R+1, 0, Y);
        for (int y = y0; y < y1; y++) for (int x = x0; x < x1; x++) { F a = (x+.5f-px)/k, b = -(y+.5f-py)/k, A = Q[2][2], B = Q[0][2]*a+Q[1][2]*b, C = Q[0][0]*a*a+2*Q[0][1]*a*b+Q[1][1]*b*b-1, D = B*B-A*C; if (D <= 0) continue; F g = sqrtf(D)/A, Z = pz-B/A+g; int u = y*X+x; if (Z > z[u]) z[u] = Z; t[u] += 2*g; } }
    /* one skin: smooth within what is joined, never across a gap in depth */
    const F gap = D0*2.6f; for (int it = 0; it < 26; it++) {
        #pragma omp parallel for
        for (int y = 0; y < Y; y++) for (int x = 0; x < X; x++) { int u = y*X+x; if (z[u] < -1e8f) { z2[u] = z[u]; continue; } F s = z[u]*2, g = 2; const int st = it < 14 ? 2 : 1; for (int b = -1; b <= 1; b++) for (int a = -1; a <= 1; a++) { int xx = x+a*st, yy = y+b*st; if ((!a && !b) || xx < 0 || yy < 0 || xx >= X || yy >= Y) continue; F c = z[yy*X+xx]; if (fabsf(c-z[u]) > gap) continue; F l = a && b ? .7f : 1; s += c*l; g += l; } z2[u] = s/g; } F *e = z; z = z2; z2 = e; }
    F *row = malloc(16*(size_t)w); for (int y = 0; y < h; y++) { for (int x = 0; x < w; x++) { F nx = 0, ny = 0, th = 0, co = 0; for (int b = 0; b < S; b++) for (int a = 0; a < S; a++) { int xx = x*S+a, yy = y*S+b, u = yy*X+xx; if (z[u] < -1e8f) continue; F d[4], c = z[u]; for (int g = 0; g < 4; g++) { int X2 = xx+(g == 0)-(g == 1), Y2 = yy+(g == 2)-(g == 3); F e = X2 < 0 || Y2 < 0 || X2 >= X || Y2 >= Y ? -1e9f : z[Y2*X+X2]; d[g] = fabsf(e-c) > gap ? -1.6f/k : e-c; } F gx = (d[1]-d[0])*.5f*k, gy = (d[3]-d[2])*.5f*k; /* slope: positive to the right and down the picture */ F l = 1/sqrtf(gx*gx+gy*gy+1); nx += gx*l; ny += gy*l; th += t[u]; co += 1; } F *f = row+4*x; if (co > 0) { f[0] = nx/co; f[1] = ny/co; f[2] = th/co; } else f[0] = f[1] = f[2] = 0; f[3] = co/(S*S); } fwrite(row, 16, w, o); } free(row);
}
static int fill(V c, V r, V vel) { int a = n; for (F z = -r.z; z <= r.z; z += D0) for (F y = -r.y; y <= r.y; y += D0) for (F x = -r.x; x <= r.x; x += D0) { F u = x/r.x, w = y/r.y, s = z/r.z; if (u*u+w*w+s*s > 1 || n >= MAXN) continue; p[n] = add(c, (V){x+D0*.12f*gau(), y+D0*.12f*gau(), z+D0*.12f*gau()}); v[n] = vel; dead[n] = 0; age[n] = 0; skin[n] = .1f; n++; } return a; }
int main(int c, char **g) {
    const char *K = g[1]; int seed = atoi(g[2]), frames = atoi(g[3]), w = atoi(g[4]), h = atoi(g[5]); FILE *o = fopen(g[6], "wb"); F fine = c > 7 ? atof(g[7]) : 1; rs = seed*104729+77; for (int i = 0; i < 9; i++) rnd();
    D0 = .42f*fine; F life = .5f, px = w/110.f, cx = .10f, cy = .5f; V right = {1, 0, 0}, up = {0, 0, 1}, eye = {0, -1, 0}; F so = seed*17.3f, first = .010f, grow = 1.02f; int sub = 0, core = 0; F owed = 0; int spare = 0;
    #define SETUP H = D0*2.35f; { R0 = 0; for (int i = -3; i <= 3; i++) for (int j = -3; j <= 3; j++) for (int k = -3; k <= 3; k++) R0 += W(D0*sqrtf(i*i+j*j+k*k)); W0 = W(.3f*H); }
    if (!strcmp(K, "burst")) { /* what a blade or a claw tears out: thrown one way, in tongues of different speed */
        SETUP; fill((V){0, 0, 0}, (V){4.6f, 3.1f, 3.4f}, (V){0, 0, 0}); COH = 9000; VIS = .16f; DRAG = 4.f; GR = 0;
        enum { TG = 11 }; V c_[TG], d_[TG]; F fan = .34f+.30f*rnd(), hard = 330+90*rnd(); for (int t = 0; t < TG; t++) { F an = 6.283f*(t+.7f*rnd())/TG*1.618f*3, r = sqrtf((t+.5f)/TG); c_[t] = (V){0, 3.1f*r*cosf(an), 3.4f*r*sinf(an)}; F y = c_[t].y/3.1f, z = c_[t].z/3.4f, sp = (.62f+.75f*rnd()*rnd()+.25f*rnd())*(1-.25f*r*r); d_[t] = (V){sp, sp*(fan*.7f*y+.12f*gau()), sp*(fan*1.15f*z+.10f*gau())}; }
        for (int i = 0; i < n; i++) { /* each tongue goes its own way as one; within it the front is faster than the root, and that draws it out into a string */ V a = p[i], s = {0, 0, 0}; F ws = 0; for (int t = 0; t < TG; t++) { F y = a.y-c_[t].y, z = a.z-c_[t].z, w = expf(-(y*y+z*z)/1.1f); s = add(s, mul(d_[t], w)); ws += w; } s = mul(s, hard/(ws+1e-9f)); F f = .16f+.92f*powf(sm(a.x, -4.9f, 4.9f), .8f)+.10f*ns(a.x*.5f+so, a.y*.7f, a.z*.7f); v[i] = mul(s, f); }
        life = .36f; first = .006f; px = w/64.f; cx = .085f; }
    else if (!strcmp(K, "fly")) { /* a heavy mass of it going through the air: seen from beside it, the air streams past and pulls tongues and drops off it */
        SETUP; fill((V){0, 0, 0}, (V){6.2f, 3.3f, 3.3f}, (V){0, 0, 0}); core = n; for (int i = 0; i < n; i++) fix[i] = 1; COH = 8200; VIS = .14f; GR = 0; DRAG = 6; WIND = (V){-460, 0, 0}; life = .44f; first = .20f; px = w/76.f; cx = .86f; }
    else { /* it bursts on something: thrown out all round and up, falls, and lies */
        D0 = .60f*fine; SETUP; FLOOR = 0; fill((V){0, 0, 7}, (V){7.4f, 7.4f, 6.2f}, (V){0, 0, 0}); COH = 5200; VIS = .08f; DRAG = 3.4f; GR = 981;
        for (int i = 0; i < n; i++) { V a = p[i]; F an = atan2f(a.y, a.x), r = sqrtf(a.x*a.x+a.y*a.y)/7.4f; F tong = ns(cosf(an)*2.6f+so, sinf(an)*2.6f, a.z*.16f)+.5f*ns(cosf(an)*6+so, sinf(an)*6, a.z*.3f); F s = 330*(.25f+.75f*r)*(1+.75f*tong); F u = 300*(.30f+.70f*sm(a.z, 0, 13))*(1+.55f*ns(a.x*.35f+so, a.y*.35f, a.z*.3f)); v[i] = (V){cosf(an)*s, sinf(an)*s, u*(1.05f-.35f*r)}; }
        life = 1.05f; first = .008f; F pitch = 50*3.14159f/180; right = (V){1, 0, 0}; eye = (V){0, -cosf(pitch), sinf(pitch)}; up = (V){0, sinf(pitch), cosf(pitch)}; px = w/150.f; cx = .5f; cy = .60f; }
    F dt = .0011f*fine;
    /* the flying mass: its heart is held, fresh blood wells out over the front of it and the air drags that back along the sides, into tongues and strings behind */
    #define FEED(DT) if (core) { owed += 56000/(fine*fine*fine)*(DT); while (owed >= 1) { owed -= 1; int j = -1; if (n < MAXN && spare == 0) j = n++; else for (int k = 0; k < MAXN; k++) { spare = (spare+1)%n; if (dead[spare]) { j = spare; break; } if (k > 4000) break; } if (j < 0) continue; F a = 6.283f*rnd(), b = -.35f+1.35f*rnd(), r = sqrtf(fmaxf(1-b*b, 0)); F bump = 1.10f+.16f*ns(cosf(a)*2+so, sinf(a)*2, now*9); p[j] = (V){6.2f*b*bump, 3.3f*r*cosf(a)*bump, 3.3f*r*sinf(a)*bump}; F tong = .55f+1.1f*cl(ns(cosf(a)*2.2f+so, sinf(a)*2.2f, now*7+3)+.25f, 0, 1); v[j] = (V){-260*tong, 60*cosf(a)*r*tong, 60*sinf(a)*r*tong}; dead[j] = 0; fix[j] = 0; age[j] = 0; skin[j] = .3f; } for (int i = core; i < n; i++) if (!dead[i] && (p[i].x < -72 || fabsf(p[i].z) > 26)) dead[i] = 1; if (n >= MAXN-8 && !spare) spare = core; }
    for (F s = 0; s < first; s += dt) { FEED(dt) step(dt); } F every = (life)/frames; (void)sub; fprintf(stderr, "%s %d: %d drops\n", K, seed, n);
    for (int f = 0; f < frames; f++) {
        draw(o, w, h, right, up, eye, cx, cy, px, grow);
        F t = f/(F)frames, de = strcmp(K, "burst") ? every : every*(.55f+.9f*t)*1.0f; int k = ceilf(de/dt); for (int s = 0; s < k; s++) { FEED(de/k) step(de/k); } }
    fclose(o); return 0;
}
