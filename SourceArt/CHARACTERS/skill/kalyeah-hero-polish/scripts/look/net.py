"""one closed net from neck over chest and shoulder to the arm, for a hero whose arm was a piece of its own.
python3 net.py OWN.json SOURCE.json OUT.json : takes the net of a finished hero with the same rings, warps it by the rings, lays it on the own surface, keeps the own arm, neck and paint"""
import json,base64,sys,numpy as np
from collections import Counter
from scipy.interpolate import RBFInterpolator
nz=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12);enc=lambda a:base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
class M:
    def __init__(s,f):
        s.J=J=json.load(open(f));d=lambda k,t:np.frombuffer(base64.b64decode(J[k]),t).copy();s.v=d('v',np.float32).reshape(-1,3);n=len(s.v);s.nn=d('nn',np.float32).reshape(-1,3);s.uv=d('uv',np.float32).reshape(-1,2);s.src=d('src',np.int32);s.wi=d('wi',np.uint8).reshape(n,-1);s.ww=d('ww',np.float32).reshape(n,-1);s.T=d('T',np.uint16).reshape(-1,3).astype(int);s.p=np.array(J['part']);s.V=s.v.astype(float);s.H=dict(zip(J['names'],J['H']));_,f_,w=np.unique(s.V.round(3),axis=0,return_index=True,return_inverse=True);s.w=w.ravel();s.f=f_
    def ax(s,q):A=np.array(s.H['upperarm_'+q]);return A,nz(np.array(s.H['lowerarm_'+q])-A)
def loops(t):
    E=Counter(tuple(sorted((int(f[a]),int(f[(a+1)%3])))) for f in t for a in range(3));ad={}
    for (a,b),c in E.items():
        if c==1:ad.setdefault(a,[]).append(b);ad.setdefault(b,[]).append(a)
    out=[];seen=set()
    for s in ad:
        if s in seen:continue
        l=[s];seen.add(s)
        while 1:
            k=[x for x in ad[l[-1]] if x not in seen]
            if not k:break
            l.append(k[0]);seen.add(k[0])
        out.append(l)
    return out
O,I=M(sys.argv[1]),M(sys.argv[2]);P=lambda m,l:m.V[m.f[l]]
# rings around an arm: walk the arm faces outward and take the first ring of 20 beyond t0
def armcut(m,q,t0):
    A,u=m.ax(q);k=(m.p[m.T]=='arm_'+q).all(1);C=(m.V[m.T].mean(1)-A)@u
    for t in np.arange(t0,t0+5,.1):
        far=m.w[m.T[k&(C>t)]];L=[l for l in loops(far) if len(l)==20 and ((P(m,l)-A)@u).max()<t0+7]
        if len(L)==1:return k&(C<=t),L[0],t
    raise SystemExit('no ring '+q)
def match(a,b,m1,m2):
    """turn ring b so that it lies on ring a: same start, same way round"""
    X=P(m1,a);X=X-X.mean(0);Y=P(m2,b);Y=Y-Y.mean(0);best=min(((np.linalg.norm(X-np.roll(Y[::s],k,0),axis=1).sum(),s,k) for s in(1,-1) for k in range(len(b))));return list(np.roll(np.array(b)[::best[1]],best[2]))
rm=np.isin(O.p[O.T],('chest','side')).all(1);net=(I.p[I.T]=='chest').all(1);src_ring=[];dst=[]
for q in'lr':
    co,ro,to=armcut(O,q,9.5);ci,ri,ti=armcut(I,q,8.2);rm|=co;net|=ci;ri=match(ro,ri,O,I);src_ring+=ri;dst+=ro;print(q,'own ring at',round(to,1),'source ring at',round(ti,1))
