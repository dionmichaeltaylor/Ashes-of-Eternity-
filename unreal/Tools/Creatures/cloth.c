/* Cloth for dressing the people of Greyhaven. Small steps, one pass of constraints each (XPBD), a signed distance grid for the body, a hash for cloth against cloth.
   gcc -O3 -march=native -ffast-math -shared -fPIC -o cloth.so cloth.c -lm */
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct { int nx, ny, nz; float res, lo[3]; const float *d; } Grid;
static inline float at(const Grid *g, float x, float y, float z, float *n) {
    float u = (x-g->lo[0])/g->res, v = (y-g->lo[1])/g->res, w = (z-g->lo[2])/g->res; int i = (int)u, j = (int)v, k = (int)w;
    if (u < 1 || v < 1 || w < 1 || i >= g->nx-2 || j >= g->ny-2 || k >= g->nz-2) return 1.f;
    u -= i; v -= j; w -= k; const float *p = g->d+((size_t)i*g->ny+j)*g->nz+k; const size_t X = (size_t)g->ny*g->nz, Y = g->nz;
    float a = p[0], b = p[1], c = p[Y], d = p[Y+1], e = p[X], f = p[X+1], h = p[X+Y], q = p[X+Y+1];
    float x00 = a+(e-a)*u, x01 = b+(f-b)*u, x10 = c+(h-c)*u, x11 = d+(q-d)*u, y0 = x00+(x10-x00)*v, y1 = x01+(x11-x01)*v;
    if (n) { n[0] = ((e-a)*(1-v)+(h-c)*v)*(1-w)+((f-b)*(1-v)+(q-d)*v)*w; n[1] = (x10-x00)*(1-w)+(x11-x01)*w; n[2] = y1-y0; float l = sqrtf(n[0]*n[0]+n[1]*n[1]+n[2]*n[2])+1e-9f; n[0] /= l; n[1] /= l; n[2] /= l; }
    return y0+(y1-y0)*w;
}
/* P: n points, moved in place. goal, pin: where a point is held and how hard (1 = nailed). E: ne pairs, L: their rest lengths. B: nb pairs across a fold, M: their rest lengths. Q: the cut shape, to know which points are neighbours. */
void hang(int n, float *P, const float *goal, const float *pin, int ne, const int *E, const float *L, int nb, const int *B, const float *M, const float *Q,
          int gx, int gy, int gz, float res, const float *lo, const float *D, float thick, float friction, int frames, int sub, float gravity, float stretch, float squash, float bend, float own, float air, const float *dir) {
    Grid g = {gx, gy, gz, res, {lo[0], lo[1], lo[2]}, D}; float *V = calloc(3*(size_t)n, 4), *O = malloc(12*(size_t)n); const float dt = 1.f/30.f/sub, i2 = 1.f/(dt*dt);
    const float cs = stretch*i2, cq = squash*i2, cb = bend*i2; const int H = 1 << 18; int *head = malloc(4*(size_t)H), *next = malloc(4*(size_t)n); const float cell = own*1.01f, own2 = own*own;
    for (int f = 0; f < frames; f++) for (int s = 0; s < sub; s++) {
        const float drag = expf(-air*dt), late = f > frames*.75f ? expf(-9.f*dt) : 1.f; memcpy(O, P, 12*(size_t)n);
        for (int i = 0; i < n; i++) { float *v = V+3*i, *p = P+3*i; if (pin[i] >= .999f) { v[0] = v[1] = v[2] = 0; continue; } v[0] += dir[0]*gravity*dt; v[1] += dir[1]*gravity*dt; v[2] += dir[2]*gravity*dt; for (int k = 0; k < 3; k++) { v[k] *= drag*late; float m = v[k]*dt; if (m > .003f) m = .003f; if (m < -.003f) m = -.003f; p[k] += m; } }
        for (int e = 0; e < ne; e++) { int a = E[2*e], b = E[2*e+1]; float wa = pin[a] >= .999f ? 0 : 1, wb = pin[b] >= .999f ? 0 : 1, w = wa+wb; if (w == 0) continue; float *p = P+3*a, *q = P+3*b, dx = p[0]-q[0], dy = p[1]-q[1], dz = p[2]-q[2], l = sqrtf(dx*dx+dy*dy+dz*dz)+1e-9f, c = l-L[e], t = -c/(w+(c > 0 ? cs : cq))/l; p[0] += wa*t*dx; p[1] += wa*t*dy; p[2] += wa*t*dz; q[0] -= wb*t*dx; q[1] -= wb*t*dy; q[2] -= wb*t*dz; }
        for (int e = 0; e < nb; e++) { int a = B[2*e], b = B[2*e+1]; float wa = pin[a] >= .999f ? 0 : 1, wb = pin[b] >= .999f ? 0 : 1, w = wa+wb; if (w == 0) continue; float *p = P+3*a, *q = P+3*b, dx = p[0]-q[0], dy = p[1]-q[1], dz = p[2]-q[2], l = sqrtf(dx*dx+dy*dy+dz*dz)+1e-9f, c = l-M[e]; if (c > 0) continue; float t = -c/(w+cb)/l; p[0] += wa*t*dx; p[1] += wa*t*dy; p[2] += wa*t*dz; q[0] -= wb*t*dx; q[1] -= wb*t*dy; q[2] -= wb*t*dz; }
        if (own > 0 && (s & 1) == 0) { /* cloth against cloth */
            memset(head, -1, 4*(size_t)H);
            #define KEY(a, b, c) ((((unsigned)(a)*73856093u)^((unsigned)(b)*19349663u)^((unsigned)(c)*83492791u))&(H-1))
            for (int i = 0; i < n; i++) { unsigned k = KEY((int)floorf(P[3*i]/cell), (int)floorf(P[3*i+1]/cell), (int)floorf(P[3*i+2]/cell)); next[i] = head[k]; head[k] = i; }
            for (int i = 0; i < n; i++) { float *p = P+3*i; int cx = (int)floorf(p[0]/cell), cy = (int)floorf(p[1]/cell), cz = (int)floorf(p[2]/cell);
                for (int a = -1; a <= 1; a++) for (int b = -1; b <= 1; b++) for (int c = -1; c <= 1; c++) for (int j = head[KEY(cx+a, cy+b, cz+c)]; j >= 0; j = next[j]) { if (j <= i) continue; float *q = P+3*j, dx = p[0]-q[0], dy = p[1]-q[1], dz = p[2]-q[2], d2 = dx*dx+dy*dy+dz*dz; if (d2 >= own2 || d2 < 1e-14f) continue;
                    const float *u = Q+3*i, *v = Q+3*j; float r2 = (u[0]-v[0])*(u[0]-v[0])+(u[1]-v[1])*(u[1]-v[1])+(u[2]-v[2])*(u[2]-v[2]); if (r2 < 5.3f*own2) continue; float wa = pin[i] >= .999f ? 0 : 1, wb = pin[j] >= .999f ? 0 : 1, w = wa+wb; if (w == 0) continue; float l = sqrtf(d2), t = .8f*(own-l)/l/w; p[0] += wa*t*dx; p[1] += wa*t*dy; p[2] += wa*t*dz; q[0] -= wb*t*dx; q[1] -= wb*t*dy; q[2] -= wb*t*dz; } } }
        for (int i = 0; i < n; i++) { float *p = P+3*i, *o = O+3*i, m[3]; if (pin[i] >= .999f) continue; if (pin[i] > 0) for (int k = 0; k < 3; k++) p[k] += (goal[3*i+k]-p[k])*pin[i]*.35f;
            float d = at(&g, p[0], p[1], p[2], m); if (d < thick) { float t = thick-d; if (t > .006f) t = .006f; if (t < 0) t = 0; for (int k = 0; k < 3; k++) p[k] += m[k]*t; float x = p[0]-o[0], y = p[1]-o[1], z = p[2]-o[2], q = x*m[0]+y*m[1]+z*m[2]; x -= q*m[0]; y -= q*m[1]; z -= q*m[2]; float l = sqrtf(x*x+y*y+z*z)+1e-12f, c = friction*(t+.0004f)/l; if (c > 1) c = 1; p[0] -= x*c; p[1] -= y*c; p[2] -= z*c; }
            float step = 0; for (int k = 0; k < 3; k++) step += (p[k]-o[k])*(p[k]-o[k]); step = sqrtf(step); if (step > .008f) for (int k = 0; k < 3; k++) p[k] = o[k]+(p[k]-o[k])*.008f/step; /* nothing leaps */
            for (int k = 0; k < 3; k++) V[3*i+k] = (p[k]-o[k])/dt; }
    }
    free(V); free(O); free(head); free(next);
}
