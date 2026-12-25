# slippers in clean quads on his own outline: sole with a round edge, two bands that go down between the toes
import numpy as np,pickle
from fit import closest
from scipy.spatial import cKDTree
from scipy.interpolate import splprep,splev
nz=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def wts(X,V,wi,ww,k=4):
    d,i=cKDTree(V).query(X,k=k);g=1/(d+.05)**2;M=np.zeros((len(X),int(wi.max())+1))
    for a in range(k):
        for c in range(4):np.add.at(M,(np.arange(len(X)),wi[i[:,a],c]),ww[i[:,a],c]*g[:,a])
    M/=M.sum(1)[:,None];o=np.argsort(-M,1)[:,:4];w=np.take_along_axis(M,o,1);return o,w/w.sum(1)[:,None]
def out(V,F):
    q=V[F];n=np.cross(q[:,2]-q[:,0],q[:,3]-q[:,1]);c=q.mean(1)-V.mean(0);return F if (n*c).sum()>0 else F[:,::-1]
def sole(V,F,wi,ww,a=6,b=16):
    N=2*(a+b);c=V.mean(0)
    from scipy.spatial import ConvexHull
    import collections
    hi=V[:,2];sil=V[np.unique(F[F>=0])];ang=np.arctan2(sil[:,1]-c[1],sil[:,0]-c[0]);tt=np.linspace(-np.pi,np.pi,181)[:-1];R=[]
    L=[(V[x],V[y]) for f in F for x,y in zip(f[f>=0],np.roll(f[f>=0],-1))];A0=np.array([l[0][:2] for l in L])-c[:2];B0=np.array([l[1][:2] for l in L])-c[:2]
    for t in tt:      # outline seen from above: farthest edge in every direction
        d=np.array([np.cos(t),np.sin(t)]);n=np.array([-d[1],d[0]]);p,q=A0@n,B0@n;m=(p*q<=0)&(np.abs(p-q)>1e-9);u=p[m]/(p[m]-q[m]);R.append(((A0[m]+(B0[m]-A0[m])*u[:,None])@d).max())
    P=np.c_[np.cos(tt),np.sin(tt)]*np.array(R)[:,None]+c[:2];tk,_=splprep(np.r_[P,P[:1]].T,s=1.2,per=1);P=np.array(splev(np.linspace(0,1,721),tk)).T;s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    ax=nz(np.linalg.eigh(np.cov((V[:,:2]-c[:2]).T))[1][:,1]);long=(P[:-1]-c[:2])@ax;st=s[np.argmax(long)];at=lambda q:np.array([np.interp((q+st)%s[-1],s,P[:,k]) for k in(0,1)]).T
    # corners of the grid: a cells across the toe and the heel
    ring=at((np.arange(N)-a/2)/N*s[-1]);c0,c1,c2,c3=0,a,a+b,2*a+b;G=np.zeros((a+1,b+1,2));bot,rt,top,lf=ring[:a+1],ring[a:a+b+1],ring[a+b:2*a+b+1][::-1],np.r_[ring[2*a+b:],ring[:1]][::-1]
    u,v=np.meshgrid(np.linspace(0,1,a+1),np.linspace(0,1,b+1),indexing='ij');u,v=u[...,None],v[...,None];G=(1-v)*bot[:,None]+v*top[:,None]+(1-u)*lf[None]+u*rt[None]-((1-u)*(1-v)*bot[0]+u*(1-v)*bot[-1]+(1-u)*v*top[0]+u*v*top[-1])
    up=V[V[:,2]>V[:,2].mean()];zt=lambda X:(lambda d,i:(up[i,2]/(d+.3)).sum(1)/(1/(d+.3)).sum(1))(*cKDTree(up[:,:2]).query(X,k=6));z0=V[:,2].min();n=(a+1)*(b+1);id_=lambda i,j:i*(b+1)+j
    rid=np.array([id_(i,0) for i in range(a)]+[id_(a,j) for j in range(b)]+[id_(i,b) for i in range(a,0,-1)]+[id_(0,j) for j in range(b,0,-1)])
    g=G.reshape(-1,2);cn=g.mean(0);tan=nz(np.roll(ring,-1,0)-np.roll(ring,1,0));nr=np.c_[tan[:,1],-tan[:,0]];nr*=np.sign(((ring-cn)*nr).sum());ins=.46
    # inner grids are pulled in by the width of the round edge
    def inset(g):
        d,i=cKDTree(ring).query(g);k=np.exp(-(d/2.2)**2);return g-nr[i]*(ins*k)[:,None]
    gi=inset(g);T=np.c_[gi,zt(g)];Bt=np.c_[gi,np.full(len(g),z0)];ztr=zt(ring)
    e1=np.c_[ring-nr*.12,ztr-.24];e2=np.c_[ring,ztr*.62+z0*.38];e3=np.c_[ring-nr*.10,np.full(N,z0+.26)]
    X=np.concatenate([T,e1,e2,e3,Bt]);F_=[[id_(i,j),id_(i+1,j),id_(i+1,j+1),id_(i,j+1)] for i in range(a) for j in range(b)];nT=len(F_);j=np.arange(N);k=(j+1)%N;lv=[rid,n+j,n+N+j,n+2*N+j,n+3*N+rid]
    for p,q in zip(lv[:-1],lv[1:]):F_+=np.c_[p,q,q[k],p[k]].tolist()
    F_+=[[n+3*N+id_(i,j_),n+3*N+id_(i,j_+1),n+3*N+id_(i+1,j_+1),n+3*N+id_(i+1,j_)] for i in range(a) for j_ in range(b)];F_=np.array(F_);F2=out(X,F_)
    U=np.zeros((len(F_),4,2));U[:nT]=X[F2[:nT]][...,:2];U[-nT:]=X[F2[-nT:]][...,:2]+[60,0]
    ls=s[-1]/N;hs=[0,.42,.95,1.7,2.15]
    lt={};[lt.setdefault((q,int(v)),i) for q in range(5) for i,v in enumerate(lv[q])]
    for q in range(4):
        for i in range(N):
            f=nT+q*N+i
            for c_ in range(4):
                v=int(F2[f,c_]);r=q if (q,v) in lt else q+1;h=lt[(r,v)];h=h+N if i==N-1 and h==0 else h;U[f,c_]=[120+h*ls,hs[r]]
    return X,F2,*wts(X,V,wi,ww),U
