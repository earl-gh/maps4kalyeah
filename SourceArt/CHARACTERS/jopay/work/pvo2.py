"""original with its own texture, any parts"""
import sys,numpy as np
from multiprocessing import Pool
from pv import *
from PIL import Image,ImageDraw
Z=np.load('old/hero.npz');T0=Z['T0'];UV=Z['uv0'][T0];LV=Z['lv0'][T0];V0=(Z['v0']-[0,0,Z['v0'][:,2].min()])*166.78271489032713
im=np.asarray(Image.open('../../src/T_C04_Jopay_Albedo.png').convert('RGB')).astype(float)
from comp import COMP0
def tex(j):
    a,cen,K,w,h,parts=j;m=np.isin(COMP0,parts) if parts else np.ones(len(T0),bool);P=rot(V0-np.array(cen),a);p=np.stack([w/2+P[:,0]*K,h/2-P[:,2]*K,P[:,1]],1);buf=np.full((h,w),1e9);I=np.full((h,w,3),205.)
    for t in np.where(m)[0]:
        A,b,c=p[LV[t]];x0,x1=int(max(0,min(A[0],b[0],c[0]))),int(min(w-1,max(A[0],b[0],c[0])+1));y0,y1=int(max(0,min(A[1],b[1],c[1]))),int(min(h-1,max(A[1],b[1],c[1])+1));d=(b[0]-A[0])*(c[1]-A[1])-(c[0]-A[0])*(b[1]-A[1])
        if x1<x0 or y1<y0 or abs(d)<1e-9:continue
        yy,xx=np.mgrid[y0:y1+1,x0:x1+1];u=((xx-A[0])*(c[1]-A[1])-(c[0]-A[0])*(yy-A[1]))/d;v=((b[0]-A[0])*(yy-A[1])-(xx-A[0])*(b[1]-A[1]))/d;q=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6);y=A[2]+u*(b[2]-A[2])+v*(c[2]-A[2]);B=buf[y0:y1+1,x0:x1+1];q&=y<B
        if not q.any():continue
        B[q]=y[q];uv=UV[t,0]+u[q][:,None]*(UV[t,1]-UV[t,0])+v[q][:,None]*(UV[t,2]-UV[t,0]);I[y0:y1+1,x0:x1+1][q]=im[np.clip(((1-uv[:,1])*2048).astype(int),0,2047),np.clip((uv[:,0]*2048).astype(int),0,2047)]
    return Image.fromarray(I.clip(0,255).astype(np.uint8))
if __name__=='__main__':
    al=None;J=[(a,(0,0,65),11,560,560,(1,3,4)) for a in(0,90,180,-90)]+[(a,(16,-8,82),12,560,560,(5,6)) for a in(0,45,90,-60)]+[(a,(0,0,92),7.5,560,560,(0,1,3,4,5,6,7,8)) for a in(0,45,180,90)]
    with Pool(4) as p:sheet(p.map(tex,J),'t/parts.png')
