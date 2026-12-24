import numpy as np
from PIL import Image,ImageDraw
d=np.load('lod0.npz'); V=d['V'];F=d['F'];U=d['UV'];FP=d['FP']; FC=d['FC'] if 'FC' in d.files else None
tri=(F[:,3]==F[:,2])|(F[:,3]<0)|(F[:,3]==F[:,0]); print('faces',len(F),'tri',tri.sum(),'tris',2*(~tri).sum()+tri.sum(),'V',len(V))
key=np.round(np.concatenate([np.repeat(np.round(V,4),1,0)]),4); _,w=np.unique(key,axis=0,return_inverse=True); w=w.ravel()
rows=[];ids=[]
for f in range(len(F)):
    n=3 if tri[f] else 4
    for k in range(n): rows.append((w[F[f,k]],round(U[f,k,0],5),round(U[f,k,1],5))); ids.append((f,k))
r=np.array(rows); q,inv=np.unique(r,axis=0,return_inverse=True); inv=inv.ravel(); print('pos',w.max()+1,'pos+uv',len(q),'ratio',len(q)/(w.max()+1))
p=np.arange(len(q))
def f_(x):
    while p[x]!=x: p[x]=p[p[x]]; x=p[x]
    return x
first={}
for (f,k),i in zip(ids,inv):
    if f in first:
        a,b=f_(first[f]),f_(i)
        if a!=b:p[a]=b
    else: first[f]=i
c=np.array([f_(first[f]) for f in range(len(F))]); u,n=np.unique(c,return_counts=True); print('islands',len(u),'tiny<=4',(n<=4).sum())
im=Image.new('L',(1024,1024)); dr=ImageDraw.Draw(im)
for f in range(len(F)): dr.polygon([tuple(U[f,k]*1024) for k in range(3 if tri[f] else 4)],fill=255)
print('used',(np.array(im)>0).mean(), 'uvrange',U.min(),U.max())
