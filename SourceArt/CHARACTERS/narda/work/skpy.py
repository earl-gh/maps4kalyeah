# Runs the skirt solver on poses and writes the result into the skirt bones.
from rig import *
import solve
C8=['f','fl','l','bl','b','br','r','fr'];NEED=['pelvis','spine_01','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r','ball_l','ball_r']
r=lambda n:REST[IX[n]][:3,3]
SV=solve.S(dict(rest=D['skrest'],pel=REST[IX['pelvis']],rad=D['rad'],tl=r('calf_l')-r('thigh_l'),tr=r('calf_r')-r('thigh_r')))
def frames(P,Rp):
    s=SV;d=np.diff(P,axis=1);d/=np.linalg.norm(d,axis=2,keepdims=True)+1e-9;mid=(P[:,1:]+P[:,:-1])/2;t=np.roll(mid,-1,0)-np.roll(mid,1,0);r0=(s.rest[:,1:]+s.rest[:,:-1])/2;tr=(np.roll(r0,-1,0)-np.roll(r0,1,0))@Rp.T
    t=t+.6*tr;t-=d*(t*d).sum(2,keepdims=True);t/=np.linalg.norm(t,axis=2,keepdims=True)+1e-9;return np.stack([t,d,np.cross(t,d)],axis=3)
F0=frames(SV.rest,np.eye(3));OFF={(i,j):F0[i,j].T@REST[IX['skirt_%s_%02d'%(c,j+1)]][:3,:3] for i,c in enumerate(C8) for j in range(4)}
def skirt(P,loop=False,wind=0.,windv=None,**kw):
    """wind: how fast she moves, as a share that the cloth feels (model units, pushed toward her back)."""
    F=[{n:p.W[IX[n]] for n in NEED} for p in P];out=SV.solve(F,loop=loop,wind=windv or (0,wind,0),**kw);R=[]
    for p,o in zip(P,out):
        q=p.copy();pm=p.W[IX['pelvis']]@SV.pinv;Fr=frames(o,pm[:3,:3]);q.Q[IX['skirt_root']]=[1,0,0,0];q.L[IX['skirt_root']]=0;root=pm[:3,:3]@REST[IX['skirt_root']][:3,:3]
        for i,c in enumerate(C8):
            pa=root
            for j in range(4):
                k=IX['skirt_%s_%02d'%(c,j+1)];W=Fr[i,j]@OFF[i,j];q.Q[k]=m2q((pa@LOC[k][:3,:3]).T@W);q.L[k]=0;pa=W
        q.fk();R.append(q)
    return R
