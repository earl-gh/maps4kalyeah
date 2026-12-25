# quick soft pictures of meshes without a browser: python3 pvw.py out.png file.npz key:angle:cx,cy,cz:size ...
import sys,numpy as np
from PIL import Image
def draw(V,F,ang,c,size,col=None,W=400,elev=8):
    a,e=np.radians(ang),np.radians(elev);P=V-np.array(c,float);x=P[:,0]*np.cos(a)+P[:,1]*np.sin(a);d=-P[:,0]*np.sin(a)+P[:,1]*np.cos(a);z=P[:,2]*np.cos(e)-(-d)*np.sin(e)*-1*0;z=P[:,2]*np.cos(e)+d*np.sin(e);d=d*np.cos(e)-P[:,2]*np.sin(e)
    T=[];Q=np.asarray(F)
    T=np.r_[Q[:,[0,1,2]],Q[:,[0,2,3]]] if Q.shape[1]==4 else Q
    T=T[(T[:,0]!=T[:,2])&(T[:,1]!=T[:,2])]
    q=np.c_[x,d,z];fn=np.cross(q[T[:,1]]-q[T[:,0]],q[T[:,2]]-q[T[:,0]]);n=np.zeros_like(q)
    for i in range(3):np.add.at(n,T[:,i],fn)
    n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
    sx=(x/size+.5)*W;sy=(.5-z/size)*W;im=np.full((W,W,3),150.);zb=np.full((W,W),1e9);L=np.array([-.4,-.7,.6]);L/=np.linalg.norm(L)
    for t in T:
        X,Y=sx[t],sy[t];x0,x1=int(max(np.floor(X.min()),0)),int(min(np.ceil(X.max()),W-1));y0,y1=int(max(np.floor(Y.min()),0)),int(min(np.ceil(Y.max()),W-1))
        if x1<x0 or y1<y0:continue
        D=(Y[1]-Y[2])*(X[0]-X[2])+(X[2]-X[1])*(Y[0]-Y[2])
        if abs(D)<1e-9:continue
        gx,gy=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5);l0=((Y[1]-Y[2])*(gx-X[2])+(X[2]-X[1])*(gy-Y[2]))/D;l1=((Y[2]-Y[0])*(gx-X[2])+(X[0]-X[2])*(gy-Y[2]))/D;l2=1-l0-l1;m=(l0>=-1e-4)&(l1>=-1e-4)&(l2>=-1e-4)
        if not m.any():continue
        dd=l0*d[t[0]]+l1*d[t[1]]+l2*d[t[2]];b=zb[y0:y1+1,x0:x1+1];m&=dd<b
        if not m.any():continue
        nn=l0[...,None]*n[t[0]]+l1[...,None]*n[t[1]]+l2[...,None]*n[t[2]];nn/=np.linalg.norm(nn,axis=-1,keepdims=True)+1e-9;s=nn@L;s=np.where(nn[...,1]>0,-s,s);c_=(col[t].mean(0) if col is not None else np.array([225,180,150.]))
        sh=(.35+.65*np.clip(s,0,1))[...,None]*c_;b[m]=dd[m];im[y0:y1+1,x0:x1+1][m]=sh[m]
    return Image.fromarray(np.clip(im,0,255).astype(np.uint8))
def sheet(ims,cols,out):
    w,h=ims[0].size;o=Image.new('RGB',(w*cols,h*((len(ims)+cols-1)//cols)))
    for i,a in enumerate(ims):o.paste(a,(i%cols*w,i//cols*h))
    o.save(out)
