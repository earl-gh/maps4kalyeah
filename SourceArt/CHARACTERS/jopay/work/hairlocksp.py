"""the shaggy shoulder hair of Jopay: a cap and three layers of pointed locks on the ORIGINAL hair, parting on the left side of the head, fringe over the right brow.
Every lock is one closed tube of quads that runs along the hair. Writes hairq.npz, same form as for hero 3, and hairgrp.npz for the soft motion"""
import pickle,sys,numpy as np
from fit import *
from pv import tri
from scipy.interpolate import PchipInterpolator,CubicSpline,RegularGridInterpolator as RG
from scipy.ndimage import gaussian_filter,median_filter
CH=np.array([0,1.6,147.]);M_=10;TH=np.arange(M_)*2*np.pi/M_
K,_i=np.unique(np.round(OV[OT[COMP==2].ravel()],2),axis=0,return_inverse=True);H_=_i.reshape(-1,3)
import scipy.sparse as sp;from scipy.sparse.csgraph import connected_components as cc
_l=cc(sp.coo_matrix((np.ones(3*len(H_)),(H_.ravel(),np.roll(H_,-1,1).ravel())),(len(K),len(K))),False)[1];H_=H_[_l[H_[:,0]]==np.bincount(_l[H_[:,0]]).argmax()]      # loose strips of the old file mislead
HD=np.load('head.npz',allow_pickle=True);HV,HT=HD['V'],tri(HD['F'])
rg=np.random.default_rng(4)
AZ=np.radians(np.arange(0,360,6));HG=np.r_[np.arange(-34,0,2.),np.arange(0,91,6.)]
def org(a,h):      # middle point and direction: above the middle of the head by angle, below it straight out from the axis at that height (cm)
    a,h=np.broadcast_arrays(a,h);e=np.radians(np.maximum(h,0));o=np.stack([0*a,0*a+CH[1],CH[2]+np.minimum(h,0)],-1);return o,np.stack([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)],-1)
def table():
    A,Hh=np.meshgrid(AZ,HG);o,d=org(A,Hh);r=ray(K,H_,o.reshape(-1,3),d.reshape(-1,3),'far').reshape(A.shape);s=ray(HV,HT,o.reshape(-1,3),d.reshape(-1,3),'far').reshape(A.shape);s=np.where(np.isfinite(s),s,0)
    front=np.abs((np.degrees(A)+180)%360-180);bad=~np.isfinite(r)|((front<58)&(Hh<4));r[bad]=np.nan
    for j in range(A.shape[0]):
        g=np.isfinite(r[j]);
        if g.sum()>6:r[j]=np.interp(np.arange(60),np.r_[np.where(g)[0]-60,np.where(g)[0],np.where(g)[0]+60],np.tile(r[j][g],3))
    for i in range(60):g=np.isfinite(r[:,i]);r[:,i]=np.interp(HG,HG[g],r[g,i])
    p=np.concatenate([r[:,-6:],r,r[:,:6]],1);p=median_filter(p,(3,5),mode='nearest');p=gaussian_filter(p,(1.0,1.6),mode='nearest')[:,6:-6];return np.maximum(p,s+.75),s
R0,S0=table();f_=lambda R:RG((HG,np.r_[AZ,2*np.pi]),np.c_[R,R[:,:1]],bounds_error=False,fill_value=None);RF=f_(R0)
def surf(a,h,off=0.):a=np.mod(np.asarray(a,float),2*np.pi);h=np.asarray(h,float);o,d=org(a,h);return o+d*(RF(np.stack(np.broadcast_arrays(np.clip(h,-34,90),a),-1)).reshape(np.broadcast(h,a).shape)+off)[...,None]
def smooth_curve(P,n,pw=1.):
    P=np.array(P,float);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];q=(1-(1-np.linspace(0,1,n))**pw)*s[-1];return CubicSpline(s,P,bc_type='natural')(q),q/s[-1],s[-1]
