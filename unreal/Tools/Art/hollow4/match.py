# The approved sheet over the candidate, same scale, same views, same grey behind. match.py OUT
import cv2,numpy as np,sys,subprocess,os; os.environ['SIZE']='520,800'; from PIL import Image,ImageDraw,ImageFont
subprocess.run('python3 look4.py /tmp/dp/m1.jpg sheet 0,0,2.42,1.12 -90,0,2.42,1.12 180,0,2.42,1.12 -42,50,2.42,1.05',shell=True,capture_output=True); subprocess.run('python3 look4.py /tmp/dp/m2.jpg clay 0,0,2.42,1.12 -90,0,2.42,1.12 180,0,2.42,1.12 -42,50,2.42,1.05',shell=True,capture_output=True)
a=cv2.imread('/tmp/dp/m1.jpg'); c=cv2.imread('/tmp/dp/m2.jpg'); g=a[4,4].astype('f4'); W,H_=520,800; o=[]; k=800/2.42*2.265e-3 # points of the sheet to points of the render
for n in ('front','side','back'):
    v=cv2.imread('/tmp/hv/hi_%s.png'%n,-1); v=v[:,::-1] if n!='front' else v; al=v[...,3:]/255.; im=v[...,:3]*al+g*(1-al); M=np.array([[k/2,0,W/2-(505 if n!='side' else 1024-508)*k],[0,k/2,H_/2+1.12/2.42*800-975*k]],'f4')
    if n=='back': M[0,2]=W/2-(1024-505)*k
    o.append(cv2.warpAffine(im.astype('f4'),M,(W,H_),flags=cv2.INTER_AREA,borderValue=tuple(map(float,g))))
top=np.hstack(o+[np.full((H_,W,3),g,'f4')]).clip(0,255).astype('u1'); s=np.vstack([top,a,c]); im=Image.fromarray(cv2.cvtColor(s,cv2.COLOR_BGR2RGB)); d=ImageDraw.Draw(im); f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',22)
for y,t in ((0,'APPROVED SHEET'),(H_,'NEW MODEL, NOT IN THE GAME YET'),(2*H_,'NEW MODEL, SHAPE ONLY')): w=int(f.getlength(t))+28; d.rectangle((0,y,w,y+40),fill=(13,10,9)); d.text((14,y+7),t,font=f,fill=(233,223,205))
d.text((3*W+40,40),'far right column: the angle\nof the game camera\n\nlight set up like the sheet:\nstrong from above, dark below',font=f,fill=(30,30,30)); im.save(sys.argv[1],quality=92)
