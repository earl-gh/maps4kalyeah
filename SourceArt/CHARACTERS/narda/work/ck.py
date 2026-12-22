# Check without Blender: legs through the skirt, feet under the floor, waist gap, foot drift.
from rig import *
import sys
from scipy.spatial import cKDTree
z=np.load('weights.npz');lab=z['lab'];CL=np.where((lab==4)&(D['co'][:,2]<.47))[0];LG=np.where(lab==2)[0]
Tc=D['tri'][np.isin(D['tri'],CL).all(1)];LT=D['tri'][np.isin(D['tri'],LG).all(1)]
def through(V):
    """Leg points outside the cloth: along the way out from the leg, the nearest cloth is behind instead of in front."""
    A=V[Tc];c=A.mean(1);n=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
    L=V[LG];d,i=cKDTree(c).query(L);v=((L-c[i])*n[i]).sum(1);side=np.linalg.norm((L-c[i])-v[:,None]*n[i],axis=1);return int(((v>.0015)&(d<.05)&(side<.012)).sum()),v
def rep(n):
    P=nclip(n);r=[];hem=[]
    for p in P:V=lbs(p);r.append(through(V)[0]);hem.append(V[CL][:,2].min())
    lo=min(p.pos('ball_'+q)[2] for p in P for q in'lr');mid=[max(p.pos('skirt_%s_04'%c)[2]-(p.pos('thigh_l')[2]+p.pos('calf_l')[2])/2 for c in('f','b','l','r')) for p in P]
    return n,np.mean(r),max(r),int(np.argmax(r)),lo*130,max(mid)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor as X
    N=sys.argv[1:] or [k[2:] for k in np.load('new.npz') if k[0]=='Q']
    with X(8) as x:R=sorted(x.map(rep,N),key=lambda r:-r[1])
    print('leg points through skirt: mean, worst, at frame | lowest ball of foot cm | hem over mid thigh')
    for r in R:print(r[0].ljust(30),'%5.1f %4d f%-3d %6.1f %6.3f'%r[1:])
