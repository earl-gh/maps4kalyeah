# textured quick pictures (tris only), vectorised over triangles by dense point splat
import numpy as np
from PIL import Image
def view(V,T,UV,img,ang,c,size,W=400,elev=6,shade=True,flat=None,cull=False):
    a,e=np.radians(ang),np.radians(elev);P=V-np.array(c,float);x=P[:,0]*np.cos(a)+P[:,1]*np.sin(a);d=-P[:,0]*np.sin(a)+P[:,1]*np.cos(a);z=P[:,2]*np.cos(e)+d*np.sin(e);d=d*np.cos(e)-P[:,2]*np.sin(e)
    q=np.c_[x,d,z];fn=np.cross(q[T[:,1]]-q[T[:,0]],q[T[:,2]]-q[T[:,0]]);n=np.zeros_like(q)
    for i in range(3):np.add.at(n,T[:,i],fn)
    n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9;px=size/W;H=img.shape[0] if img is not None else 1
    k=(np.abs(q[T].mean(1)[:,0])<size*.8)&(np.abs(q[T].mean(1)[:,2])<size*.8)
    if cull:k&=fn[:,1]<0
    I=np.where(k)[0];ar=np.sqrt(np.linalg.norm(fn[I],axis=1)/2)
    el=np.maximum.reduce([np.linalg.norm(q[T[I,i]]-q[T[I,(i+1)%3]],axis=1) for i in range(3)]);m=np.minimum(np.ceil(el/px*1.3).astype(int)+1,160)
    im=np.full((W*W,3),150.);zb=np.full(W*W,1e9)
    for mm in np.unique(m):
        J=I[m==mm];g=np.array([(i,j) for i in range(mm+1) for j in range(mm+1-i)])/mm;b=np.c_[g,1-g.sum(1)]
        for ch in np.array_split(J,max(1,len(J)*len(b)//2000000)):
            p=np.einsum('bk,tkc->tbc',b,q[T[ch]]).reshape(-1,3);nn=np.einsum('bk,tkc->tbc',b,n[T[ch]]).reshape(-1,3);X=((p[:,0]/size+.5)*W).astype(int);Y=((.5-p[:,2]/size)*W).astype(int);ok=(X>=0)&(X<W)&(Y>=0)&(Y<W)
            if flat is None:
                u=np.einsum('bk,tkc->tbc',b,UV[ch]).reshape(-1,2);cc=img[np.clip(((1-u[:,1])*H).astype(int),0,H-1),np.clip((u[:,0]*H).astype(int),0,H-1)].astype(float)
            else:cc=np.repeat(flat[ch],len(b),0).astype(float)
            if shade:
                nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-9;s=nn@np.array([-.45,-.62,.64]);s=np.where(nn[:,1]>0,-s,s);cc=cc*(.45+.6*np.clip(s,0,1))[:,None]
            i=(Y*W+X)[ok];dd=p[ok,1];cc=cc[ok];o=np.argsort(-dd,kind='stable');i=i[o];dd=dd[o];cc=cc[o]
            # last write wins = nearest
            _,l=np.unique(i[::-1],return_index=True);l=len(i)-1-l;ii=i[l];g=dd[l]<zb[ii];zb[ii[g]]=dd[l][g];im[ii[g]]=cc[l][g]
    return Image.fromarray(np.clip(im.reshape(W,W,3),0,255).astype(np.uint8))
def sheet(ims,cols,out):
    w,h=ims[0].size;o=Image.new('RGB',(w*cols,h*((len(ims)+cols-1)//cols)))
    for i,a in enumerate(ims):o.paste(a,(i%cols*w,i//cols*h))
    o.save(out)
