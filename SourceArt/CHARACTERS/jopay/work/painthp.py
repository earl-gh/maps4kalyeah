# his hair: the flat near black of his own sheet, soft strands along the lock, darker where locks cover each other
import numpy as np
from geo_ import *
from PIL import Image
from scipy import ndimage as nd
R=1024;Z=np.load('hairuv.npz');V,T,U=Z['V'],Z['T'],Z['U'];p=np.stack([U[...,0]*R-.5,(1-U[...,1])*R-.5],-1);fid=np.full((R,R),-1,np.int32);bc=np.zeros((R,R,3))
for g in(1.2,0.):
    for t in range(len(T)):
        a,c,d=p[t];x0,y0=np.floor(p[t].min(0)-g).astype(int);x1,y1=np.ceil(p[t].max(0)+g).astype(int);X,Y=np.meshgrid(np.arange(max(x0,0),min(x1,R-1)+1),np.arange(max(y0,0),min(y1,R-1)+1));D=(c[0]-a[0])*(d[1]-a[1])-(d[0]-a[0])*(c[1]-a[1])
        if abs(D)<1e-9 or X.size==0:continue
        v=((X-a[0])*(d[1]-a[1])-(d[0]-a[0])*(Y-a[1]))/D;w=((c[0]-a[0])*(Y-a[1])-(X-a[0])*(c[1]-a[1]))/D;u=1-v-w;e=g*max(np.linalg.norm(c-a),np.linalg.norm(d-a),np.linalg.norm(d-c))/abs(D);m=(u>=-e-1e-6)&(v>=-e-1e-6)&(w>=-e-1e-6)
        if g:m&=fid[Y,X]<0
        fid[Y[m],X[m]]=t;bc[Y[m],X[m]]=np.stack([u,v,w],-1)[m]
I=np.argwhere(fid>=0);t=fid[I[:,0],I[:,1]];w=np.clip(bc[I[:,0],I[:,1]],0,1);w/=w.sum(1)[:,None];at=lambda A:(A[T[t]]*(w[...,None] if A.ndim>1 else w)).sum(1)
fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);vn=np.zeros_like(V);[np.add.at(vn,T[:,i],fn) for i in range(3)];vn=nz(vn)
# where hair covers hair: rays through a grid of .5 cm
h=.5;lo=V.min(0)-3;sh=np.ceil((V.max(0)+3-lo)/h).astype(int);G=np.zeros(sh,bool);rg=np.random.default_rng(1)
for _ in range(40):r=rg.random((len(T),2));m=r.sum(1)>1;r[m]=1-r[m];q=V[T[:,0]]+(V[T[:,1]]-V[T[:,0]])*r[:,:1]+(V[T[:,2]]-V[T[:,0]])*r[:,1:];G[tuple(((q-lo)/h).astype(int).T)]=True
k=np.arange(80)+.5;ph=np.arccos(1-2*k/80);th=np.pi*(1+5**.5)*k;occ=np.zeros(len(V));wt=occ.copy()
for s in np.c_[np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)]:
    c=vn@s;ok=c>.15;hit=np.zeros(len(V))
    for l in np.arange(.8,7,.45):g=((V+vn*.8+s*l-lo)/h).astype(int);inn=((g>=0)&(g<sh)).all(1);x=np.zeros(len(V),bool);x[inn]=G[tuple(g[inn].T)];hit=np.maximum(hit,x*(1-l/8))
    occ+=np.where(ok,c*hit,0);wt+=np.where(ok,c,0)
ao=1-occ/np.maximum(wt,1e-6);A=nbr_(np.c_[T,-np.ones(len(T),int)],len(V));ao=.4*ao+.6*(A@ao);P=at(V);ao=at(ao)
# strands run from the root to the tip of every lock; the cap has them as lines round the crown
AC=(Z['A'][t]*w[...,None]).sum(1);lk=np.round(Z['A'][t][:,0,2]).astype(int);cp=lk==0;rl=np.random.default_rng(4);ph=rl.uniform(0,6.3,(300,5));tone=rl.normal(0,.055,300);a=AC[:,0]*2*np.pi;al=AC[:,1];wb=a+.22*np.sin(al*5+ph[lk,4])
q=P-[0,1.6,0];ro=np.hypot(q[:,0],q[:,1]);an=np.arctan2(q[:,0],-q[:,1]);b=an+.06*np.sin(P[:,2]*.33+an*2)
stl=.55*np.sin(3*wb+ph[lk,0])+.6*np.sin(5*wb+ph[lk,1]+1.2*al)+.5*np.sin(9*wb+ph[lk,2])+.3*np.sin(17*wb+ph[lk,3]);stc=(.5*np.sin(b*23+1)+.6*np.sin(b*41+2)+.5*np.sin(b*67+.5))*sm((ro-1.2)/3);st=np.where(cp,stc,stl)/1.5
v=(1+.10*st+tone[lk])*(.50+.50*np.clip(ao/.95,0,1))*np.where(cp,.86,1-.16*sm((.22-al)/.22));C=np.array([47,41,40.])*v[:,None]
red=np.clip(st-.25,0,1)*np.where(cp,.3,sm((al-.12)/.35));C+=(red*ao)[:,None]*np.array([24,19,17.])
K=np.zeros((R,R),bool);K[I[:,0],I[:,1]]=1;_,(iy,ix)=nd.distance_transform_edt(~K,return_indices=True)
def put(v):v=v.reshape(len(I),-1);o=np.zeros((R,R,v.shape[1]));o[I[:,0],I[:,1]]=v;return o[iy,ix]
Image.fromarray(put(C).clip(0,255).astype(np.uint8)).save('site/h.png');hb=nd.gaussian_filter(put(st)[...,0],.7);gy,gx=np.gradient(hb);N=np.stack([np.clip(-gx*.55,-.5,.5),np.clip(gy*.55,-.5,.5),1+0*gx],-1);N/=np.linalg.norm(N,axis=-1,keepdims=True);Image.fromarray(((N+1)*127.5).round().astype(np.uint8)).save('site/hn.png');print('hair painted',ao.mean().round(2))
