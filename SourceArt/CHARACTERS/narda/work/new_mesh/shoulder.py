# how much height the new shoulders miss against the original model, top view, both sides together. Writes shoulder.npz for sleeve.py. python3 shoulder.py narda.json, run in the work folder
import sys,numpy as np;sys.path.insert(0,'bp')
from shom import *
from scipy.ndimage import gaussian_filter
O,OT,oc=orig();white=oc.min(1)>.42;N,V,T,part=load(sys.argv[1]);S=T[part[T[:,0]]=='shirt'];X=np.arange(8.,25,.75);Y=np.arange(-8.,11,1.);d=np.array([0,0,-1.])
def top(V_,T_,x,y):
    r=[(lambda h:130-h[0].min() if len(h[0]) else np.nan)(ray(V_,T_,np.array([s*x+.003,y+.003,130.]),d)) for s in(1,-1)];r=[q for q in r if q<119];return np.mean(r) if r else np.nan
g=np.array([[top(O,OT[white],x,y)-top(V,S,x,y) for y in Y] for x in X]);ok=np.isfinite(g)&(np.abs(g)<4);g=np.where(ok,np.clip(g,0,2.6),0);g[X<11]=0;D=gaussian_filter(g*1.,1.)/np.maximum(gaussian_filter(ok*1.,1.),.3);D*=np.clip((24-X)/5,0,1)[:,None];np.savez('n43/shoulder.npz',x=X,y=Y,d=D);print('missing height',D.max().round(2),np.round(D[::2,::3],1).tolist())
