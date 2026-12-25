# mesh with quads to a json for still.js
import numpy as np,json,base64
e=lambda a,t:base64.b64encode(np.ascontiguousarray(np.asarray(a).astype(t)).tobytes()).decode()
def out(fn,V,F,col=None,uvc=None):
    """V points, F quads with -1 for triangles, col per point, uvc uv per face corner (then points are split)"""
    F=np.asarray(F);q=F[:,3]>=0;T=np.r_[F[:,:3],F[q][:,[0,2,3]]];E=np.concatenate([np.c_[F[:,i],F[:,(i+1)%4]] for i in range(4)]);E=np.r_[E[(E>=0).all(1)],F[~q][:,[2,0]]]
    n=np.zeros((len(V),3));fn_=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
    for i in range(3):np.add.at(n,T[:,i],fn_)
    n/=np.linalg.norm(n,axis=1)[:,None]+1e-9;d=dict(wide=1)
    if uvc is not None:
        U=np.r_[uvc[:,:3],uvc[q][:,[0,2,3]]].reshape(-1,2);c=T.ravel();d['uv']=e(U,'f4');T=np.arange(len(c)).reshape(-1,3);E=np.zeros((0,2),int);V,n=V[c],n[c];col=None if col is None else col[c]
    d.update(v=e(V,'f4'),nn=e(n,'f4'),T=e(T,'u4'));
    if len(E):d['E']=e(E,'u4')
    if col is not None:d['col']=e(col,'f4')
    json.dump(d,open(fn,'w'))
