"""his own hair lock by lock. From every tip of the ORIGINAL the lock is cut across, step by step down to the root; the cuts are laid on his original surface and joined to one closed tube of quads that runs along the hair.
Under the locks a cap at the depth of the valleys. Writes hairq.npz (all quads) and locks.pkl"""
import pickle,sys,numpy as np
from clothi import *
from scipy.interpolate import PchipInterpolator,CubicSpline
from scipy.ndimage import minimum_filter,gaussian_filter
import scipy.sparse as sp;from scipy.sparse.csgraph import connected_components as cc
CH=np.array([0,1.2,146.]);M_=10;STEP=.7;GROW=.34
a_=np.load('hq_in.npz');K,H,SK=a_['V'],a_['H'],a_['S'];_,LB=cc(sp.coo_matrix((np.ones(3*len(H)),(H.ravel(),np.roll(H,-1,1).ravel())),(len(K),len(K))),False);LF=LB[H[:,0]]
main_=np.bincount(LF).argmax()
def tipse():
    an=np.zeros(len(K));vv=np.zeros_like(K);cnt=np.zeros(len(K))
    for i in range(3):
        e=nz(K[H[:,(i+1)%3]]-K[H[:,i]]);f=nz(K[H[:,(i+2)%3]]-K[H[:,i]]);np.add.at(an,H[:,i],np.arccos(np.clip((e*f).sum(1),-1,1)));np.add.at(vv,H[:,i],-(e+f)/2);np.add.at(cnt,H[:,i],1)
    ax=nz(vv);out=np.linalg.norm(vv/np.maximum(cnt,1)[:,None],axis=1);t=np.where((cnt>2)&(an<4.5)&(out>.42))[0];sk=closest(K,SK,K[t]);sk=sk[0] if isinstance(sk,tuple) else sk;t=t[np.linalg.norm(sk-K[t],axis=1)>.35]
    # outside: a ray straight on from the tip meets no hair
    h=ray(K,H,K[t]+ax[t]*.05,ax[t],'near');t=t[~np.isfinite(h)|(h>3)];o=t[np.argsort(an[t])];tp=[]
    for i in o:
        if all(np.linalg.norm(K[i]-K[j])>1.6 for j in tp):tp.append(i)
    return tp,ax
