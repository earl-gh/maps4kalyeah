import collections,numpy as np
def loops(F):
    E=collections.Counter(tuple(sorted(e)) for f in F for e in zip([a for a in f if a>=0],np.roll([a for a in f if a>=0],-1)));nx=collections.defaultdict(list)
    for (a,b),c in E.items():
        if c==1:nx[a].append(b);nx[b].append(a)
    left=set(nx);L=[]
    while left:
        a=min(left);l=[a];left.discard(a)
        while 1:
            c=[x for x in nx[l[-1]] if x in left]
            if not c:break
            l.append(c[0]);left.discard(c[0])
        L.append(np.array(l))
    return sorted(L,key=lambda l:-len(l))
