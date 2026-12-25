# his own hair, cleaned and not rebuilt: same silhouette, even quads, no hidden inside faces, band apart. Writes hairq.npz (V, Q quads, -1 for the few triangles)
import sys;sys.path.append('../pyl')
import numpy as np,pymeshlab as ml,collections
from hair import *
RA=np.arange(0,360,20);RR_=np.array([18.1,17.4,15.8,14.5,13.8,13.8,12.9,12.3,12.3,12.3,12.6,12.9,13.1,13.8,14.4,15.4,16.7,17.8])
def bandr(a):return np.interp(np.degrees(a)%360,np.r_[RA,360],np.r_[RR_,RR_[0]])
def bandc(a):c=.5+.5*np.cos(a);return np.interp(c,[0,.5,1],[142.7,145.8,148.6]),np.interp(c,[0,.5,1],[1.75,2.35,2.9])
def main():
    z=np.load('old_parts.npz');key,inv=np.unique(np.round(z['V'],3),axis=0,return_inverse=True);T=inv.ravel()[z['hair']];V=key
    P=V-[0,.8,0];a=np.arctan2(P[:,0],-P[:,1]);r=np.hypot(P[:,0],P[:,1]);zc,hf=bandc(a);d=r-bandr(a);on=(np.abs(d)<.95)&(np.abs(P[:,2]-zc)<hf+.95);inn=(d<-.4)&(np.abs(P[:,2]-zc)<hf+.95)
    cz=V[T].mean(1);drop=(on|inn)[T].all(1)
    # faces nobody can see from outside
    c=V[T].mean(1);S=np.c_[[1],[1]];k=np.arange(120)+.5;ph=np.arccos(1-2*k/120);th=np.pi*(1+5**.5)*k;S=np.c_[np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)];S=S[S[:,2]>-.75];allV=np.r_[V,HV];allT=np.r_[T,HT+len(V)];vis=np.zeros(len(T),int)
    n=nz(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]));
    def blocked(o,d):
        a_,b_,c_=allV[allT].transpose(1,0,2);e1,e2=b_-a_,c_-a_;p=np.cross(d,e2);D=(e1*p).sum(1);D=np.where(abs(D)<1e-12,1e-12,D);s=o[:,None]-a_[None];u=(s*p).sum(2)/D;q=np.cross(s,e1[None]);v=(q@d)/D;t=(e2*q).sum(2)/D;return((u>=0)&(v>=0)&(u+v<=1)&(t>.02)).any(1)
    import os;SKIP=os.path.exists('vis.npy')
    if SKIP:vis=np.load('vis.npy')
    for s in(() if SKIP else S):
        m=np.where(~drop&((n@s)>.05))[0]
        if len(m):vis[m]+=~blocked(c[m]+n[m]*.03,s)
    np.save('vis.npy',vis)
    keep=~drop&(vis>0);nb=collections.defaultdict(set)
    for i,t in enumerate(T):
        for v in t:nb[v].add(i)
    k2=keep.copy()
    for i in np.where(~keep&~drop)[0]:
        if sum(keep[j] for v in T[i] for j in nb[v])>=6:k2[i]=True
    T=T[k2];print('faces',len(keep),'band',drop.sum(),'hidden',(~k2&~drop).sum(),'left',len(T))
    M=ml.MeshSet();M.add_mesh(ml.Mesh(V,T));M.meshing_remove_unreferenced_vertices();M.meshing_repair_non_manifold_edges();M.meshing_remove_connected_component_by_face_number(mincomponentsize=6)
    M.meshing_isotropic_explicit_remeshing(iterations=8,targetlen=ml.PureValue(1.15),featuredeg=42,checksurfdist=True,maxsurfdist=ml.PureValue(.25),adaptive=False)
    m=M.current_mesh();V=m.vertex_matrix();F=m.face_matrix()
    kk=np.round(V,3);w_=np.unique(kk,axis=0,return_inverse=True)[1].ravel();ks=np.sort(w_[F],1);u_,iv,ct=np.unique(ks,axis=0,return_inverse=True,return_counts=True);F=F[(ct[iv.ravel()]==1)&(ks[:,0]!=ks[:,1])&(ks[:,1]!=ks[:,2])];print('folded',(ct>1).sum())
    u_=np.unique(F);r_=np.full(len(V),-1);r_[u_]=np.arange(len(u_));V=V[u_];F=r_[F];G=nbr(np.c_[F,-np.ones(len(F),int)],len(V))
    # tips stay: where the angles round a point add up to little
    an=np.zeros(len(V))
    for i in range(3):
        x=nz(V[F[:,(i+1)%3]]-V[F[:,i]]);y=nz(V[F[:,(i+2)%3]]-V[F[:,i]]);np.add.at(an,F[:,i],np.arccos(np.clip((x*y).sum(1),-1,1)))
    E=collections.Counter(tuple(sorted(e)) for f in F for e in zip(f,np.roll(f,-1)));bd=np.zeros(len(V),bool);bd[np.unique([e for e,c in E.items() if c==1])]=True
    tip=(an<3.6)|bd;hold=np.where(tip,0.,1.);h2=hold*(.35+.65*np.clip((G@hold),0,1)**2);V0=V.copy()
    for _ in range(7):
        V=V+(.55*h2)[:,None]*(G@V-V);V=V-(.57*h2)[:,None]*(G@V-V)
    cr=(np.linalg.norm((V-[13.5,-1.6,157.0])*[.35,1,1],axis=1)<2.6)&(V[:,0]>4)
    for _ in range(40):V=np.where(cr[:,None],V+.5*(G@V-V),V)
    print('crack',cr.sum());print('moved mean',np.linalg.norm(V-V0,axis=1).mean().round(3),'max',np.linalg.norm(V-V0,axis=1).max().round(2),'pts',len(V),'tris',len(F))
    # pair triangles to quads, best pairs first: flat and near to a square
    n=nz(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]));ed=collections.defaultdict(list)
    for i,f in enumerate(F):
        for a_,b_ in zip(f,np.roll(f,-1)):ed[tuple(sorted((int(a_),int(b_))))].append(i)
    C=[]
    for (a_,b_),l in ed.items():
        if len(l)!=2:continue
        i,j=l;f=F[i];o=[v for v in F[j] if v not in(a_,b_)][0];p=int(np.where(~np.isin(f,(a_,b_)))[0][0]);q=[f[p],f[(p+1)%3],o,f[(p+2)%3]];Q=V[q];ang=[np.degrees(np.arccos(np.clip(nz(Q[k-1]-Q[k])@nz(Q[(k+1)%4]-Q[k]),-1,1))) for k in range(4)];dv=max(abs(x-90) for x in ang);fl=n[i]@n[j]
        if fl>.35 and max(ang)<165:C.append((dv+60*(1-fl),i,j,q))
    C.sort(key=lambda x:x[0])
    A_=[[] for _ in F];
    for c,i,j,q in C:A_[i].append((c,j,q));A_[j].append((c,i,q))
    mt=[-1]*len(F);qd={}
    for c,i,j,q in C:
        qd[(i,j)]=qd[(j,i)]=q
        if mt[i]<0 and mt[j]<0:mt[i]=j;mt[j]=i
    for i in range(len(F)):      # single triangles look for a partner over up to 25 others
        if mt[i]>=0:continue
        pre={i:None};q_=[i];end=None
        while q_ and end is None and len(pre)<160:
            u=q_.pop(0)
            for c,v,_ in sorted(A_[u]):
                if v in pre or (mt[v]>=0 and mt[v] in pre):continue
                if mt[v]<0:end=(u,v);break
                pre[mt[v]]=(u,v);q_.append(mt[v])
        if end:
            u,v=end
            while True:
                p=pre[u];o=mt[u];mt[u]=v;mt[v]=u
                if p is None:break
                u,v=p
    Q_=[];us=set()
    for i in range(len(F)):
        j=mt[i]
        if j>i:assert mt[j]==i;Q_.append([int(x) for x in qd[(i,j)]]);us|={i,j}
    R_=[list(map(int,F[i]))+[-1] for i in range(len(F)) if i not in us];Q_=np.array(Q_+R_);print('quads',len(Q_)-len(R_),'triangles',len(R_));np.savez('hairq.npz',V=V,Q=Q_,V0=key,T0=inv.ravel()[z['hair']])
    from mj import out
    out('hq.json',V,Q_)
if __name__=='__main__':main()
