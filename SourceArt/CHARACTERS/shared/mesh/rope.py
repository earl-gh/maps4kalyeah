# the waist rope: three abaca strands twisted, tied tight. It follows the cloth all the way round and presses into it, so it never floats. Knot and two short tails in front
import numpy as np
from geo import *
from PIL import Image
from scipy import ndimage as nd
PITCH=3.0;RAD=.50;C0=np.array([0,-1.6,0.])
def tube(path,rad,m=10,out=None,closed=False,s0=0.):
    p=np.array(path,float);k=len(p);d=nz(np.roll(p,-1,0)-np.roll(p,1,0)) if closed else nz(np.gradient(p,axis=0));up=out if out is not None else np.tile([0,-1.,.2],(k,1));u=nz(up-d*(up*d).sum(1)[:,None]);v=np.cross(d,u);seg=np.linalg.norm(np.diff(p,axis=0),axis=1);s=np.r_[0,np.cumsum(seg)]+s0
    if closed:p=np.r_[p,p[:1]];u=np.r_[u,u[:1]];v=np.r_[v,v[:1]];tot=s[-1]+np.linalg.norm(p[-1]-p[-2]);n=round(tot/PITCH);s=np.r_[s,tot]/tot*n*PITCH
    rad=np.broadcast_to(rad,(len(p),)) if np.ndim(rad)==0 else np.asarray(rad);V=[];U=[]
    for i in range(len(p)):
        for j in range(m+1):
            a=2*np.pi*j/m;ph=np.abs(np.sin(np.pi*(3*j/m+s[i]/PITCH)));r=rad[i]*(.84+.22*ph);V.append(p[i]+(u[i]*np.cos(a)+v[i]*np.sin(a))*r);U.append([s[i]/PITCH,j/m])
    F=[[i*(m+1)+j,i*(m+1)+j+1,(i+1)*(m+1)+j+1,(i+1)*(m+1)+j] for i in range(len(p)-1) for j in range(m)];V=np.array(V);f=np.array(F[len(F)//2]);c=p[(len(p)-1)//2]
    n=np.cross(V[f[2]]-V[f[0]],V[f[3]]-V[f[1]])
    if n@(V[f].mean(0)-p[f[0]//(m+1)])<0:F=[x[::-1] for x in F]
    return V,F,np.array(U)
def make(V,T,zof):
    """V,T cloth, zof angle -> height"""
    def surf(a,z):
        d=np.array([np.sin(a),-np.cos(a),0]);w=80-ray(V,T,(C0+[0,0,z]+d*80)[None],-d[None],'near')[0];return w,d
    K=132;A=np.linspace(-np.pi,np.pi,K,False);R=np.array([np.median([x for x in(surf(a,zof(a)+e)[0] for e in(-.3,0,.3)) if np.isfinite(x)] or [np.nan]) for a in A]);bad=~np.isfinite(R);R[bad]=np.interp(A[bad],A[~bad],R[~bad]);raw=R.copy()
    for _ in range(3):R=.5*R+.25*(np.roll(R,1)+np.roll(R,-1))
    ring=np.array([C0+[0,0,zof(a)]+np.array([np.sin(a),-np.cos(a),0])*(r+.16) for a,r in zip(A,R)]);o=nz((ring-C0)*[1,1,0]);print('rope: cloth and rope apart, most',np.abs(R-raw).max().round(2),'cm; length',np.linalg.norm(np.roll(ring,-1,0)-ring,axis=1).sum().round(1))
    PS=[tube(ring,RAD,10,o,True)];kA=np.radians(9);w,d=surf(kA,zof(kA));t=np.array([-d[1],d[0],0]);c=C0+[0,0,zof(kA)]+d*(w+.45);z=np.array([0,0,1.])
    # the knot: one and a half turn over the rope
    q=np.linspace(-.35,3.6,26)*np.pi;PS.append(tube([c+t*(-.75+1.5*(x+1.1)/12.4)+d*(.62*np.cos(x)+.18)+z*(.78*np.sin(x)) for x in q],.40,8,np.tile(d,(26,1))))
    for sg,L,dx in((1,6.2,1.5),(-1,4.8,-1.0)):
        u=np.linspace(0,1,14);P=[]
        for x in u:
            zz=c[2]-.35-L*x;a=kA+np.arctan2(dx*(.25+.75*x**.7)*1.0,w);ww,dd=surf(a,zz);ww=w if not np.isfinite(ww) else ww;P.append(C0+[0,0,zz]+dd*(max(ww,w-.4)+.34+.5*(1-x)**3))
        P=np.array(P)
        for _ in range(3):P[1:-1]=.5*P[1:-1]+.25*(P[2:]+P[:-2])
        r=np.where(u>.80,.47,.37);r=np.where(u>.90,.40+.0*u,r);r[-1]=.52;PS.append(tube(P,r,8,np.tile(d,(14,1))))
    V=[];F=[];U=[];of=0
    for a,b,e in PS:V.append(a);F+=[[x+of for x in f] for f in b];U.append(e);of+=len(a)
    return np.concatenate(V),np.array(F),np.concatenate(U),ring
def sheet(f):
    n=1024;r=np.random.default_rng(3);Y,X=np.mgrid[0:n,0:n];u=(X+.5)/n;v=1-(Y+.5)/n;ph=(3*v+u)%1;s=np.abs(np.sin(np.pi*ph));L=u*.55-ph*.45;fb=sum(np.sin(2*np.pi*(k*ph+m*u)+p) for k,m,p in((7,1,.3),(11,-2,1.7),(16,1,4.),(23,2,2.2)))/2
    c=np.array([188,146,92.])*(1-s[...,None])*.42+np.array([205,166,108.])*s[...,None]*(1+.055*fb[...,None]);c=c*(.93+.07*np.sin(2*np.pi*np.floor(3*v+u)*.37)[...,None]);e=np.exp(-((s-.93)/.07)**2);c+=np.array([22,19,14.])*e[...,None]*(.5+.5*np.sin(2*np.pi*u*2+ph*5))[...,None];Image.fromarray(c.clip(45,232).astype(np.uint8)).resize((512,512),Image.LANCZOS).save(f)
