# the finished pouch as plain arrays: points, normals, uv, triangles (cm, zero = hang point)
import sys,numpy as np
sys.path.insert(0,sys.argv[1])
from shape import *;from sheet import layout_as
base=build(0);D={}
for lod in(0,1):
    m=build(lod);P,N_,A,Q,I=flat(m);uv=layout_as(m,base);T=np.r_[Q[:,:3],Q[:,[0,2,3]]];g=P.round(4);k=[(g[t]!=g[np.roll(t,1)]).any(1).all() for t in T];T=T[np.array(k)]
    ar=np.linalg.norm(np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]),axis=1);T=T[ar>1e-7];key=np.c_[P.round(4),N_.round(3),uv.round(5)];_,f,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);T=inv.ravel()[T];u,i=np.unique(T,return_inverse=True);f=f[u]
    D.update({f'v{lod}':P[f],f'n{lod}':N_[f],f'uv{lod}':uv[f],f'T{lod}':i.reshape(-1,3)});P=P[f];T=i.reshape(-1,3);fn=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]);print(lod,len(P),len(T),'faces along normals',((fn*N_[f][T[:,0]]).sum(1)>0).mean().round(3),P.min(0).round(2),P.max(0).round(2))
np.savez('pouch3d.npz',**D)
