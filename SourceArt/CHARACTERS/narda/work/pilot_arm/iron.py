import sys,pickle,time
from weights1 import *
from geo import closest
src,seed,kd=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]);B=pickle.load(open(src,'rb'));V=B['V'].copy();rng=np.random.default_rng(seed)
rows=B['srows'];mv=np.array(sum(rows[1:-1],[]));sh=np.array(B['sh']);SF=B['SF'];oldT=set(map(lambda t:tuple(sorted(map(int,t))),sh));keep={tuple(sorted(map(int,f))) for f in B['keepS']};mid=np.array([t for t in sh if tuple(sorted(map(int,t))) not in keep])
Kp=tris(B['keepS']);rim=set(rows[0])|set(rows[-1]);Kp=Kp[np.isin(Kp,list(rim)).any(1)];olds=np.unique(mid);olds=np.r_[V[olds],V[mid].mean(1)]
def split(V):
    '''cut each quad along the diagonal that bends less; stored as quad start so the final triangle cut is the same'''
    o=[]
    for f in SF:
        n=lambda a,b,c:(lambda x:x/(np.linalg.norm(x)+1e-15))(np.cross(V[b]-V[a],V[c]-V[a]));a,b,c,d=f;o.append((a,b,c,d) if n(a,b,c)@n(a,c,d)>=n(b,c,d)@n(b,d,a) else (b,c,d,a))
    return o
def setup(SF):
    T=np.r_[tris(SF),Kp];E=collections.defaultdict(list)
    for i,t in enumerate(T):
        for a in range(3):E[tuple(sorted((int(t[a]),int(t[(a+1)%3]))))].append(i)
    return T,np.array([v for v in E.values() if len(v)==2]),np.array([k for k,v in E.items() if len(v)==2])
def en(V,T,pr,ek,info=False):
    n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);A=np.linalg.norm(n,axis=1);n=n/np.maximum(A,1e-15)[:,None];g=np.degrees(np.arccos(np.clip((n[pr[:,0]]*n[pr[:,1]]).sum(1),-1,1)));nf=len(tris(SF));own=(pr<nf).any(1)
    e=V[T[:nf][:,[0,1,2]]]-V[T[:nf][:,[1,2,0]]];l=np.linalg.norm(e,axis=2);thin=np.maximum(0,.25-2*A[:nf]/(l.max(1)**2)).sum()
    d1=np.linalg.norm(closest(V[mv],V,mid_)-V[mv],axis=1)/cm if False else np.linalg.norm(closest(V[mv],V0,mid)-V[mv],axis=1)/cm;d2=np.linalg.norm(closest(olds,V,T[:nf])-olds,axis=1)/cm
    if info:return int(np.maximum(0,g[own]-40).sum()),(g[own]>55).sum(),round(d1.max(),2),round(d2.max(),2),round(d2.mean(),3)
    return (np.maximum(0,g[own]-30)**2).sum()/900+kd*((d1**2).sum()+(d2**2).sum())+6*thin
V0=B['V'].copy();SF=split(V);T,pr,ek=setup(SF);print('start',en(V,T,pr,ek,True));t0=time.time();e=en(V,T,pr,ek);n=0;st=.35
while time.time()-t0<38:
    n+=1;i=rng.choice(mv);o=V[i].copy();V[i]=o+rng.normal(size=3)*st*cm*rng.random();x=en(V,T,pr,ek)
    if x<e:e=x
    else:V[i]=o
    if n%1500==0:SF=split(V);T,pr,ek=setup(SF);e=en(V,T,pr,ek);st=max(.08,st*.85)
SF=split(V);T,pr,ek=setup(SF);print('tries',n,'end',en(V,T,pr,ek,True),'cuts itself',cross_pairs(V,np.r_[tris(SF),tris(B['keepS'])]))
B['V']=V;B['SF']=SF;pickle.dump(B,open(sys.argv[4],'wb'))
