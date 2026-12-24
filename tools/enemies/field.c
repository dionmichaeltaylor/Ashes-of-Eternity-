// Distance fields for sculpting, and noise. gcc -O3 -march=native -ffast-math -shared -fPIC field.c -o field.so -lm
#include <math.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#define NP 24
typedef float f;
static inline f mn(f a,f b){return a<b?a:b;} static inline f mx(f a,f b){return a>b?a:b;}
// p: 0 type 1 op 2 k 3 bone 4..: ell c(4-6) r(7-9) R(10-18) | cone a(4-6) b(7-9) ra 10 rb 11 flat 12 (squash axis 13-15) | box c r R(10-18) round 19 | plane n(4-6) d 7
static f prim(const f*p,f x,f y,f z){
  int t=(int)p[0];
  if(t==0||t==2){ f a=x-p[4],b=y-p[5],c=z-p[6]; f u=p[10]*a+p[11]*b+p[12]*c,v=p[13]*a+p[14]*b+p[15]*c,w=p[16]*a+p[17]*b+p[18]*c;
    if(t==0){ f k0=sqrtf(u*u/(p[7]*p[7])+v*v/(p[8]*p[8])+w*w/(p[9]*p[9])),k1=sqrtf(u*u/(p[7]*p[7]*p[7]*p[7])+v*v/(p[8]*p[8]*p[8]*p[8])+w*w/(p[9]*p[9]*p[9]*p[9])); if(k1<1e-6f)return -mn(p[7],mn(p[8],p[9])); return k0*(k0-1)/k1; }
    f r=p[19]; f qx=fabsf(u)-p[7]+r,qy=fabsf(v)-p[8]+r,qz=fabsf(w)-p[9]+r; f ox=mx(qx,0),oy=mx(qy,0),oz=mx(qz,0); return sqrtf(ox*ox+oy*oy+oz*oz)+mn(mx(qx,mx(qy,qz)),0)-r; }
  if(t==1){ f ax=x-p[4],ay=y-p[5],az=z-p[6],bx=p[7]-p[4],by=p[8]-p[5],bz=p[9]-p[6]; f L=bx*bx+by*by+bz*bz+1e-9f; f h=(ax*bx+ay*by+az*bz)/L; h=h<0?0:h>1?1:h; f dx=ax-bx*h,dy=ay-by*h,dz=az-bz*h; f fl=p[12]; if(fl!=1.f){ f s=(dx*p[13]+dy*p[14]+dz*p[15]); s*=(1.f/fl-1.f); dx+=s*p[13];dy+=s*p[14];dz+=s*p[15]; f r=p[10]+(p[11]-p[10])*h; f l=sqrtf(dx*dx+dy*dy+dz*dz); return (l-r)*(fl<1?mn(1.f,fl+.35f):1.f);} return sqrtf(dx*dx+dy*dy+dz*dz)-(p[10]+(p[11]-p[10])*h); }
  return p[4]*x+p[5]*y+p[6]*z-p[7];
}
static void box(const f*p,f m,f*lo,f*hi){ int t=(int)p[0]; if(t==1){ f r=mx(p[10],p[11])*mx(1.f,p[12])+m; for(int i=0;i<3;i++){lo[i]=mn(p[4+i],p[7+i])-r;hi[i]=mx(p[4+i],p[7+i])+r;} } else if(t==3){for(int i=0;i<3;i++){lo[i]=-1e9;hi[i]=1e9;}} else { f r=t==2?sqrtf(p[7]*p[7]+p[8]*p[8]+p[9]*p[9])+m:mx(p[7],mx(p[8],p[9]))+m; for(int i=0;i<3;i++){lo[i]=p[4+i]-r;hi[i]=p[4+i]+r;} } }
static inline f op(f d,f e,int o,f k){ if(o==1)e=-e; if(k<=1e-6f) return o==0?mn(d,e):mx(d,e); f h=mx(k-fabsf(d-e),0)/k; return o==0?mn(d,e)-h*h*k*.25f:mx(d,e)+h*h*k*.25f; }
void grid(const f*P,int n,const f*org,f s,int nx,int ny,int nz,f*D){ // D[x][y][z], starts filled by the caller
  for(int i=0;i<n;i++){ const f*p=P+i*NP; int o=(int)p[1]; f lo[3],hi[3]; if(o==2){lo[0]=lo[1]=lo[2]=-1e9;hi[0]=hi[1]=hi[2]=1e9;} else box(p,p[2]+.05f,lo,hi);
    int a[3],b[3],N[3]={nx,ny,nz}; for(int j=0;j<3;j++){ f q=(lo[j]-org[j])/s,r=(hi[j]-org[j])/s; a[j]=q<0?0:q>N[j]?N[j]:(int)q; b[j]=r<0?0:r>N[j]-1?N[j]:(int)r+1; }
    #pragma omp parallel for
    for(int x=a[0];x<b[0];x++)for(int y=a[1];y<b[1];y++){ f*d=D+((long)x*ny+y)*nz; for(int z=a[2];z<b[2];z++) d[z]=op(d[z],prim(p,org[0]+x*s,org[1]+y*s,org[2]+z*s),o,p[2]); } } }
void weigh(const f*P,int n,const f*V,int m,f soft,int nb,f*W){ // how much each bone holds each point, from the shapes that made it
  #pragma omp parallel for
  for(int i=0;i<m;i++){ const f*v=V+i*3; f*w=W+(long)i*nb; f best=1e9; for(int j=0;j<n;j++){ const f*p=P+j*NP; if(p[1]!=0||p[3]<0)continue; f d=prim(p,v[0],v[1],v[2]); if(d<best)best=d; }
    f s=0; for(int j=0;j<n;j++){ const f*p=P+j*NP; if(p[1]!=0||p[3]<0)continue; f d=prim(p,v[0],v[1],v[2])-best; if(d>soft*7)continue; f e=expf(-d/soft); int b=(int)p[3]; if(e>w[b]){s+=e-w[b];w[b]=e;} } for(int b=0;b<nb;b++)w[b]/=s+1e-9f; } }