TH=np.arange(M_)*2*np.pi/M_
def harm(r,k=3):f=np.fft.rfft(r);f[k+1:]=0;f[k]*=.6;return np.fft.irfft(f,len(r))
NR=[]
def net(V,n):
    """rings along the lock; the tip is a tiny ring closed with a ladder of quads, so no pole and no folded face"""
    V=np.array(V);G=[g for g in range(n-1) if capr(V[1+g*M_:1+(g+1)*M_]).max()<-.05]
    k=next((g for g in range(n-1) if all(h in G for h in range(g,n-1))),n-2);n=k+2;V=V[:1+(n-1)*M_]      # rings nobody can see are left out
    tip=V[0];r1=V[1:1+M_];d=r1-tip;V=np.r_[tip+d*np.minimum(1,.09/np.maximum(np.linalg.norm(d,axis=1),1e-6))[:,None],V[1:]]
    NR.append(n);return V,np.array([[(j-1)*M_+m,(j-1)*M_+(m+1)%M_,j*M_+(m+1)%M_,j*M_+m] for j in range(1,n) for m in range(M_)]+[[i,i+1,M_-2-i,M_-1-i] for i in range(M_//2-1)])
def frame(T,U):B=nz(np.cross(T,U));return B,nz(np.cross(B,T))
def march(i,ax):
    """cuts across the lock from tip to root: centre, radii, direction"""
    F=H[LF==LB[i]];T=-ax[i];c=K[i]+T*.45;U=np.array([0,0,1.]) if abs(T[2])<.8 else np.array([0,1.,0]);C=[];R=[];old=None;hold=0;sub=6
    for st in range(34):
        for _ in range(2):
            B,N=frame(T,U);d=np.cos(TH)[:,None]*B+np.sin(TH)[:,None]*N;h=ray(K,F,np.repeat(c[None],M_,0),d,'near');lim=(np.full(M_,.9) if old is None else old*1.07+.30+.10*old.mean());h=np.where(np.isfinite(h),h,99);far=h>lim;r=np.minimum(h,lim)
            if far.sum()<=M_//3:c=c+(d*r[:,None]).mean(0)*.6
        r=ray(K,F,np.repeat(c[None],M_,0),d,'near');r=np.where(np.isfinite(r),r,99);far=r>lim;r=np.where(far,(lim if old is None else np.minimum(lim,old+GROW)),r);C.append(c.copy());R.append(r);old=np.maximum(r,.12);dep=np.linalg.norm((c-CH)/[11.,13.5,12.6]);hold+=far.mean()>.55
        if dep<1.0 or hold>3 or r.mean()>5.5:break
        if len(C)>2:t=nz(C[-1]-C[max(0,len(C)-4)]);T=nz(T*.6+t*.36+nz(CH-c)*.09)
        U=N;c=c+T*STEP
    return np.array(C),np.array(R),hold
def tube(i,ax):
    C,R,hold=march(i,ax)
    if len(C)<4:return None
    tip=K[i];P=np.r_[tip[None],C];s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];L=s[-1]
    # middle line and radii made smooth along the lock
    f=np.arange(len(P));k=np.exp(-((s[:,None]-s[None])/1.3)**2/2);k/=k.sum(1,keepdims=True);Pm=k@P;Pm[0]=tip;w=np.minimum(s/1.5,1)[:,None];Pm=P*(1-w)+Pm*w;Rr=np.r_[np.zeros((1,M_)),R]
    rr=k@Rr;rr=np.array([harm(x) for x in rr]);ww=np.minimum(s/1.2,1)[:,None];rr=Rr*(1-ww)+rr*ww;rr=np.maximum(rr,0);r2=np.array([np.interp(1.6,s,rr[:,j]) for j in range(M_)]);near=s<1.6;rr[near]=(s[near,None]/1.6)**.85*r2
    # the frames, one turned out of the last
    n=int(np.clip(round(L/1.35),5,11));q=np.linspace(0,1,n)**1.15*L;cp=CubicSpline(s,Pm)(q);T=nz(np.gradient(cp,axis=0));U=np.array([0,0,1.]) if abs(T[0][2])<.8 else np.array([0,1.,0]);V=[tip];rq=np.array([np.interp(q,s,rr[:,j]) for j in range(M_)]).T
    g=lambda a:a
    for j in range(1,n):
        B,N=frame(T[j],U);U=N;V+=list(cp[j]+(np.cos(TH)*rq[j])[:,None]*B+(np.sin(TH)*rq[j])[:,None]*N)
    V,n=sink(V,cp[-1],T[-1],n);V,F=net(V,n)
    V=np.array(V);F=np.array(F);return dict(V=V,F=orient2(V,F) if 0 else F,C=cp,L=L,R=rq.mean(1).max(),n=n,hold=hold,tip=tip,main=LB[i]==main_)
def capr(P):d=P-CH;R=np.linalg.norm(d,axis=1);return R-CAPR(np.c_[np.arcsin(d[:,2]/R),np.arctan2(d[:,0],-d[:,1])%(2*np.pi)])
def sink(V,c,T,n):
    """the root goes on into the head until the whole ring is under the cap"""
    last=np.array(V[-M_:]);c=c.copy()
    for _ in range(5):
        if capr(last).max()<-.35:break
        T=nz(T*.5+nz(CH-c)*.5);k=c+T*1.5;last=k+(last-c)*.90;c=k;V+=list(last);n+=1
    return V,n
def outw(V,F,C):
    p=V[F];n=np.cross(p[:,2]-p[:,0],p[:,3]-p[:,1]);c=p.mean(1);m=C[np.linalg.norm(c[:,None]-C[None],axis=2).argmin(1)];return F if ((c-m)*n).sum()>0 else F[:,::-1]
DROP=[0,2,4,6,9,15,21,42,29,30,35,36,38,44,45,46,47,48,49,50,51,52,53,54,55,57,58,59,60,61,62,63,65,66]    # false tips, and the front locks that are traced below
# front locks, traced on the front view of the original: x, z, half width; last row the tip x, y, z; own piece or not; how thick for its width
FRONT=[([(-.2,149.6,1.5),(-.2,154,2.2),(1.6,157.6,2.7),(4.8,159.4,2.8),(9.2,161,2.5),(12,163.2,1.4)],(13.5,-1.9,166.),1,1.0),
([(-4,149.8,1.9),(-4.3,154,2.2),(-3.9,157.5,2.1),(-1.9,160.4,1.6),(1.1,162.7,.95)],(4.7,-6.5,164.9),1,.9),
([(-6.1,149.8,.8,-10.8),(-7,154,1.05,-10.9),(-6.95,157.5,1.0,-10.2),(-5.9,160.6,.7,-8.6)],(-3.9,-6.9,162.6),1,.95),
([(.9,149.8,1.1),(2.2,152.8,1.6),(5,154.2,2.05),(8.5,154.7,2.0),(11,156.3,1.4),(12.6,158.4,.7)],(13.7,-8.6,160.),1,.95),
([(-4.4,147.8,1.3,-10.6),(-6.9,145.4,1.9,-11.9),(-9,143.2,1.95,-13.7),(-11.6,141.1,1.2,-13.1)],(-14.4,-11.9,139.1),0,.5),
([(-1.7,149.4,1.2,-12.2),(-2.3,146.4,1.35,-14.2),(-3.4,144.2,1.25,-15.4),(-5.2,142.4,.75,-16.3)],(-7.5,-16.8,140.9),0,.6),
([(1.6,150.2,1.7,-12.3),(1.6,147.2,2.0,-14.6),(.9,144.6,1.85,-16.0),(-.7,142.1,1.15,-17.0)],(-2.8,-17.2,139.),0,.55),
([(4.5,149.4,1.0,-11.8),(4.4,146.4,1.15,-13.9),(3.3,144,.85,-15.4),(2.0,142.3,.5,-16.4)],(.8,-16.9,140.9),0,.6)]
SEC_=np.array([np.cos(TH)*(1+.10*np.cos(4*TH)),np.sin(TH)*(.92-.10*np.cos(2*TH))])
def traced(way,tip,own_,tk):
    w=np.array(way,float);yw=w[:,3] if w.shape[1]>3 else None;tip=np.array(tip);F=H[LF==main_] if own_ else H[LF!=main_];n0=len(w);p=np.r_[w[:,:2],[tip[[0,2]]]];s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];n=int(np.clip(round(s[-1]/1.3),7,13));q=1-(1-np.linspace(0,1,n+1))**1.12;q=q*s[-1];xz=CubicSpline(s,p)(q);W=PchipInterpolator(np.r_[s,],np.r_[w[:,2],0])(q);W=np.maximum(W,.0)
    t=s[-1]-q;W=np.minimum(W,.55*t**.8+0*t);D_=W*tk;y=ray(K,F,np.c_[xz[:,0],0*q-45,xz[:,1]],np.tile([0,1.,0],(n+1,1)),'near')-45;y=np.where(np.isfinite(y),y,np.nan);y[-1]=np.nan;g=np.isfinite(y)
    if tk<.8:   # bangs: his own depth at the ends of the piece
        pass
    y=y+D_*.93;y[-1]=tip[1];g[-1]=True;y=np.interp(q,q[g],y[g]);k=np.exp(-((q[:,None]-q[None])/1.5)**2/2);k/=k.sum(1,keepdims=True);ys=k@y;e=np.minimum(t/2.,1);y=y*(1-e)+ys*e;y=y if yw is None else PchipInterpolator(s,np.r_[yw,tip[1]])(q);C=np.c_[xz[:,0],y,xz[:,1]];C[-1]=tip;T=nz(np.gradient(C,axis=0));N=nz(C-CH);N=nz(N*.5+np.array([0,-.8,0]));N=nz(N-T*(N*T).sum(1)[:,None]);B=np.cross(T,N);C=C[::-1];T=-T[::-1];B=B[::-1];N=N[::-1];W=W[::-1];D_=D_[::-1];V=[tip]
    for j in range(1,n+1):V+=list(C[j]+SEC_[0][:,None]*W[j]*B[j]+SEC_[1][:,None]*D_[j]*N[j])
    n+=1;V,n=sink(V,C[-1],T[-1],n);V,F=net(V,n);V=np.array(V);F=np.array(F);return dict(V=V,F=outw(V,F,C),C=C,L=s[-1],R=W.max(),n=n,hold=0,tip=tip,main=False)
# locks that lie on the original surface where two spikes leave a flat place: from angle, height to angle, height, half width
FILL=[(172,66,174,14,3.6),(204,62,216,20,3.0),(140,60,132,22,3.0),(186,30,191,-16,3.4),(160,24,153,-18,3.0),(214,22,221,-14,3.0),(84,74,62,40,3.2),(110,66,104,36,3.0),(252,64,264,26,3.0),(292,66,304,36,2.8),
(181,-24,185,-63,3.0),(161,-24,156,-61,2.8),(202,-24,208,-61,2.8),(140,-20,134,-55,2.6),(222,-20,229,-55,2.6),(112,2,120,-32,2.6),(248,2,241,-32,2.6),(100,30,92,4,2.6),(262,26,270,2,2.6)]
def fill(a0,e0,a1,e1,w):
    n=9;q=np.linspace(0,1,n);a=np.radians(a0+(a1-a0)*q**1.3)+np.radians(5)*np.sin(q*np.pi)*np.sign(a1-a0);e=np.radians(e0+(e1-e0)*q);d=np.stack([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)],-1);W=np.interp(q,[0,.2,.5,.8,1],[.7,.95,1,.6,.0])*w;R=CAPR(np.c_[e,a%(2*np.pi)]);D_=W*.42;C=CH+d*(R+.15+.9*q**2.5)[:,None];tip=C[-1].copy();T=nz(np.gradient(C,axis=0));N=nz(d-T*(d*T).sum(1)[:,None]);B=np.cross(T,N);C,T,N,B,W,D_=C[::-1],-T[::-1],N[::-1],B[::-1],W[::-1],D_[::-1];V=[tip]
    for j in range(1,n):V+=list(C[j]+SEC_[0][:,None]*W[j]*B[j]+SEC_[1][:,None]*D_[j]*N[j])
    V,n=sink(V,C[-1],T[-1],n);V,F=net(V,n);return dict(V=V,F=outw(V,F,C),C=C,L=1,R=w,n=n,hold=0,tip=tip,main=False)
