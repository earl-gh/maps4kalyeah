from pvt import *
import collections
from geo import closest
W='/opt/kalyeah-hero-study/narda/work/';C=np.load(W+'clips0.npz');T=C['tri'];uv=C['triuv'];X=np.load('../nrd/fix.npz');lab=X['lab'];co=X['co']*149.68;hair=np.zeros(len(lab),bool);hair[X['hair']]=1
im=np.asarray(Image.open('../nrd/site/a_old.png').convert('RGB'));H=2048
b=np.array([[1/3]*3,[.6,.2,.2],[.2,.6,.2],[.2,.2,.6]]);u=np.einsum('bk,tkc->tbc',b,uv);col=im[np.clip(((1-u[...,1])*H).astype(int),0,2047),np.clip((u[...,0]*H).astype(int),0,2047)].astype(float).mean(1)
L=lab[T[:,0]].copy();hs=hair[T].sum(1)>=2;L[hs]=18
I=np.where(L==18)[0];p={}
def f(a):
    p.setdefault(a,a)
    while p[a]!=a:p[a]=p[p[a]];a=p[a]
    return a
# faces joined over edges only
ed=collections.defaultdict(list)
for i in I:
    t=T[i]
    for a,c in((0,1),(1,2),(2,0)):ed[tuple(sorted((t[a],t[c])))].append(i)
for v in ed.values():
    for q in v[1:]:p[f(q)]=f(v[0])
g=collections.defaultdict(list)
for i in I:g[f(i)].append(i)
for k,v in sorted(g.items(),key=lambda x:-len(x[1])):
    P=co[T[v]].reshape(-1,3);print(len(v),P.min(0).round(1),P.max(0).round(1),'col',col[v].mean(0).round())
print('hair faces that are pale or skin',((col[I].mean(1)>120)).sum(), 'shirt faces dark',(col[L==5].mean(1)<120).sum())
