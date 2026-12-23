import sys
# new rows for the right arm and sleeve. Everything outside the two rebuilt tubes keeps its points and faces.
from armposes import *
from geo import *
lab=np.load('/opt/kalyeah-hero-study/narda/work/weights.npz')['lab'];T=D['tri'];co=D['co'].astype(float);z=np.load('split.npz')
j=lambda b:REST[IX[b]][:3,3].astype(float)
S,E_,H=j('upperarm_r'),j('lowerarm_r'),j('hand_r');du=(E_-S)/np.linalg.norm(E_-S);dl=(H-E_)/np.linalg.norm(H-E_);cm=1/130
W0=np.zeros((len(co),NB))
for k in range(4):np.add.at(W0,(np.arange(len(co)),D['wi'][:,k]),D['ww'][:,k])
arm=T[lab[T[:,0]]==0];sh=T[z['shirt']];sh=sh[co[sh].mean(1)[:,2]<.83];hair=T[z['hair']]
def bary(X,V,Tt):
    Q=closest(X,V,Tt);A,B,C=V[Tt[:,0]],V[Tt[:,1]],V[Tt[:,2]];r=[]
    for q in Q:
        v0,v1,v2=B-A,C-A,q-A;d00=(v0*v0).sum(1);d01=(v0*v1).sum(1);d11=(v1*v1).sum(1);d20=(v2*v0).sum(1);d21=(v2*v1).sum(1);dn=np.maximum(d00*d11-d01*d01,1e-20);v=(d11*d20-d01*d21)/dn;w=(d00*d21-d01*d20)/dn;b=np.clip(np.stack([1-v-w,v,w],1),0,1);b/=b.sum(1,keepdims=True);e=np.linalg.norm((np.stack([A,B,C],1)*b[...,None]).sum(1)-q,axis=1);i=e.argmin();r.append((Tt[i],b[i]))
    return Q,r
def align(a,b,V):
    """turn and flip ring b so that its points face the points of ring a"""
    n=len(a);A=V[a]-V[a].mean(0);B0=V[b]-V[b].mean(0);A=A/np.linalg.norm(A,axis=1,keepdims=True);B0=B0/np.linalg.norm(B0,axis=1,keepdims=True);best=max(((A*np.roll(B0[::f],k,0)).sum(),f,k) for f in(1,-1) for k in range(n));return [int(x) for x in np.roll(np.array(b)[::best[1]],best[2])]
def ray(o,d,V,Tt):
    A=V[Tt[:,0]];e1=V[Tt[:,1]]-A;e2=V[Tt[:,2]]-A;p=np.cross(d,e2);det=(e1*p).sum(1);det=np.where(abs(det)<1e-14,1e-14,det);t_=o-A;u=(t_*p).sum(1)/det;q=np.cross(t_,e1);v=(q@d)/det;t=(e2*q).sum(1)/det;m=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)&(t>0);return o+d*t[m].max() if m.any() else None
V=[*co];F=[];new=[]
def add(p):V.append(np.array(p));return len(V)-1
# ---------- arm
r1,_=loop(co,arm,S+(E_-S)*.68,du,S+(E_-S)*.68);r2,_=loop(co,arm,E_+(H-E_)*.92,dl,E_+(H-E_)*.92);r2=align(r1,r2,co)
top=cutoff(arm,r1,int(np.unique(arm)[((co[np.unique(arm)]-S)@du).argmin()]));tip=cutoff(arm,r2,int(np.unique(arm)[((co[np.unique(arm)]-E_)@dl).argmax()]))
assert not(top&tip);keep=top|tip;mid=np.array([f for k,f in enumerate(arm) if k not in keep]);print('arm: kept',len(keep),'triangles, replaced',len(mid))
c1,c2=co[r1].mean(0),co[r2].mean(0);bk=np.array([0,1.,0]);bend=np.cross(du,POLE['upperarm_r']);bend/=np.linalg.norm(bend)
def cen(h):
    """middle of the arm at h cm from the elbow bone"""
    d=du if h<0 else dl;P=E_+d*h*cm;m=np.unique(mid);x=co[m];k=np.abs((x-P)@d)<1.3*cm;x=x[k];return x.mean(0)-d*((x.mean(0)-P)@d)
