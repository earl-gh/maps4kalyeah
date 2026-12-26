import sys,numpy as np
from multiprocessing import Pool
from pv import *
from comp import OV,OT,COMP
COL=np.array([[225,165,125],[225,165,125],[70,60,60],[215,215,225],[90,120,170],[200,150,60],[150,110,190],[240,240,240],[220,60,50],[120,80,160],[90,60,50],[0,255,0]],float)
def go(j):
    a,cen,K,w,h,parts=j;m=np.isin(COMP,parts);T=OT[m];V=OV[T].reshape(-1,3);k=np.unique(np.round(V,2),axis=0,return_inverse=True)[1].ravel();n=np.repeat(np.cross(OV[T[:,1]]-OV[T[:,0]],OV[T[:,2]]-OV[T[:,0]]),3,0);s=np.zeros((k.max()+1,3));np.add.at(s,k,n)
    return raster(V,np.arange(len(V)).reshape(-1,3),np.repeat(COL[COMP[m]],3,0),a,cen,K,w,h,vn=s[k])
if __name__=='__main__':
    J=[(a,(0,0,97),9,560,560,(0,1,3,4)) for a in(0,45,90,180,-45,-90,-135,135)]
    with Pool(4) as p:sheet(p.map(go,J),'t/shirt0.png')
    from lp import loops
    from fit import *
    T=OT[COMP==3];K,ix=np.unique(np.round(OV[T.ravel()],2),axis=0,return_inverse=True);F=ix.reshape(-1,3);F=F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2])]
    for l in loops(F):
        if len(l)>9:q=K[l];print(len(l),q.min(0).round(1),q.max(0).round(1))
