"""polish, not rebuild: a clean mesh is pulled onto the ORIGINAL surface. The move is even over neighbours, so the quads stay clean while the shape is his own"""
from fit import nz,sm,nbr,smooth,closest,OV,OT
import numpy as np
mir=np.array([-1,1,1])
def nrm(V,T):
    n=np.zeros_like(V);k=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);[np.add.at(n,T[:,i],k) for i in range(3)];return nz(n)
def stick(V,F,TV,TT,keep,rounds=8,reach=2.5,even=2,both=True,only=None,amount=1.):
    """keep: 1 where the point may move, 0 where it stays, soft between. both: mean of his left and right side"""
    V=V.copy();G=nbr(F,len(V));T=np.r_[F[:,:3],F[F[:,3]>=0][:,[0,2,3]]];keep=np.asarray(keep,float)
    TN=nz(np.cross(TV[TT[:,1]]-TV[TT[:,0]],TV[TT[:,2]]-TV[TT[:,0]]))
    from scipy.spatial import cKDTree
    tree=cKDTree(TV[TT].mean(1))
    for r in range(rounds):
        n=nrm(V,T);k=np.where(keep>0)[0];S=np.zeros(len(k));W=np.zeros(len(k))
        for m in((np.ones(3),mir) if both else (np.ones(3),)):
            p=V[k]*m;q=closest(TV,TT,p,30);d=q-p;l=np.linalg.norm(d,axis=1);dn=(d*n[k]*m).sum(1);tn=TN[tree.query(q)[1]];ok=(l<reach)&(np.abs((tn*n[k]*m).sum(1))>.35)&(np.abs(dn)>.6*l-.12);S+=dn*ok;W+=ok
        x=np.zeros(len(V));w=np.zeros(len(V));x[k]=S/np.maximum(W,1);w[k]=W>0
        x0=x.copy();h=w>0
        for _ in range(12):m=G@w;x=np.where(h,x0,(G@(x*w))/np.maximum(m,1e-6)*(m>0));w=np.maximum(w,(m>0)*.999)
        for _ in range(even):x=.5*x+.5*(G@x)
        dr=n if only is None else np.tile(only,(len(V),1));V=V+dr*(x*keep*.8*amount)[:,None] if only is None else V+dr*((x*n@np.eye(1)[0] if False else x*np.sign((n*only).sum(1))*np.abs((n*only).sum(1)))*keep*.8*amount)[:,None]
    return V