static inline f h3(int x,int y,int z,int s){ uint32_t h=(uint32_t)x*374761393u+(uint32_t)y*668265263u+(uint32_t)z*2147483647u+(uint32_t)s*1274126177u; h=(h^(h>>13))*1274126177u; h^=h>>16; return (h&0xffffff)/8388607.5f-1.f; }
static f vn(f x,f y,f z,int s){ int i=(int)floorf(x),j=(int)floorf(y),k=(int)floorf(z); f a=x-i,b=y-j,c=z-k; a=a*a*a*(a*(a*6-15)+10);b=b*b*b*(b*(b*6-15)+10);c=c*c*c*(c*(c*6-15)+10); f r=0; for(int q=0;q<8;q++){int u=q&1,v=q>>1&1,w=q>>2&1; r+=h3(i+u,j+v,k+w,s)*(u?a:1-a)*(v?b:1-b)*(w?c:1-c);} return r; }
void noise(const f*V,long m,f fx,f fy,f fz,int oct,int seed,f*O){
  #pragma omp parallel for
  for(long i=0;i<m;i++){ f a=.5,r=0,x=V[i*3]*fx+seed*1.7f,y=V[i*3+1]*fy+seed*.9f,z=V[i*3+2]*fz; for(int o=0;o<oct;o++){ r+=a*vn(x,y,z,seed+o); a*=.5f; x=x*2.03f+9.1f; y=y*2.03f; z=z*2.03f+3.3f; } O[i]=r; } }
void cells(const f*V,long m,f s,int seed,f*O){ // distance to the nearest cell edge: scales, cracked skin, hammer marks
  #pragma omp parallel for
  for(long q=0;q<m;q++){ f x=V[q*3]*s,y=V[q*3+1]*s,z=V[q*3+2]*s; int i=(int)floorf(x),j=(int)floorf(y),k=(int)floorf(z); f a=9,b=9; for(int u=-1;u<2;u++)for(int v=-1;v<2;v++)for(int w=-1;w<2;w++){ f px=i+u+.5f+.45f*h3(i+u,j+v,k+w,seed)-x,py=j+v+.5f+.45f*h3(i+u,j+v,k+w,seed+7)-y,pz=k+w+.5f+.45f*h3(i+u,j+v,k+w,seed+13)-z; f d=sqrtf(px*px+py*py+pz*pz); if(d<a){b=a;a=d;}else if(d<b)b=d; } O[q]=b-a; } }
void sample(const f*D,const f*org,f s,int nx,int ny,int nz,const f*V,long m,f*O){
  #pragma omp parallel for
  for(long i=0;i<m;i++){ f x=(V[i*3]-org[0])/s,y=(V[i*3+1]-org[1])/s,z=(V[i*3+2]-org[2])/s; x=x<0?0:x>nx-1.001f?nx-1.001f:x;y=y<0?0:y>ny-1.001f?ny-1.001f:y;z=z<0?0:z>nz-1.001f?nz-1.001f:z; int a=(int)x,b=(int)y,c=(int)z; x-=a;y-=b;z-=c; const f*d=D+((long)a*ny+b)*nz+c; long X=(long)ny*nz,Y=nz;
    O[i]=((d[0]*(1-z)+d[1]*z)*(1-y)+(d[Y]*(1-z)+d[Y+1]*z)*y)*(1-x)+((d[X]*(1-z)+d[X+1]*z)*(1-y)+(d[X+Y]*(1-z)+d[X+Y+1]*z)*y)*x; } }
void raster(const f*UV,int nt,int n,int*ID,f*BC){ // which triangle each texel belongs to, spread a little past the edges
  for(int pass=0;pass<2;pass++) for(int t=0;t<nt;t++){ const f*q=UV+t*6; f ax=q[0]*n,ay=q[1]*n,bx=q[2]*n,by=q[3]*n,cx=q[4]*n,cy=q[5]*n; f d=(bx-ax)*(cy-ay)-(cx-ax)*(by-ay); if(fabsf(d)<1e-9f)continue; f pad=pass?2.5f:0.f; int x0=(int)floorf(mn(ax,mn(bx,cx))-pad-1),x1=(int)ceilf(mx(ax,mx(bx,cx))+pad+1),y0=(int)floorf(mn(ay,mn(by,cy))-pad-1),y1=(int)ceilf(mx(ay,mx(by,cy))+pad+1); if(x0<0)x0=0;if(y0<0)y0=0;if(x1>n)x1=n;if(y1>n)y1=n;
    f la=sqrtf((cx-bx)*(cx-bx)+(cy-by)*(cy-by)),lb=sqrtf((cx-ax)*(cx-ax)+(cy-ay)*(cy-ay)),lc=sqrtf((bx-ax)*(bx-ax)+(by-ay)*(by-ay)),D=fabsf(d);
    for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++){ long i=(long)y*n+x; if(ID[i]>=0)continue; f X=x+.5f,Y=y+.5f; f u=((X-ax)*(cy-ay)-(cx-ax)*(Y-ay))/d,v=((bx-ax)*(Y-ay)-(X-ax)*(by-ay))/d,w=1-u-v; if(w*D/la>-pad-.01f&&u*D/lb>-pad-.01f&&v*D/lc>-pad-.01f){ ID[i]=t; BC[i*2]=u<-.2f?-.2f:u>1.2f?1.2f:u; BC[i*2+1]=v<-.2f?-.2f:v>1.2f?1.2f:v; } } } }
