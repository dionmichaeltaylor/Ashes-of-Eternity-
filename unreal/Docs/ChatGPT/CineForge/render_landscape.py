"""Local procedural 3D terrain preview. No stock media or external generation API."""
import sys, math, subprocess, tempfile, wave
from pathlib import Path
import numpy as np
from scipy.ndimage import zoom
from scipy.signal import butter, sosfilt
from numba import njit, prange, set_num_threads
@njit(inline='always')
def samp(a,x,y):
    x=max(0.,min(a.shape[1]-1.01,x)); y=max(0.,min(a.shape[0]-1.01,y));i=int(x);j=int(y);u=x-i;v=y-j
    return (a[j,i]*(1-u)+a[j,i+1]*u)*(1-v)+(a[j+1,i]*(1-u)+a[j+1,i+1]*u)*v
@njit(cache=True,parallel=True)
def frame(h,tex,w,hh,phase):
    out=np.zeros((hh,w,3),np.uint8);cx=512+phase*10;cy=40+phase*12;cz=177+phase*2
    for j in prange(hh):
        for i in range(w):
            xdir=(i/w-.5)*1.4;zdir=(.5-j/hh)*.7875-.16;yj=1.;norm=math.sqrt(xdir*xdir+zdir*zdir+1);dx=xdir/norm;dy=yj/norm;dz=zdir/norm
            sun=max(0.,-.62*dx+.67*dy+.40*dz)**14;cloud=samp(tex,510+dx*650+phase*4,430+dz*820);r=.33+.32*sun-.10*max(0,dz)-.12*cloud;g=.39+.17*sun-.10*cloud;b=.45+.04*sun-.07*cloud
            t=2.;last=0.
            while t<1100:
                x=cx+dx*t;y=cy+dy*t;z=cz+dz*t
                if x<2 or x>1021 or y<2 or y>1021:break
                d=z-samp(h,x,y)
                if d<.15:
                    lo=last;hi=t
                    for k in range(6):
                        m=(lo+hi)*.5
                        if cz+dz*m>samp(h,cx+dx*m,cy+dy*m):lo=m
                        else:hi=m
                    t=(lo+hi)*.5;x=cx+dx*t;y=cy+dy*t;z=samp(h,x,y)
                    nx=(samp(h,x-1,y)-samp(h,x+1,y))*.5;ny=(samp(h,x,y-1)-samp(h,x,y+1))*.5
                    lit=max(0.,(-nx*.62+ny*.67+.40)/math.sqrt(nx*nx+ny*ny+1));sh=1.
                    for dist in (8.,22.,55.,90.):
                        if samp(h,x-.62*dist,y+.67*dist)>z+.40*dist+1.:sh=.28
                    q=.13+.17*samp(tex,x,y);fog=min(.96,1.-math.exp(-t*.0018)+.10*math.exp(-max(0.,z-35.)*.03))
                    r=q*(.60+lit*sh*1.65)*(1-fog)+(.35+.17*sun)*fog;g=q*(.71+lit*sh*.95)*(1-fog)+(.40+.05*sun)*fog;b=q*(.80+lit*sh*.65)*(1-fog)+.46*fog
                    break
                last=t;t+=max(.8,min(17.,d*.40))
            vign=1-.22*((i/w-.5)**2+(j/hh-.5)**2)*2
            out[j,i,0]=int(255*max(0.,min(1.,(r*vign)**.78)));out[j,i,1]=int(255*max(0.,min(1.,(g*vign)**.78)));out[j,i,2]=int(255*max(0.,min(1.,(b*vign)**.78)))
    return out

def main():
    set_num_threads(4);rng=np.random.default_rng(92);n=1024
    def noise(k):return zoom(rng.random((k,k),dtype=np.float32),n/k,order=3)[:n,:n].clip(0,1)
    y,x=np.mgrid[:n,:n].astype(np.float32);a=noise(10);b=noise(23);c=noise(64);d=noise(170);e=noise(420);s=1-np.exp(-((x-515-75*np.sin(y*.010)-32*np.sin(y*.025))/145)**2)
    h=np.ascontiguousarray(12+(70+240*s)*(.35+.65*(1-np.abs(2*a-1))**2.5)*(.40+.60*b)*(.18+.82*s)+45*(1-np.abs(2*b-1))**2*s+21*(c-.5)+8*(d-.5)+2.5*(e-.5)+85*np.exp(-((y-780)/170)**2)*(.4+.6*s),dtype=np.float32)
    tex=np.ascontiguousarray(.42*b+.34*c+.16*d+.08*e,dtype=np.float32)
    output=Path(sys.argv[1]);w=640;hh=360;fps=24;seconds=4
    if output.suffix=='.png':
        from PIL import Image
        Image.fromarray(frame(h,tex,w,hh,0.)).save(output);return
    if output.exists():raise SystemExit('Output already exists')
    with tempfile.TemporaryDirectory() as td:
        wind=Path(td)/'wind.wav';sr=48000;t=np.arange(seconds*sr)/sr;z=sosfilt(butter(2,[45,800],btype='bandpass',fs=sr,output='sos'),rng.normal(size=t.size));env=np.minimum(1,t/.5)*np.minimum(1,(seconds-t)/.6)*(.8+.2*np.sin(t*1.5));s=np.clip(z*env*.15,-1,1)
        with wave.open(str(wind),'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((s*32767).astype('<i2').tobytes())
        p=subprocess.Popen(['ffmpeg','-v','error','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{w}x{hh}','-framerate','24','-i','-','-i',str(wind),'-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart','-shortest',str(output)],stdin=subprocess.PIPE)
        for k in range(seconds*fps):
            u=k/(seconds*fps-1);u=u*u*(3-2*u);p.stdin.write(frame(h,tex,w,hh,u).tobytes())
        p.stdin.close()
        if p.wait():raise SystemExit('Encoding failed')
if __name__=='__main__':main()
