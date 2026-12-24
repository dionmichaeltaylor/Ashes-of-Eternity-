/* Fire as a real moving gas: heat rises, swirls and burns out. Writes frames as R heat, G soot.
   fire burst|lick|tongue seed frames out.raw   (each frame CELL x CELL x 2 bytes)   Public domain. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define N 512
#define CELL 256
#ifndef COOL
#define COOL .0215f
#endif
#define I(x,y) ((y)*N+(x))
typedef float F; static F u[N*N],v[N*N],h[N*N],s[N*N],a[N*N],b[N*N],p[N*N],d[N*N],w[N*N],fu[N*N];
static unsigned rs; static F rnd(void){rs^=rs<<13;rs^=rs>>17;rs^=rs<<5;return (rs&0xffffff)/(F)0x1000000;}
static F cl(F x,F l,F g){return x<l?l:x>g?g:x;}
static F at(const F*q,F x,F y){x=cl(x,1,N-2.01f);y=cl(y,1,N-2.01f);int i=(int)x,j=(int)y;F f=x-i,g=y-j;const F*r=q+I(i,j);return (r[0]*(1-f)+r[1]*f)*(1-g)+(r[N]*(1-f)+r[N+1]*f)*g;}
static void adv(F*q,F dt){ /* there and back again, so detail survives */
  #pragma omp parallel for
  for(int y=0;y<N;y++)for(int x=0;x<N;x++)a[I(x,y)]=at(q,x-dt*u[I(x,y)],y-dt*v[I(x,y)]);
  #pragma omp parallel for
  for(int y=0;y<N;y++)for(int x=0;x<N;x++){int k=I(x,y);F bx=at(a,x+dt*u[k],y+dt*v[k]);F r=a[k]+.5f*(q[k]-bx);F X=cl(x-dt*u[k],1,N-2.01f),Y=cl(y-dt*v[k],1,N-2.01f);const F*c=q+I((int)X,(int)Y);F lo=fminf(fminf(c[0],c[1]),fminf(c[N],c[N+1])),hi=fmaxf(fmaxf(c[0],c[1]),fmaxf(c[N],c[N+1]));b[k]=cl(r,lo,hi);}
  memcpy(q,b,sizeof a);}
static F lat[64][64]; static F ns(F x,F y){int i=floorf(x),j=floorf(y);F f=x-i,g=y-j;f=f*f*(3-2*f);g=g*g*(3-2*g);
  #define L(a,b) lat[(a)&63][(b)&63]
  return (L(i,j)*(1-f)+L(i+1,j)*f)*(1-g)+(L(i,j+1)*(1-f)+L(i+1,j+1)*f)*g;}
