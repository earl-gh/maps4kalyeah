"""quick gray pictures of a head or body without a browser. from pv import shot"""
import numpy as np
from PIL import Image,ImageDraw
def rot(V,az):a=np.radians(az);c,s=np.cos(a),np.sin(a);return np.c_[V[:,0]*c-V[:,1]*-s*-1,V[:,0]*s*1+V[:,1]*c,V[:,2]] if 0 else np.c_[V[:,0]*c+V[:,1]*s,-V[:,0]*s+V[:,1]*c,V[:,2]]
def raster(V,T,C,az,cen,K,w,h,vn=None,edge=None,L=(-.45,-.75,.48)):
    P=rot(V-np.array(cen),az);p=np.stack([w/2+P[:,0]*K,h/2-P[:,2]*K,P[:,1]],1)
    if vn is None:
        f=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);vn=np.zeros_like(V);[np.add.at(vn,T[:,i],f) for i in range(3)]
    n=rot(vn/(np.linalg.norm(vn,axis=1)[:,None]+1e-9),az);buf=np.full((h,w),1e9);im=np.full((h,w,3),205.);C=np.broadcast_to(np.asarray(C,float),(len(V),3))
    q=p[T];lo=q[...,:2].min(1);hi=q[...,:2].max(1);d=(q[:,1,0]-q[:,0,0])*(q[:,2,1]-q[:,0,1])-(q[:,2,0]-q[:,0,0])*(q[:,1,1]-q[:,0,1]);ok=np.where((hi[:,0]>=0)&(hi[:,1]>=0)&(lo[:,0]<w)&(lo[:,1]<h)&(np.abs(d)>1e-9))[0];L=np.array(L)/np.linalg.norm(L)
    for t in ok:
        a,b,c=q[t];x0,x1=int(max(0,lo[t,0])),int(min(w-1,hi[t,0]+1));y0,y1=int(max(0,lo[t,1])),int(min(h-1,hi[t,1]+1));yy,xx=np.mgrid[y0:y1+1,x0:x1+1]
        u=((xx-a[0])*(c[1]-a[1])-(c[0]-a[0])*(yy-a[1]))/d[t];v=((b[0]-a[0])*(yy-a[1])-(xx-a[0])*(b[1]-a[1]))/d[t];m=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6);z=a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]);B=buf[y0:y1+1,x0:x1+1];m&=z<B
        if not m.any():continue
        B[m]=z[m];e=np.c_[1-u[m]-v[m],u[m],v[m]];nn=e@n[T[t]];nn/=np.linalg.norm(nn,axis=1)[:,None]+1e-9;s=.28+.80*np.clip(nn@L,0,1)+.10*np.clip(nn[:,2],0,1);im[y0:y1+1,x0:x1+1][m]=(e@C[T[t]])*s[:,None]
    I=Image.fromarray(im.clip(0,255).astype(np.uint8))
    if edge is not None:
        dr=ImageDraw.Draw(I);seen=n[:,1]<.15
        for a,b in edge:
            if seen[a] and seen[b]:
                x,y=((p[a]+p[b])/2)[:2].astype(int)
                if 0<=x<w and 0<=y<h and (p[a,2]+p[b,2])/2<buf[y,x]+.35:dr.line([tuple(p[a,:2]),tuple(p[b,:2])],fill=(40,40,60))
    return I
def edges(F):
    s=set()
    for f in F:
        q=[int(a) for a in f if a>=0]
        for a,b in zip(q,q[1:]+q[:1]):s.add((min(a,b),max(a,b)))
    return list(s)
def tri(F):F=np.asarray(F);return F if F.shape[1]==3 else np.r_[F[:,:3],F[F[:,3]>=0][:,[0,2,3]]]
def sheet(items,out,cols=4):
    w,h=items[0].size;I=Image.new('RGB',(w*min(cols,len(items)),h*((len(items)+cols-1)//cols)))
    for i,a in enumerate(items):I.paste(a,(i%cols*w,i//cols*h))
    I.save(out)
