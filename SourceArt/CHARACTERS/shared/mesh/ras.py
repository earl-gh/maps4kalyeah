# which face and which place on it lies under every pixel of the new sheet, and the nearest place on the old skin
import numpy as np,sys
from scipy.spatial import cKDTree
from geo import ptri
R=2048
b=np.load('base.npz');l=np.load('lod0.npz');F=l['F'];UV=l['UV'];FP=l['FP'];VI=l['vi'];nm=[str(x) for x in b['parts']]
q=F[:,3]>=0;T=np.r_[F[:,:3],F[q][:,[0,2,3]]];TU=np.r_[UV[:,:3],UV[q][:,[0,2,3]]];TP=np.r_[FP,FP[q]];TF=np.r_[np.arange(len(F)),np.where(q)[0]]
fid=np.full((R,R),-1,np.int32);bc=np.zeros((R,R,3),np.float32)
p=np.stack([TU[...,0]*R-.5,(1-TU[...,1])*R-.5],-1)
for g in(1.6,0.):       # first with a rim round every piece, then exact
    for t in range(len(T)):
        if nm[TP[t]] in('cord','wrap','stone','glasses'):continue
        a,c,d=p[t];x0,y0=np.floor(p[t].min(0)-g).astype(int);x1,y1=np.ceil(p[t].max(0)+g).astype(int);X,Y=np.meshgrid(np.arange(max(x0,0),min(x1,R-1)+1),np.arange(max(y0,0),min(y1,R-1)+1));D=(c[0]-a[0])*(d[1]-a[1])-(d[0]-a[0])*(c[1]-a[1])
        if abs(D)<1e-9 or X.size==0:continue
        v=((X-a[0])*(d[1]-a[1])-(d[0]-a[0])*(Y-a[1]))/D;w=((c[0]-a[0])*(Y-a[1])-(X-a[0])*(c[1]-a[1]))/D;u=1-v-w;e=g*max(np.linalg.norm(c-a),np.linalg.norm(d-a),np.linalg.norm(d-c))/abs(D);m=(u>=-e-1e-6)&(v>=-e-1e-6)&(w>=-e-1e-6)
        if g:m&=fid[Y,X]<0
        fid[Y[m],X[m]]=t;bc[Y[m],X[m]]=np.stack([u,v,w],-1)[m]
I=np.argwhere(fid>=0);t=fid[I[:,0],I[:,1]];w=bc[I[:,0],I[:,1]].astype(float);tv=T[t];g=lambda A:(A[VI[tv]]*w[...,None]).sum(1)
wc=np.clip(w,0,1);wc/=wc.sum(1)[:,None];pos=(b['V'][VI[tv]]*wc[...,None]).sum(1);op=(b['OP'][VI[tv]]*wc[...,None]).sum(1)
fn=np.cross(l['V'][T[:,1]]-l['V'][T[:,0]],l['V'][T[:,2]]-l['V'][T[:,0]]);vn=np.zeros_like(l['V'])
for i in range(3):np.add.at(vn,T[:,i],fn)
vn/=np.linalg.norm(vn,axis=1,keepdims=True)+1e-9;nr=(vn[tv]*wc[...,None]).sum(1);nr/=np.linalg.norm(nr,axis=1,keepdims=True)+1e-9
np.savez('ras.npz',I=I.astype(np.int16),t=t,w=wc.astype(np.float32),pos=pos.astype(np.float32),op=op.astype(np.float32),nr=nr.astype(np.float32),part=TP[t].astype(np.int8),T=T,TU=TU,TP=TP);print('pixels used',len(I)/R/R,{n:round((TP[t]==i).mean(),3) for i,n in enumerate(nm)})
dens={}
for i,n in enumerate(nm[:11]):
    k=TP==i;A3=np.linalg.norm(fn[k],axis=1).sum()/2;print(n,'pixels a cm',round(np.sqrt((TP[t]==i).sum()/max(A3,1)),1),end='; ')
