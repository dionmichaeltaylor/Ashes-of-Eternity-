/* Silk of light: thin sheets that a wandering source lets go of and the air folds. Each sheet carries a fixed amount of light, so it is faint where it is spread and bright where it is
   folded or seen along its edge, as real veils of smoke are.   silk seed frames W H out.raw    one float a pixel. The source is 80% across, all streams to the left.
   gcc -O3 -march=native -ffast-math -fopenmp -o silk silk.c -lm         Public domain. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
typedef float F; enum { SHEETS = 5, U = 420, AGE = 150 }; typedef struct { F x, y, z, a; } P; static P p[SHEETS][AGE][U]; static F *im;
static unsigned h3(int x, int y, int z) { unsigned h = x*374761393u+y*668265263u+z*2147483647u; h = (h^(h>>13))*1274126177u; return h^(h>>16); }
static F ns(F x, F y, F z) { int i = floorf(x), j = floorf(y), k = floorf(z); F a = x-i, b = y-j, c = z-k; a = a*a*a*(a*(a*6-15)+10); b = b*b*b*(b*(b*6-15)+10); c = c*c*c*(c*(c*6-15)+10); F r = 0; for (int o = 0; o < 8; o++) { int X = o&1, Y = o>>1&1, Z = o>>2; r += (h3(i+X, j+Y, k+Z)&0xffff)/32768.f*(X ? a : 1-a)*(Y ? b : 1-b)*(Z ? c : 1-c); } return r-1; }
int main(int c, char **g) {
    int seed = atoi(g[1]), frames = atoi(g[2]), W = atoi(g[3]), H = atoi(g[4]); FILE *o = fopen(g[5], "wb"); im = malloc(4*(size_t)W*H); F so = seed*31.7f; const int SUB = 3; int warm = AGE/SUB+4; /* lengths are shares of the picture's width */
    for (int s = 0; s < SHEETS; s++) for (int a = 0; a < AGE; a++) for (int u = 0; u < U; u++) p[s][a][u] = (P){9, 9, 9, 0};
    for (int f = -warm; f < frames; f++) {
        for (int q = 0; q < SUB; q++) { F t = (f*SUB+q)/(F)SUB;
            #pragma omp parallel for
            for (int s = 0; s < SHEETS; s++) { memmove(p[s][1], p[s][0], sizeof(P)*U*(AGE-1));
                for (int u = 0; u < U; u++) { F v = u/(F)(U-1)-.5f, an = s*1.257f+t*.045f+so, w = .034f+.018f*ns(t*.05f, s*3.1f, so); /* a short edge that turns and sways */ F y = v*w*2, k = .016f*sinf(an*2.1f+s); p[s][0][u] = (P){.80f+.012f*cosf(v*5+s)-.010f*s*.4f, y*cosf(an)+k+.010f*ns(v*3, t*.09f, s*7+so), y*sinf(an)+.012f*ns(v*3+9, t*.08f, s*5+so), 1}; }
                for (int a = 0; a < AGE; a++) { F old = a/(F)AGE, free_ = old*(2-old); for (int u = 0; u < U; u++) { P *i = &p[s][a][u]; if (i->x > 5) continue; const F e = .06f; F X = i->x*4.6f+t*.012f, Y = i->y*6.5f+s*.35f, Z = i->z*6.5f+t*.028f+so; /* turning air: the curl of three smooth fields */
                        F n1 = ns(X, Y+e, Z)-ns(X, Y-e, Z), n2 = ns(X, Y, Z+e)-ns(X, Y, Z-e), n3 = ns(X+e, Y, Z+40)-ns(X-e, Y, Z+40), n4 = ns(X, Y, Z+40+e)-ns(X, Y, Z+40-e), n5 = ns(X+e, Y+17, Z)-ns(X-e, Y+17, Z), n6 = ns(X, Y+17+e, Z)-ns(X, Y+17-e, Z); F m = .0042f*(.25f+1.5f*free_)/(2*e)/SUB*3;
                        X = i->x*11+t*.03f; Y = i->y*15; Z = i->z*15-t*.05f+so*2; F q1 = ns(X, Y+e, Z)-ns(X, Y-e, Z), q2 = ns(X, Y, Z+e)-ns(X, Y, Z-e), q3 = ns(X+e, Y+17, Z)-ns(X-e, Y+17, Z); F m2 = m*.30f;
                        i->x += -.0150f/SUB*3*(1-.35f*old)*.62f+(n1-n4)*m*.45f+q1*m2*.4f; i->y += (n2-n5)*m+(q2-q3)*m2-i->y*.004f; i->z += (n3-n6)*m+q3*m2-i->z*.004f; } } } }
        if (f < 0) continue; memset(im, 0, 4*(size_t)W*H);
        for (int s = 0; s < SHEETS; s++) for (int a = 0; a+1 < AGE; a++) { F old = (a+.5f)/AGE; F light = powf(1-old, 1.25f)*(a < 4 ? (a+1)/5.f : 1); for (int u = 0; u+1 < U; u++) { P *A = &p[s][a][u], *B = &p[s][a+1][u]; if (B->x > 5) continue; F edge = sinf(3.14159f*(u+.5f)/(U-1)); F l = light*powf(edge, .6f)*.030f; const int S1 = 4, S2 = 2; for (int i = 0; i < S1; i++) for (int j = 0; j < S2; j++) { F q = (i+.5f)/S1, r = (j+.5f)/S2; F x = (A[0].x*(1-r)+A[1].x*r)*(1-q)+(B[0].x*(1-r)+B[1].x*r)*q, y = (A[0].y*(1-r)+A[1].y*r)*(1-q)+(B[0].y*(1-r)+B[1].y*r)*q; F X = x*W-.5f, Y = (H*.5f-y*W)-.5f; int xx = floorf(X), yy = floorf(Y); if (xx < 0 || yy < 0 || xx >= W-1 || yy >= H-1) continue; F fx = X-xx, fy = Y-yy, v = l; F *k = im+(size_t)yy*W+xx; k[0] += v*(1-fx)*(1-fy); k[1] += v*fx*(1-fy); k[W] += v*(1-fx)*fy; k[W+1] += v*fx*fy; } } }
        fwrite(im, 4, (size_t)W*H, o); }
    fclose(o); return 0; }