Hs=[-3.9,-2.4,-1.1,0.2,1.5,2.9,4.6,6.9,9.4];h1=((c1-E_)@du)/cm;h2=((c2-E_)@dl)/cm;print('ends at cm',h1.round(1),h2.round(1))
ang=lambda R,c,d:(lambda u,w:np.unwrap(np.arctan2((co[R]-c)@w,(co[R]-c)@u)))(*(lambda u:(u,np.cross(d,u)))((bk-d*(bk@d))/np.linalg.norm(bk-d*(bk@d))))
a1,a2=ang(r1,c1,du),ang(r2,c2,dl);a2+=2*np.pi*np.round((a1-a2).mean()/2/np.pi)
rows=[r1];FAN=.42
from scipy.interpolate import interp1d
CX=np.array([h1]+Hs+[h2]);CY=np.array([c1]+[cen(h) for h in Hs]+[c2]);CY[1:-1]=(CY[:-2]+2*CY[1:-1]+CY[2:])/4;cc=interp1d(CX,CY,axis=0,kind='cubic')
for h in Hs:
    t=(h-h1)/(h2-h1);even=a1.mean()+(np.arange(11)-5)*np.sign(a1[-1]-a1[0])*2*np.pi/11;a=a1*(1-t)+a2*t;k=min(t,1-t)*2;a=a*(1-k)+even*k
    R=[]
    for th in a:
        o=np.cos(th);x=np.clip(h*(1+FAN*o*np.exp(-(h/5)**2)),h1,h2);k=np.clip((x+1.2)/2.4,0,1);d=du*(1-k)+dl*k;d/=np.linalg.norm(d);u=bk-d*(bk@d);u/=np.linalg.norm(u);v=np.cross(d,u);dr=u*np.cos(th)+v*np.sin(th);c=cc(x);p=ray(c,dr,co,mid);R.append(add(p))
    rows.append(R)
rows.append(r2);AF=[]
def strip(rows,V,like):
    q=[]
    for A,B in zip(rows,rows[1:]):
        n=len(A);q+=[(A[i],A[(i+1)%n],B[(i+1)%n],B[i]) for i in range(n)]
    c=np.mean([V[i] for R in rows for i in R],0);X=np.array(V);s=0
    cs=[np.mean(X[r],0) for r in rows]
    for k,(A,B) in enumerate(zip(rows,rows[1:])):
        f=q[k*len(A)];s+=np.sign(np.cross(X[f[1]]-X[f[0]],X[f[3]]-X[f[0]])@(X[f[0]]-cs[k]))
    return q if s>0 else [t[::-1] for t in q]
AF=strip(rows,V,None);armrows=rows
# ---------- sleeve
P=S+(E_-S)*.55;vs=np.unique(sh);val=collections.Counter(sh.ravel().tolist());capc=int(max((v for v in vs if co[v][0]<-.1 and np.linalg.norm(np.cross(co[v]-S,du))<2.5*cm),key=lambda v:val[v]))
seen={capc};layer=[capc];rg=[]
for k in range(5):
    fs=sh[np.isin(sh,layer).any(1)];nx=[v for v in np.unique(fs) if v not in seen];seen|=set(nx);layer=nx;x=co[nx];print('layer from the cap',k,len(nx),'along cm',(((x-P)@du)/cm).round(1),'radius',(np.linalg.norm(np.cross(x-S,du),axis=1)/cm).round(1));rg.append(nx)
