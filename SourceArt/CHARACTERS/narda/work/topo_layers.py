# hidden faces, cloth layers, intersections. Read only.
import bpy,numpy as np,collections,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath='/opt/kalyeah-hero-study/narda/work/m0.blend');o=bpy.data.objects['C01_Narda_LOD0'];me=o.data
V=[v.co.copy() for v in me.vertices];F=[tuple(p.vertices) for p in me.polygons];T=BVHTree.FromPolygons(V,F)
par=list(range(len(V)))
def f(i):
    while par[i]!=i:par[i]=par[par[i]];i=par[i]
    return i
for a in F:
    par[f(a[0])]=f(a[1]);par[f(a[1])]=f(a[2])
C=collections.Counter(f(a[0]) for a in F);nm={r:i for i,(r,_) in enumerate(sorted(C.items(),key=lambda t:-t[1]))}
rng=np.random.default_rng(0);X=rng.normal(size=(160,3));X/=np.linalg.norm(X,axis=1,keepdims=True);X=[Vector(x) for x in X]
hid=collections.Counter()
for p in me.polygons:
    c=p.center;n=p.normal;seen=False
    for d in X:
        s=1 if d.dot(n)>0 else -1
        if T.ray_cast(c+n*s*2e-4,d)[0] is None:seen=True;break
    if not seen:hid[nm[f(p.vertices[0])]]+=1
print('OUT faces never visible from outside at rest, per shell',dict(hid),'total',sum(hid.values()))
for z in(.18,.25,.35,.45,.5,.53):
    r=[]
    for k in range(36):
        a=math.tau*k/36;d=Vector((math.cos(a),math.sin(a),0));p=Vector((0,-.015,z))+d*.6;n=0;hits=[]
        while n<12:
            h=T.ray_cast(p,-d,.6)
            if h[0] is None:break
            hits.append((nm[f(F[h[2]][0])],round((.6-(h[0]-Vector((0,-.015,z))-d*.6).length)*130,2)));p=h[0]-d*1e-5;n+=1
        sk=[q for s,q in hits if s==0];r.append((len(sk),sk[0]-sk[1] if len(sk)>1 else None))
    print('OUT height',round(z*130),'cm skirt layers crossed',dict(collections.Counter(x[0] for x in r)),'gap first two cm',np.round(np.nanmedian([x[1] if x[1] is not None else np.nan for x in r]),2))
P=collections.defaultdict(list)
for i,a in enumerate(F):P[nm[f(a[0])]].append(a)
B={k:BVHTree.FromPolygons(V,v) for k,v in P.items()}
print('OUT crossing triangle pairs between pieces',{(i,j):n for i in B for j in B if i<j and (n:=len(B[i].overlap(B[j])))})
self={k:sum(1 for a,b in B[k].overlap(B[k]) if a<b and not set(P[k][a])&set(P[k][b])) for k in B};print('OUT crossing with itself',self)
