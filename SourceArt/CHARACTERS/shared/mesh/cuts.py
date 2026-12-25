# where the skin of the hero is cut for the picture sheet: few pieces, cuts where a tailor cuts. Writes labels and extra cut edges
import collections
import heapq
from geo import *
from qk import edges
z=np.load('base.npz');nm=[str(x) for x in z['parts']];V=z['V'];F=z['F'];FP=z['FP'];CL=np.zeros(len(F),int);tag=z['htag'];h0=np.where(z['VP']==nm.index('head'))[0][0];SEAM=[]
I=lambda p:np.where(FP==nm.index(p))[0];cen=np.array([V[[i for i in t if i>=0]].mean(0) for t in F]);NN=nz(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]))
def path(fs,way,w=3.):
    # line of edges through way points, close to the straight line between them
    g=collections.defaultdict(list);E=edges(F[fs]);u=np.array(sorted({a for e in E for a in e}));way=[np.array(p,float) for p in way];o=[]
    for a,b in zip(way,way[1:]):
        s,t=u[np.linalg.norm(V[u]-a,axis=1).argmin()],u[np.linalg.norm(V[u]-b,axis=1).argmin()];d=nz(b-a);off=lambda p:np.linalg.norm((p-a)-d*((p-a)@d));g={}
        for (x,y) in E:l=np.linalg.norm(V[x]-V[y])*(1+w*off((V[x]+V[y])/2));g.setdefault(x,[]).append((y,l));g.setdefault(y,[]).append((x,l))
        D={s:0};P={};h=[(0,s)]
        while h:
            c,x=heapq.heappop(h)
            if x==t:break
            for y,l in g[x]:
                if c+l<D.get(y,1e9):D[y]=c+l;P[y]=x;heapq.heappush(h,(c+l,y))
        if t not in P:t=min(P,key=lambda q:np.linalg.norm(V[q]-b));print('cut ends early',V[t].round(1),'wanted',b.round(1))
        x=t
        while x!=s:o.append((min(x,P[x]),max(x,P[x])));x=P[x]
    SEAM.extend(o);return o
import collections
def adj(fs):
    A=[[] for _ in fs]
    for l in edges(F[fs]).values():
        for a in l:
            for b in l:
                if a!=b:A[a].append(b)
    return A
def tidy(fs,lab,it=6):
    A=adj(fs)
    for _ in range(it):
        n=lab.copy()
        for i,a in enumerate(A):
            if a:
                v,c=np.unique(lab[a],return_counts=True)
                if c.max()>len(a)/2:n[i]=v[c.argmax()]
        lab=n
    return lab
def grow(fs,k,al=.05,it=25,seed=1,S=None):
    # pieces that are as flat as possible and hang together
    A=adj(fs);N=NN[fs];C=cen[fs];ar=np.linalg.norm(np.cross(V[F[fs][:,1]]-V[F[fs][:,0]],V[F[fs][:,2]]-V[F[fs][:,0]]),axis=1);S0=S
    if S is None:S=[int(np.random.default_rng(seed).integers(len(fs)))]
    for _ in range(k-1 if S0 is None else 0):d=np.min([np.linalg.norm(C-C[s],axis=1)*(1.2-(N@N[s])) for s in S],0);S.append(int(d.argmax()))
    for _ in range(it):
        L=np.full(len(fs),-1);pn=[N[s].copy() for s in S];h=[]
        for j,s in enumerate(S):heapq.heappush(h,(0,s,j))
        ct=[C[s] for s in S]
        while h:
            c,i,j=heapq.heappop(h)
            if L[i]>=0:continue
            L[i]=j
            for b in A[i]:
                if L[b]<0:heapq.heappush(h,(1-N[b]@pj[j] +al*np.linalg.norm(C[b]-ct[j]) if _ else (1-N[b]@pn[j])+al*np.linalg.norm(C[b]-ct[j]),b,j))
        pj=[nz((N[L==j]*ar[L==j][:,None]).sum(0)) for j in range(k)];S=[]
        for j in range(k):
            q=np.where(L==j)[0];S.append(int(q[(1-N[q]@pj[j]+.02*np.linalg.norm(C[q]-C[q].mean(0),axis=1)).argmin()]))
    return tidy(fs,L,3)
