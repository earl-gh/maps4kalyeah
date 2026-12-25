# the strands in front of the face get rounder: one step of smooth subdivision there only. Points on the seam to the rest stay on their old straight edge, so nothing opens
import numpy as np,collections
def refine(p,sel,keep=.45):
    V,W,OP=p['V'],p['W'],p['OP'];F=[list(f) for f in p['F']];c=np.array([V[f].mean(0) for f in F]);S=sel(c);E=collections.defaultdict(list)
    for i,f in enumerate(F):
        for a in range(len(f)):E[tuple(sorted((f[a-1],f[a])))].append(i)
    nV=[v for v in V];nW=[w for w in W];nO=[o for o in OP];FP={};EP={}
    def add(v,w,o):nV.append(v);nW.append(w);nO.append(o);return len(nV)-1
    for i in np.where(S)[0]:f=F[i];FP[i]=add(V[f].mean(0),W[f].mean(0),OP[f].mean(0))
    inn=collections.defaultdict(list);hard=set();ve=collections.defaultdict(list)
    for e,l in E.items():
        a,b=e;k=[i for i in l if S[i]]
        if not k:continue
        mid=(V[a]+V[b])/2
        if len(k)!=len(l):hard|={a,b};v=mid                                   # seam to the part that stays
        elif len(l)==2:v=(V[a]+V[b]+nV[FP[l[0]]]+nV[FP[l[1]]])/4;ve[a].append((e,0));ve[b].append((e,0))
        else:v=mid;ve[a].append((e,1));ve[b].append((e,1))                   # open edge
        EP[e]=add(v,(W[a]+W[b])/2,(OP[a]+OP[b])/2)
    vf=collections.defaultdict(list)
    for i in np.where(S)[0]:
        for x in F[i]:vf[x].append(i)
    out=[v.copy() for v in nV]
    for x,fs in vf.items():
        if x in hard:continue
        op=[e for e,o in ve[x] if o]
        if op:
            if len(op)!=2:continue
            nb=[a if b==x else b for a,b in op];t=V[x]*.75+(V[nb[0]]+V[nb[1]])*.125
        else:
            n=len(fs);Q=np.mean([nV[FP[i]] for i in fs],0);R=np.mean([(V[a]+V[b])/2 for (a,b),_ in ve[x]],0);t=(Q+2*R+(n-3)*V[x])/n
        out[x]=t*(1-keep)+V[x]*keep
    # open edges follow a round line through their ends
    for (a,b),l in E.items():
        if (a,b) in EP and len([i for i in l if S[i]])==len(l) and len(l)!=2:
            na=[y for e,o in ve[a] if o for y in e if y not in(a,b)];nb=[y for e,o in ve[b] if o for y in e if y not in(a,b)]
            if len(na)==1 and len(nb)==1:out[EP[(a,b)]]=(9*(V[a]+V[b])-V[na[0]]-V[nb[0]])/16
    nF=[]
    for i,f in enumerate(F):
        if not S[i]:nF.append(f);continue
        n=len(f)
        for k in range(n):nF.append([f[k],EP[tuple(sorted((f[k],f[(k+1)%n])))],FP[i],EP[tuple(sorted((f[k-1],f[k])))]])
    r=dict(p);r.update(V=np.array(out),W=np.array(nW),OP=np.array(nO),F=nF);N=len(nV);r['par']=np.zeros((N,2));r['bl']=np.zeros((2,N,3));r['cl']=np.zeros(len(nF),int);print('hair strands in front: faces',int(S.sum()),'to',len(nF)-len(F)+int(S.sum()));return r
