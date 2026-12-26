"""the sheet of the creature bag: lavender white fluff, red mouth, pink tongue, cream teeth, black bead eyes, teal feet, dark carabao horns with rings"""
import numpy as np,pickle
from PIL import Image
from scipy import ndimage as nd
from bagp import BOX
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1));R=2048;FM=np.load('furmap.npz');AL=np.ones((R,R));C=np.zeros((R,R,3));H=np.zeros((R,R));RO=np.full((R,R),.95);rg=np.random.default_rng(5)
def noise(h,w,s):a=nd.gaussian_filter(rg.normal(size=(h,w)),s,mode='wrap');return a/a.std()
for k,(bx,by,bw,bh) in BOX.items():
    x0,x1,y0,y1=[int(round(q*R)) for q in(bx,bx+bw,by,by+bh)];w,h=x1-x0,y1-y0;U,V=np.meshgrid((np.arange(w)+.5)/w,(np.arange(h)+.5)/h);u=np.clip((U*bw-.012)/(bw-.024),0,1);v=np.clip((V*bh-.012)/(bh-.024),0,1)
    n1=noise(h,w,(24,3.));n2=noise(h,w,3);c=None;hh=0*u
    if k=='body':      # lavender shade at the root of a clump, soft white at its tip, fine threads; the belly is darker; the face is smooth and light
        cut=lambda n_:FM[n_][y0:y1,x0:x1];h_,a_,f_,s_,z_,e_=[cut(n_) for n_ in'HAFSZE'];g=sm((e_-.32)/.5);t=(sm((z_+12)/22)*.86)[...,None];lo=np.array([142,137,200.])*(1-t)+np.array([176,173,226.])*t;hi=np.array([222,219,246.])*(1-t)+np.array([253,252,255.])*t
        c=(lo*(1-g[...,None])+hi*g[...,None])*(1+.045*s_)[...,None];fc=(np.array([222,220,244.])*(1-t)+np.array([240,239,252.])*t)*(1+.018*s_)[...,None];c=np.where(f_[...,None]>.5,fc,c);hh=nd.gaussian_filter(e_,2)*9+s_*.55*(f_<.5)+s_*.25*(f_>.5);AL[y0:y1,x0:x1]=np.clip(h_,.03,1)
    if k=='ear':c=np.array([206,204,234.])*(1+.03*n1)[...,None];hh=n1*.4
    if k=='mouth':c=np.array([214,66,72.])*(1-.62*sm((v-.25)/.55))[...,None]*(1+.02*n2)[...,None];RO[y0:y1,x0:x1]=.55
    if k=='tongue':c=np.array([232,112,118.])*(1+.03*n2)[...,None];RO[y0:y1,x0:x1]=.5;hh=n2*.25
    if k=='tooth':c=np.array([238,228,204.])*(1-.12*(1-v))[...,None];RO[y0:y1,x0:x1]=.4
    if k=='eye':c=np.zeros((h,w,3))+np.array([14,15,20.]);RO[y0:y1,x0:x1]=.18
    if k=='foot':c=np.array([48,142,150.])*(1+.03*n2)[...,None]*(.82+.25*v)[...,None];RO[y0:y1,x0:x1]=.7
    if k=='horn':      # carabao: rings that get closer to the root, dark, a little paler at the root
        g=np.sin((v**.75)*2*np.pi*15);m=1-sm((v-.45)/.4);c=(np.array([62,54,50.])*(1-sm(v/.5))[...,None]+np.array([36,32,31.])*sm(v/.5)[...,None])*(1+.13*g*m+.04*n1)[...,None];hh=g*m*1.6+n1*.3;RO[y0:y1,x0:x1]=.5
    C[y0:y1,x0:x1]=c;H[y0:y1,x0:x1]=hh
Image.fromarray(np.dstack([C[::-1].clip(0,255),AL[::-1]*255]).round().astype(np.uint8)).save('site/b.png');gy,gx=np.gradient(nd.gaussian_filter(H[::-1],.8));N=np.stack([np.clip(-gx*.9,-.6,.6),np.clip(gy*.9,-.6,.6),1+0*gx],-1);N/=np.linalg.norm(N,axis=-1,keepdims=True);Image.fromarray(((N+1)*127.5).round().astype(np.uint8)).save('site/bn.png');Image.fromarray((RO[::-1]*255).astype(np.uint8)).resize((512,512)).save('site/br.png');print('bag painted')
