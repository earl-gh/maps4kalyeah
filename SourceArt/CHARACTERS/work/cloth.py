import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/work')
from rl import *
import glob,re,collections
for h,pre in(('C01_Narda','skirt'),('C05_Oriang','skirt'),('C07_Kikay','skirt'),('C08_Karding','cape')):
    a,b=load(h);me=b.data;G={g.index:g.name for g in b.vertex_groups}
    W=[{G[g.group]:g.weight for g in v.groups if g.weight>.001} for v in me.vertices];S=[sum(w for n,w in x.items() if n.startswith(pre)) for x in W]
    par=list(range(len(W)))
    def f(i):
        while par[i]!=i:par[i]=par[par[i]];i=par[i]
        return i
    for e in me.edges:
        x,y=f(e.vertices[0]),f(e.vertices[1]);par[x]=y
    C=collections.defaultdict(list)
    for i in range(len(W)):C[f(i)].append(i)
    z=[(b.matrix_world@v.co).z for v in me.vertices];zz=(min(z),max(z))
    for r,I in sorted(C.items(),key=lambda t:-len(t[1])):
        s=[S[i] for i in I];n=sum(x>.05 for x in s)
        if n<20:continue
        cl=[i for i in I if S[i]>.05];mix=collections.Counter()
        for i in cl:
            for k,w in W[i].items():
                if not k.startswith(pre):mix[re.sub('_\d*','',k)]+=w
        zs=np.array([z[i] for i in I]);
        lv=len({round(v,2) for v in zs})
        print('OUT',h,'piece verts',len(I),'with',pre,'weight',n,'mean share',round(float(np.mean([S[i] for i in cl])),2),'fully',pre,sum(x>.99 for x in s),'height',round(float(zs.min()),2),round(float(zs.max()),2),'of',[round(q,2) for q in zz],'other bones',[(k,round(w/len(cl),3)) for k,w in mix.most_common(4)])
        hi=[i for i in I if z[i]>zs.max()-.03];print('OUT   top edge weights',collections.Counter({k:round(sum(W[i].get(k,0) for i in hi)/len(hi),2) for k in {q for i in hi for q in W[i]}}).most_common(4))
