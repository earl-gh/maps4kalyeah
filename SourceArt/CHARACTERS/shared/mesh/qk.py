# quad tools: closed point loops, open edges, strips
import numpy as np,collections,sys
sys.path.insert(0,'/home/user/maps4kalyeah/SourceArt/CHARACTERS/work/measure')
from loops import closed_faces
def edges(F):
    E=collections.defaultdict(list)
    for i,t in enumerate(F):
        t=[x for x in t if x>=0]
        for k in range(len(t)):E[tuple(sorted((int(t[k]),int(t[(k+1)%len(t)]))))].append(i)
    return E
def open_loops(F):
    nb=collections.defaultdict(list)
    for (a,b),l in edges(F).items():
        if len(l)==1:nb[a].append(b);nb[b].append(a)
    seen=set();o=[]
    for s in nb:
        if s in seen:continue
        p=[s];seen.add(s)
        while 1:
            n=[x for x in nb[p[-1]] if x not in seen]
            if not n:break
            p.append(n[0]);seen.add(n[0])
        o.append(p)
    return o
def point_loops(F):
    # closed lines of edges that go straight on at points with four edges
    E=edges(F);nb=collections.defaultdict(set);fe=collections.defaultdict(set)
    for (a,b),l in E.items():
        nb[a].add(b);nb[b].add(a)
        for i in l:fe[a].add(i);fe[b].add(i)
    fs=lambda a,b:set(E.get((min(a,b),max(a,b)),[]))
    seen=set();o=[]
    for (a,b) in E:
        if (a,b) in seen:continue
        p=[a,b];ok=False
        for _ in range(500):
            u,v=p[-2:];
            if len(nb[v])!=4 or len(fe[v])!=4:
                # on an open edge the line goes on along the edge
                n=[w for w in nb[v] if w!=u and len(fs(v,w))==1] if len(fs(u,v))==1 else []
                if len(n)!=1:break
                w=n[0]
            else:
                n=[w for w in nb[v] if w!=u and not (fs(u,v)&fs(v,w))]
                if len(n)!=1:break
                w=n[0]
            if (v,w)==(a,b):ok=True;break
            p.append(w)
        for x,y in zip(p,p[1:]):seen.add((min(x,y),max(x,y)))
        if ok:o.append(p[:-1])
    return o
