# the strand sheet of the hair: three strips for locks, one dark strip for the layer below. Colour and bumps
import numpy as np
from PIL import Image
from scipy import ndimage as nd
R=1024;w=R//4;r=np.random.default_rng(8);C=np.zeros((R,R,3));Hh=np.zeros((R,R));y=np.linspace(0,1,R)[:,None];sm=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
for s in range(4):
    x=np.linspace(-1,1,w)[None];d=sum(np.sin(y*f*6.28+p)*a for f,p,a in zip((.6,1.1,1.9),r.uniform(0,6.3,3),(.05,.03,.015)));u=x+d*(1-x*x);f=lambda lo,hi,k:sum(np.sin(u*q+p+np.sin(y*g*6.28+p2)*.5) for q,p,p2,g in zip(r.uniform(lo,hi,k),r.uniform(0,6.3,k),r.uniform(0,6.3,k),r.uniform(.5,2,k)))/k**.5
    big,mid,fine=f(5,11,5),f(16,34,7),f(55,100,9);h=.55*big+.42*mid+.2*fine;t=np.clip(.52+.15*big+.13*mid+.07*fine,0,1)
    t=t*(1-.55*sm((np.abs(x)-.72)/.28))*(.55+.45*sm((y-.03)/.16))+.07*np.exp(-((y-.30)/.07)**2)+.10*sm((y-.72)/.28);t=np.clip(t,0,1)
    if s==3:t*=.55
    C[:,s*w:(s+1)*w]=np.array([44,31,25.])*(1-t[...,None])+np.array([112,81,57.])*t[...,None];Hh[:,s*w:(s+1)*w]=h
Image.fromarray(C.clip(0,255).astype(np.uint8)).save('../nrd/site/h.png');g=nd.gaussian_filter(Hh,.8);gy,gx=np.gradient(g);n=np.stack([-gx*1.5,gy*.5,np.ones_like(g)],-1);n/=np.linalg.norm(n,axis=-1,keepdims=True);Image.fromarray(((n+1)*127.5).round().astype(np.uint8)).save('../nrd/site/hn.png')
