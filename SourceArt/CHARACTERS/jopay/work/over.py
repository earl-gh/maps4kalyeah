"""sheet over the ORIGINAL 3D face, straight front, no perspective. python3 over.py out.png [K]   K: dots a cm. Prints how far the landmarks are apart"""
import numpy as np,sys
from PIL import Image,ImageOps,ImageDraw
W='__WORK__/';R='__HEROES__/'
out=sys.argv[1];K=float(sys.argv[2]) if len(sys.argv)>2 else 44
Z=np.load(W+'work/JOPAY/hero.npz');C=np.load(W+'hero/jop/comp.npz');S=185.4617633
V=Z['v0']*S;T=Z['lv0'][Z['T0']];UV=Z['uv0'][Z['T0']];im=np.asarray(Image.open(R+'characters/C04_Jopay/textures/T_C04_Jopay_Albedo.png').convert('RGB')).astype(float)
IX,IZ=.05,158.2;w,h=1440,1080;X0,Y0=720,440
P=np.stack([X0+(V[:,0]-IX)*K,Y0-(V[:,2]-IZ)*K,V[:,1]],1);buf=np.full((h,w),1e9);pic=np.full((h,w,3),200.)
for t in np.where(V[T][:,:,2].max(1)>132)[0]:
    a,b,c=P[T[t]];x0,x1=int(max(0,min(a[0],b[0],c[0]))),int(min(w-1,max(a[0],b[0],c[0])+1));y0,y1=int(max(0,min(a[1],b[1],c[1]))),int(min(h-1,max(a[1],b[1],c[1])+1))
    if x1<x0 or y1<y0:continue
    d=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
    if abs(d)<1e-9:continue
    yy,xx=np.mgrid[y0:y1+1,x0:x1+1];u=((xx-a[0])*(c[1]-a[1])-(c[0]-a[0])*(yy-a[1]))/d;v=((b[0]-a[0])*(yy-a[1])-(xx-a[0])*(b[1]-a[1]))/d;q=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)
    y=a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]);B=buf[y0:y1+1,x0:x1+1];q&=y<B
    if not q.any():continue
    tc=UV[t,0]+u[q][:,None]*(UV[t,1]-UV[t,0])+v[q][:,None]*(UV[t,2]-UV[t,0]);n=im.shape[0];B[q]=y[q]
    pic[y0:y1+1,x0:x1+1][q]=im[np.clip(((1-tc[:,1])*n).astype(int),0,n-1),np.clip((tc[:,0]*n).astype(int),0,n-1)]
sh=ImageOps.exif_transpose(Image.open(R+'sheets/C4 Jopay.jpg')).convert('RGB');s=17.6*2752/2752;u0,v0=546,544.5;f=K/s
sh=sh.transform((w,h),Image.AFFINE,(1/f,0,u0-X0/f,0,1/f,v0-Y0/f),Image.BICUBIC);m=Image.fromarray(pic.clip(0,255).astype(np.uint8))
o=Image.new('RGB',(w*3//2,h//2))
for i,a in enumerate((sh,m,Image.blend(sh,m,.5))):
    a=a.copy();d=ImageDraw.Draw(a)
    for y in range(0,h,int(K*2)):d.line([(0,y),(w,y)],fill=(0,190,190))
    for x in range(X0%int(K*2),w,int(K*2)):d.line([(x,0),(x,h)],fill=(0,190,190))
    o.paste(a.resize((w//2,h//2)),(i*w//2,0))
o.save(out)