tn=I.w[I.T[net]];LN=loops(tn);nk=[l for l in LN if len(l)==14 and P(I,l)[:,2].mean()>114][0];hd=[l for l in loops(O.w[O.T[(O.p[O.T]=='chest').all(1)]]) if len(l)==14 and P(O,l)[:,2].mean()>118][0];nk=match(hd,nk,O,I);src_ring+=nk;dst+=hd
ids=np.unique(tn);loc={k:i for i,k in enumerate(ids)};t=np.vectorize(loc.get)(tn);X0=I.V[I.f[ids]]
# warp: rings land on rings, bones on bones, the ribs below follow the shirt
S1=P(I,src_ring);D1=P(O,dst);b=['spine_03','spine_04','spine_05','clavicle_l','clavicle_r'];S2=np.array([I.H[k] for k in b]);D2=np.array([O.H[k] for k in b])
X=RBFInterpolator(np.r_[S1,S2],np.r_[D1,D2],kernel='thin_plate_spline',smoothing=.3)(X0)
fix=np.array([loc[k] for k in src_ring]);X[fix]=D1
# own surface: the skin that is there, arm and ribs without what lies inside the other, and the shirt from within
def surf(k):
    f=O.T[k];a=O.V[f];n=nz(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]));G=np.array([(i/4,j/4,1-i/4-j/4) for i in range(5) for j in range(5-i)]);pt=np.einsum('gk,fkc->fgc',G,a).reshape(-1,3);return pt,np.repeat(n,len(G),0)
from scipy.spatial import cKDTree
arm=np.isin(O.p[O.T],('arm_l','arm_r')).all(1);sd=np.isin(O.p[O.T],('side','chest')).all(1);pa,na=surf(arm);ps,ns=surf(sd);pt,nt=surf((O.p[O.T]=='tank').all(1));ka,ks,kt=cKDTree(pa),cKDTree(ps),cKDTree(pt)
def inside(x,k,p,n,r):d,i=k.query(x,4);return ((x-p[i[:,0]])*n[i].mean(1)).sum(1)<-.05 if 1 else 0
keep=~(inside(pa,ks,ps,ns,3)&(ks.query(pa)[0]<4));pa,na=pa[keep],na[keep];keep=~(inside(ps,ka,surf(arm)[0],surf(arm)[1],3)&(ka.query(ps)[0]<4));ps,ns=ps[keep],ns[keep];SP=np.r_[pa,ps];SN=np.r_[na,ns];KS=cKDTree(SP)
nb=[set() for _ in ids]
for f in t:
    for a in range(3):nb[f[a]]|={f[(a+1)%3],f[(a+2)%3]}
nb=[np.array(sorted(s)) for s in nb];low=np.isin(np.arange(len(ids)),[loc[k] for l in LN for k in l])&~np.isin(np.arange(len(ids)),fix);free=~np.isin(np.arange(len(ids)),fix)
def normals(X):
    a=X[t];f=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);n=np.zeros_like(X)
    for q in range(3):np.add.at(n,t[:,q],f)
    return nz(n)
Y=X.copy()
for it in range(60):
    N=normals(X);d,i=KS.query(X,6);w=np.exp(-(d/1.0)**2)*((SN[i]*N[:,None]).sum(2)>.25);W=w.sum(1);tg=(SP[i]*w[...,None]).sum(1)/np.maximum(W,1e-9)[:,None];g=np.clip(W/1.2,0,1)*.6;X=X+(tg-X)*(g*free)[:,None]
    L=np.array([X[n].mean(0) for n in nb]);X=X+(L-X)*(.32*free*(~low))[:,None]
    d,i=kt.query(X);dep=((pt[i]-X)*nt[i]).sum(1);k=(d<5)&(dep<.8)&free;X[k]-=nt[i[k]]*np.minimum(.8-dep[k],.8)[:,None]