def strap(V,F,wi,ww,foot,rows=19,wd=1.55):
    XX=[];FF=[];UU=[];o=0
    FV,FF_=foot;ok_=(FV[FF_[:,:3]][...,2]<14).all(1);FF_=FF_[ok_];FT=np.r_[FF_[:,:3],FF_[FF_[:,3]>=0][:,[0,2,3]]];FNs=nz(np.cross(FV[FT[:,1]]-FV[FT[:,0]],FV[FT[:,2]]-FV[FT[:,0]]))
    for sg in(1,-1):
        P=V[V[:,0]*sg>0];ap=P[P[:,1]<P[:,1].min()+1.6].mean(0);far=P[P[:,1]>P[:,1].max()-.8].mean(0)
        # two arms: split by the line from the apex to the middle of both ends
        t=P-ap;w=t[:,:2]@np.array([1.,0])*sg;ends=[P[P[:,0]*sg==(P[:,0]*sg).max()][0],P[P[:,0]*sg==(P[:,0]*sg).min()][0]];mid=(ends[0]+ends[1])/2-ap;sd=t[:,0]*mid[1]-t[:,1]*mid[0]
        for q,ch in enumerate((sd>0,sd<=0)):
            A=P[ch];r=np.linalg.norm(A-ap,axis=1);b=np.linspace(r.min(),r.max()+1e-6,9);C=np.array([A[(r>=x)&(r<y)].mean(0) for x,y in zip(b[:-1],b[1:]) if ((r>=x)&(r<y)).sum()>1]);C=C[1:]
            end=C[-1]+nz(C[-1]-C[-2])*.7;end[2]=1.15;pt=ap+[0,0,-.15];C=np.r_[[pt+[0,.12,-2.3]],[pt+[0,.05,-1.2]],[pt],C,[end]];tk,_=splprep(C.T,s=.10);X=np.array(splev(np.linspace(0,1,400),tk)).T;s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X,axis=0),axis=1))];S=np.linspace(0,s[-1],rows);X=np.array([np.interp(S,s,X[:,k]) for k in range(3)]).T
            free=np.clip((S-3.6)/1.,0,1)*1.
            for _ in range(14):      # the band lies on the skin of the foot, all of its width
                q_=closest(FV,FT,X);d_=X-q_;l_=np.linalg.norm(d_,axis=1);cn=FNs[cKDTree(FV[FT].mean(1)).query(q_)[1]];h_=(d_*cn).sum(1);nn_=np.where((h_>0)[:,None],nz(d_),cn);hh_=np.where(h_>0,l_,-l_);mv=np.clip(.34-hh_,0,1.2)*free;X=X+nn_*mv[:,None];Y_=X.copy();Y_[1:-1]=.6*X[1:-1]+.2*(X[2:]+X[:-2]);X=X+(Y_-X)*free[:,None];X[-1,2]=1.0;cf=FV[FT].mean((0,1));pull=np.r_[X[-1,:2]-X[-3,:2]];
            T=nz(np.gradient(X,axis=0));inn=np.array([(ends[0][0]+ends[1][0])/2,(ends[0][1]+ends[1][1])/2,0.4])*[1,1,1];up=nz(X-inn);up[:3]=nz(np.array([0,-1,.25]));
            for _ in range(3):up[1:-1]=nz(up[1:-1]*2+up[2:]+up[:-2])
            up=nz(up-T*(up*T).sum(1)[:,None]);W=np.cross(T,up);post=np.clip((X[:,2]-1.0)/3.,0,1)*0+np.clip(S/4.2,0,1);hw=.26+(.52*wd-.26)*post**1.2;th=.26-.06*post
            a=np.radians([28,90,152,208,270,332]);ca=np.sign(np.cos(a))*np.abs(np.cos(a))**.55;sa=np.sign(np.sin(a))*np.abs(np.sin(a))**.8
            G=X[:,None]+W[:,None]*(ca[None]*hw[:,None])[...,None]+up[:,None]*(sa[None]*th[:,None])[...,None];n=len(a);Y=G.reshape(-1,3);i,j=np.meshgrid(np.arange(rows-1),np.arange(n),indexing='ij');i,j=i.ravel(),j.ravel();f=np.c_[i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j]
            per=2*(hw.max()*2+.3)/n;u=np.stack([np.stack([j,i],-1),np.stack([j+1,i],-1),np.stack([j+1,i+1],-1),np.stack([j,i+1],-1)],1)*[per,S[1]]+[0,(q+(sg<0)*2)*30.]
            nq=np.cross(Y[f[:,2]]-Y[f[:,0]],Y[f[:,3]]-Y[f[:,1]]);cc=X[i]
            if ((Y[f].mean(1)-cc)*nq).sum()<0:f=f[:,::-1];u=u[:,::-1]
            XX.append(Y);FF.append(f+o);UU.append(u);o+=len(Y)
    X=np.concatenate(XX);return X,np.concatenate(FF),*wts(X,V,wi,ww),np.concatenate(UU)
def build(P):
    r={k:sole(*P[k]) for k in('sole_l','sole_r')};r['strap']=strap(*P['strap'],P['leg'][:2]);return r
if __name__=='__main__':
    import mj
    P=pickle.load(open('parts.pkl','rb'))['P'];B=build(P);pickle.dump(dict(P={k:v[:4] for k,v in B.items()}),open('sc.pkl','wb'));VV=[];FF=[];C=[];o=0
    for k,c,(v,f) in(('leg',(.7,.5,.35),P['leg'][:2]),('sole_l',(.85,.65,.2),B['sole_l'][:2]),('strap',(.9,.87,.87),B['strap'][:2])):VV.append(v);FF.append(np.where(f>=0,f+o,-1));C.append(np.tile(c,(len(v),1)));o+=len(v)
    mj.out('ft.json',np.concatenate(VV),np.concatenate(FF),np.concatenate(C))
