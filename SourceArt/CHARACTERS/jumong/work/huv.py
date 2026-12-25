# big clean charts for a loose mesh: grow by direction, flatten with least angle error, split what folds over, pack on a skyline
import numpy as np,heapq,collections
import scipy.sparse as sp
from scipy.sparse.linalg import splu
nz=lambda a:a/(np.linalg.norm(a,axis=-1,keepdims=True)+1e-12)
def lscm(V,T):
    u,t=np.unique(T,return_inverse=True);t=t.reshape(-1,3);P=V[u];n=len(u);a,b,c=P[t[:,0]],P[t[:,1]],P[t[:,2]];x=nz(b-a);nn=nz(np.cross(b-a,c-a));y=np.cross(nn,x);x2=((b-a)*x).sum(1);x3=((c-a)*x).sum(1);y3=((c-a)*y).sum(1);A2=np.sqrt(np.maximum(x2*y3,1e-9));m=len(t)
    W=[((x3-x2)/A2,y3/A2),(-x3/A2,-y3/A2),(x2/A2,0*x2)];r=np.arange(m);R=[];C=[];D=[]
    for k,(re,im) in enumerate(W):
        for rr,cc,d in((r,t[:,k],re),(r,t[:,k]+n,-im),(r+m,t[:,k],im),(r+m,t[:,k]+n,re)):R.append(rr);C.append(cc);D.append(d)
    M=sp.csr_matrix((np.concatenate(D),(np.concatenate(R),np.concatenate(C))),(2*m,2*n));p=P.mean(0);i=((P-p)**2).sum(1).argmax();j=((P-P[i])**2).sum(1).argmax();d=np.linalg.norm(P[i]-P[j]);fx=np.array([i,j,i+n,j+n]);val=np.array([0,d,0,0.]);fr=np.setdiff1d(np.arange(2*n),fx);Mf=M[:,fr];s=np.zeros(2*n);s[fx]=val;b_=-(M[:,fx]@val);s[fr]=splu((Mf.T@Mf+1e-9*sp.eye(len(fr))).tocsc()).solve(Mf.T@b_);U=np.c_[s[:n],s[n:]]
    q=U[t];ar=((q[:,1,0]-q[:,0,0])*(q[:,2,1]-q[:,0,1])-(q[:,2,0]-q[:,0,0])*(q[:,1,1]-q[:,0,1]))/2;a3=np.linalg.norm(np.cross(b-a,c-a),axis=1)/2;U*=np.sqrt(a3.sum()/max(abs(ar.sum()),1e-9));q=U[t];ar=((q[:,1,0]-q[:,0,0])*(q[:,2,1]-q[:,0,1])-(q[:,2,0]-q[:,0,0])*(q[:,1,1]-q[:,0,1]))/2
    if ar.sum()<0:U[:,0]*=-1;ar=-ar
    return u,t,U,ar,a3
def overlap(U,t,h=.35):
    """share of the chart that lies on itself"""
    lo=U.min(0);q=(U[t]-lo)/h;c=collections.Counter();
    for tri in q:
        x0,y0=np.floor(tri.min(0)).astype(int);x1,y1=np.ceil(tri.max(0)).astype(int);X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1));a,b,d=tri;D=(b[0]-a[0])*(d[1]-a[1])-(d[0]-a[0])*(b[1]-a[1])
        if abs(D)<1e-9:continue
        v=((X-a[0])*(d[1]-a[1])-(d[0]-a[0])*(Y-a[1]))/D;w=((b[0]-a[0])*(Y-a[1])-(X-a[0])*(b[1]-a[1]))/D;m=(v>1e-4)&(w>1e-4)&(v+w<1-1e-4)
        for k in zip(X[m],Y[m]):c[k]+=1
    n=len(c);return sum(1 for x in c.values() if x>1)/max(n,1)