# skirt: four pieces along the columns
n=76;i=I('skirt');CL[i]=((np.arange(len(i))%n+10)%n)//19
# legs
i=I('leg');c=cen[i];sd=np.where(c[:,0]>.2,0,1);lv=np.where(c[:,2]>42.585,0,np.where(c[:,2]>13.45,1,2));CL[i]=sd+2*lv
for s,q in((1,'l'),(-1,'r')):
    f=i[(CL[i]==(0 if s>0 else 1))];p=V[np.unique(F[f][F[f]>=0])];lo=p[p[:,2]<42.75];a=lo[(-lo[:,0]*s).argmax()];path(f,[[.3,1.0,63.3],a])
    f=i[(CL[i]==(2 if s>0 else 3))];u=np.unique(F[f][F[f]>=0]);p=V[u];hi=p[p[:,2]>42.3];lo=p[p[:,2]<14.2];path(f,[hi[(-hi[:,0]*s).argmax()],lo[(-lo[:,0]*s).argmax()]],1.)
    f=i[(CL[i]==(4 if s>0 else 5))];u=np.unique(F[f][F[f]>=0]);p=V[u];hi=p[p[:,2]>13.2];lo=p[p[:,2]<2.6];a=hi[hi[:,1].argmax()];b=lo[(lo[:,1]).argmax()];path(f,[a,b],1.)
# head: eyes, ears, face with one cut down the neck
i=I('head');c=cen[i];tg=np.array([tag[F[x][0]-h0] for x in i]);lab=np.zeros(len(i),int)
ea=(np.abs(c[:,0])>8.75)&(c[:,1]>-2.2)&(c[:,2]>126.3)&(c[:,2]<138.6);lab[ea&(c[:,0]>0)]=3;lab[ea&(c[:,0]<0)]=4;lab=tidy(i,lab,5);lab[[t.startswith("('balll") for t in tg]]=1;lab[[t.startswith("('ballr") for t in tg]]=2;CL[i]=lab
nk=lab==0;nk&=(c[:,2]<118.9+(c[:,1]+7)*.60)&(np.abs(c[:,0])<7.6)|(c[:,1]>2.6)&(np.abs(c[:,0])<9.4);lab[nk]=5;lab=tidy(i,lab,4);CL[i]=lab
f=i[lab==5];u=np.unique(F[f][F[f]>=0]);p=V[u];k=(np.abs(p[:,0])<2.5)&(p[:,1]>1.5);q=p[k];path(f,[q[q[:,2].argmin()],q[q[:,2].argmax()]],1.);print('faces of the neck',(lab==5).sum())
# shirt: front, back, two sleeves with the cut under the arm
i=I('shirt');c=cen[i];lab=np.where((np.abs(c[:,0])>15.2)&(c[:,2]>90)|(np.abs(c[:,0])>13.4)&(c[:,2]>92)&(np.abs(c[:,0])*.77+(112-c[:,2])*.64>15.8),np.where(c[:,0]>0,2,3),np.where(c[:,1]<.6,0,1));lab=tidy(i,lab,4);CL[i]=lab
H=dict(zip([str(x) for x in z['names']],z['H']))
for s,q in((1,'l'),(-1,'r')):
    f=i[lab==(2 if s>0 else 3)];u=np.unique(F[f][F[f]>=0]);p=V[u];A_,E_=H['upperarm_'+q],H['lowerarm_'+q];d=nz(E_-A_);t=(p-A_)@d;r=p-A_-np.outer(t,d);un=nz(np.array([0,0,-1.])-d*(-d[2]));an=(nz(r)@un);k=np.where(an>.75)[0]
    path(f,[p[k[t[k].argmin()]],p[k[t[k].argmax()]]],1.)
i=I('hair');arH=np.linalg.norm(np.cross(V[F[i][:,1]]-V[F[i][:,0]],V[F[i][:,2]]-V[F[i][:,0]]),axis=1)
def score(L):
    o=0;N=NN[i]
    for j in np.unique(L):k=L==j;m=nz((N[k]*arH[k][:,None]).sum(0));o+=(arH[k]*np.clip(.35-N[k]@m,0,None)).sum()
    return o/arH.sum()
