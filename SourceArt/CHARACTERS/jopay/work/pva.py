import pickle,sys,numpy as np
from multiprocessing import Pool
from pv import *
COLP=dict(tee=(150,85,170),shorts=(85,120,155),band_w=(240,240,240),band_r=(215,50,45),strap_b=(240,240,245),sole_l=(120,75,150),sole_r=(120,75,150),strap=(235,190,50),hips=(70,75,85),bag=(200,195,240),horn=(70,62,58),pocket=(75,110,145),pouch=(170,120,70),hair=(45,42,42),scalp=(60,50,45))
def load(extra=()):
    P=dict(pickle.load(open('parts.pkl','rb'))['P']);
    try:
        import os
        if os.path.exists('sc.pkl'):P.update(pickle.load(open('sc.pkl','rb'))['P'])
    except Exception as e:print(e)
    return P
def pack(P):
    VV=[];FF=[];C=[];o=0
    for k,q in P.items():V,F=q[0],np.asarray(q[1]);VV.append(V);FF.append(np.where(F>=0,F+o,-1));C.append(np.tile(COLP.get(k,(222,165,125)),(len(V),1)));o+=len(V)
    return np.concatenate(VV),np.concatenate(FF),np.concatenate(C)
P=load();A,B,C=pack(P);E=None
def go(j):a,cen,K,w,h=j;return raster(A,tri(B),C,a,cen,K,w,h)
if __name__=='__main__':
    J=[(a,(0,0,64),7,460,900) for a in(0,45,90,180,-90)]
    with Pool(4) as p:sheet(p.map(go,J+[(-15,(-4,0,116),24,460,500)]*0),sys.argv[1] if len(sys.argv)>1 else 't/all.png',5)