HL=int(np.argmax([np.median((co[r]-P)@du)+.3*np.median(np.linalg.norm(np.cross(co[r]-S,du),axis=1)) for r in rg[:3]]));hr=rg[HL];c=co[hr].mean(0);u=np.cross(du,bk);u/=np.linalg.norm(u);w=np.cross(du,u);s1=[hr[i] for i in np.argsort(np.arctan2((co[hr]-c)@w,(co[hr]-c)@u))];print('hem ring is layer',HL)
TP=float(sys.argv[8]) if len(sys.argv)>8 else -.065;BT=float(sys.argv[9]) if len(sys.argv)>9 else -.085;a,b=np.array([TP,0,.765]),np.array([BT,0,.655]);n=np.cross(b-a,[0,1,0]);n/=np.linalg.norm(n);n*=np.sign(-n[0]);s0,_=loop(co,sh,(a+b)/2,n,(a+b)/2,rad=.05);s1=align(s0,s1,co)
body=cutoff(sh,s0,int(vs[co[vs][:,0].argmax()]));hem=cutoff(sh,s1,capc);assert not(body&hem),(len(body),len(hem));smid=np.array([f for k,f in enumerate(sh) if k not in body and k not in hem]);print('sleeve: kept',len(body),'body and',len(hem),'hem, replaced',len(smid))
M=int(sys.argv[4]) if len(sys.argv)>4 else 5
def even(G):
    '''same spacing down each column, so rows can never pass each other'''
    d=np.r_[np.zeros((1,G.shape[1])),np.cumsum(np.linalg.norm(np.diff(G,axis=0),axis=2),0)];H=G.copy()
    for j in range(G.shape[1]):
        for a in range(3):H[:,j,a]=np.interp(np.linspace(0,d[-1,j],len(G)),d[:,j],G[:,j,a])
    return H
G=np.array([co[s0]*(1-t)+co[s1]*t for t in np.linspace(0,1,M+2)])
AR=float(sys.argv[5]) if len(sys.argv)>5 else .1
for it in range(40):
    L=(G[:-2]+G[2:])/2;L2=(np.roll(G,1,1)+np.roll(G,-1,1))[1:-1]/2;G[1:-1]=G[1:-1]*(.65-AR)+.35*L+AR*L2;G=even(G)
    if it%4==3:G[1:-1]=closest(G[1:-1].reshape(-1,3),co,smid).reshape(M,14,3)
srows=[s0]+[[add(p) for p in r] for r in G[1:-1]]+[s1];SF=strip(srows,V,None)
V=np.array(V)
tri=lambda Q:np.array([t for f in Q for t in((f[0],f[1],f[2]),(f[0],f[2],f[3]))])
rng=np.random.default_rng(0)
def smp(Tt,n=1500,V_=None):
    A=(V if V_ is None else V_)[Tt];ar=np.linalg.norm(np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]),axis=1);i=rng.choice(len(Tt),n,p=ar/ar.sum());b=rng.dirichlet([1,1,1],n);return (A[i]*b[...,None]).sum(1)
NORMAL=False
def fit(rows,Q,old,it,smooth):
    """move the new points until the new surface lies on the old one; rows slide only a little"""
    free=np.array(sum(rows[1:-1],[]));isf=np.zeros(len(V),bool);isf[free]=1;q=tri(Q);k=np.array(rows)
    for t in range(it):
        X=np.r_[smp(old,900),co[np.unique(old)],co[np.unique(old)]];C,r=bary(X,V,q);num=np.zeros_like(V);den=np.zeros(len(V))
        for x,c,(tt,b) in zip(X,C,r):num[tt]+=b[:,None]**1*(x-c);den[tt]+=b*b
        mv=.7*(num[free]/(den[free,None]+.6))
        if NORMAL:
            fn=np.cross(V[q[:,1]]-V[q[:,0]],V[q[:,2]]-V[q[:,0]]);vn=np.zeros_like(V)
            for a in range(3):np.add.at(vn,q[:,a],fn)
            vn=vn[free];vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-15);mv=vn*(mv*vn).sum(1,keepdims=True)
        V[free]+=mv
        if smooth:
            G=V[k];L=((np.roll(G,1,1)+np.roll(G,-1,1))[1:-1]*.5+(G[:-2]+G[2:])*.5)/2-G[1:-1];n=np.cross(np.roll(G,-1,1)[1:-1]-np.roll(G,1,1)[1:-1],G[2:]-G[:-2]);n/=np.linalg.norm(n,axis=2,keepdims=True);L-=n*(L*n).sum(2,keepdims=True);V[k[1:-1].ravel()]+=(smooth*L).reshape(-1,3)
