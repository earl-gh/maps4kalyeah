"""the middle line of the ORIGINAL arms and legs, both sides laid on each other. Cuts across the limb, area middle of the outline"""
import numpy as np
from scipy.spatial import ConvexHull
from comp import OV,OT,COMP
mir=np.array([-1,1,1.]);nz=lambda v:v/np.linalg.norm(v)
def cut(T,p,n,near=9.):
    """middle, girth and half widths of the cut of the surface with a plane"""
    d=(OV[T]-p)@n;q=[]
    for i,j in((0,1),(1,2),(2,0)):
        m=d[:,i]*d[:,j]<0;t=d[m,i]/(d[m,i]-d[m,j]);q.append(OV[T[m,i]]+(OV[T[m,j]]-OV[T[m,i]])*t[:,None])
    q=np.concatenate(q);q=q[np.linalg.norm(q-p,axis=1)<near]
    if len(q)<6:return None
    a=nz(np.cross(n,[0,1.,0]));b=np.cross(n,a);u=np.c_[(q-p)@a,(q-p)@b];h=ConvexHull(u);k=u[h.vertices];x,y=k.T;X,Y=np.roll(x,-1),np.roll(y,-1);c=x*Y-X*y;A=c.sum()/2;m=np.array([((x+X)*c).sum(),((y+Y)*c).sum()])/(6*A);return p+a*m[0]+b*m[1],h.area,np.ptp(u,0)
def line(T,a,b,n=30,near=9.):
    o=[];P=np.linspace(a,b,n)
    for _ in range(3):
        o=[]
        for i,p in enumerate(P):
            d=nz(P[min(i+1,n-1)]-P[max(i-1,0)]);r=cut(T,p,d,near);o.append((p,np.nan,np.array([np.nan]*2)) if r is None else r)
        Q=np.array([x[0] for x in o]);Q[1:-1]=.25*Q[:-2]+.5*Q[1:-1]+.25*Q[2:];P=Q
    return P,np.array([x[1] for x in o]),np.array([x[2] for x in o])
def both(f):
    l,r=f(1),f(-1);return (l[0]+r[0]*mir)/2,np.nanmean([l[1],r[1]],0),np.nanmean([l[2],r[2]],0),np.linalg.norm(l[0]-r[0]*mir,axis=1)
c=OV[OT].mean(1)
def arm(s):T=OT[np.isin(COMP,[0,7,8])&(c[:,0]*s>20)&(c[:,2]<108)];return line(T,np.array([25*s,3,103.]),np.array([44*s,-1,79.]),30,7.5)
def leg(s):T=OT[np.isin(COMP,[1])&(c[:,0]*s>1)];return line(T,np.array([13*s,1,54.]),np.array([19*s,3,10.]),30,11.)
if __name__=='__main__':
    for n,f in(('arm',arm),('leg',leg)):
        P,g,w,d=both(f);print(n,'left and right apart',np.nanmean(d).round(2))
        for p,a,b in list(zip(P,g,w))[::2]:print('  ',p.round(1),'girth',round(a,1),'wide',b.round(1))
