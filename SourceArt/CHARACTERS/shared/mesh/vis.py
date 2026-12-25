# which faces can ever be seen: rays from points of a face to all sides, stopped by the mesh. hidden(V,F,own,others) -> share of free rays
import numpy as np
from geo import nz
def free(V,T,c,n,dirs,near=.05):
    a=V[T[:,0]];e1=V[T[:,1]]-a;e2=V[T[:,2]]-a;o=np.zeros((len(c),len(dirs)),bool)
    for j,d in enumerate(dirs):
        p=np.cross(d,e2);det=(e1*p).sum(1);k=np.abs(det)>1e-12;inv=1/np.where(k,det,1);on=(n@d)>.08
        # project all on the plane across d: only triangles whose box covers the point
        for i in np.where(on)[0]:
            t=c[i]-a;u=(t*p).sum(1)*inv;m=k&(u>=0)&(u<=1)
            I=np.where(m)[0]
            if not len(I):o[i,j]=1;continue
            q=np.cross(t[I],e1[I]);v=(q@d)*inv[I];s=(e2[I]*q).sum(1)*inv[I];o[i,j]=not ((v>=0)&(u[I]+v<=1)&(s>near)).any()
    return o.mean(1)
def ball(n):
    k=np.arange(n)+.5;z=1-2*k/n;a=np.pi*(1+5**.5)*k;r=np.sqrt(1-z*z);return np.c_[r*np.cos(a),r*np.sin(a),z]