from jt import cross_pairs
FS=float(sys.argv[6]) if len(sys.argv)>6 else .3;FA=float(sys.argv[7]) if len(sys.argv)>7 else .2
def fair(rows,Q,old,lam,sp=True,it=30):
    '''fit and smooth together, ends stay; the last steps only smooth lightly so no fold can stay'''
    k=np.array(rows)
    for t in range(it):
        if lam==0:return
        if t<it-3:fit(rows,Q,old,1,0)
        G=V[k].copy()
        if sp:G=even(G)
        d1=np.linalg.norm(G[1:-1]-G[:-2],axis=2,keepdims=True);d2=np.linalg.norm(G[2:]-G[1:-1],axis=2,keepdims=True);A=(G[:-2]/d1+G[2:]/d2)/(1/d1+1/d2)
        e1=np.linalg.norm(np.roll(G,1,1)-G,axis=2,keepdims=True);e2=np.linalg.norm(np.roll(G,-1,1)-G,axis=2,keepdims=True);B=((np.roll(G,1,1)/e1+np.roll(G,-1,1)/e2)/(1/e1+1/e2))[1:-1]
        L=(A+B)/2-G[1:-1];G[1:-1]+=lam*L
        if t%2==1:
            c=G[1:-1].mean(1,keepdims=True);G[1:-1]+=(-lam*L)*.8       # undo shrinking, keep the smoothing
        V[k[1:-1].ravel()]=G[1:-1].reshape(-1,3)
import sys
selfc=lambda:cross_pairs(V,np.r_[tri(SF),sh[sorted(body|hem)]])
MODE=sys.argv[1] if len(sys.argv)>1 else 'n';SM=float(sys.argv[2]) if len(sys.argv)>2 else .25;OUT=sys.argv[3] if len(sys.argv)>3 else 'b1.pkl'
print('before the fit: sleeve cuts itself',selfc());fit(armrows,AF,mid,10,.15);NORMAL=MODE=='n';fair(srows,SF,smid,FS);fair(armrows,AF,mid,FA,sp=False);print('after the fit',MODE,SM,selfc())

# ---------- weights: old ones carried over, then the elbow is made row by row in build2
W=np.zeros((len(V),NB));W[:len(co)]=W0
for R,Tt in((sum(armrows[1:-1],[]),mid),(sum(srows[1:-1],[]),smid)):
    _,r=bary(V[R],co,Tt)
    for i,(t,b) in zip(R,r):W[i]=(W0[t]*b[:,None]).sum(0)
keepA=[tuple(arm[k]) for k in sorted(keep)];keepS=[tuple(sh[k]) for k in sorted(body|hem)]
def dev(X,Tt):return np.linalg.norm(closest(X,V,Tt)-X,axis=1)/cm
for nm,o,q in(('arm',mid,tri(AF)),('sleeve',smid,tri(SF))):
    a,b=dev(smp(o),q),dev(smp(q),o);print(nm,'triangles',len(o),'->',len(q),'| shape difference cm: mean',a.mean().round(3),b.mean().round(3),'worst',a.max().round(2),b.max().round(2))
import pickle;pickle.dump(dict(V=V,W=W,AF=AF,SF=SF,keepA=keepA,keepS=keepS,armrows=armrows,srows=srows,arm=arm,sh=sh,hair=hair,Hs=Hs,h1=h1,h2=h2),open(OUT,'wb'))
from pic import *
def one(a):
    Q,az,el,t,sp=a;F=Q[0];return paint(V,F,np.array(Q[1]),np.array(t),az,el,sp,px=520)
if __name__=='__main__' and OUT=='b1.pkl':
    sk,bl=(.88,.64,.5),(.62,.68,.92);N=([*keepA,*AF,*keepS,*SF],[sk]*(len(keepA)+len(AF))+[bl]*(len(keepS)+len(SF)));O=([*map(tuple,arm),*map(tuple,sh)],[sk]*len(arm)+[bl]*len(sh))
    from concurrent.futures import ProcessPoolExecutor as X
    J=[(Q,az,el,t,sp) for Q in(O,N) for az,el,t,sp in((-90,10,(-.16,0,.63),.3),(-20,10,(-.14,0,.66),.26),(-150,15,(-.14,0,.66),.26),(-60,55,(-.1,0,.7),.24))]
    with X(4) as x:I=list(x.map(one,J))
    sheet([I[:4],I[4:]],'build1.png',[['old side','front','back','top'],['new side','front','back','top']])