JOIN=60
def unwrap(V,faces,size=1024,pad=4,ang=70,seeds=None):
    """faces: quads with -1. returns uv per face corner"""
    F=faces;q=F[:,3]>=0;nf=len(F);fn=np.zeros((nf,3));fn+=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);fn[q]+=np.cross(V[F[q,2]]-V[F[q,0]],V[F[q,3]]-V[F[q,0]]);ar=np.linalg.norm(fn,axis=1)/2;fn=nz(fn);ed=collections.defaultdict(list)
    for i,f in enumerate(F):
        f=[v for v in f if v>=0]
        for a,b in zip(f,f[1:]+f[:1]):ed[(min(a,b),max(a,b))].append(i)
    nb=[[] for _ in range(nf)]
    for l in ed.values():
        if len(l)==2:nb[l[0]].append(l[1]);nb[l[1]].append(l[0])
    A=sp.csr_matrix((np.ones(sum(map(len,nb))),(np.repeat(np.arange(nf),[len(x) for x in nb]),np.concatenate([x for x in nb if x]).astype(int))),(nf,nf));sm_=fn.copy()
    for _ in range(4):sm_=nz(sm_*1.+A@sm_)
    done=np.full(nf,-1);ch=[]
    def grow(pool,ang):
        lim=np.cos(np.radians(ang));pool=set(pool);out=[]
        while pool:
            s=max(pool,key=lambda i:ar[i]*(1+len(nb[i])));mean=sm_[s].copy();cur={s};hp=[(0,s)];pool.discard(s);cur=[]
            while hp:
                c,i=heapq.heappop(hp);
                if c and mean@sm_[i]/np.linalg.norm(mean)<lim:pool.add(i);continue
                cur.append(i);mean=mean+sm_[i]*ar[i]*.3
                for j in nb[i]:
                    if j in pool:pool.discard(j);heapq.heappush(hp,(1.001-sm_[i]@sm_[j]*.5-mean@sm_[j]/np.linalg.norm(mean)*.5+1e-6,j))
            out.append(cur)
        return out
    def merge(cs):      # crumbs join the neighbour with the longest common border
        own=np.full(nf,-1)
        for k,c in enumerate(cs):own[c]=k
        cs=[list(c) for c in cs]
        for k in sorted(range(len(cs)),key=lambda k:len(cs[k])):
            if 0<len(cs[k])<14:
                cnt=collections.Counter(own[j] for i in cs[k] for j in nb[i] if own[j]!=k and own[j]>=0)
                if cnt:m=cnt.most_common(1)[0][0];cs[m]+=cs[k];own[cs[k]]=m;cs[k]=[]
        return[c for c in cs if c]
    st=[(c,ang) for c in merge(grow(range(nf),ang))];res=[]
    while st:
        c,a=st.pop();c=np.array(c);f=F[c];qq=f[:,3]>=0;t=np.r_[f[:,:3],f[qq][:,[0,2,3]]]
        try:u,tt,U,au,a3=lscm(V,t);bad=a3[au<=0].sum()/a3.sum();st_=np.sqrt(np.clip(au,1e-9,None)/np.maximum(a3,1e-9));ov=overlap(U,tt) if bad<.03 else 1;w=a3>1e-3;big=np.percentile(st_[w],95)/np.percentile(st_[w],5)
        except Exception as e:bad=ov=big=9
        if len(c)>6 and a>12 and (bad>.015 or ov>.03 or big>4.2):
            pc=grow(list(c),a*.72);pc=pc if len(pc)>1 else grow(list(c),a*.5);st+=[(p,a*.72) for p in pc]
        else:
            # turn to the smallest box
            b=None
            for g in np.radians(np.arange(0,90,3)):r=np.array([[np.cos(g),-np.sin(g)],[np.sin(g),np.cos(g)]]);W=U@r.T;e=np.ptp(W,0);b=(e[0]*e[1],W-W.min(0)) if b is None or e[0]*e[1]<b[0] else b
            res.append((c,u,b[1]))
    # small charts join a neighbour as long as the joined chart still lies flat
    own=np.full(nf,-1);cs={k:list(r[0]) for k,r in enumerate(res)};box={k:(r[1],r[2]) for k,r in enumerate(res)}
    for k,c in cs.items():own[c]=k
    tri=lambda c:(lambda f:np.r_[f[:,:3],f[f[:,3]>=0][:,[0,2,3]]])(F[np.array(c)]);go=True;no=set()
    while go:
        go=False
        for k in sorted(cs,key=lambda k:len(cs[k])):
            if k not in cs or len(cs[k])>JOIN:continue
            cnt=collections.Counter(own[j] for i in cs[k] for j in nb[i] if own[j]!=k)
            for m,_ in cnt.most_common(4):
                key_=(k,m,len(cs[k]),len(cs[m]))
                if key_ in no:continue
                no.add(key_);c=cs[k]+cs[m]
                try:u,tt,U,au,a3=lscm(V,tri(c));w=a3>1e-3;st_=np.sqrt(np.clip(au,1e-9,None)/np.maximum(a3,1e-9));ok=a3[au<=0].sum()/a3.sum()<.012 and np.percentile(st_[w],96)/np.percentile(st_[w],4)<4.0 and overlap(U,tt)<.02
                except Exception:ok=False
                if ok:
                    b=None
                    for g in np.radians(np.arange(0,90,3)):r=np.array([[np.cos(g),-np.sin(g)],[np.sin(g),np.cos(g)]]);W=U@r.T;e=np.ptp(W,0);b=(e[0]*e[1],W-W.min(0)) if b is None or e[0]*e[1]<b[0] else b
                    cs[m]=c;own[c]=m;box[m]=(u,b[1]);del cs[k];go=True;break
    res=[(np.array(cs[k]),*box[k]) for k in cs]
    boxes=[np.ptp(r[2],0) for r in res];N=512
    def pack(s):
        sky=np.zeros(N);o={};p=pad/size
        for b in sorted(range(len(boxes)),key=lambda i:-max(boxes[i])):
            best=None
            for rot in(0,1):
                w,g=(boxes[b]*s+p)[::1-2*rot];k=max(1,int(np.ceil(w*N)))
                if k>N:continue
                m=np.lib.stride_tricks.sliding_window_view(sky,k).max(1);x=int(np.argmin(m+np.arange(len(m))*1e-7));y=m[x]
                if y+g<=1 and (best is None or y+g<best[0]):best=(y+g,x,y,k,rot)
            if best is None:return None
            t,x,y,k,rot=best;sky[x:x+k]=t;o[b]=(x/N+p/2,y+p/2,rot)
        return o
    lo,hi=1e-4,.2
    for _ in range(22):
        m=(lo+hi)/2
        if pack(m):lo=m
        else:hi=m
    P=pack(lo);UV=np.zeros((nf,4,2));tot=0
    for b,(c,u,W) in enumerate(res):
        x,y,rot=P[b];W=W*lo;W=np.c_[boxes[b][1]*lo-W[:,1],W[:,0]] if rot else W;f=F[c];ix=np.searchsorted(u,np.where(f>=0,f,f[:,:1]));UV[c]=W[ix]+[x,y]
    return UV,len(res),lo*size,ar.sum()*lo*lo
if __name__=='__main__':
    z=np.load('hairq.npz');UV,n,d,u=unwrap(z['V'],z['Q']);import pickle;print('charts',n,'dots a cm',round(d,1),'filled',round(u,2))