N=normals(X);d,_=KS.query(X);print('net points',len(ids),'faces',len(t),'to own skin: median %.2f, 90%% %.2f cm'%(np.median(d),np.percentile(d,90)))
a=X[t];e=np.linalg.norm(a-np.roll(a,1,1),axis=2);print('edges',e.min().round(2),np.median(e).round(2),e.max().round(2),'faces turned over',int((( np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]))*N[t].sum(1)).sum(1).__lt__(0).sum()))
# weights: the source net, at the rings exactly those of the own skin
SI=I.f[ids];wi=I.wi[SI].copy();ww=I.ww[SI].copy()
for a,b in zip(fix,dst):k=O.f[b];wi[a]=O.wi[k];ww[a]=O.ww[k]
for a,b in zip(fix,dst):
    k=np.where(O.w==b)[0];k=[x for x in k if O.p[x] in('arm_l','arm_r','head')];N[a]=nz(O.nn[k].astype(float).mean(0)) if k else N[a]
# paint: the drawn collar bones stay where the old chest lay, everything else is clean skin
from scipy.spatial import cKDTree as KD
f=O.T[(O.p[O.T]=='chest').all(1)];G=np.array([(i/6,j/6,1-i/6-j/6) for i in range(7) for j in range(7-i)]);cp=np.einsum('gk,fkc->fgc',G,O.V[f]).reshape(-1,3);cu=np.einsum('gk,fkc->fgc',G,O.uv[f].astype(float)).reshape(-1,2);cd,ci_=KD(cp).query(X);U=cu[ci_];ok=(cd<.75)
qa=np.where((O.p=='arm_l'))[0];A,u=O.ax('l');tt=(O.V[qa]-A)@u;from_=qa[np.abs(tt-16).argmin()];CL=O.uv[from_]
from PIL import Image
IM=np.asarray(Image.open(sys.argv[4]).convert('RGB')).astype(int);col=lambda q:IM[int(q[1]*len(IM))%len(IM),int(q[0]*len(IM))%len(IM)]
base=np.array([156,109,77]);cand=[k for k in qa if 13<(O.V[k]-A)@u<20 and np.abs(col(O.uv[k])-base).max()<8];CL=O.uv[cand[len(cand)//2]];print('clean skin dot',col(CL))
key={};vs=[];tr=[]
for f in t:
    paint=ok[f].all() and max(np.linalg.norm(U[f[a]]-U[f[a-1]]) for a in range(3))<.05;r=[]
    for a in f:
        k=(int(a),bool(paint))
        if k not in key:key[k]=len(vs);vs.append((a,U[a] if paint else CL))
        r.append(key[k])
    tr.append(r)
vi=np.array([a for a,_ in vs]);off=len(O.v);tr=np.array(tr)+off;print('painted faces',sum(1 for f in t if ok[f].all()))
J=O.J;keepf=~rm;n0=J['grp'][0][1]//3;assert not rm[n0:].any();T=np.r_[O.T[:n0][keepf[:n0]],tr,O.T[n0:]];dl=(int(keepf[:n0].sum())+len(tr)-n0)*3;J['grp']=[[a+(dl if k else 0),b+(0 if k else dl),nm] for k,(a,b,nm) in enumerate(J['grp'])]
part=O.p.astype(object).copy();used=np.zeros(off,bool);used[np.unique(T[T<off])]=True;part[~used&np.isin(O.p,('chest','arm_l','arm_r'))]='gone'
J['part']=[str(x) for x in part]+['chest']*len(vs);J['T']=enc(T.astype(np.uint16));J['v']=enc(np.r_[O.v,X[vi].astype(np.float32)]);J['nn']=enc(np.r_[O.nn,N[vi].astype(np.float32)]);J['uv']=enc(np.r_[O.uv,np.array([u for _,u in vs],np.float32)]);J['src']=enc(np.r_[O.src,(vi+O.src.max()+1).astype(np.int32)]);J['wi']=enc(np.r_[O.wi,wi[vi]]);J['ww']=enc(np.r_[O.ww,ww[vi]]);J['n']=off+len(vs)
json.dump(J,open(sys.argv[3],'w'));print('taken out',int(rm.sum()),'put in',len(tr))
