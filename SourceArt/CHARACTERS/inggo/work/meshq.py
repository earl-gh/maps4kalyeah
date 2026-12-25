"""mesh check: every part must be clean quads before it gets a texture. python3 meshq.py [parts.pkl]"""
import pickle,sys,numpy as np,collections
P=pickle.load(open(sys.argv[1] if len(sys.argv)>1 else 'parts.pkl','rb'))['P'];nz=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12);bad=0
print('part       faces quads%  thin(95%) angle(5%,95%) bent>75  poles>5 loose nonman  ok')
for k,q in P.items():
    V,F=q[0],np.asarray(q[1]);Q=F[F[:,3]>=0];p=V[Q];e=np.linalg.norm(np.roll(p,-1,1)-p,axis=2);a=np.maximum((e[:,0]+e[:,2])/(e[:,1]+e[:,3]+1e-9),(e[:,1]+e[:,3])/(e[:,0]+e[:,2]+1e-9))
    d1=nz(np.roll(p,-1,1)-p);d2=nz(np.roll(p,1,1)-p);an=np.degrees(np.arccos(np.clip((d1*d2).sum(-1),-1,1)))
    n1=nz(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]));n2=nz(np.cross(p[:,2]-p[:,0],p[:,3]-p[:,0]));bent=((n1*n2).sum(1)<np.cos(np.radians(75))).sum()
    E=collections.Counter(tuple(sorted(x)) for f in F for x in zip([i for i in f if i>=0],np.roll([i for i in f if i>=0],-1)));val=collections.Counter(i for x in E for i in x);nm=sum(c>2 for c in E.values());lo=len(V)-len(np.unique(F[F>=0]))
    t=len(Q)/len(F)*100;th=np.percentile(a,95);w=(np.percentile(an,5),np.percentile(an,95));pl=sum(v>5 for v in val.values());ok=t>96 and th<4.5 and bent<=len(Q)*.004 and nm==0 and w[0]>40 and w[1]<145;bad+=not ok
    print(f'{k:10}{len(F):6}{t:7.1f}{th:9.1f}   {w[0]:5.0f}{w[1]:5.0f} {bent:8}{pl:8}{lo:6}{nm:6}   {"ok" if ok else "LOOK"}')
print('parts to look at:',bad)
