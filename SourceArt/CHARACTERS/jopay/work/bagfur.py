"""the wool of the creature bag: soft combed clumps as a height picture over the round body. bagp.py makes thin layers from it, paintbag.py paints it. Writes furmap.npz"""
import numpy as np
from multiprocessing import Pool
from scipy.spatial import cKDTree
from scipy import ndimage as nd
import bagp as B
nz=B.nz;sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1));RW,RH=2048,2048
MW,MH,MZ=B.MOUTH
def nrm(q):n=nz(np.sign(q)*np.abs(q/B.R0)**(B.PW-1)/B.R0);return nz(n*np.stack([0*q[...,0]+1,1/B.st1(q[...,1]),0*q[...,0]+1],-1))
def facem(q,g=0.):
    """1 on the smooth face: around eyes and mouth"""
    x,y,z=q[...,0],q[...,1],q[...,2];r=((np.abs(x)/(9.5+g))**3.4+(np.abs(z-.2)/(9.5+g))**3.4)**(1/3.4);return sm((1.06-r)/.12)*sm((y-2.5)/2)
def seeds():
    rg=np.random.default_rng(11);q=nz(rg.normal(size=(90000,3)));q=q*B.shape(q)[:,None];de=B.st1(q[:,1])*(q**2).sum(1);q=q[rg.random(len(q))<de/de.max()];n=nrm(q);P=B.pull(q);out=[];got=np.zeros((0,3));fm=facem(q)
    for k in range(len(q)):
        if fm[k]>.5:continue
        w=rg.choice([rg.uniform(1.5,2.0),rg.uniform(2.2,3.0)]);gap=1.05*w+.35
        if len(got) and np.linalg.norm(got-P[k],axis=1).min()<gap:continue
        x,y,z=q[k];nn=n[k];t=sm((nn[2]-.45)/.4);d=np.array([nn[0]*.5,-.30,-1.])*(1-t)+np.array([np.sign(x)*.45+nn[0],-1.,.1])*t
        if y>3 and z>6:d=np.array([x*.05,.35,-1.])*1.
        d=d+rg.normal(size=3)*.27;d=nz(d-nn*(d@nn));got=np.r_[got,P[k][None]];out.append(np.r_[P[k],d,np.cross(nn,d),w,w*rg.uniform(2.0,2.7),rg.uniform(-.22,.22),rg.uniform(.80,1.0),rg.uniform(0,100)])
        if len(out)>900:break
    return np.array(out)
_g=np.random.default_rng(3);NS=nd.gaussian_filter(_g.normal(size=(1024,1024)),(9,1.1),mode='wrap');NS/=NS.std();NS2=nd.gaussian_filter(_g.normal(size=(1024,1024)),(3,2.4),mode='wrap');NS2/=NS2.std()
smp=lambda N,a,b:nd.map_coordinates(N,[np.mod(a,1024),np.mod(b,1024)],order=1,mode='wrap')
def cell(fi):
    """pixel window of one of the six sides, and the place on the body for every pixel"""
    bx,by,bw,bh=B.BOX['body'];m=.012;x0,x1=[int(round(v*RW)) for v in(bx+bw*(fi%3)/3,bx+bw*(fi%3+1)/3)];y0,y1=[int(round(v*RH)) for v in(by+bh*(fi//3)/2,by+bh*(fi//3+1)/2)]
    X,Y=np.meshgrid((np.arange(x0,x1)+.5)/RW,(np.arange(y0,y1)+.5)/RH);u=((X-bx-m)/(bw-2*m)*3-fi%3-B.GM)/(1-2*B.GM);v=((Y-by-m)/(bh-2*m)*2-fi//3-B.GM)/(1-2*B.GM);a,b=np.tan((2*u-1)*np.pi/4),np.tan((2*v-1)*np.pi/4);one=np.ones_like(a)
    d=[(a,one,b),(-a,-one,b),(one,-a,b),(-one,a,b),(a,-b,one),(a,b,-one)][fi];d=nz(np.stack(d,-1));return (x0,x1,y0,y1),d*B.shape(d)[...,None]
def side(j):
    fi,S=j;w,q=cell(fi);sh=q.shape[:2];q=q.reshape(-1,3);P=B.pull(q);T=cKDTree(S[:,:3]+S[:,3:6]*S[:,10:11]*.5);E=np.zeros(len(q));A=np.zeros(len(q));ST=np.zeros(len(q))
    for c in np.array_split(np.arange(len(q)),24):
        I=T.query(P[c],k=16)[1];s=S[I];r=P[c][:,None]-s[...,:3];L=s[...,10];a=(r*s[...,3:6]).sum(-1)/L;b=(r*s[...,6:9]).sum(-1)-s[...,11]*L*a*a
        pr=(.70+.42*np.clip(a,0,1))*np.sqrt(np.clip(1-(np.clip(a-.50,0,1)/.50)**2.4,0,1));k=np.abs(b)/(s[...,9]*pr+1e-6);ok=(a>0)&(a<1)&(k<1);e=(.28+.72*np.clip(a,0,1)**.75)*s[...,12]*(1-np.clip(k,0,1)**3*.55)*ok;j_=e.argmax(1);R=np.arange(len(c));E[c]=np.maximum(e[R,j_],.20);A[c]=np.where(e[R,j_]>0,np.clip(a[R,j_],0,1),0)
        ST[c]=.7*smp(NS,a[R,j_]*L[R,j_]*14+s[R,j_,13]*37,b[R,j_]*34+s[R,j_,13]*91)+.3*smp(NS2,a[R,j_]*L[R,j_]*30,b[R,j_]*40+s[R,j_,13]*53)
    # free places: mouth with its lip, eyes, and a short pile over the rest of the face
    x,z=q[:,0],q[:,2];fr=q[:,1]>3;mo=((np.abs(x)/(MW+.9))**3.4+(np.abs(z-MZ)/(MH+.9))**3.4)**(1/3.4);near=np.where(fr,np.minimum(mo,np.hypot((np.abs(x)-5.4)/1.9,(z-B.EZ)/2.3)),9.);cut=sm((near-1.)/.16);fm=facem(q);lk=np.where(A>0,1.,1-fm);E=E*lk*cut+(.10*fm)*(1-lk*cut);A=A*lk*cut+(1-lk*cut)*.8
    H=np.clip(E*(1+.20*ST),.03,1);F=np.where(lk*cut<.5,1.,0.);return w,H.reshape(sh),A.reshape(sh),F.reshape(sh),ST.reshape(sh),q[:,2].reshape(sh),E.reshape(sh)
def make():
    S=seeds();print('clumps',len(S));O=np.zeros((6,RH,RW),np.float32)
    with Pool(4) as p:
        for w,*L in p.map(side,[(i,S) for i in range(6)]):
            for k,a in enumerate(L):O[k,w[2]:w[3],w[0]:w[1]]=a
    np.savez('furmap.npz',H=O[0],A=O[1],F=O[2],S=O[3],Z=O[4],E=O[5]);return O[0]
