# Light and dark spots on the face, now and with smoothed normals. Needs grid.py first. Run: OUT=folder python3 shade.py C01_Narda
import os,numpy as np,sys,scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
c=sys.argv[1]; d=np.load(os.path.join(os.environ['OUT'],f'{c}_g.npz')); P,T,dom=d['P'],d['T'],d['dom']
key=np.round(P,3); _,w=np.unique(key,axis=0,return_inverse=True); w=w.ravel(); n=w.max()+1; T=w[T]; V=np.zeros((n,3)); V[w]=P; D=np.empty(n,object); D[w]=dom
fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); N=np.zeros((n,3))
NL=np.zeros((n,3)); np.add.at(NL,T.ravel(),d['N'].reshape(-1,3)); N=NL/np.maximum(np.linalg.norm(NL,axis=1),1e-9)[:,None]
E=np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); A=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(n,n)).tocsr(); A.data[:]=1; deg=np.array(A.sum(1)).ravel(); W=sp.diags(1/np.maximum(deg,1))@A
hz=V[D=='head']; z=hz[:,2].min(); xm=np.median(hz[:,0]); face=(D=='head')&(N[:,1]<-.35)&(V[:,2]>z+1)&(V[:,2]<z+17)&(abs(V[:,0]-xm)<8)
_,lab=connected_components(A[face][:,face]); big=np.argmax(np.bincount(lab)); idx=np.where(face)[0][lab==big]
S=N.copy()
for _ in range(6): S=.5*S+.5*(W@S); S/=np.maximum(np.linalg.norm(S,axis=1),1e-9)[:,None]
def comps(M):
    r=[]
    for a in np.radians([-70,-50,-30,30,50,70]):
        for e in np.radians([20,40,60]):
            L=np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)]); lit=(M[idx]@L)>.35; B=A[idx][:,idx]; k=0
            for m in (lit,~lit):
                if m.sum(): k+=connected_components(B[m][:,m])[0]
            r.append(k)
    return np.mean(r)
print(c,'face pts',len(idx),'light patches now %.1f smoothed %.1f'%(comps(N),comps(S)),'normal change deg med %.1f p95 %.1f'%tuple(np.percentile(np.degrees(np.arccos(np.clip((N[idx]*S[idx]).sum(1),-1,1))),[50,95])))
