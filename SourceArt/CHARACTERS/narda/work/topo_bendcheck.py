"""Tests the joint test itself: same bend, several reaches and ways to measure. If the numbers disagree, the measure proves nothing. Reads only."""
import sys,io,contextlib;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work')
from rig import *
D_=D;co=D['co'];tri=D['tri'];lab=np.load('/opt/kalyeah-hero-study/narda/work/weights.npz')['lab']
def sect(V,P,n,rad,bend):
    """true cut: hull area, real radial area, thinnest width in the bend plane"""
    T=tri[np.linalg.norm(V[tri].mean(1)-P,axis=1)<rad];s=(V-P)@n;S=[]
    for t in T:
        p=[]
        for i,j in((0,1),(1,2),(2,0)):
            a,b=t[i],t[j]
            if s[a]*s[b]<0:k=s[a]/(s[a]-s[b]);p.append(V[a]+(V[b]-V[a])*k)
        if len(p)==2:S.append(p)
    S=np.array(S);u=np.cross(bend,n);u/=np.linalg.norm(u);X=np.stack([S@u,S@bend],-1);c=X.reshape(-1,2).mean(0)
    from scipy.spatial import ConvexHull
    H=ConvexHull(X.reshape(-1,2)).volume;r=[]
    for th in np.linspace(0,2*np.pi,72,endpoint=False):
        d=np.array([np.cos(th),np.sin(th)]);a=X[:,0]-c;b=X[:,1]-c;ca=a[:,0]*d[1]-a[:,1]*d[0];cb=b[:,0]*d[1]-b[:,1]*d[0];k=ca*cb<0
        if not k.any():r.append(np.nan);continue
        t=ca[k]/(ca[k]-cb[k]);q=a[k]+(b[k]-a[k])*t[:,None];q=q@d;q=q[q>0];r.append(q.max() if len(q) else np.nan)
    r=np.array(r);A=np.nansum(.5*r**2*2*np.pi/72);w=r[:36]+r[36:];return H,A,np.nanmin(w),w[0],int(np.isnan(r).sum())
for f0,f1 in((1.,1.),(1.4,1.4),(2.,2.)):
  for nm,b,p,cd,R in(('elbow_l','lowerarm_l','upperarm_l','hand_l',.035),('knee_l','calf_l','thigh_l','foot_l',.05)):
      a=Pose();P0=a.pos(b);d1=P0-a.pos(p);d1/=np.linalg.norm(d1);d2=a.pos(cd)-P0;d2/=np.linalg.norm(d2);bend=np.cross(d1,POLE[p]);bend/=np.linalg.norm(bend);V0=lbs(a);n0=d1+d2;n0/=np.linalg.norm(n0);m0=sect(V0,P0,n0,R*f0,bend)
      I=np.where(np.linalg.norm(co-P0,axis=1)<R*1.4)[0]
      for deg in(60,100,130):
          c=a.copy();c.turn(b,rot(bend,-deg));e2=c.pos(cd)-P0;e2/=np.linalg.norm(e2);n1=d1+e2;n1/=np.linalg.norm(n1);V1=lbs(c);m=sect(V1,P0,n1,R*f1,bend)
          T=tri[np.isin(tri,I).all(1)];N0=np.cross(V0[T[:,1]]-V0[T[:,0]],V0[T[:,2]]-V0[T[:,0]]);N1=np.cross(V1[T[:,1]]-V1[T[:,0]],V1[T[:,2]]-V1[T[:,0]])
          ar=np.linalg.norm(N1,axis=1)/np.linalg.norm(N0,axis=1)
          print(f'reach {f0} {nm} {deg:3d}: hull {m[0]/m0[0]*100:4.0f}%  real area {m[1]/m0[1]*100:4.0f}%  depth in bend plane {m[3]/m0[3]*100:4.0f}%  thinnest {m[2]/m0[2]*100:4.0f}%  gaps {m0[4]},{m[4]}  faces crushed under 20% area {np.mean(ar<.2)*100:3.0f}%  stretched over 3x {np.mean(ar>3)*100:3.0f}%')
