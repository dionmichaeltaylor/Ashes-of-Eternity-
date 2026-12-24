/* Liquid thrown from a point towards +x: sheets, then strings, then beads. Drawn as one smooth surface.
   splash seed frames out.raw   (each frame CELL x CELL: R,G slope, B thickness, A cover)   Public domain. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define N 512
#define CELL 256
typedef float F; static F q[N*N]; static unsigned rs; static F rnd(void){rs^=rs<<13;rs^=rs>>17;rs^=rs<<5;return (rs&0xffffff)/(F)0x1000000;}
static F nrm(void){return (rnd()+rnd()+rnd()+rnd()-2)*1.2f;} static F cl(F x,F l,F g){return x<l?l:x>g?g:x;}
static void dab(F x,F y,F r,F m){int x0=x-r,x1=x+r+1,y0=y-r,y1=y+r+1;if(x0<0)x0=0;if(y0<0)y0=0;if(x1>N-1)x1=N-1;if(y1>N-1)y1=N-1;for(int j=y0;j<=y1;j++)for(int i=x0;i<=x1;i++){F d=((i-x)*(i-x)+(j-y)*(j-y))/(r*r);if(d<1){d=1-d;q[j*N+i]+=m*d*d*d;}}}
static F lat[64][64]; static F ns(F x,F y){int i=floorf(x),j=floorf(y);F f=x-i,g=y-j;f=f*f*(3-2*f);g=g*g*(3-2*g);
  #define L_(a,b) lat[(a)&63][(b)&63]
  return (L_(i,j)*(1-f)+L_(i+1,j)*f)*(1-g)+(L_(i,j+1)*(1-f)+L_(i+1,j+1)*f)*g-.5f;}
/* everything is carried by the same uneven air, so strings wave and cross instead of fanning out like a firework */
static void put(F r,F A,F rad,F m,F t){F x=cosf(A)*r,y=sinf(A)*r,k=(.25f+t)*60;F X=x+k*(ns(x*.011f+3,y*.016f)+.5f*ns(x*.03f,y*.03f+7)),Y=y+k*1.3f*(ns(x*.012f+20,y*.016f+5)+.5f*ns(x*.034f+9,y*.03f));dab(N*.10f+X,N*.5f+Y,rad,m);}
int main(int c,char**g){rs=atoi(g[1])*104729+77;int frames=atoi(g[2]);for(int i=0;i<64;i++)for(int j=0;j<64;j++)lat[i][j]=rnd();FILE*o=fopen(g[3],"wb");enum{S=30,K=90};static F ang[S],spd[S],mass[S],ph[S],bend[S],br[S];static F lone[150][5];
  F fan=.20f+.16f*rnd();for(int i=0;i<S;i++){ang[i]=nrm()*fan*1.5f;spd[i]=(.30f+.70f*powf(rnd(),1.4f))*(1-.35f*fabsf(ang[i]));mass[i]=.35f+powf(rnd(),3)*2.4f;ph[i]=rnd()*6.28f;bend[i]=nrm()*.10f;br[i]=6+rnd()*9;}
  for(int i=0;i<150;i++){lone[i][0]=nrm()*fan*2.1f;lone[i][1]=.25f+rnd()*.95f;lone[i][2]=.9f+powf(rnd(),4)*7.5f;lone[i][3]=nrm()*.05f;lone[i][4]=rnd();}
  for(int f=0;f<frames;f++){memset(q,0,sizeof q);F t=(f+.8f)/frames,go=1-expf(-2.6f*t),thin=powf(1-t,.75f);
    F L=N*.80f;
    F tail=cl((t-.16f)/.8f,0,1); /* the strings leave the wound */
    for(int i=0;i<S;i++)for(int k=0;k<K;k++){F e=k/(F)(K-1);if(e<tail*.9f)continue;F r=L*spd[i]*go*(.08f+.92f*e);F A=ang[i]*(.75f+.25f*e)+bend[i]*sinf(e*5+ph[i])*t;F bead=.5f+.5f*sinf(e*br[i]*6.28f+ph[i]);F brk=cl(t*2.1f-.2f,0,1);F rad=(3.0f+8.5f*mass[i]*(1-.55f*e)*(1-.35f*t))*(1-brk*(1-bead)*.95f)*(.35f+.65f*thin);if(e>.93f)rad*=1.25f;if(rad<1.6f)continue;{F hole=ns(r*.02f+ph[i],A*7+3)+.5f;put(r,A,rad*(1.15f+1.1f*hole),.30f+.55f*hole,t);};}
    for(int i=0;i<150;i++){F r=L*lone[i][1]*go;if(t<.06f)continue;F rad=lone[i][2]*(1.25f-.6f*t)*1.9f;if(lone[i][4]<t*t*.8f)continue;put(r,lone[i][0],rad+1.2f,1.1f,t);put(r-rad*1.3f,lone[i][0],rad*.7f+1,.8f,t);}
    static F hgt[N*N],tmp[N*N];for(int k=0;k<N*N;k++)hgt[k]=sqrtf(cl(q[k]-.30f,0,6));
    for(int k2=0;k2<2;k2++){for(int j=1;j<N-1;j++)for(int i=1;i<N-1;i++){int k=j*N+i;tmp[k]=(hgt[k]*4+hgt[k-1]+hgt[k+1]+hgt[k-N]+hgt[k+N])/8;}memcpy(hgt,tmp,sizeof hgt);}
    for(int y=0;y<CELL;y++)for(int x=0;x<CELL;x++){F A=0,T=0,GX=0,GY=0;for(int j=0;j<2;j++)for(int i=0;i<2;i++){int X=x*2+i,Y=y*2+j,k=Y*N+X;A+=cl((q[k]-.25f)*5,0,1);T+=hgt[k];if(X>0&&Y>0&&X<N-1&&Y<N-1){GX+=(hgt[k-1]-hgt[k+1]);GY+=(hgt[k-N]-hgt[k+N]);}}
      F ex=cl(fminf(fminf(x,CELL-1-x),fminf(y,CELL-1-y))/5.f,0,1);fputc((int)cl(127.5f+GX*150,0,255),o);fputc((int)cl(127.5f+GY*150,0,255),o);fputc((int)cl(T*.25f/1.9f*255,0,255),o);fputc((int)(A*.25f*255*ex),o);}
  } fclose(o);return 0;}
