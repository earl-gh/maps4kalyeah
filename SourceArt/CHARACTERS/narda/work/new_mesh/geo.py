import numpy as np
from scipy.spatial import cKDTree
nz=lambda v:np.asarray(v,float)/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
def tris(F):
    F=np.asarray(F);return F if F.shape[1]==3 else np.r_[F[:,[0,1,2]],F[:,[0,2,3]]]
def ray(V,T,o,d,mode='far'):
    # one hit distance per ray, nan when nothing is hit
    o=np.atleast_2d(o).astype(float);d=nz(np.atleast_2d(d));a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]];e1,e2=b-a,c-a;out=np.full(len(o),np.nan)
    for i in range(len(o)):
        p=np.cross(d[i],e2);det=(e1*p).sum(1);k=np.abs(det)>1e-12;inv=np.where(k,1/np.where(k,det,1),0);t=o[i]-a;u=(t*p).sum(1)*inv;q=np.cross(t,e1);v=(q@d[i])*inv;s=(e2*q).sum(1)*inv;m=k&(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)&(s>1e-6)
        if m.any():out[i]=s[m].max() if mode=='far' else s[m].min()
    return out
def closest(V,T,P,k=24):
    c=V[T].mean(1);_,I=cKDTree(c).query(P,k=min(k,len(T)));o=np.empty_like(P);
    for i,p in enumerate(P):
        t=T[I[i]];a,b,cc=V[t[:,0]],V[t[:,1]],V[t[:,2]];q=ptri(np.repeat(p[None],len(t),0),a,b,cc);o[i]=q[np.linalg.norm(q-p,axis=1).argmin()]
    return o
def ptri(p,a,b,c):
    n=np.cross(b-a,c-a);nn=(n*n).sum(1)+1e-18;w=p-a;g=(np.cross(b-a,w)*n).sum(1)/nn;be=(np.cross(w,c-a)*n).sum(1)/nn;al=1-g-be;q=al[:,None]*a+be[:,None]*b+g[:,None]*c;bad=(al<0)|(be<0)|(g<0)
    if bad.any():
        best=None
        for x,y in((a,b),(b,c),(c,a)):
            t=np.clip(((p-x)*(y-x)).sum(1)/(((y-x)**2).sum(1)+1e-18),0,1);r=x+(y-x)*t[:,None];dd=np.linalg.norm(r-p,axis=1)
            if best is None:best=r.copy();bd=dd
            else:
                m=dd<bd;best[m]=r[m];bd=np.minimum(bd,dd)
        q[bad]=best[bad]
    return q
