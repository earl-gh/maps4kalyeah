"""how deep hair and items go into the things near them, over the whole take. python3 wcheck.py DUMP hero
For every point: the nearest place on the other thing, its outer side, the depth now against the depth at rest. Only what gets deeper than at rest counts"""
import sys,json,base64,numpy as np
from scipy.spatial import cKDTree
D,h=sys.argv[1:3];MX=int(sys.argv[3]) if len(sys.argv)>3 else 60
M={m['f']:m for m in json.load(open(D+'/meta.json'))}[h];T=np.frombuffer(base64.b64decode(M['T']),np.uint32).reshape(-1,3).astype(int);V=np.frombuffer(base64.b64decode(M['V']),np.float32).reshape(-1,3).astype(float);pt=np.array(M['part'],object);ix=np.array(M['ix']);inv=np.full(M['n'],-1);inv[ix]=np.arange(len(ix));G=np.zeros(len(T),object)
for a,c,n in M['grp']:
    if a>=0:G[a//3:(a+c)//3]=n
F=[];X=[]
for k in range(4):
    try:f=json.load(open(f'{D}/fr_{k}.json'))
    except FileNotFoundError:continue
    x=np.fromfile(f'{D}/{h}_{k}.bin',np.int16).reshape(-1,len(ix),3);F+=f;X.append(x[:len(f)])
X=np.concatenate(X);st=max(1,len(F)//MX);F=F[::st];X=X[::st]
tp=pt[T[:,0]];S0=lambda m:T[m&(inv[T]>=0).all(1)]
PAIR=dict(narda=[('hair',['shirt']),('hair',['arm_l','arm_r']),('hair',['head']),('hair',['band']),('hair',['cord','stone']),('hair',['sling']),('cord',['shirt']),('stone',['shirt']),('cord',['head']),('hair',['glasses'])],
 jumong=[('hair',['towelskin']),('towelskin',['tank']),('towelskin',['arm_l','arm_r','head']),('wrist',['arm_l']),('bracelets',['arm_r']),('hair',['tank']),('hair',['band']),('hair',['head']),('band',['head']),('hair',['arm_l','arm_r']),('hair',['chest']),('hair',['sling'])],
 inggo=[('hair',['tank']),('hair',['chest']),('hair',['head']),('hair',['arm_l','arm_r']),('ribbon',['hair']),('hair',['ribbon']),('hair',['sling'])])[h]
def surf(t,P):a=P[t];n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);l=np.linalg.norm(n,axis=1);k=l>1e-6;a,n,l=a[k],n[k],l[k];return a,n/l[:,None],l/2,k
def depth(q,t,P,bc,own,cap=3.):
    """depth under the surface: over the nearest samples, the least one wins, so an edge does not count"""
    A=P[t];n=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9;s=np.einsum('ij,ijk->ik',bc,A[own]);d,i=cKDTree(s).query(q,k=6,distance_upper_bound=cap);ok=np.isfinite(d);i=np.where(ok,i,0);v=((q[:,None]-s[i])*n[own[i]]).sum(-1);v=np.where(ok,v,9.);return v.max(1),d[:,0]
r=np.random.default_rng(1);print(h,len(F),'pictures of the take',F[0],'..',F[-1])
for a,b in PAIR:
    q=np.where((pt==a)&(inv>=0))[0]
    if b==['sling']:t=S0(G=='sling')
    else:t=S0(np.isin(tp,b)&(G!='sling'))
    if not len(t) or not len(q):print(a,b,'nothing');continue
    if len(q)>6000:q=r.choice(q,6000,replace=False)
    A=V[t];ar=np.linalg.norm(np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]),axis=1)+1e-9;own=np.r_[np.arange(len(t)),r.choice(len(t),20000,p=ar/ar.sum())];bc=r.dirichlet((1,1,1),len(own))
    v0,d0=depth(V[q],t,V,bc,own);bad=[];wr=np.zeros(len(q));cnt=np.zeros(len(q))
    for f,x in zip(F,X):
        P=np.zeros((M['n'],3));P[ix]=x/100.;v,dd=depth(P[q],t,P,bc,own);e=np.where((v<-.12)&(dd<2.5),-(v-np.minimum(v0,0)),0);e[e<.12]=0;bad.append((e.max(),(e>.25).mean(),f));wr=np.maximum(wr,e);cnt+=e>.25
    B=np.array(bad);o=np.argsort(-B[:,1])[:4];w=np.argsort(-cnt)[:4]
    print(f"{a:7s} in {'+'.join(b):12s} pictures with over 1% of points deeper than 0.25 cm: {(B[:,1]>.01).sum():3d}/{len(B)}  worst depth {B[:,0].max():.2f}  worst share {B[:,1].max()*100:.1f}%  at {[int(F[k]) for k in o]}  rest inside {(v0<-.12).mean()*100:.0f}%  where {[V[q[k]].round(0).astype(int).tolist() for k in w if cnt[k]]}")
