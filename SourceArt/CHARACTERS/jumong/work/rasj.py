# which face lies under every dot of the sheet; shade from the shape itself
import numpy as np
from geo_ import *
R=2048;B=np.load('body.npz');V,F,UV,FP=B['V'],B['F'],B['UV'],B['FP'];q=F[:,3]>=0;T=np.r_[F[:,:3],F[q][:,[0,2,3]]];TU=np.r_[UV[:,:3],UV[q][:,[0,2,3]]];TP=np.r_[FP,FP[q]]
fid=np.full((R,R),-1,np.int32);bc=np.zeros((R,R,3),np.float32);p=np.stack([TU[...,0]*R-.5,(1-TU[...,1])*R-.5],-1)
for g in(1.6,0.):
    for t in range(len(T)):
        a,c,d=p[t];x0,y0=np.floor(p[t].min(0)-g).astype(int);x1,y1=np.ceil(p[t].max(0)+g).astype(int);X,Y=np.meshgrid(np.arange(max(x0,0),min(x1,R-1)+1),np.arange(max(y0,0),min(y1,R-1)+1));D=(c[0]-a[0])*(d[1]-a[1])-(d[0]-a[0])*(c[1]-a[1])
        if abs(D)<1e-9 or X.size==0:continue
        v=((X-a[0])*(d[1]-a[1])-(d[0]-a[0])*(Y-a[1]))/D;w=((c[0]-a[0])*(Y-a[1])-(X-a[0])*(c[1]-a[1]))/D;u=1-v-w;e=g*max(np.linalg.norm(c-a),np.linalg.norm(d-a),np.linalg.norm(d-c))/abs(D);m=(u>=-e-1e-6)&(v>=-e-1e-6)&(w>=-e-1e-6)
        if g:m&=fid[Y,X]<0
        fid[Y[m],X[m]]=t;bc[Y[m],X[m]]=np.stack([u,v,w],-1)[m]
I=np.argwhere(fid>=0);t=fid[I[:,0],I[:,1]];w=np.clip(bc[I[:,0],I[:,1]].astype(float),0,1);w/=w.sum(1)[:,None]
key=np.unique(np.round(V,3),axis=0,return_inverse=True)[1].ravel();fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);vn=np.zeros((key.max()+1,3));[np.add.at(vn,key[T[:,i]],fn) for i in range(3)];vn=nz(vn)[key]
# how open every point is to the sky round it: rays through a grid of 0.8 cm filled by all parts
import json,base64
D=json.load(open('site/jumong.json'));ar=lambda k,ty:np.frombuffer(base64.b64decode(D[k]),ty);av=ar('v','f4').reshape(-1,3).astype(float);aT=ar('T','u2').reshape(-1,3).astype(int);gp={g:(a,n) for a,n,g in D['grp']};keep=np.r_[tuple(np.arange(a//3,(a+n)//3) for g,(a,n) in gp.items() if g not in('sling',))];aT=aT[keep]
h=.8;lo=av.min(0)-3;sh=np.ceil((av.max(0)+3-lo)/h).astype(int);G=np.zeros(sh,bool);rg=np.random.default_rng(1)
for _ in range(60):r=rg.random((len(aT),2));m=r.sum(1)>1;r[m]=1-r[m];P_=av[aT[:,0]]+(av[aT[:,1]]-av[aT[:,0]])*r[:,:1]+(av[aT[:,2]]-av[aT[:,0]])*r[:,1:];G[tuple(((P_-lo)/h).astype(int).T)]=True
nd_=96;k=np.arange(nd_)+.5;ph=np.arccos(1-2*k/nd_);th=np.pi*(1+5**.5)*k;S=np.c_[np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)];occ=np.zeros(len(V));wt=np.zeros(len(V))
for s in S:
    c=(vn@s);ok=c>.12;hit=np.zeros(len(V));p0=V+vn*1.1
    for l in np.arange(.9,14,.7):
        g=((p0+s*l-lo)/h).astype(int);inn=((g>=0)&(g<sh)).all(1);x=np.zeros(len(V),bool);x[inn]=G[tuple(g[inn].T)];hit=np.maximum(hit,x*(1-l/15))
    occ+=np.where(ok,c*hit,0);wt+=np.where(ok,c,0)
ao=1-occ/wt;G_=nbr_(F,len(V))
for _ in range(2):ao=.5*ao+.5*(G_@ao)
g=lambda A:(A[T[t]]*(w[...,None] if A.ndim>1 else w)).sum(1);np.savez('ras.npz',I=I.astype(np.int16),t=t,w=w.astype(np.float32),pos=g(V).astype(np.float32),nr=nz(g(vn)).astype(np.float32),ao=g(ao).astype(np.float32),part=TP[t].astype(np.int8),T=T,TU=TU);print('sheet used',round(len(I)/R/R,3),'open',[(str(n),ao[B['VP']==i].mean().round(2)) for i,n in enumerate(B['parts'])])