static F fb(F x,F y){return ns(x,y)*.5f+ns(x*2.1f+9,y*2.1f)*.27f+ns(x*4.3f,y*4.3f+5)*.15f+ns(x*8.7f,y*8.7f)*.08f;}
int main(int c,char**g){int burst=g[1][0]=='b',tongue=g[1][0]=='t',frames=atoi(g[3]);rs=atoi(g[2])*7919+13;for(int i=0;i<64;i++)for(int j=0;j<64;j++)lat[i][j]=rnd();FILE*o=fopen(g[4],"wb");
  F ox=rnd()*50,oy=rnd()*50; int sub=5; F cx=N*.5f,cy=burst?N*.5f:tongue?N*.11f:N*.24f;
  if(burst)for(int y=0;y<N;y++)for(int x=0;x<N;x++){F X=(x-cx)/N,Y=(y-cy)/N,r=hypotf(X,Y),t=atan2f(Y,X);F e=.105f*(.55f+1.1f*fb(cosf(t)*2.4f+ox,sinf(t)*2.4f+oy));F q=cl((e-r)/.014f,0,1);h[I(x,y)]=q*(1.05f+.35f*fb(X*30+ox,Y*30));s[I(x,y)]=q*.8f;}
  /* A tongue is lit long before the camera starts, so the first picture is already a standing flame; half way it is cut off at the root and lets go. */
  for(int f=tongue?-26:0;f<frames;f++){
    for(int k=0;k<sub;k++){F t=(f*sub+k)/(F)(frames*sub),dt=1.f;
      memset(d,0,sizeof d);
      #pragma omp parallel for
      for(int y=1;y<N-1;y++)for(int x=1;x<N-1;x++){int q=I(x,y);F X=(x-cx)/N,Y=(y-cy)/N;
        if(tongue){F on=cl((.46f-t)/.10f,0,1);F wob=.030f*sinf(t*19+ox*3)+.014f*sinf(t*43+oy);F e=(X-wob)*(X-wob)/(.078f*.078f)+Y*Y/(.050f*.050f);F src=expf(-e)*on*(.45f+1.05f*fb(X*30+ox,Y*30-t*40+oy));h[q]=fmaxf(h[q],src*1.45f);s[q]=fmaxf(s[q],src);v[q]+=.55f*expf(-e)*on;u[q]+=-X*1.1f*cl(h[q],0,1);}
        else if(!burst){F on=cl((.42f-t)/.12f,0,1);F e=X*X/(.068f*.068f)+Y*Y/(.085f*.085f);F src=expf(-e)*on*(.55f+.9f*fb(X*26+ox,Y*26-t*24+oy));h[q]=fmaxf(h[q],src*1.35f);s[q]=fmaxf(s[q],src);}
        F ex=tongue?.004f:burst?.115f*expf(-t*11):.007f*expf(-t*5); d[q]=ex*cl(h[q],0,1.2f);                      /* burning gas swells */
        F curlx=fb(X*9+ox+t*3,Y*9+oy+.05f)-fb(X*9+ox+t*3,Y*9+oy-.05f),curly=fb(X*9+ox+.05f+t*3,Y*9+oy)-fb(X*9+ox-.05f+t*3,Y*9+oy); F amp=burst?4.2f*expf(-t*4):tongue?1.15f:1.7f;
        u[q]+=curlx*amp*cl(h[q]*2,0,1); v[q]+=-curly*amp*cl(h[q]*2,0,1)+(burst?.045f:tongue?.125f:.150f)*h[q]; }
      #pragma omp parallel for
      for(int y=1;y<N-1;y++)for(int x=1;x<N-1;x++)w[I(x,y)]=(v[I(x+1,y)]-v[I(x-1,y)]-u[I(x,y+1)]+u[I(x,y-1)])*.5f;
      #pragma omp parallel for
      for(int y=2;y<N-2;y++)for(int x=2;x<N-2;x++){int q=I(x,y);F gx=fabsf(w[q+1])-fabsf(w[q-1]),gy=fabsf(w[q+N])-fabsf(w[q-N]),l=sqrtf(gx*gx+gy*gy)+1e-5f,e=.30f*cl(s[q]*3,0,1);u[q]+=e*gy/l*w[q];v[q]-=e*gx/l*w[q];}
      #pragma omp parallel for
      for(int y=1;y<N-1;y++)for(int x=1;x<N-1;x++){int q=I(x,y);d[q]=(u[q+1]-u[q-1]+v[q+N]-v[q-N])*.5f-d[q];}
      for(int it=0;it<70;it++)for(int c2=0;c2<2;c2++){
        #pragma omp parallel for
        for(int y=1;y<N-1;y++)for(int x=1+((y+c2)&1);x<N-1;x+=2){int q=I(x,y);F r=(p[q-1]+p[q+1]+p[q-N]+p[q+N]-d[q])*.25f;p[q]+=1.75f*(r-p[q]);}}
      #pragma omp parallel for
      for(int y=1;y<N-1;y++)for(int x=1;x<N-1;x++){int q=I(x,y);u[q]-=.5f*(p[q+1]-p[q-1]);v[q]-=.5f*(p[q+N]-p[q-N]);}
      memcpy(fu,u,sizeof u); {static F tv[N*N];memcpy(tv,v,sizeof v);adv(tv,dt);static F tu[N*N];memcpy(tu,u,sizeof u);adv(tu,dt);adv(h,dt);adv(s,dt);memcpy(u,tu,sizeof u);memcpy(v,tv,sizeof v);}
      F cool=burst?.0068f:tongue?COOL:.0092f; for(int q=0;q<N*N;q++){h[q]=fmaxf(0,h[q]-cool*(.35f+h[q]*h[q]*1.3f));s[q]*=burst?.988f:.980f;u[q]*=.992f;v[q]*=.992f;}
    }
    if(f<0)continue;
    for(int y=CELL-1;y>=0;y--)for(int x=0;x<CELL;x++){F H=0,S2=0;for(int j=0;j<2;j++)for(int i=0;i<2;i++){H+=h[I(x*2+i,y*2+j)];S2+=s[I(x*2+i,y*2+j)];}
      F ex=cl(fminf(fminf(x,CELL-1-x),fminf(y,CELL-1-y))/10.f,0,1);if(tongue){F top=y/(F)CELL,side=fabsf(x/(F)CELL-.5f);ex*=cl((.97f-top)/.34f,0,1)*cl((.40f-side)/.12f,0,1);}fputc((int)cl(H*.25f/1.35f*255*ex,0,255),o);fputc((int)cl(S2*.25f*255*ex,0,255),o);}
  } fclose(o);return 0;}