def cap():
    """closed cap under the locks, in the depth of the valleys; ends at the hairline"""
    n=44;m=17;az=np.arange(n)*2*np.pi/n;ee=np.radians(np.arange(86,-61,-3.));A,E=np.meshgrid(az,ee);dr=lambda A,E:np.stack([np.sin(A)*np.cos(E),-np.cos(A)*np.cos(E),np.sin(E)],-1);d=dr(A,E).reshape(-1,3);o=np.repeat(CH[None],len(d),0);r=ray(K,H[LF==main_],o,d,'far').reshape(A.shape);s=ray(HV_,HT_,o,d,'far').reshape(A.shape)
    h=np.isfinite(r);q=np.degrees(np.minimum(az,2*np.pi-az));el=np.radians(PchipInterpolator([0,28,45,68,84,108,130,150,180],[12,9,-4,-8,-10,-14,-36,-50,-53])(q))
    r=np.where(h,r,np.nan);r=np.where(np.isfinite(r),r,13.);mn=minimum_filter(np.pad(r,((3,3),(6,6)),'wrap') if 0 else np.concatenate([r[:,-6:],r,r[:,:6]],1),size=(3,3),mode='nearest');mn=gaussian_filter(mn,1.2,mode='nearest')[:,6:-6]-.1;mn=np.clip(np.maximum(mn,np.nan_to_num(s,nan=0)*(E<np.radians(35))+.3),9.0,17)
    V=[];top=float(mn[0].mean());V.append(CH+[0,0,top])
    from scipy.interpolate import RegularGridInterpolator as RG
    G_=RG((ee[::-1],np.r_[az,2*np.pi]),np.c_[mn,mn[:,0]][::-1],bounds_error=False,fill_value=None);SS=RG((ee[::-1],np.r_[az,2*np.pi]),np.c_[np.nan_to_num(s,nan=11.),np.nan_to_num(s[:,0],nan=11.)][::-1],bounds_error=False,fill_value=None)
    global CAPR;CAPR=lambda p:G_(np.c_[np.clip(p[:,0],ee[-1],ee[0]),p[:,1]])
    for j in range(1,m+1):
        e=np.pi/2+(el-np.pi/2)*(j/m);R=G_(np.c_[np.clip(e,ee[-1],ee[0]),az]);
        if j>=m-1:sk=SS(np.c_[np.clip(e,ee[-1],ee[0]),az]);R=np.minimum(R,sk+(.35 if j==m-1 else -.5))
        V+=list(CH+dr(az,e)*R[:,None])
    F=[[1+(j-1)*n+k,1+j*n+k,1+j*n+(k+1)%n,1+(j-1)*n+(k+1)%n] for j in range(1,m) for k in range(n)]+[[0,1+k,1+k+1,1+(k+2)%n] for k in range(0,n,2)];V=np.array(V);return V,outw(V,np.array(F),CH[None])