SEC=np.array([np.cos(TH)*(1+.10*np.cos(4*TH)),np.sin(TH)*(.92-.10*np.cos(2*TH))])
BODY_=None
def body_():
    """what the hair may not go into: shirt, neck and shoulders"""
    global BODY_
    if BODY_ is None:
        try:P=pickle.load(open('parts.pkl','rb'))['P'];VV=[P['tee'][0],P['upper'][0]];FF=[P['tee'][1],P['upper'][1]]
        except Exception:VV=[OV];FF=[OT[COMP==3]]
        o=0;T=[]
        for v,f in zip(VV,FF):T.append(tri(f)+o);o+=len(v)
        BODY_=(np.concatenate(VV),np.concatenate(T))
    return BODY_
def lock(P,w,prof=(.55,.9,1.,.72,.0),tk=.36,n=None,grp='back',skin=.35):
    """P points from root to tip on the hair surface, w half width"""
    L=np.linalg.norm(np.diff(np.array(P),axis=0),axis=1).sum();n=n or int(np.clip(round(L/2.1),8,17));C,q,L=smooth_curve(P,n,1.15)
    W=PchipInterpolator(np.linspace(0,1,len(prof)),prof)(q)*w;D=np.maximum(W*tk,.0);D=np.minimum(D,1.0)
    # outside the head and the body
    o,t=body_();
    for it in range(6):
        for V_,T_,g in((HV,HT,skin),(o,t,.25)):
            m=C[:,2]<(150 if V_ is HV else 126)
            if not m.any():continue
            c=closest(V_,T_,C[m],24);tn=nz(np.cross(V_[T_[:,1]]-V_[T_[:,0]],V_[T_[:,2]]-V_[T_[:,0]]));k=cKDTree(V_[T_].mean(1)).query(c)[1];d=((C[m]-c)*tn[k]).sum(1);l=np.linalg.norm(C[m]-c,axis=1);need=np.where((d<0)&(l<4),l+g+D[m],np.where(l<g+D[m],g+D[m]-l,0));dr=np.where((d<0)[:,None],tn[k],nz(C[m]-c));C[m]+=dr*np.minimum(need,1.5)[:,None]
        C[1:-1]+=.35*((C[2:]+C[:-2])/2-C[1:-1])
    T=nz(np.gradient(C,axis=0));ax=np.c_[0*C[:,0],0*C[:,0]+CH[1],np.minimum(C[:,2],CH[2])];N=nz(C-ax);N=nz(N-T*(N*T).sum(1)[:,None])
    for _ in range(3):N[1:-1]=nz(N[1:-1]*2+N[2:]+N[:-2])
    N=nz(N-T*(N*T).sum(1)[:,None]);B=np.cross(T,N);V=[C[-1]]
    for j in range(n-2,-1,-1):V+=list(C[j]+SEC[0][:,None]*W[j]*B[j]+SEC[1][:,None]*D[j]*N[j])
    V=np.array(V);tip=V[0];r1=V[1:1+M_];d=r1-tip;V=np.r_[tip+d*np.minimum(1,.09/np.maximum(np.linalg.norm(d,axis=1),1e-6))[:,None],V[1:]];k=n
    F=np.array([[(j-1)*M_+m,(j-1)*M_+(m+1)%M_,j*M_+(m+1)%M_,j*M_+m] for j in range(1,k) for m in range(M_)]+[[i,i+1,M_-2-i,M_-1-i] for i in range(M_//2-1)])
    p=V[F];nn=np.cross(p[:,2]-p[:,0],p[:,3]-p[:,1]);c=p.mean(1);m_=C[np.linalg.norm(c[:,None]-C[None],axis=2).argmin(1)];F=F if ((c-m_)*nn).sum()>0 else F[:,::-1];return dict(V=V,F=F,C=C[::-1],L=L,tip=tip,grp=grp)
D_=np.radians
def down(az,top,tiph,out,w,sweep=0.,grp='back',az0=None,tk=.36,prof=(.55,.95,1.,.70,0.),lift=0.):
    """a lock that falls from the crown: az at the side, tiph height of its tip in cm under the middle (or angle above it)"""
    az0=az if az0 is None else az0;n=7;u=np.linspace(0,1,n);tot=lambda x:np.where(x>0,x*.25,x);h0,h1=top*.25,(tiph*.25 if tiph>0 else tiph);hh=h0+(h1-h0)*u;hh=np.where(hh>0,hh*4,hh);a=az0+(az-az0)*np.minimum(1,u*1.8)+sweep*u**2;of=lift+np.r_[-1.6,-.2,.1,.15,.2,.35+out*.25,out];return lock([surf(D_(x),y,z) for x,y,z in zip(a,hh,of)],w,prof,tk,grp=grp)
def front(pts,w,tk=.40,prof=(.6,.95,1.,.75,0.),grp='fringe',off=.25):
    """traced on the front view of the original: x, z (y of its own surface, or given)"""
    P=[]
    for i,p in enumerate(pts):
        x,z=p[:2]
        if len(p)>2:P.append((x,p[2],z));continue
        yy=np.linspace(-20,2,45);e_=np.degrees(np.arctan2(z-CH[2],np.hypot(x,yy-CH[1])));hh_=np.where(z>=CH[2],e_,z-CH[2]);q_=np.c_[0*yy+x,yy,0*yy+z];sf=surf(np.arctan2(x,-(yy-CH[1])),hh_);o_=org(np.arctan2(x,-(yy-CH[1])),hh_)[0];ins=np.linalg.norm(q_-o_,axis=1)-np.linalg.norm(sf-o_,axis=1);ysf=yy[np.argmax(ins<.9)]
        y=ray(K,H_,np.array([[x+.01,-45.,z]]),np.array([[0,1.,0]]),'near')[0]-45;y=max(y,ysf) if np.isfinite(y) and y<6 else ysf;P.append((x,y-off,z))
    P=np.array(P);g=np.isfinite(P[:,1]);P[~g,1]=np.interp(np.where(~g)[0],np.where(g)[0],P[g,1]);return lock(P,w,prof,tk,grp=grp)
def build():
    L=[];j=lambda s:float(rg.uniform(-s,s))
    # lowest layer: long, onto the back and in front of the shoulders
    for i,az in enumerate(np.arange(78,284,11.5)):b=np.cos(D_(az-180));L.append(down(az+j(2),62,-27.5-3.0*max(b,0)+j(1.6),1.9+j(.7),3.0,j(6),'back' if 120<az<240 else 'side',lift=-.55))
    # middle layer: the points that stand out on the outline
    for i,az in enumerate(np.arange(74,290,13.5)):L.append(down(az+j(2),66,-15.5+j(3.4),3.3+j(.8),2.9,j(6),'mid',lift=-.1))
    for i,az in enumerate(np.arange(80,284,17.)):L.append(down(az+j(2),74,-5.5+j(3),2.8+j(.7),3.0,j(6),'mid',lift=.2))
    # top layer from the crown
    for i,az in enumerate(np.arange(64,300,23.)):L.append(down(az+j(2),82,13+j(6),.55,3.7,j(5),'top',lift=.35,prof=(.6,1.,1.,.7,0)))
    # over the crown: from the parting back and to the right side
    for a,e,t,w_,a0 in((40,66,10,2.8,40),(270,80,20,3.4,290),(60,72,14,3.2,45)):L.append(down(a,86,t,.45,w_,0,'top',az0=a0,lift=.45,prof=(.8,1.,1.,.7,0)))
    # long locks beside the face
    L+=[down(66,60,-29.5,.6,2.5,-14,'sidef',az0=50),down(56,58,-23,.8,1.9,-6,'sidef',az0=44,lift=.2),down(74,62,-19,1.2,2.2,-6,'sidef',az0=58,lift=.3),down(294,62,-29.5,.6,2.5,16,'sidef',az0=310),down(304,58,-24,.8,2.0,6,'sidef',az0=318,lift=.2),down(286,62,-19,1.2,2.2,6,'sidef',az0=300,lift=.3)]
    L+=[front([(7.5,-3.5,164.2),(-3,-3.,165.),(-11,-2.2,160.8),(-16,-2.,152.5),(-19.5,-1.5,141.)][:0] or [(7.5,164.2,-3.5),(-3,165.2,-4.),(-11,161.2,-3.6),(-16,152.5,-3.),(-19.8,141.,-2.)],3.4,grp='top'),front([(6.5,165.2,.5),(-4,166.2,.5),(-12,162,1.),(-17.2,153.5,1.5),(-20.6,143.,2.)],3.4,grp='top'),front([(7.6,163.5,-5.8),(-2,163.4,-7.6),(-9.5,158.8,-8.),(-14.8,150.5,-6.8),(-17.6,140.5,-5.4)],3.0,grp='top')]
    # fringe: from the parting over the brow
    L+=[front([(6.5,163.),(-1,161.3),(-8,156.5),(-13,149.5),(-15.6,139.2)],3.1),front([(8,161),(1,159.),(-6.2,153.8),(-11,147.3),(-13.6,140.2)],2.9),front([(8.6,159.2),(2.6,156.4),(-3.2,151.6),(-7.6,146.4),(-10.6,141.4)],2.6,off=.45),front([(8.9,158.2),(5.,154.8),(1.6,150.8),(-1.8,143.2)],1.9,off=.55),front([(9.1,157.),(7.4,153.4),(4.9,147.6)],1.15,off=.45)]
    L+=[front([(8.6,161.),(12.,157.),(13.8,151.),(14.1,145),(13.2,137.5)],2.3,off=.3),front([(8.9,158.5),(11.2,154.),(12.2,149.5),(12.3,143.2)],1.5,off=.2)]
    return L
def cap():
    """closed shell under the locks. At the forehead it ends at the hairline, behind it goes down to the neck and turns in to the skin"""
    n=48;m=24;az=np.arange(n)*2*np.pi/n;q=np.degrees(np.minimum(az,2*np.pi-az));end=PchipInterpolator([0,28,45,58,70,84,100,130,180],[30,26,17,4,-9,-19,-24.5,-26,-26.5])(q);V=[surf(0,90,-1.0)]
    sk=f_(S0);x=lambda h:np.where(h>0,h*.25,h);y=lambda t:np.where(t>0,t*4,t)
    for k in range(1,m+1):
        h=y(x(90.)+(x(end)-x(90.))*(k/m));p=surf(az,h,-1.15);o,d=org(az,h);r=np.linalg.norm(p-o,axis=1);s=sk(np.stack([np.clip(h,-34,90),az],-1))
        if k>=m-1:s=np.where(s<1,6.5,s);r=np.minimum(r,s+(3.2 if k==m-1 else .3))
        V+=list(o+d*r[:,None])
    F=[[1+(j-1)*n+k,1+j*n+k,1+j*n+(k+1)%n,1+(j-1)*n+(k+1)%n] for j in range(1,m) for k in range(n)]+[[0,1+k,1+k+1,1+(k+2)%n] for k in range(0,n,2)];V=np.array(V);F=np.array(F);p=V[F];nn=np.cross(p[:,2]-p[:,0],p[:,3]-p[:,1]);c=p.mean(1)-np.c_[0*p[:,0,0],0*p[:,0,0]+1.6,np.minimum(p.mean(1)[:,2],147)];return V,(F if (c*nn).sum()>0 else F[:,::-1])
if __name__=='__main__':
    cv,cf=cap();L=build();VV=[cv];FF=[cf];o=len(cv)
    for t in L:VV.append(t['V']);FF.append(t['F']+o);o+=len(t['V'])
    V=np.concatenate(VV);F=np.concatenate(FF);np.savez('hairq.npz',V=V,Q=F,V0=K,T0=H_,ncap=len(cf),nv=np.array([len(t['V']) for t in L]),nf=np.array([len(t['F']) for t in L]),M=M_,cv=len(cv),grp=np.array([t['grp'] for t in L]));print('locks',len(L),'points',len(V),'quads',len(F),V.min(0).round(1),V.max(0).round(1),'original',K.min(0),K.max(0))
