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
# strands run from the parting to the tips: lines of equal angle round the crown
q=P-[0,2.5,0];ro=np.hypot(q[:,0],q[:,1]);an=np.arctan2(q[:,0],-q[:,1]);wob=.06*np.sin(P[:,2]*.33+an*2)+.03*np.sin(P[:,2]*.9+an*5);b=an+wob;S=lambda f,o:np.sin(b*f+o);st=(.5*S(23,1)+.6*S(41,2)+.5*S(67,.5)*sm((ro-3)/4)+.35*S(131,3)*sm((ro-5)/4))/1.9;st*=sm((ro-1.2)/3)
lay=np.sin(P[:,2]*.55+2*np.sin(an*3))*.5;v=(1+.075*st+.05*lay)*(.50+.50*np.clip(ao/.95,0,1));C=np.array([45,46.5,52.])*v[:,None];C+=np.clip(st-.45,0,1)[:,None]*np.array([7,6,5.5])*ao[:,None]
K=np.zeros((R,R),bool);K[I[:,0],I[:,1]]=1;_,(iy,ix)=nd.distance_transform_edt(~K,return_indices=True)
def put(v):v=v.reshape(len(I),-1);o=np.zeros((R,R,v.shape[1]));o[I[:,0],I[:,1]]=v;return o[iy,ix]
Image.fromarray(put(C).clip(0,255).astype(np.uint8)).save('site/h.png');hb=nd.gaussian_filter(put(st)[...,0],.7);gy,gx=np.gradient(hb);N=np.stack([np.clip(-gx*.55,-.5,.5),np.clip(gy*.55,-.5,.5),1+0*gx],-1);N/=np.linalg.norm(N,axis=-1,keepdims=True);Image.fromarray(((N+1)*127.5).round().astype(np.uint8)).save('site/hn.png');print('hair painted',ao.mean().round(2))
