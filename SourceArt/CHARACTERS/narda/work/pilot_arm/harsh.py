# hard look at the newest arm: quad shape, face size jumps, corner count, edge kinks, against the original
from weights1 import *
AF=B1['AF'];Q=[f for f in AF if len(f)==4];print('faces',len(AF),'quads',len(Q),'triangles',sum(len(f)==3 for f in AF),'as triangles',sum(len(f)-2 for f in AF))
x=V[np.array(Q)];e=np.roll(x,-1,1)-x;l=np.linalg.norm(e,axis=2);u=e/l[...,None];c=np.degrees(np.arccos(np.clip(-(u*np.roll(u,1,1)).sum(2),-1,1)))
n1=np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0]);n2=np.cross(x[:,2]-x[:,0],x[:,3]-x[:,0]);w=np.degrees(np.arccos(np.clip((n1*n2).sum(1)/np.linalg.norm(n1,axis=1)/np.linalg.norm(n2,axis=1),-1,1)))
mid=x.mean(1);h=((mid-E_)@du)/cm;near=(np.abs(h)<7)
for nm,k in(('all',h>-99),('7 cm round the elbow',near)):print(nm,'quads',k.sum(),'worst corner off 90: mean',np.abs(c[k]-90).max(1).mean().round(),'max',np.abs(c[k]-90).max().round(),'| over 45 off:',(np.abs(c[k]-90).max(1)>45).sum(),'| long to short side mean',(l[k].max(1)/l[k].min(1)).mean().round(2),'max',(l[k].max(1)/l[k].min(1)).max().round(1),'| bent quad mean',w[k].mean().round(1),'max',w[k].max().round(1))
T=tris(AF);ed={}
for f in AF:
    for a,b in zip(f,list(f[1:])+[f[0]]):ed[tuple(sorted((a,b)))]=ed.get(tuple(sorted((a,b))),0)+1
import collections
val=collections.Counter(a for k in ed for a in k);bd={a for k,v in ed.items() if v==1 for a in k};print('points',len(val),'open edge points',len(bd),'inner points by number of edges',collections.Counter(v for a,v in val.items() if a not in bd));print('edges used by 3 or more faces',sum(v>2 for v in ed.values()))
print('keys in b1',list(B1.keys()));print('V',V.shape,'any uv?', 'UV' in B1)
