# share of the surface that lies on closed rings of quads, by part. Run: python3 loops.py mesh.npz [parts.npz]
# mesh.npz: V points, F faces (4 numbers, a triangle repeats its last point or has -1), FP part number of each face
# parts.npz: "parts", names in order. A ring counts only if it closes and never crosses itself. One triangle breaks a ring.
import sys
import numpy as np
from collections import defaultdict

def closed_faces(F):
    edges=defaultdict(list)
    for i,q in enumerate(F):
        if q[3]>=0:
            for k in range(4): edges[tuple(sorted((q[k],q[(k+1)%4])))].append((i,k))
    seen=set(); good=np.zeros(len(F),bool)
    for i,q in enumerate(F):
        if q[3]<0: continue
        for way in (0,1):
            if (i,way) in seen: continue
            f,k=i,way; path=[(i,way)]; used={i}; closed=False; simple=True
            for _ in range(len(F)):
                far=(k+2)%4; e=tuple(sorted((F[f][far],F[f][(far+1)%4]))); nxt=[x for x in edges[e] if x[0]!=f]
                if len(nxt)!=1: break
                f,k=nxt[0]
                if f==i and k%2==way: closed=True; break
                simple&=f not in used; used.add(f); path.append((f,k%2))
            seen.update(path)
            if closed and simple: good[[p[0] for p in path]]=True
    return good

def self_test():
    n,m=12,8; tube=np.array([[j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i] for j in range(m-1) for i in range(n)])
    sheet=tube[np.arange(len(tube))%n!=n-1]
    assert closed_faces(tube).all() and not closed_faces(sheet).any()
    broken=tube.copy(); broken[5,3]=-1; assert closed_faces(broken).sum()==len(tube)-n

if __name__=='__main__':
    self_test()
    z=np.load(sys.argv[1]); V=z['V'].astype(float); F=z['F'].astype(int).copy(); F[F[:,3]==F[:,2],3]=-1
    a=V[F[:,2]]-V[F[:,0]]; b=V[np.where(F[:,3]<0,F[:,2],F[:,3])]-V[F[:,1]]; A=.5*np.linalg.norm(np.cross(a,b),axis=1)
    g=closed_faces(F); quad=F[:,3]>=0
    print('all        quads %3.0f%%  on closed rings %5.1f%%'%(100*quad.mean(),100*A[g].sum()/A.sum()))
    if 'FP' in z.files:
        P=z['FP']; names=[str(x) for x in np.load(sys.argv[2])['parts']] if len(sys.argv)>2 else [str(i) for i in range(P.max()+1)]
        for i,n in enumerate(names):
            m=P==i
            if m.any(): print('%-10s quads %3.0f%%  on closed rings %5.1f%%'%(n,100*quad[m].mean(),100*A[m&g].sum()/A[m].sum()))