HK=22
def job(a):
    # start with few pieces, then again and again open the piece that is worst to lay flat
    L=grow(i,6,a[1],12,a[0]);N=NN[i];C=cen[i]
    while len(np.unique(L))<HK:
        w=[];S=[]
        for j in np.unique(L):
            q=np.where(L==j)[0];m=nz((N[q]*arH[q][:,None]).sum(0));e=np.clip(.45-N[q]@m,0,None);w.append(((e*arH[q]).sum()+.0*len(q),j,q[e.argmax()]));S.append(int(q[(1-N[q]@m+.02*np.linalg.norm(C[q]-C[q].mean(0),axis=1)).argmin()]))
        w.sort(reverse=True);S.append(int(w[0][2]));n0=len(np.unique(L));L=grow(i,len(S),a[1],7,0,S)
        if len(np.unique(L))<=n0:a=(a[0]+1,a[1]*.8);S.append(int(w[1][2]));L=grow(i,len(S),a[1],7,0,S)
        if a[0]>12:break
    return score(L),len(np.unique(L)),L
if __name__=='__main__':
    from multiprocessing import Pool
    with Pool(4) as po:R=po.map(job,[(s_,al) for s_ in range(4) for al in(.03,.06)])
    R.sort(key=lambda t:t[0]);print('hair charts, worst sides',[(round(float(r[0]),4),r[1]) for r in R]);CL[i]=R[0][2]
i=I('band');CL[i]=0
i=I('strap');sd=cen[i][:,0]>0
for s in(0,1):f=i[sd==bool(s)];CL[f]=grow(f,2,.05)+3*s
for q in'lr':
    i=I('arm_'+q);CL[i]=z['CL'][i];i=I('sole_'+q);CL[i]=np.where(NN[i][:,2]<-.8,1,0)
def whole(fs,small=9):
    # scraps join the neighbour with the longest common border
    for _ in range(4):
        lab=CL[fs];g=list(range(len(fs)))
        def fd(a):
            while g[a]!=a:g[a]=g[g[a]];a=g[a]
            return a
        E=edges(F[fs])
        for l in E.values():
            if len(l)==2 and lab[l[0]]==lab[l[1]]:g[fd(l[0])]=fd(l[1])
        P=np.array([fd(a) for a in range(len(fs))]);sz=np.bincount(P,minlength=len(fs));bo=collections.defaultdict(lambda:collections.defaultdict(float));main={}
        for L in np.unique(lab):q=np.unique(P[lab==L]);main[L]=q[sz[q].argmax()]
        for (a,b),l in E.items():
            if len(l)==2 and P[l[0]]!=P[l[1]]:
                w=np.linalg.norm(V[a]-V[b]);bo[P[l[0]]][P[l[1]]]+=w;bo[P[l[1]]][P[l[0]]]+=w
        n=0;nx=max(lab)+1
        for q in np.unique(P):
            if P[main[lab[q]]]==q and sz[q]>=small:continue
            if sz[q]<small and bo[q]:CL[fs[P==q]]=lab[max(bo[q],key=bo[q].get)];n+=1
            elif sz[q]>=small:CL[fs[P==q]]=nx;nx+=1;n+=1
        if not n:break
def disk(fs):
    # a piece with more than one border gets a cut between them, so that it can lie flat
    E=edges(F[fs]);sm={tuple(e) for e in SEAM}
    for _ in range(6):
        bd=[e for e,l in E.items() if len(l)!=2 or e in sm];p={}
        def fd(a):
            p.setdefault(a,a)
            while p[a]!=a:p[a]=p[p[a]];a=p[a]
            return a
        for a,b in bd:p[fd(a)]=fd(b)
        G=collections.defaultdict(list)
        for a in list(p):G[fd(a)].append(a)
        if len(G)<2:break
        L=sorted(G.values(),key=len);a=L[0];rest=[x for l in L[1:] for x in l];d=np.linalg.norm(V[a][:,None]-V[rest][None],axis=2);i_,j_=np.unravel_index(d.argmin(),d.shape);n0=len(SEAM);path(fs,[V[a[i_]],V[rest[j_]]],.5);sm={tuple(e) for e in SEAM}
        if len(SEAM)==n0:break
    u=len({x for e in E for x in e});return u-len(E)+len(fs)
for p in('shirt','hair','strap','head'):whole(I(p),9 if p!='shirt' else 14)
hx=[]
for p in('hair','strap'):
    for L in np.unique(CL[I(p)]):hx.append((p,int(L),int((CL[I(p)]==L).sum()),int(disk(I(p)[CL[I(p)]==L]))))
print('pieces with a hole or a handle before the cut',[x for x in hx if x[3]!=1])
np.savez('cuts.npz',CL=CL,SEAM=np.array(SEAM));print('cut edges',len(SEAM),{p:len(np.unique(CL[I(p)])) for p in nm})
