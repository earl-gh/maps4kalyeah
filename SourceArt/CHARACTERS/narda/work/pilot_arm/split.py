from armposes import *
import collections
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
lab=np.load('/opt/kalyeah-hero-study/narda/work/weights.npz')['lab'];T=D['tri'];co=D['co'];C=np.load('facecol.npy')
S=np.where(lab[T[:,0]]==5)[0];sc=C[S];dark=(sc.max(1)<.42)&(sc[:,0]>sc[:,2]+.02)
E=collections.defaultdict(list)
for i,f in enumerate(S):
    for a,b in((0,1),(1,2),(2,0)):E[tuple(sorted((T[f,a],T[f,b])))].append(i)
P=np.array([v for v in E.values() if len(v)==2]);G=coo_matrix((np.ones(len(P)),(P[:,0],P[:,1])),(len(S),)*2);G=G+G.T
def comps(m):
    n,l=connected_components(G[m][:,m]);r=np.where(m)[0];return [r[l==i] for i in range(n)]
for it in range(6):
    for m,val in((dark,False),(~dark,True)):
        for q in comps(m.copy()):
            if len(q)<60:dark[q]=val
print('hair',dark.sum(),[len(q) for q in comps(dark)],'shirt',(~dark).sum(),[len(q) for q in comps(~dark)])
shirt=S[~dark];hair=S[dark]
c=co[T[shirt]].mean(1);print(c.min(0),c.max(0))
np.savez('split.npz',shirt=shirt,hair=hair)
from pic import *
F=T[shirt];col=C[shirt]
def one(a):return paint(co,F,col,np.array(a[2]),a[0],a[1],a[3],px=700)
from concurrent.futures import ProcessPoolExecutor as X
if __name__=='__main__':
    with X(4) as x:I=list(x.map(one,[(180,10,(0,.03,.66),.34),(-150,10,(-.08,.03,.7),.24),(-90,10,(-.1,0,.7),.24),(0,10,(0,.03,.66),.34),(-60,60,(-.06,.01,.72),.28),(-90,-40,(-.1,.0,.68),.24)]))
    sheet([I[:3],I[3:]],'split.png',[['back','back 3/4','side'],['front','top','below']])
