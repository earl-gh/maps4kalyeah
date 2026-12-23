import numpy as np,heapq,collections
def loop(V,F,P,n,c,lam=3.,rad=.09,only=None):
    """closed line of mesh edges once around the axis n at c, as close as possible to the plane through P"""
    n=n/np.linalg.norm(n);G=collections.defaultdict(set)
    for f in F:
        for i in range(len(f)):a,b=f[i],f[(i+1)%len(f)];G[a].add(b);G[b].add(a)
    u=np.cross(n,[.31,.2,.93]);u/=np.linalg.norm(u);w=np.cross(n,u);h=(V-P)@n;q=V-c;th=np.arctan2(q@w,q@u);ok=lambda i:abs(h[i])<rad and np.linalg.norm(V[i]-P)<.12 and (only is None or i in only)
    S=[i for i in G if ok(i)];cut=[i for i in S if abs(th[i])>2.4 and abs(h[i])<rad*.6];best=(1e9,None)
    for s in cut:
        D={(s,0):0.};H=[(0.,s,0)];pr={};goal=None
        while H:
            k,i,x=heapq.heappop(H)
            if k>D.get((i,x),1e9) or k>best[0]:continue
            if i==s and abs(x)==1:goal=(i,x);break
            for j in G[i]:
                if not ok(j):continue
                dt=th[j]-th[i];y=x+(1 if dt<-np.pi else -1 if dt>np.pi else 0)
                if abs(y)>1:continue
                m=k+np.linalg.norm(V[i]-V[j])*(.3+lam*(abs(h[i])+abs(h[j]))/.02)
                if m<D.get((j,y),1e9):D[(j,y)]=m;pr[(j,y)]=(i,x);heapq.heappush(H,(m,j,y))
        if goal and D[goal]<best[0]:
            p=[goal]
            while p[-1]!=(s,0):p.append(pr[p[-1]])
            best=(D[goal],[a for a,_ in p[1:]])
    return best[1],(h[best[1]] if best[1] else None)
def cutoff(F,ring,seed_v):
    """faces on the side of the ring that holds the vertex seed_v"""
    R={frozenset((ring[i],ring[(i+1)%len(ring)])) for i in range(len(ring))};E=collections.defaultdict(list)
    for k,f in enumerate(F):
        for i in range(len(f)):E[frozenset((f[i],f[(i+1)%len(f)]))].append(k)
    st=[k for k,f in enumerate(F) if seed_v in f];s=set(st)
    while st:
        k=st.pop();f=F[k]
        for i in range(len(f)):
            e=frozenset((f[i],f[(i+1)%len(f)]))
            if e in R:continue
            for j in E[e]:
                if j not in s:s.add(j);st.append(j)
    return s
def closest(X,V,T):
    """closest point on triangles for every x, plain numpy"""
    A,B,C=V[T[:,0]],V[T[:,1]],V[T[:,2]];out=np.zeros_like(X)
    for i,p in enumerate(X):
        ab,ac,ap=B-A,C-A,p-A;d1=(ab*ap).sum(1);d2=(ac*ap).sum(1);bp=p-B;d3=(ab*bp).sum(1);d4=(ac*bp).sum(1);cp=p-C;d5=(ab*cp).sum(1);d6=(ac*cp).sum(1)
        va=d3*d6-d5*d4;vb=d5*d2-d1*d6;vc=d1*d4-d3*d2;s=va+vb+vc;s=np.where(abs(s)<1e-20,1e-20,s);v,w=vb/s,vc/s;Q=A+ab*v[:,None]+ac*w[:,None];ins=(va>=0)&(vb>=0)&(vc>=0)
        def seg(a,b):t=np.clip(((p-a)*(b-a)).sum(1)/np.maximum(((b-a)**2).sum(1),1e-20),0,1);return a+(b-a)*t[:,None]
        K=np.stack([seg(A,B),seg(B,C),seg(C,A)]);d=((K-p)**2).sum(2);j=d.argmin(0);K=K[j,np.arange(len(T))];Q=np.where(ins[:,None],Q,K);out[i]=Q[((Q-p)**2).sum(1).argmin()]
    return out
