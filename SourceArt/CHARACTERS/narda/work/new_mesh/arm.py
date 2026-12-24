# new arms and hands: the free CC0 child body, moved bone by bone onto her joints. Writes arm.npz (quads, weights on her bones)
import numpy as np,json
D='../ready/';N=json.load(open(D+'narda.json'));names=N['names'];H=dict(zip(names,np.array(N['H'],float)));ix={b:i for i,b in enumerate(names)}
K=np.load('mh.npz',allow_pickle=True);kn=[str(x) for x in K['names']];KV,KW,KF=K['V'],K['W'],K['Fa'];kh=dict(zip(kn,K['H']));kt=dict(zip(kn,K['T']))
nz=lambda v:v/np.linalg.norm(v);sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
def fr(d,n):
    d=nz(d);n=nz(n-d*(n@d));return np.c_[d,n,np.cross(d,n)]
fing=['thumb','index','middle','ring','pinky'];out={}
def build(q):
    bs=['upperarm_'+q,'lowerarm_'+q,'hand_'+q]+[f'{f}_0{k}_{q}' for f in fing for k in(1,2,3)];jj=[kn.index(b) for b in bs]
    w=KW[:,jj];tot=w.sum(1);keep=tot>.5
    a=kh['upperarm_'+q];e=kh['lowerarm_'+q];u=(KV-a)@nz(e-a)/np.linalg.norm(e-a);s=1 if q=='l' else -1
    keep&=(KV[:,0]*s>0)&((u>.12)|(w[:,1:].sum(1)>.3))
    F=[f for f in KF if keep[f].all()];vs=np.unique(np.concatenate(F));m=np.full(len(KV),-1);m[vs]=np.arange(len(vs));F=np.array([m[f] for f in F]);X=KV[vs];W=w[vs]/w[vs].sum(1)[:,None]
    def nxt(A,b,tail=None):
        f=b[:-4] if b[-3].isdigit() or True else b
        if b.startswith('upperarm'):return A['lowerarm_'+q]
        if b.startswith('lowerarm'):return A['hand_'+q]
        if b.startswith('hand'):return A['middle_01_'+q]
        k=int(b.split('_')[1]);p=b.split('_')[0]
        if k<3:return A[f'{p}_0{k+1}_{q}']
        return A[b]+nz(A[b]-A[f'{p}_02_{q}'])*np.linalg.norm(A[b]-A[f'{p}_02_{q}'])
    # palm normals and the bend plane of the elbow
    def pn(A):return nz(np.cross(A['index_01_'+q]-A['pinky_01_'+q],A['middle_01_'+q]-A['hand_'+q]))*s
    def el(A):
        c=np.cross(A['lowerarm_'+q]-A['upperarm_'+q],A['hand_'+q]-A['lowerarm_'+q]);return nz(c)
    T={}
    for b in bs:
        ka,kb=kh[b],nxt(kh,b);na,nb=H[b],nxt(H,b)
        if b.startswith(('upper','lower')):
            # both rest poses bend the elbow forward: the side axis of the body lies in the same place
            kn_,nn_=np.array([0,-1.,0]),np.array([0,-1.,0])
        else:kn_,nn_=pn(kh),pn(H)
        A,B=fr(kb-ka,kn_),fr(nb-na,nn_);L=np.linalg.norm(nb-na)/np.linalg.norm(kb-ka);T[b]=(ka,na,A,B,L)
    size=149.6/126.8
    c={}
    for b in bs:
        ka,na,A,B,L=T[b];g=size*(1.0 if b.startswith(('upper','lower')) else .98);l=(X-ka)@A;l=l*np.array([L,g,g]);c[b]=na+l@B.T
    Y=sum(W[:,k:k+1]*c[b] for k,b in enumerate(bs));print(q,'points',len(Y),'quads',len(F),'stretch',{b[:9]:round(T[b][4]/size,2) for b in bs})
    return Y,F,W,bs
for q in'lr':
    Y,F,W,bs=build(q);out.update({'V'+q:Y,'F'+q:F,'W'+q:W,'B'+q:np.array(bs)})
np.savez('armh.npz',**out)
