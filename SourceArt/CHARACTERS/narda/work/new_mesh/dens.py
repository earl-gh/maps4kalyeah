import numpy as np
b=np.load('base.npz');l=np.load('lod0.npz');z=np.load('ras.npz');nm=[str(x) for x in b['parts']];TU=z['TU'];TP=z['TP'];T=z['T']
c=np.bincount(z['t'],minlength=len(TU));e,f=TU[:,1]-TU[:,0],TU[:,2]-TU[:,0]
A=np.abs(e[:,0]*f[:,1]-e[:,1]*f[:,0])/2*2048**2;V=l['V'];A3=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1)/2
d=A/np.maximum(A3,1e-6)
for i,n in enumerate(nm[:11]):
    q=TP==i;print(n,q.sum(),'without pixels',(q&(c==0)&(A>.5)).sum(),'density 1,10,50,90,99 %',np.percentile(d[q],[1,10,50,90,99]).round(1))
k=(TP==nm.index('head'))&(d<20);print(k.sum(),V[T[k]].mean(1)[:12].round(1),d[k][:12])
