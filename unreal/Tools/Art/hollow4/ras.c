#include <math.h>
#include <string.h>
// Fills a picture of size n with what lies at each point of the unfolded mesh: k numbers a corner, and which triangle.
void ras(int n,int nt,const float*uv,const float*at,int k,float*out,int*tri){
 for(int t=0;t<nt;t++){const float*u=uv+t*6; float x0=u[0]*n-.5f,y0=u[1]*n-.5f,x1=u[2]*n-.5f,y1=u[3]*n-.5f,x2=u[4]*n-.5f,y2=u[5]*n-.5f; float d=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0); if(fabsf(d)<1e-9f)continue;
  int a=(int)fmaxf(0,floorf(fminf(x0,fminf(x1,x2)))-1),b=(int)fminf(n-1,ceilf(fmaxf(x0,fmaxf(x1,x2)))+1),c=(int)fmaxf(0,floorf(fminf(y0,fminf(y1,y2)))-1),e=(int)fminf(n-1,ceilf(fmaxf(y0,fmaxf(y1,y2)))+1); float E=.75f*sqrtf(fmaxf((x1-x0)*(x1-x0)+(y1-y0)*(y1-y0),fmaxf((x2-x0)*(x2-x0)+(y2-y0)*(y2-y0),(x2-x1)*(x2-x1)+(y2-y1)*(y2-y1))))/fabsf(d);
  for(int y=c;y<=e;y++)for(int x=a;x<=b;x++){float w1=((x-x0)*(y2-y0)-(x2-x0)*(y-y0))/d,w2=((x1-x0)*(y-y0)-(x-x0)*(y1-y0))/d,w0=1-w1-w2; int in=w0>=0&&w1>=0&&w2>=0; if(!in&&(w0<-E||w1<-E||w2<-E))continue; int i=y*n+x; if(!in&&tri[i]>=0)continue; if(in&&tri[i]>=0&&tri[i]<(1<<28))continue;
   for(int q=0;q<k;q++)out[i*k+q]=w0*at[(t*3)*k+q]+w1*at[(t*3+1)*k+q]+w2*at[(t*3+2)*k+q]; tri[i]=in?t:t|(1<<28);}}
}
