# the scalp: goes on from the open edge of the face skin and the back of the neck, up under the hair. Quads only, one closed ring at the skin
import numpy as np,collections,pickle
from scipy.spatial import cKDTree
from hairlocksp import CH
def scalp(H,wi,ww,rows=8,gap=.45):
    V,F=H['V'],H['F'];E=collections.Counter()
    D={}
    for f in F:
        f=f[f>=0]
        for a,b in zip(f,np.roll(f,-1)):E[tuple(sorted((int(a),int(b))))]+=1;D[(int(a),int(b))]=1
    nx=collections.defaultdict(list)
    for (a,b) in D:
        if E[tuple(sorted((a,b)))]==1:nx[b].append(a)            # against the skin, so the new faces look the same way
    best=[];seen=set()
    for s in list(nx):
        if s in seen:continue
        l=[s];seen.add(s)
        while nx[l[-1]] and nx[l[-1]][0]not in seen:l.append(nx[l[-1]][0]);seen.add(l[-1])
        if V[l,2].min()>125 and len(l)>len(best) and np.ptp(V[l,1])>10:best=l
    L=np.array(best);n=len(L);P=V[L];Z=np.load('hairq.npz');cv=Z['V'][:int(Z['cv'])];d=cv-CH;cr=np.linalg.norm(d,axis=1);t=cKDTree(d/cr[:,None])
    d0=P-CH;r0=np.linalg.norm(d0,axis=1);u0=d0/r0[:,None];ph=np.arctan2(u0[:,1],u0[:,0]);e0=np.arcsin(u0[:,2]);R=[P]
    # smooth the ring on the way up: angles even out, so the faces keep an even size
    pu=np.unwrap(ph);sg=np.sign(pu[-1]-pu[0]);ev=pu.copy();el=e0.copy()
    for k in range(1,rows+1):
        q=k/rows
        for _ in range(3):
            ev_=np.r_[ev[-1]-sg*2*np.pi,ev,ev[0]+sg*2*np.pi];ev=.5*ev+.25*(ev_[2:]+ev_[:-2]);el=.5*el+.25*(np.roll(el,1)+np.roll(el,-1))
        e=el+(np.radians(66)-el)*q;u=np.c_[np.cos(e)*np.cos(ev),np.cos(e)*np.sin(ev),np.sin(e)];dd,i=t.query(u,k=6);w=1/(dd+.02);rc=(cr[i]*w).sum(1)/w.sum(1)-gap;b=min(1,q*2.2);R.append(CH+u*(np.minimum(r0,rc+.6)*(1-b)+rc*b)[:,None])
    X=np.concatenate(R);j=np.arange(n);Q=np.concatenate([np.c_[k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j] for k in range(rows)]);wi_=np.tile(wi[L],(rows+1,1));ww_=np.tile(ww[L],(rows+1,1));lk=np.repeat(np.arange(rows+1),n);W=np.where(lk[:,None]>=2,0,1)
    U=np.stack([np.stack([np.tile(np.r_[j]+o,rows)*1.1,np.repeat(np.arange(rows),n)*1.4+s*1.4],-1) for o,s in((0,0),(1,0),(1,1),(0,1))],1)
    return X,Q,wi_,ww_,U,n
if __name__=='__main__':
    P=pickle.load(open('parts.pkl','rb'))['P']['head'];X,Q,_,_,U,n=scalp(np.load('head.npz',allow_pickle=True),P[2],P[3]);print('ring',n,'faces',len(Q),X.min(0).round(1),X.max(0).round(1));pickle.dump(dict(P=dict(scalp=(X,Q,None,None))),open('sc.pkl','wb'))
