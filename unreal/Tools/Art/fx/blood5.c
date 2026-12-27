/* Looks at a mesh of liquid from the side. For each point: how much blood lies behind it, which way its skin faces, how much of it is covered. gcc -O3 -march=native -shared -fPIC */
#include <math.h>
#include <string.h>
void look(int n,int nt,const float*v,const float*nr,const int*t,float x0,float z1,float s,float*thick,float*front,float*out){
  /* v: x right, y away, z up. s points to a metre. out: nx, ny, nz of the nearest skin. */
  for(int i=0;i<n*n;i++)front[i]=1e9f; memset(thick,0,sizeof(float)*n*n);
  for(int k=0;k<nt;k++){ const int*q=t+3*k; float X[3],Y[3],D[3]; for(int j=0;j<3;j++){X[j]=(v[3*q[j]]-x0)*s;Y[j]=(z1-v[3*q[j]+2])*s;D[j]=v[3*q[j]+1];}
    float ar=(X[1]-X[0])*(Y[2]-Y[0])-(X[2]-X[0])*(Y[1]-Y[0]); if(fabsf(ar)<1e-7f)continue; float a=fminf(X[0],fminf(X[1],X[2])),b=fmaxf(X[0],fmaxf(X[1],X[2])),c=fminf(Y[0],fminf(Y[1],Y[2])),d=fmaxf(Y[0],fmaxf(Y[1],Y[2]));
    int xa=(int)fmaxf(ceilf(a-.5f),0),xb=(int)fminf(floorf(b-.5f),n-1),ya=(int)fmaxf(ceilf(c-.5f),0),yb=(int)fminf(floorf(d-.5f),n-1); float sg=ar>0?1:-1;
    for(int y=ya;y<=yb;y++)for(int x=xa;x<=xb;x++){ float px=x+.5f,py=y+.5f; float w0=((X[1]-px)*(Y[2]-py)-(X[2]-px)*(Y[1]-py))/ar,w1=((X[2]-px)*(Y[0]-py)-(X[0]-px)*(Y[2]-py))/ar,w2=1-w0-w1; if(w0<0||w1<0||w2<0)continue;
      float dep=w0*D[0]+w1*D[1]+w2*D[2]; int i=y*n+x; thick[i]+=sg*dep; if(dep<front[i]){front[i]=dep; for(int j=0;j<3;j++)out[3*i+j]=w0*nr[3*q[0]+j]+w1*nr[3*q[1]+j]+w2*nr[3*q[2]+j];} } } }
