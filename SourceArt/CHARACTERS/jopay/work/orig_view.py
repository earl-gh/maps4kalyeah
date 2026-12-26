"""the ORIGINAL face straight from the front with the ruler of the sheet: 47.6 dots a cm, iris on line 355. color and shade"""
from fit import OV,OT,COMP
import numpy as np
from PIL import Image
Z=np.load('old/hero.npz');T=Z['lv0'][Z['T0']];UV=Z['uv0'][Z['T0']];V=(Z['v0']-[0,0,Z['v0'][:,2].min()])*166.78271489032713;im=np.asarray(Image.open('../../src/T_C04_Jopay_Albedo.png').convert('RGB')).astype(float)
C=np.load('comp.npz');K=47.6;P=np.stack([720+V[:,0]*K,355-(V[:,2]-142.2)*K,V[:,1]],1);w,h=1440,1160;buf=np.full((h,w),1e9);pic=np.full((h,w,3),200.);sha=pic.copy()
from comp import COMP0
f=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);f/=np.linalg.norm(f,axis=1)[:,None]+1e-9
vn=np.zeros_like(V);[np.add.at(vn,T[:,i],f) for i in range(3)]
key=np.unique(np.round(V,2),axis=0,return_inverse=True)[1].ravel();s=np.zeros((key.max()+1,3));np.add.at(s,key,vn);vn=s[key];vn/=np.linalg.norm(vn,axis=1)[:,None]+1e-9
for t in np.where((V[T][:,:,2].max(1)>118)&(COMP0!=2)&(COMP0!=5))[0]:
    a,b,c=P[T[t]];x0,x1=int(max(0,min(a[0],b[0],c[0]))),int(min(w-1,max(a[0],b[0],c[0])+1));y0,y1=int(max(0,min(a[1],b[1],c[1]))),int(min(h-1,max(a[1],b[1],c[1])+1))
    d=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
    if x1<x0 or y1<y0 or abs(d)<1e-9:continue
    yy,xx=np.mgrid[y0:y1+1,x0:x1+1];u=((xx-a[0])*(c[1]-a[1])-(c[0]-a[0])*(yy-a[1]))/d;v=((b[0]-a[0])*(yy-a[1])-(xx-a[0])*(b[1]-a[1]))/d;q=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6);y=a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]);B=buf[y0:y1+1,x0:x1+1];q&=y<B
    if not q.any():continue
    uv=UV[t,0]+u[q][:,None]*(UV[t,1]-UV[t,0])+v[q][:,None]*(UV[t,2]-UV[t,0]);B[q]=y[q];pic[y0:y1+1,x0:x1+1][q]=im[np.clip(((1-uv[:,1])*2048).astype(int),0,2047),np.clip((uv[:,0]*2048).astype(int),0,2047)]
    n=vn[T[t,0]]*(1-u-v)[q][:,None]+vn[T[t,1]]*u[q][:,None]+vn[T[t,2]]*v[q][:,None];n/=np.linalg.norm(n,axis=1)[:,None]+1e-9;sha[y0:y1+1,x0:x1+1][q]=(60+170*np.clip(n@np.array([-.45,-.75,.48]),0,1))[:,None]
Image.fromarray(pic.clip(0,255).astype(np.uint8)).save('t/orig.png');Image.fromarray(sha.clip(0,255).astype(np.uint8)).save('t/origs.png')
