// Round cones pressed into a volume, each only where it reaches.  gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC prim.c -o prim.so -lm
#include <math.h>
#define S(x) ((x)*(x))
static inline float smin(float a,float b,float k){ if(k<=0) return a<b?a:b; float h=k-fabsf(a-b); h=h>0?h/k:0; return (a<b?a:b)-h*h*k*.25f; }
// p: ax ay az bx by bz ra rb k flat fx fy fz   (flat <1 squeezes along f)
void cones(const float*p,long n,float*D,int nx,int ny,int nz,const float*o,float h,float pad){
  for(long q=0;q<n;q++){ const float*c=p+q*13; float r=(c[6]>c[7]?c[6]:c[7])+pad; int lo[3],hi[3],N[3]={nx,ny,nz}; int bad=0;
    for(int i=0;i<3;i++){ float a=(c[i]<c[3+i]?c[i]:c[3+i])-r,b=(c[i]>c[3+i]?c[i]:c[3+i])+r; lo[i]=(int)floorf((a-o[i])/h); hi[i]=(int)ceilf((b-o[i])/h); if(lo[i]<0)lo[i]=0; if(hi[i]>N[i]-1)hi[i]=N[i]-1; if(lo[i]>hi[i])bad=1; }
    if(bad) continue; float dx=c[3]-c[0],dy=c[4]-c[1],dz=c[5]-c[2],L=dx*dx+dy*dy+dz*dz+1e-12f,fl=c[9]>0?1.f/c[9]:1.f;
    #pragma omp parallel for schedule(static)
    for(int x=lo[0];x<=hi[0];x++)for(int y=lo[1];y<=hi[1];y++){ float*d=D+((long)x*ny+y)*nz; for(int z=lo[2];z<=hi[2];z++){
      float X=o[0]+x*h-c[0],Y=o[1]+y*h-c[1],Z=o[2]+z*h-c[2],t=(X*dx+Y*dy+Z*dz)/L; t=t<0?0:t>1?1:t; X-=t*dx;Y-=t*dy;Z-=t*dz; float f=X*c[10]+Y*c[11]+Z*c[12]; X+=f*(fl-1)*c[10];Y+=f*(fl-1)*c[11];Z+=f*(fl-1)*c[12];
      float e=sqrtf(X*X+Y*Y+Z*Z)-(c[6]+(c[7]-c[6])*t); d[z]=smin(d[z],e,c[8]); } } } }