HV_,HT_=HD['V'],tri(HD['F'])
if __name__=='__main__':
    cv,cf=cap();tp,ax=tipse();L=[];nn=-1
    for i in tp:
        t=tube(i,ax)
        if not t:continue
        nn+=1
        if nn in DROP and '-all' not in sys.argv:continue
        t['F']=outw(t['V'],t['F'],t['C']);L.append(t)
    if '-all' not in sys.argv:L+=[traced(*x) for x in FRONT]+[fill(*x) for x in FILL]
    print('tips',len(tp),'locks',len(L));pickle.dump(L,open('locks.pkl','wb'))
    from mj import out
    VV=[cv];FF=[cf];CC=[np.tile([.25,.2,.18],(len(cv),1))];o=len(cv);rg=np.random.default_rng(3)
    for t in L:VV.append(t['V']);FF.append(t['F']+o);CC.append(np.tile(np.array([.42,.36,.33])*rg.uniform(.85,1.2),(len(t['V']),1)));o+=len(t['V'])
    V=np.concatenate(VV);F=np.concatenate(FF);np.savez('hairq.npz',V=V,Q=F,V0=K,T0=H,ncap=len(cf),nv=np.array([len(t['V']) for t in L]),nf=np.array([len(t['F']) for t in L]),M=M_,cv=len(cv));o_=dict(P=dict(cap=(cv,cf),locks=(np.concatenate(VV[1:]),np.concatenate(FF[1:])-len(cv))));pickle.dump(o_,open('hq.pkl','wb'))
    V=np.r_[V,HV_];F=np.r_[F,np.where(HD['F']<0,-1,HD['F']+o)];CC.append(np.tile([.8,.55,.4],(len(HV_),1)));out('hq.json',V,F,np.concatenate(CC));print('quads',sum(len(f) for f in FF))
