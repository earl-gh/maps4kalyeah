# get the artist's quads back: pair the triangles so that four edges meet at each point. No point moves.
import sys;import numpy as np,collections
sys.path.insert(0,'/home/user/maps4kalyeah/SourceArt/CHARACTERS/work/measure')
from loops import closed_faces
def recover(V,T,rew=2.2):
    n=len(V);E=collections.defaultdict(list)
    for i,t in enumerate(T):
        for k in range(3):E[tuple(sorted((t[k],t[(k+1)%3])))].append((i,k))
    val=np.zeros(n);bd=np.zeros(n,bool)
    for (a,b),l in E.items():
        val[a]+=1;val[b]+=1
        if len(l)!=2:bd[a]=bd[b]=1
    # valence wanted: 4 inside, 3 on an open edge
    want=np.where(bd,3,4);C=[]
    for (a,b),l in E.items():
        if len(l)!=2 or l[0][0]==l[1][0]:continue
        (i,k),(j,m)=l;t,u=T[i],T[j];q=[t[k],u[(m+2)%3],t[(k+1)%3],t[(k+2)%3]]
        if len(set(q))<4:continue
        if u[m]!=t[(k+1)%3]:continue   # both faces must face the same way
        P=V[q];d=np.roll(P,-1,0)-P;d/=np.linalg.norm(d,axis=1)[:,None]+1e-12;an=np.degrees(np.arccos(np.clip(-(np.roll(d,1,0)*d).sum(1),-1,1)))
        n1=np.cross(P[1]-P[0],P[2]-P[0]);n2=np.cross(P[2]-P[0],P[3]-P[0]);fl=n1@n2/(np.linalg.norm(n1)*np.linalg.norm(n2)+1e-12)
        # is this edge the longest of both faces? (cut quads usually are cut across)
        bad=np.abs(an-90).max()
        if fl<.2 or an.sum()<300:continue
        C.append((i,j,a,b,q,1-bad/100-.35*(1-fl)))
    # one exact problem: each triangle in at most one pair, every point as near to its wanted number of edges as possible
    from scipy.optimize import milp,LinearConstraint,Bounds
    import scipy.sparse as sp
    m=len(C);us=np.unique(T);ix={v:k for k,v in enumerate(us)};nu=len(us)
    I=[];J=[];D=[]
    for c,q in enumerate(C):
        for t in q[:2]:I.append(t);J.append(c);D.append(1)
    A1=sp.csr_matrix((D,(I,J)),(len(T),m+2*nu));I=[];J=[];D=[]
    for c,q in enumerate(C):
        for v in q[2:4]:I.append(ix[v]);J.append(c);D.append(-1)
    for k in range(nu):I+=[k,k];J+=[m+k,m+nu+k];D+=[-1,1]
    A2=sp.csr_matrix((D,(I,J)),(nu,m+2*nu));rhs=(want-val)[us]
    w=np.where(bd[us],.25,1.);cost=np.r_[[-(rew+q[5]) for q in C],w,w]
    r=milp(cost,constraints=[LinearConstraint(A1,-np.inf,1),LinearConstraint(A2,rhs,rhs)],integrality=np.r_[np.ones(m),np.zeros(2*nu)],bounds=Bounds(0,np.r_[np.ones(m),np.full(2*nu,20)]),options=dict(time_limit=TL,mip_rel_gap=1e-4))
    M=np.where(r.x[:m]>.5)[0];v=val.copy();used=set()
    for c in M:v[C[c][2]]-=1;v[C[c][3]]-=1;used|={C[c][0],C[c][1]}
    F=np.array([C[c][4] for c in M]+[[*T[i],-1] for i in range(len(T)) if i not in used]);q=us[~bd[us]];g=closed_faces(F)
    return 0,F,(len(M)*2/len(T),(v[q]==4).mean(),g.mean()),r.message[:40]
TL=45
if __name__=='__main__':
    z=np.load('base.npz');nm=[str(x) for x in z['parts']]
    for p in sys.argv[1:] or ['skirt','leg','head','shirt','band','hair','strap']:
        i=nm.index(p);F=z['F'][z['FP']==i];assert (F[:,3]<0).all();k,Q,sc,r=recover(z['V'],F[:,:3]);print(p.ljust(6),'tris',len(F),'left single',(Q[:,3]<0).sum(),'paired %.3f regular points %.3f closed rings %.3f'%sc,'round',r,flush=True);np.save('q_'+p+'.npy',Q)
